"""Splits and embeds sources that have no chunks yet.

    uv run python -m app.rag.index
    uv run python -m app.rag.index --rebuild    (after a change to the chunking)
"""

import sys
from collections.abc import Callable

import psycopg
from langchain_core.embeddings import Embeddings
from psycopg import Connection
from psycopg.rows import dict_row

from app import queries
from app.rag.chunking import Chunk, split_text
from app.rag.tables import keep_rows_of
from app.settings import get_settings


def index_sources(
    conn: Connection, embeddings: Embeddings, split: Callable[[str], list[Chunk]]
) -> int:
    """Returns the number of new chunks."""
    total = 0
    for version in queries.list_unindexed_versions(conn):
        text = version["content"]
        if version["program"] is None:
            text = keep_rows_of(version["university_programs"], text)
        chunks = split(text)
        vectors = embeddings.embed_documents([_embedded_text(version, c) for c in chunks])
        with conn.transaction():
            queries.insert_chunks(conn, version["source_version_id"], chunks, vectors)
        total += len(chunks)
    return total


def _embedded_text(version: dict, chunk: Chunk) -> str:
    """A passage such as "bis 15. Juli" means little without the place it comes from."""
    origin = ", ".join(filter(None, [version["university"], version["program"]]))
    return "\n".join(filter(None, [origin, chunk.heading, chunk.content]))


def main() -> None:
    from app.rag.embeddings import load_embeddings, load_tokenizer

    settings = get_settings()
    model = (settings.embedding_model, settings.embedding_revision)
    embeddings, tokenizer = load_embeddings(*model), load_tokenizer(*model)

    def count(text: str) -> int:
        return len(tokenizer.encode(text, add_special_tokens=False, verbose=False))

    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        with conn.transaction():
            if "--rebuild" in sys.argv:
                queries.delete_all_chunks(conn)
            added = index_sources(conn, embeddings, lambda text: split_text(text, count))
    print(f"added {added} chunks")


if __name__ == "__main__":
    main()
