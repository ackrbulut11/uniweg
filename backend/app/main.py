"""uv run uvicorn app.main:app"""

from contextlib import asynccontextmanager
from threading import Lock, Thread

from fastapi import FastAPI
from langchain_core.embeddings import Embeddings
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.api import ask, catalog, rank, review
from app.language import LanguageMiddleware
from app.rag.llm import ChatModel, load_chat_model
from app.rag.retriever import HybridRetriever
from app.settings import Settings, get_settings


def create_app(
    settings: Settings | None = None,
    embeddings: Embeddings | None = None,
    chat: ChatModel | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    lock = Lock()
    rag: list = []

    def get_rag():
        with lock:
            if not rag:
                model = embeddings
                if model is None:
                    from app.rag.embeddings import load_embeddings

                    model = load_embeddings(settings.embedding_model, settings.embedding_revision)
                rag.extend(
                    [
                        HybridRetriever(pool=app.state.pool, embeddings=model),
                        chat or load_chat_model(settings),
                    ]
                )
        return tuple(rag)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with ConnectionPool(
            settings.database_url, min_size=1, max_size=5, kwargs={"row_factory": dict_row}
        ) as pool:
            pool.wait(timeout=10)
            app.state.pool = pool
            app.state.get_rag = get_rag
            if embeddings is None:
                # Loading the model takes up to a minute. Do it now, without delaying
                # the other pages; a question asked meanwhile waits for the lock.
                Thread(target=get_rag, daemon=True).start()
            yield

    app = FastAPI(title="uniweg", lifespan=lifespan)
    app.add_middleware(LanguageMiddleware)
    for module in (catalog, rank, ask, review):
        app.include_router(module.router, prefix="/api")
    return app


app = create_app()
