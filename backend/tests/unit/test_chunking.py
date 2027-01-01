import re

from app.rag.chunking import split_text


def words(text):
    return len(text.split())


def split(text, **limits):
    return split_text(text, words, **({"max_tokens": 20, "overlap": 4} | limits))


def test_sections_are_not_mixed_and_know_their_headings():
    chunks = split("# Master KI\n\nIntro.\n\n## Frist\n\n15. Juli\n\n## Sprache\n\nDSH-2")
    assert [(c.heading, c.content) for c in chunks] == [
        ("Master KI", "Intro."),
        ("Master KI > Frist", "15. Juli"),
        ("Master KI > Sprache", "DSH-2"),
    ]


def test_long_section_is_split_and_every_part_keeps_the_heading():
    chunks = split("## Regeln\n\n" + " ".join(f"wort{i}" for i in range(50)))
    assert len(chunks) > 2
    assert {c.heading for c in chunks} == {"Regeln"}
    assert max(words(c.content) for c in chunks) <= 20
    joined = " ".join(c.content for c in chunks)
    assert all(f"wort{i}" in joined for i in range(50))


def test_long_table_repeats_its_column_names():
    rows = "\n".join(f"| Fach{i} | Datum{i} |" for i in range(12))
    chunks = split(f"## Fristen\n\n| Subject | Deadline |\n| --- | --- |\n{rows}")
    assert len(chunks) > 1
    assert all(c.content.startswith("| Subject | Deadline |\n| --- | --- |\n") for c in chunks)
    joined = "\n".join(c.content for c in chunks)
    assert all(joined.count(f"| Fach{i} |") == 1 for i in range(12))


def test_short_table_stays_with_its_introduction():
    [chunk] = split("## Noten\n\nEs gilt:\n\n| A | B |\n| --- | --- |\n| 1 | 2 |")
    assert chunk.content.startswith("Es gilt:") and "| 1 | 2 |" in chunk.content


def test_row_longer_than_the_limit_is_still_split():
    row = " ".join(f"wort{i}" for i in range(40))
    chunks = split(f"| A | B |\n| --- | --- |\n| {row} | x |")
    assert max(words(c.content) for c in chunks) <= 20
    assert all(any(f"wort{i}" in c.content for c in chunks) for i in range(40))


def test_parts_of_a_long_row_say_which_column_they_belong_to():
    # Cut in the middle, a row would put its cells under the wrong column names.
    row = "KI | " + " ".join(f"wort{i}" for i in range(40)) + " | 5"
    chunks = split(f"| Modul | Inhalt | | ECTS |\n| --- | --- | --- | --- |\n| {row} | |")
    assert len({c.content for c in chunks}) == len(chunks)
    assert chunks[0].content.startswith("Modul: KI\nInhalt: wort0 ")
    # Every part also says which row it is from.
    assert all(c.content.startswith("Modul: KI\n") for c in chunks)
    assert all("Inhalt: " in c.content for c in chunks if "wort" in c.content)
    assert not any("---" in c.content for c in chunks)


def test_table_with_very_long_column_names_becomes_text_without_empty_cells():
    head = " ".join(f"kopf{i}" for i in range(15))
    chunks = split(f"| {head} | | |\n| --- | --- | --- |\n| KI | | 5 |\n| ML | | 6 |\n| NLP | | 7 |")
    joined = "\n".join(c.content for c in chunks)
    assert joined.count("kopf0") == 1
    assert "KI | 5\nML | 6" in joined and "---" not in joined


def test_neighbouring_tables_keep_their_own_column_names():
    def table(name, count):
        rows = "\n".join(f"| {name}{i} | x |" for i in range(count))
        return f"| {name} | Wert |\n| --- | --- |\n{rows}"

    chunks = split(f"## A\n\n{table('Fach', 5)}\n\n{table('Test', 5)}")
    for chunk in chunks:
        for name in ("Fach", "Test"):
            has_rows = re.search(rf"{name}\d", chunk.content) is not None
            assert (f"| {name} | Wert |" in chunk.content) == has_rows


def test_paragraphs_stay_apart():
    [chunk] = split("## A\n\nEins\n\n- a\n- b\n\n| A |\n| --- |\n| 1 |\n\nEnde")
    assert chunk.content == "Eins\n\n- a\n- b\n\n| A |\n| --- |\n| 1 |\n\nEnde"


def test_page_after_an_empty_page():
    long = " ".join(f"wort{i}" for i in range(20))
    chunks = split(f"## A\n\n{long}\n\f\n\n\f\nneu0 neu1", overlap=0)
    assert next(c.page for c in chunks if "neu0" in c.content) == 3


def test_pdf_pages_are_known():
    chunks = split("## § 1\n\nEins\n\f\nzwei\n\f\n## § 2\n\nDrei")
    assert [(c.heading, c.page) for c in chunks] == [("§ 1", 1), ("§ 2", 3)]
    assert chunks[0].content.split() == ["Eins", "zwei"]


def test_page_of_a_part_in_the_middle_of_a_section():
    long = " ".join(f"wort{i}" for i in range(30))
    chunks = split(f"## § 1\n\n{long}\n\f\n{long.replace('wort', 'neu')}", overlap=0)
    assert next(c.page for c in chunks if "wort29" in c.content) == 1
    assert next(c.page for c in chunks if "neu29" in c.content) == 2
    assert not any("\f" in c.content or "⟦" in c.content for c in chunks)


def test_web_page_has_no_page_numbers():
    assert split("## A\n\nText")[0].page is None


def test_headings_without_text_give_no_chunk():
    assert split("## Expand All\n\n## Frage\n\nAntwort")[0].heading == "Frage"
