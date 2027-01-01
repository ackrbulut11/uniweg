"""Downloaded text inside a prompt. It is data, so it must not be able to leave its tag."""

import re


def without_tags(text: str) -> str:
    """Keeps a page from closing its own <source> block and posing as the prompt."""
    return re.sub(r"<(?=/?\s*(?:source|question)\b)", "‹", text, flags=re.IGNORECASE)


def source_block(number: int, origin: str, text: str) -> str:
    return f'<source id="{number}">\n{origin}\n{without_tags(text)}\n</source>'
