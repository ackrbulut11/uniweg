"""Splits a source text by its headings, and long sections further by length.

LangChain does the splitting. Around it we keep what a passage needs to be understood
on its own: the heading path, the page of a PDF and the column names of a table.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from itertools import groupby, zip_longest

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

# With the heading path in front this stays well below the 512 tokens e5 can read.
MAX_TOKENS = 200
OVERLAP = 30
MAX_HEADING_CHARACTERS = 300

_PAGE = re.compile(r"⟦(\d+)⟧")
_PAGES_AT_START = re.compile(r"(?:⟦\d+⟧\s*)+")
_HEADINGS = [("#" * level, str(level)) for level in range(1, 7)]


@dataclass(frozen=True)
class Chunk:
    heading: str  # "Bewerbung > Fristen", empty above the first heading
    content: str
    page: int | None  # None for web pages


def split_text(
    text: str, count: Callable[[str], int], max_tokens: int = MAX_TOKENS, overlap: int = OVERLAP
) -> list[Chunk]:
    """count returns the length of a text in tokens of the embedding model."""

    def by_length(limit: int) -> RecursiveCharacterTextSplitter:
        return RecursiveCharacterTextSplitter(
            chunk_size=limit, chunk_overlap=min(overlap, limit // 4), length_function=count
        )

    is_paged = "\f" in text
    page = 1
    chunks = []
    sections = MarkdownHeaderTextSplitter(_HEADINGS).split_text(_number_pages(text))
    for section in sections:
        heading = " > ".join(section.metadata.values())[:MAX_HEADING_CHARACTERS]
        # The heading splitter writes a blank line as two spaces at the end of a line.
        content = section.page_content.replace("  \n", "\n\n")
        for part in _split_section(content, by_length, count, max_tokens):
            marked = [int(number) for number in _PAGE.findall(part)]
            # A part that contains the start of page 5 begins on page 4, unless the
            # new page is the first thing in it.
            if start := _PAGES_AT_START.match(part.strip()):
                page = int(_PAGE.findall(start.group())[-1])
            elif marked:
                page = marked[0] - 1
            content = _PAGE.sub("", part).strip()
            if content:
                chunks.append(Chunk(heading, content, page if is_paged else None))
            if marked:
                page = marked[-1]
    return chunks


def _number_pages(text: str) -> str:
    """The splitter drops form feeds, so page starts travel as visible marks."""
    first, *others = text.split("\f")
    return first + "".join(f"⟦{n}⟧{page}" for n, page in enumerate(others, start=2))


def _split_section(text, by_length, count, max_tokens) -> list[str]:
    if count(text) <= max_tokens:
        return [text]
    parts = []
    for is_table, lines in groupby(text.splitlines(), key=lambda line: line.startswith("|")):
        block = list(lines)
        if is_table and len(block) > 2:
            parts += _split_table(block, by_length, count, max_tokens)
        else:
            parts += by_length(max_tokens).split_text("\n".join(block))
    return parts


def _split_table(lines, by_length, count, max_tokens) -> list[str]:
    """Every part repeats the column names, so that no value stands without its meaning."""
    head, rows = lines[:2], lines[2:]
    names = _cells(head[0])
    if count(head[0]) > max_tokens // 2:
        # Too long to repeat. These are wide tables of PDFs with mostly empty cells.
        filled = [" | ".join(filter(None, _cells(row))) for row in [head[0], *rows]]
        return _pack(filled, by_length, count, max_tokens)
    parts, current = [], []
    for row in rows:
        if current and count("\n".join([*head, *current, row])) > max_tokens:
            parts.append("\n".join([*head, *current]))
            current = []
        if count("\n".join([*head, row])) > max_tokens:
            parts += _split_row(names, _cells(row), by_length, count, max_tokens)
        else:
            current.append(row)
    return [*parts, "\n".join([*head, *current])] if current else parts


def _split_row(names, cells, by_length, count, max_tokens) -> list[str]:
    """A row that is too long for one part: one line "column: value" for each cell."""
    values = [
        (f"{name}: " if name else "", cell)
        for name, cell in zip_longest(names, cells, fillvalue="")
        if cell
    ]
    first = "".join(values[0])
    # The first cell says what the row is about, so every part begins with it.
    label = first if count(first) <= max_tokens // 4 else ""
    room = max_tokens - count(label)
    lines = []
    for name, cell in values[1:] if label else values:
        if count(name + cell) <= room:
            lines.append(name + cell)
        else:
            lines += [name + piece for piece in by_length(room - count(name)).split_text(cell)]
    return ["\n".join(filter(None, [label, part])) for part in _pack(lines, by_length, count, room)]


def _pack(lines, by_length, count, max_tokens) -> list[str]:
    """Joins lines to parts that are as long as allowed."""
    parts = []
    for line in filter(None, lines):
        if parts and count(joined := f"{parts[-1]}\n{line}") <= max_tokens:
            parts[-1] = joined
        else:
            parts += by_length(max_tokens).split_text(line)
    return parts


def _cells(row: str) -> list[str]:
    return [cell.strip() for cell in row.strip().strip("|").split("|")]
