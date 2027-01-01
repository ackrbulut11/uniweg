"""Our own SQL search behind LangChain's retriever interface."""

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.retrievers import BaseRetriever
from psycopg_pool import ConnectionPool

from app import queries


class PgVectorRetriever(BaseRetriever):
    pool: ConnectionPool
    embeddings: Embeddings
    k: int = 5

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        vector = self.embeddings.embed_query(query)
        with self.pool.connection() as conn:
            rows = queries.search_chunks_by_vector(conn, vector, self.k)
        return [Document(page_content=row.pop("content"), metadata=row) for row in rows]
