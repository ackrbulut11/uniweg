"""Our own SQL search behind LangChain's retriever interface."""

from itertools import chain, zip_longest

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.retrievers import BaseRetriever
from psycopg_pool import ConnectionPool

from app import queries
from app.rag.query import understand

MAX_PASSAGES = 10


class HybridRetriever(BaseRetriever):
    """Searches by meaning and by words in the pages of the universities that are named.

    The two switches exist for the evaluation, which measures what each part adds.
    """

    pool: ConnectionPool
    embeddings: Embeddings
    k: int = 5
    use_keywords: bool = True
    use_targets: bool = True

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        understood = understand(query)
        scopes, text = [{}], query
        if self.use_targets and understood.targets:
            scopes, text = [vars(target) for target in understood.targets], understood.topic
        # Each side of a comparison gets its own k places, as long as the prompt stays short.
        per_side = min(self.k, max(2, MAX_PASSAGES // len(scopes)))
        embedding = self.embeddings.embed_query(text)
        with self.pool.connection() as conn:
            results = [
                queries.search_chunks(
                    conn,
                    embedding=embedding,
                    concepts=understood.concepts if self.use_keywords else (),
                    own_words=understood.own_words if self.use_keywords else (),
                    limit=per_side,
                    **scope,
                )
                for scope in scopes
            ]
        # A comparison takes the best passage of each side in turn. Otherwise the side
        # with the longer documents could fill every place.
        in_turn = chain.from_iterable(zip_longest(*results))
        rows = {row["chunk_id"]: row for row in in_turn if row}
        return [
            Document(page_content=row.pop("content"), metadata=row)
            for row in rows.values()
        ]
