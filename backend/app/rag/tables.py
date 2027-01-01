"""University-wide pages often list every program in one table. Ninety rows about other
programs would fill the search results, so only the rows of our programs are indexed.
The stored source text is not changed."""

import re
from itertools import groupby

from app.rag.query import folded


def keep_rows_of(programs: list[str], text: str) -> str:
    names = [folded(re.sub(r"\(.*?\)", "", name)).strip() for name in programs]

    def is_ours(row: str) -> bool:
        return folded(row.strip("| ")).startswith(tuple(names))

    blocks = [
        (is_table, list(lines))
        for is_table, lines in groupby(text.split("\n"), key=lambda line: line.startswith("|"))
    ]
    # Tables of one kind share their columns, except that the first one may be called
    # "Subject" here and "Master's program" there.
    listing = {
        _columns(lines) for is_table, lines in blocks if is_table and any(map(is_ours, lines[2:]))
    }
    kept = []
    for is_table, lines in blocks:
        if is_table and _columns(lines) in listing:
            rows = [row for row in lines[2:] if is_ours(row)]
            lines = [*lines[:2], *rows] if rows else []
        kept += lines
    return "\n".join(kept)


def _columns(table: list[str]) -> str:
    return table[0].split("|", 2)[-1]
