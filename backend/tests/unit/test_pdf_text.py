import pytest
from fpdf import FPDF

from app.sources.pdf_text import PAGE_BREAK, UnreadablePdf, page_number, pdf_to_text

FILLER = "Die Hochschule regelt das Studium in dieser Satzung im Einzelnen. " * 6


def make_pdf(*pages, table=None, header=None):
    pdf = FPDF()
    pdf.set_font("Helvetica", size=11)
    for number, lines in enumerate(pages, start=1):
        pdf.add_page()
        if header:
            pdf.cell(text=header, new_x="LMARGIN", new_y="NEXT")
        for line in lines:
            pdf.multi_cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
        if table and number == 1:
            with pdf.table() as grid:
                for row in table:
                    cells = grid.row()
                    for cell in row:
                        cells.cell(cell)
        if header:
            pdf.set_y(-25)
            pdf.cell(text=f"Seite {number} von {len(pages)}")
    return bytes(pdf.output())


def test_pages_are_separated_and_can_be_found_again():
    text = pdf_to_text(make_pdf([FILLER, "Erste Regel"], [FILLER, "Zweite Regel"]))
    assert text.count(PAGE_BREAK) == 1
    assert page_number(text, text.index("Erste Regel")) == 1
    assert page_number(text, text.index("Zweite Regel")) == 2


def test_title_at_the_top_of_a_page_starts_its_own_line():
    text = pdf_to_text(make_pdf([FILLER], ["§ 6 Niederschrift", FILLER]))
    assert "\n## § 6 Niederschrift\n" in text


def test_repeated_header_and_page_numbers_are_removed():
    text = pdf_to_text(make_pdf(*[[f"Inhalt {n}", FILLER] for n in "abcd"], header="Satzung KI"))
    assert "Satzung KI" not in text
    assert "Seite 2" not in text
    assert "Inhalt c" in text


def test_section_titles_become_headings():
    lines = [
        "§ 4 Zugang zum Studium",
        "(1) Nachzuweisen sind 180 ECTS-Punkte nach",
        "§ 5 Abs. 2 und der Note.",
        "§ 6 Fristen ........ 12",
        "Anlage 2 Eignungsverfahren",
        FILLER,
    ]
    headings = [line for line in pdf_to_text(make_pdf(lines)).splitlines() if line[:1] == "#"]
    assert headings == ["## § 4 Zugang zum Studium", "## Anlage 2 Eignungsverfahren"]


def test_reference_in_the_middle_of_a_sentence_is_not_a_heading():
    lines = [
        "Die Teilnahme am Verfahren setzt neben dem Vorliegen der Voraussetzungen nach",
        "§ 4 FSB voraus, dass die Unterlagen vorliegen.",
        "Appendix I of these provisions contains the plan.",
        "§ 42 Qualifikation zum Masterstudium, Nachweise,",
        FILLER,
    ]
    headings = [line for line in pdf_to_text(make_pdf(lines)).splitlines() if line[:1] == "#"]
    assert headings == ["## § 42 Qualifikation zum Masterstudium, Nachweise,"]


def test_titles_after_short_lines_and_long_words_are_found():
    lines = [
        FILLER,
        "2. Teil: Schlussvorschriften",
        "§ 8 Abschlussbereich: Master-Thesis",
        "Article 1",
        "for § 17a (2): Entry competencies",
    ]
    headings = [line for line in pdf_to_text(make_pdf(lines)).splitlines() if line[:1] == "#"]
    assert headings == [
        "## § 8 Abschlussbereich: Master-Thesis",
        "## Article 1",
        "## for § 17a (2): Entry competencies",
    ]


def test_wrapped_line_of_the_table_of_contents_is_not_a_heading():
    lines = ["§ 4 Zulassung zum Verfahren,", "Umfang und Inhalt .......... 9", FILLER]
    assert "#" not in pdf_to_text(make_pdf(lines))


def test_no_word_is_lost_when_tables_overlap():
    pdf = FPDF()
    pdf.set_font("Helvetica", size=11)
    pdf.add_page()
    pdf.multi_cell(0, 6, FILLER, new_x="LMARGIN", new_y="NEXT")
    # Two grids side by side that start and end at different heights.
    for x, y, name in ((10, 80, "links"), (110, 92, "rechts")):
        for row in range(3):
            for column in range(2):
                pdf.set_xy(x + 40 * column, y + 10 * row)
                pdf.cell(40, 10, f"{name}{row}{column}", border=1)
    text = pdf_to_text(bytes(pdf.output()))
    for name in ("links", "rechts"):
        for cell in ("00", "01", "10", "11", "20", "21"):
            assert f"{name}{cell}" in text


def test_words_split_at_the_end_of_a_line_are_joined():
    lines = ["müs-", "sen", "Master-", "Studiengang", "Bachelor-", "und Master", "2026-", "27", FILLER]
    text = pdf_to_text(make_pdf(lines))
    assert "müssen" in text
    assert "Master-Studiengang" in text
    assert "Bachelor- und Master" in text
    assert "2026-\n27" in text  # never guess with numbers


def test_table_keeps_its_rows():
    table = [("Bereich", "ECTS"), ("Mathematik", "30"), ("Informatik", "60")]
    text = pdf_to_text(make_pdf([FILLER], table=table))
    assert "| Mathematik | 30 |" in text
    assert text.count("Mathematik") == 1


def test_pdf_without_readable_text_is_reported():
    with pytest.raises(UnreadablePdf):
        pdf_to_text(make_pdf(["Seite 42"], ["Seite 43"]))


def test_damaged_pdf_is_reported():
    with pytest.raises(UnreadablePdf):
        pdf_to_text(b"%PDF-1.7 broken")


def test_struck_through_text_is_no_longer_valid_and_left_out():
    pdf = FPDF()
    pdf.set_font("Helvetica", size=11)
    pdf.add_page()
    pdf.multi_cell(0, 6, FILLER, new_x="LMARGIN", new_y="NEXT")
    pdf.cell(text="Nachzuweisen sind ")
    left, top = pdf.get_x(), pdf.get_y()
    pdf.cell(text="120 ECTS ")
    pdf.line(left + 1, top + 2.1, left + pdf.get_string_width("120 ECTS") + 1, top + 2.1)
    pdf.cell(text="180 ECTS ")
    pdf.set_font(style="U")
    pdf.cell(text="in Informatik")
    # A rule that only touches one letter, such as a footnote mark at a table border.
    y = pdf.get_y() + 20
    pdf.text(30, y, "b")
    pdf.line(20, y - 1.3, 150, y - 1.3)
    text = pdf_to_text(bytes(pdf.output()))
    assert "Nachzuweisen sind 180 ECTS in Informatik" in text
    assert text.endswith("b")


def test_empty_page_is_accepted():
    text = pdf_to_text(make_pdf([FILLER * 3, "Erste Regel"], [], [FILLER * 3, "Zweite Regel"]))
    assert "Erste Regel" in text and "Zweite Regel" in text
