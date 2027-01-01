"""The search SQL and the retriever on a few invented pages."""

import hashlib

import pytest
from langchain_core.embeddings import Embeddings
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import queries
from app.rag.chunking import Chunk
from app.rag.index import index_sources
from app.rag.retriever import HybridRetriever
from app.seed_examples import seed_examples
from app.sources.fetch import sync_sources
from app.sources.source_list import Source

WUE, FAU = "Universität Würzburg", "FAU Erlangen-Nürnberg"
PAGES = {
    "wuerzburg-ki": (WUE, "KI", ["Studiengebühren entfallen KI", "Bewerbungsfrist KI 15. Juli"]),
    "wuerzburg-informatik": (WUE, "Informatik", ["Studiengebühren entfallen", "Bewerbungsfrist 15. März"]),
    "fau-ai": (FAU, "AI", ["Tuition fees are 4000 euros", "The application period ends in May"]),
}


class ByFirstLetter(Embeddings):
    """Similar means: starts with the same letter. Enough to tell the two searches apart."""

    def embed_query(self, text):
        return [1.0 if i == ord(text.strip()[0].lower()) % 384 else 0.01 for i in range(384)]

    def embed_documents(self, texts):
        # Skips the line with university and program that the index puts in front.
        return [self.embed_query(text.split("\n")[-1]) for text in texts]


@pytest.fixture
def search(settings, conn):
    sources = [
        Source(key, university, program, "master", ["all"], f"https://x.de/{key}", "faq")
        for key, (university, program, _) in PAGES.items()
    ]
    ids = sync_sources(conn, sources)
    for key, (_, _, lines) in PAGES.items():
        text = "\n".join(lines)
        digest = hashlib.sha256(text.encode()).hexdigest()
        queries.add_source_version(conn, ids[f"{key}-faq"], digest, text)

    def split(text):
        return [Chunk("Infos", line, None) for line in text.split("\n")]

    index_sources(conn, ByFirstLetter(), split)
    with ConnectionPool(
        settings.database_url, min_size=1, kwargs={"row_factory": dict_row}
    ) as pool:

        def run(question, **options):
            retriever = HybridRetriever(pool=pool, embeddings=ByFirstLetter(), **options)
            return retriever.invoke(question)

        run.conn, run.split = conn, split
        yield run


def test_turkish_word_finds_the_german_page(search):
    found = search("Würzburg KI ücret", k=1)
    assert found[0].page_content == "Studiengebühren entfallen KI"
    # Without the keyword search this question goes by its first letter only.
    assert search("zzz ücret", k=1, use_keywords=False)[0].page_content != found[0].page_content


def test_rare_word_counts_more_than_a_word_found_everywhere(settings, conn, search):
    version = conn.execute("SELECT min(source_version_id) AS id FROM source_versions").fetchone()
    texts = ["Bachelor Bachelor Bachelor Bachelor"] * 5 + ["Bachelor VPD"]
    chunks = [Chunk("", text, None) for text in texts]
    conn.execute("DELETE FROM chunks")
    queries.insert_chunks(conn, version["id"], chunks, [[1.0] * 384] * len(chunks))
    concepts = [("Bachelor", "Bachelorabschluss"), ("VPD",)]
    # Every chunk is equally close in meaning, so only the words decide.
    found = queries.search_chunks(conn, embedding=[1.0] * 384, concepts=concepts, limit=6)
    by_words = sorted(found, key=lambda row: -row["word_score"])
    assert by_words[0]["content"] == "Bachelor VPD"


def test_turkish_word_is_not_stemmed_as_if_it_were_german(settings, conn, search):
    version = conn.execute("SELECT min(source_version_id) AS id FROM source_versions").fetchone()
    conn.execute("DELETE FROM chunks")
    texts = ["Diese Regeln gelten immer", "Ein VPD ist nötig"]
    chunks = [Chunk("", text, None) for text in texts]
    queries.insert_chunks(conn, version["id"], chunks, [[1.0] * 384] * 2)

    def found(*words):
        rows = queries.search_chunks(conn, embedding=[1.0] * 384, own_words=words, limit=2)
        return [row["content"] for row in rows if row["word_score"] > 0]

    assert found("gelen") == []  # Turkish for "coming"; its German stem is that of "gelten"
    assert found("vpd") == ["Ein VPD ist nötig"]


def _replace_chunks(conn, texts_by_source, vectors=None):
    """Puts these texts, in this order, into the first sources of the test pages."""
    conn.execute("DELETE FROM chunks")
    versions = conn.execute("SELECT source_version_id AS id FROM source_versions ORDER BY id")
    for version, texts in zip(versions.fetchall(), texts_by_source, strict=False):
        chunks = [Chunk("", text, None) for text in texts]
        queries.insert_chunks(conn, version["id"], chunks, vectors or [[1.0] * 384] * len(texts))


def test_one_long_document_does_not_take_all_places(conn, search):
    long, short = [f"VPD VPD {n}" for n in range(6)], ["Ein VPD ist für Bewerbungen aus Drittstaaten nötig"]
    _replace_chunks(conn, [long, short])

    def found(limit):
        rows = queries.search_chunks(
            conn, embedding=[1.0] * 384, own_words=["VPD"], limit=limit
        )
        return [row["content"] for row in rows]

    # The short document is worse by words and by meaning, but the long one gets only 3 places.
    assert found(5)[3] == short[0]
    # Nothing is lost: with more places the rest of the long document follows.
    assert sorted(found(10)) == sorted(long + short)


def test_order_of_the_word_search_counts_more(conn, search):
    texts = ["VPD", "VPD VPD VPD", "Studium"]
    # By meaning "VPD" is first and "VPD VPD VPD" second, by words it is the other way.
    near = [[1.0, i] + [0.0] * 382 for i in (0.5, 1.0, 2.0)]
    _replace_chunks(conn, [texts], near)
    query = [1.0] + [0.0] * 383
    rows = queries.search_chunks(conn, embedding=query, own_words=["VPD"], limit=5)
    assert [row["content"] for row in rows][:2] == ["VPD VPD VPD", "VPD"]


def test_only_the_named_university_and_program_are_searched(search):
    found = search("Würzburg Informatik ücret", k=10)
    assert {doc.metadata["program"] for doc in found} == {"Informatik"}
    assert len(search("ücret", k=10)) == 6


def test_names_do_not_count_in_the_search_by_meaning(search):
    # Without the names the question starts with B, like the passage about the deadline.
    found = search("Würzburg Informatik Bewerbung", k=1, use_keywords=False)
    assert found[0].page_content == "Bewerbungsfrist 15. März"


def test_comparison_gets_passages_of_both_sides(search):
    found = search("FAU ile Würzburg KI ücret farkı", k=2)
    programs = [doc.metadata["program"] for doc in found]
    # Each side has its own k places, and the sides take turns.
    assert sorted(programs) == ["AI", "AI", "KI", "KI"]
    assert programs[0] != programs[1]


def test_many_universities_share_a_limited_number_of_places(search):
    question = "Würzburg, FAU, UTN, Darmstadt ve Frankfurt ücretleri"
    assert len(search(question, k=5)) <= 10


def test_no_passage_comes_twice(search):
    ids = [doc.metadata["chunk_id"] for doc in search("Würzburg KI ve Informatik ücret", k=10)]
    assert len(ids) == len(set(ids)) == 4


@pytest.mark.parametrize("question", ["' | & ! <-> :* \\", "ücret' OR 1=1 --", "a:b (c & !", "???"])
def test_special_characters_in_a_question_are_harmless(search, question):
    assert search(question, k=3)


def test_result_carries_what_a_citation_needs(search):
    metadata = search("FAU ücret", k=1)[0].metadata
    assert metadata["url"] == "https://x.de/fau-ai"
    assert metadata["heading"] == "Infos" and metadata["page"] is None
    assert metadata["university"] == FAU and metadata["fetched_at"]


def test_examples_disappear_as_soon_as_real_pages_exist(search):
    seed_examples(search.conn)
    index_sources(search.conn, ByFirstLetter(), search.split)
    assert not any(doc.metadata["is_example"] for doc in search("ücret", k=50))
