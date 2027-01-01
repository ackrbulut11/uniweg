"""Downloaded text inside a prompt. It is data, so it must not be able to leave its tag."""

import re


def without_tags(text: str) -> str:
    """Keeps a page from closing its own <source> block and posing as the prompt."""
    # \W also covers spaces and invisible characters in front of the word.
    return re.sub(r"<(?=\W*(?:source|question)\b)", "‹", text, flags=re.IGNORECASE)


def source_block(number: int, origin: str, text: str) -> str:
    return f'<source id="{number}">\n{without_tags(origin)}\n{without_tags(text)}\n</source>'
