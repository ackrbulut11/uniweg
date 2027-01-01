"""HTML page -> plain text with Markdown headings, lists and tables."""

import json
import re
from collections.abc import Iterator

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify

_NOISE = ["script", "style", "noscript", "template", "svg", "iframe", "nav", "footer"]
_BLOCK_HTML = re.compile(r"\s*<(p|ul|ol|dl|table|div|h[1-6])\b", re.IGNORECASE)


def html_to_text(content: bytes) -> str:
    soup = BeautifulSoup(content, "lxml")  # also detects the encoding
    hidden = _page_data_html(soup)
    root = soup.find("main") or soup.find(attrs={"role": "main"})
    if root is None:
        root = soup.body or soup
        for header in root.find_all("header"):
            header.decompose()
    text = _to_markdown(root)
    if hidden:
        extra = _without_known_sections(_to_markdown(BeautifulSoup(hidden, "lxml")), text)
        text = f"{text}\n\n{extra}".strip()
    return text


def _to_markdown(root: Tag) -> str:
    for tag in root.find_all(_NOISE):
        tag.decompose()
    tables = []
    # Innermost tables first, so an outer table sees plain text in its cells.
    for table in reversed(root.find_all("table")):
        tables.append(table_to_markdown(_table_rows(table)))
        marker = BeautifulSoup(f"<p>@@TABLE{len(tables) - 1}@@</p>", "lxml").p
        table.replace_with(marker)
    text = markdownify(
        str(root),
        heading_style="ATX",
        bullets="-",
        # Only the words matter: markup inside a sentence would break the quote check.
        strip=["a", "img", "b", "strong", "i", "em", "code", "sub", "sup", "del", "s"],
        escape_asterisks=False,
        escape_underscores=False,
        escape_misc=False,
    )
    for number in range(len(tables) - 1, -1, -1):
        text = text.replace(f"@@TABLE{number}@@", tables[number])
    return tidy(text)


def tidy(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    lines = [re.sub(r"[ \t]+", " ", line).rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


# --- Tables


def table_to_markdown(rows: list[list[str]]) -> str:
    rows = [row for row in rows if any(row)]
    if not rows:
        return ""
    width = max(map(len, rows))
    lines = [f"| {' | '.join(row + [''] * (width - len(row)))} |" for row in rows]
    return "\n".join([lines[0], f"|{' --- |' * width}", *lines[1:]])


def clean_cell(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().replace("|", "/")


def _span(cell: Tag, name: str) -> int:
    value = str(cell.get(name, "1"))
    return min(max(int(value), 1), 200) if value.isdigit() else 1


def _table_rows(table: Tag) -> list[list[str]]:
    """Merged cells are repeated in every row and column they cover, so that each row
    makes sense on its own."""
    grid: dict[tuple[int, int], str] = {}
    own_rows = [tr for tr in table.find_all("tr") if tr.find_parent("table") is table]
    for y, tr in enumerate(own_rows):
        x = 0
        for cell in tr.find_all(["td", "th"], recursive=False):
            while (y, x) in grid:
                x += 1
            text = clean_cell(cell.get_text(" "))
            for dy in range(min(_span(cell, "rowspan"), len(own_rows) - y)):
                for dx in range(_span(cell, "colspan")):
                    grid[y + dy, x + dx] = text
            x += _span(cell, "colspan")
    width = max((x for _, x in grid), default=-1) + 1
    return [[grid.get((y, x), "") for x in range(width)] for y in range(len(own_rows))]


# --- Next.js page data
#
# Some sites (Frankfurt) send collapsed sections only as data for JavaScript:
#   self.__next_f.push([1, "1a:T30,<p>...</p>9:{\"headline\": ..., \"text\": \"$1a\"}\n"])
# The pushed strings form one stream of rows "id:json\n" or "id:T<hex length>,<text>",
# and "$1a" in the JSON refers to row 1a.

_PUSH = re.compile(r"self\.__next_f\.push\((.*)\)\s*;?\s*$", re.DOTALL)
_ROW_ID = re.compile(rb"([0-9a-f]+):")
_TEXT_ROW = re.compile(rb"T([0-9a-f]+),")
_SKIPPED_KEYS = {"footer", "header", "breadcrumbs", "seo", "topicPageRoot"}


def _page_data_html(soup: BeautifulSoup) -> str:
    stream = ""
    for script in soup.find_all("script"):
        match = _PUSH.match((script.string or "").strip())
        if not match:
            continue
        try:
            pushed = json.loads(match[1])
        except ValueError:
            continue
        if len(pushed) == 2 and pushed[0] == 1 and isinstance(pushed[1], str):
            stream += pushed[1]
    texts, objects = _read_rows(stream.encode())
    return "".join(piece for obj in objects for piece in _sections(obj, texts))


def _read_rows(data: bytes) -> tuple[dict[str, str], list]:
    texts, objects, position = {}, [], 0
    while position < len(data):
        match = _ROW_ID.match(data, position)
        if not match:  # a hint for the browser; rows end with a line break
            line_end = data.find(b"\n", position)
            position = len(data) if line_end < 0 else line_end + 1
            continue
        row_id, start = match[1].decode(), match.end()
        if text_row := _TEXT_ROW.match(data, start):
            position = text_row.end() + int(text_row[1], 16)
            texts[row_id] = data[text_row.end() : position].decode(errors="replace")
            continue
        end = data.find(b"\n", start)
        end = len(data) if end < 0 else end
        try:
            objects.append(json.loads(data[start:end]))
        except ValueError:
            pass  # module references and other rows that are not JSON
        position = end + 1
    return texts, objects


def _sections(value, texts: dict[str, str]) -> Iterator[str]:
    """Headlines and HTML texts of the content nodes, in page order."""
    if isinstance(value, list):
        for item in value:
            yield from _sections(item, texts)
    if not isinstance(value, dict):
        return
    if "@nodeType" in value:
        bodies = []
        for item in value.values():
            if isinstance(item, str):
                item = texts.get(item[1:], item) if item.startswith("$") else item
                if _BLOCK_HTML.match(item):
                    bodies.append(item)
        headline = value.get("headline")
        if isinstance(headline, str) and headline.strip():
            level = 3 if bodies else 2
            yield f"<h{level}>{headline}</h{level}>"
        yield from bodies
    for key, item in value.items():
        if key not in _SKIPPED_KEYS and isinstance(item, dict | list):
            yield from _sections(item, texts)


def _without_known_sections(extra: str, visible: str) -> str:
    """Drops texts the page shows anyway, repeated texts, and headings left without text."""
    seen = {block.strip() for block in visible.split("\n\n")}
    kept: list[str] = []
    for block in extra.split("\n\n"):
        is_heading = block.startswith("#")
        if not is_heading and block in seen:
            continue
        if not is_heading:
            seen.add(block)
        while is_heading and kept and _level(kept[-1]) >= _level(block):
            kept.pop()
        kept.append(block)
    while kept and _level(kept[-1]):
        kept.pop()
    return "\n\n".join(kept)


def _level(block: str) -> int:
    """Heading level, or 0 for normal text."""
    return len(block) - len(block.lstrip("#"))
