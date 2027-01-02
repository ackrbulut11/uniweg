"""PDF -> plain text with section headings, tables and page breaks."""

import io
import re
from collections import Counter

import pdfplumber

from app.sources.html_text import clean_cell, table_to_markdown, tidy

# A form feed counts as whitespace, so a quote may run over the end of a page.
PAGE_BREAK = "\n\f\n"
MIN_CHARACTERS_PER_PAGE = 200

_HEADING = re.compile(
    r"(§ ?\d+ ?[a-z]? (?!(Abs|Satz|Nr|Nummer|S)\b)[A-ZÄÖÜ]"
    r"|for § ?\d[^:]{0,30}: \S"  # TU Darmstadt: "for § 17a (2): Entry competencies"
    r"|Article \d+$"
    r"|(Anlage|Anhang|Abschnitt|Teil|Appendix|Annex) [A-Z\d]+\b(?! [a-zäöü]))"
)
_LETTER = r"[^\W\d_]"
_TABLE_OF_CONTENTS = re.compile(r"(\.\s?){4,}\s*\d*$")


class UnreadablePdf(Exception):
    pass


def pdf_to_text(content: bytes) -> str:
    try:
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            pages = []
            for page in pdf.pages:
                pages.append(_page_text(_without_struck_text(page)))
                page.close()  # frees memory; regulations can have 200 pages
    except Exception as error:  # pdfminer raises many unrelated types
        raise UnreadablePdf(f"PDF açılamadı ({type(error).__name__})") from error

    pages = _without_running_lines(pages)
    if sum(map(len, pages)) < MIN_CHARACTERS_PER_PAGE * len(pages):
        raise UnreadablePdf("PDF'te okunabilir metin yok, taranmış olabilir")
    return PAGE_BREAK.join(tidy(_join_split_words(_mark_headings(page))) for page in pages)


def page_number(text: str, position: int) -> int:
    return text.count("\f", 0, position) + 1


def _without_struck_text(page):
    """Leaves out text with a line through it. Some universities publish regulations with
    their changes marked, and a deleted rule must not be quoted as if it were valid."""
    struck = set()
    for line in page.lines + page.rects:
        if line["height"] > 2 or line["width"] < 2:
            continue
        y = (line["top"] + line["bottom"]) / 2
        crossed = [
            char
            for char in page.chars
            if line["x0"] - 1 <= (char["x0"] + char["x1"]) / 2 <= line["x1"] + 1
            and char["top"] + 0.25 * char["height"] < y < char["bottom"] - 0.25 * char["height"]
        ]
        # A table border can touch a letter, but it does not run through text all along.
        if sum(char["width"] for char in crossed) > 0.7 * line["width"]:
            struck |= {_place(item) for item in [line, *crossed]}
    return page.filter(lambda item: _place(item) not in struck) if struck else page


def _place(item: dict) -> tuple:
    return item["object_type"], item["x0"], item["top"], item["x1"], item["bottom"]


def _page_text(page) -> str:
    """Page with its tables as rows. Falls back to plain text when a complicated
    table would cost a single word."""
    plain, structured = page.extract_text(), _with_tables(page)
    return structured if not _words(plain) - _words(structured) else plain


def _words(text: str) -> Counter:
    return Counter(re.findall(r"\w+", text))


def _with_tables(page) -> str:
    """Text above, inside and below each table, in reading order."""
    parts, top = [], page.bbox[1]
    left, _, right, bottom = page.bbox
    for table in sorted(page.find_tables(), key=lambda t: t.bbox[1]):
        rows = [[clean_cell(cell or "") for cell in row] for row in table.extract()]
        if len(rows) < 2 or max(map(len, rows)) < 2 or table.bbox[1] < top:
            continue  # a frame around text, or a table inside another one
        if table.bbox[1] > top:
            parts.append(page.crop((left, top, right, table.bbox[1])).extract_text())
        parts.append(f"\n{table_to_markdown(rows)}\n")
        top = min(table.bbox[3], bottom)
    if top < bottom:
        parts.append(page.crop((left, top, right, bottom)).extract_text())
    return "\n".join(part for part in parts if part)


def _without_running_lines(pages: list[str]) -> list[str]:
    """Removes headers, footers and page numbers: lines at the edge of at least half
    of the pages that differ only in their numbers."""
    if len(pages) < 3:
        return pages

    def shape(line: str) -> str:
        return re.sub(r"\d+", "0", line.strip())

    def edges(lines: list[str]) -> set[int]:
        return {i for i in (0, 1, len(lines) - 2, len(lines) - 1) if 0 <= i < len(lines)}

    split = [page.splitlines() for page in pages]
    counts = Counter(s for lines in split for s in {shape(lines[i]) for i in edges(lines)})
    repeated = {s for s, n in counts.items() if s and n * 2 >= len(pages)}
    return [
        "\n".join(
            line
            for i, line in enumerate(lines)
            if not (i in edges(lines) and shape(line) in repeated)
        )
        for lines in split
    ]


def _mark_headings(page: str) -> str:
    lines, previous = [], ""
    source = [line.strip() for line in page.splitlines()]
    width = max((len(line) for line in source if not line.startswith("|")), default=0)
    # Not strict: an empty page has no lines at all.
    for text, following in zip(source, [*source[1:], ""], strict=False):
        line = text
        # A title can wrap in the table of contents; the dots are then on its second line.
        is_table_of_contents = _TABLE_OF_CONTENTS.search(text) or _TABLE_OF_CONTENTS.search(
            following
        )
        # "... nach" + "§ 4 FSB voraus" is one sentence, not a new section. A sentence
        # only continues on the next line when its own line is full.
        inside_sentence = (
            re.search(rf"({_LETTER}|,|-)$", previous) and len(previous) > 0.7 * width
        )
        if (
            _HEADING.match(text)
            and len(text) <= 120
            and not is_table_of_contents
            and not inside_sentence
            and not text.endswith((".", ";"))
        ):
            line = f"\n## {text}\n"
        lines.append(line)
        previous = text
    return "\n".join(lines)


def _join_split_words(text: str) -> str:
    # "Bachelor-" + "und Master": the hyphen belongs to the word.
    text = re.sub(rf"(?<={_LETTER})-\n(?=(und|oder|bzw|sowie|and|or)\b)", "- ", text)
    # "Master-" + "Studiengang": a compound. "müs-" + "sen": one word.
    text = re.sub(rf"(?<={_LETTER})-\n(?=[A-ZÄÖÜ])", "-", text)
    return re.sub(rf"(?<={_LETTER})-\n(?={_LETTER})", "", text)
