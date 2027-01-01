"""Checks that a quote really occurs in its source text.

Only whitespace, line breaks and hyphenation are normalized. Case, punctuation
and digits must match exactly.
"""

import re

_LETTER = r"[^\W\d_]"
_HYPHEN_BETWEEN_LETTERS = re.compile(rf"(?<={_LETTER})-\s*(?={_LETTER})")


def normalize(text: str) -> str:
    text = text.replace("\u2010", "-").replace("\u2011", "-")
    # A soft hyphen is an invisible break point, so it counts as hyphenation.
    text = re.sub(r"\u00ad\s*", "", text)
    # Dropped on both sides, and never next to a digit, so numbers stay intact.
    text = _HYPHEN_BETWEEN_LETTERS.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def quote_in_source(quote: str, source: str) -> bool:
    needle = normalize(quote)
    if not any(char.isalnum() for char in needle):
        return False
    pattern = re.escape(needle)
    # "umfasst 12" must not match "umfasst 120", nor "mindestens 2" match "2,5".
    if needle[0].isdigit():
        pattern = r"(?<!\w)(?<!\d[.,])" + pattern
    elif needle[0].isalpha():
        # A digit may stand before it: regulations number their sentences, "2Die" or "²Die".
        pattern = r"(?<![^\W\d_²³¹⁰⁴-⁹])" + pattern
    if needle[-1].isalnum():
        pattern += r"(?!\w)(?![.,]\d)"
    elif re.search(r"\d[.,]$", needle):
        pattern += r"(?!\d)"  # "Note 2," is not a quote of "Note 2,5"
    return re.search(pattern, normalize(source)) is not None
