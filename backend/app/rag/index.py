"""Splits and embeds sources that have no chunks yet.

    uv run python -m app.rag.index
"""

from collections.abc import Callable

import psycopg
from langchain_core.embeddings import Embeddings
from psycopg import Connection
from psycopg.rows import dict_row

from app import queries
from app.settings import get_settings


def index_sources(
    conn: Connection, embeddings: Embeddings, split: Callable[[str], list[str]]
) -> int:
    """Returns the number of new chunks."""
    total = 0
    for version in queries.list_unindexed_versions(conn):
        texts = split(version["content"])
        with conn.transaction():
            queries.insert_chunks(
                conn, version["source_version_id"], texts, embeddings.embed_documents(texts)
            )
        total += len(texts)
    return total


def main() -> None:
    from app.rag.chunking import split_text
    from app.rag.embeddings import load_embeddings, load_tokenizer

    settings = get_settings()
    model = (settings.embedding_model, settings.embedding_revision)
    embeddings, tokenizer = load_embeddings(*model), load_tokenizer(*model)
    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        count = index_sources(conn, embeddings, lambda content: split_text(content, tokenizer))
    print(f"added {count} chunks")


if __name__ == "__main__":
    main()
