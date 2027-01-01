"""Understands a Turkish question well enough to search German and English pages.

The embedding model matches meaning across languages, but a keyword search finds
nothing when the question says "ücret" and the page says "Studiengebühren". A small
list of terms (config/search.yaml) closes that gap without asking a language model.
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import cache

import yaml
from pydantic import BaseModel

from app.catalog import CONFIG_DIR

_WORD = re.compile(r"[^\W_]+(?:-[^\W_]+)*")
_EXACT_UP_TO = 4  # "ki" must not match "kira", nor "fau" match "fauna"


class University(BaseModel):
    names: list[str]
    city: list[str] = []
    programs: dict[str, list[str]] = {}


class Term(BaseModel):
    words: list[str]
    search: list[str]


class SearchConfig(BaseModel):
    universities: dict[str, University]
    ignore: list[str]
    terms: list[Term]
    fields: dict[str, list[str]]


@dataclass(frozen=True)
class Target:
    """One side of the question: a university, without the programs that are not meant."""

    university: str
    without_programs: tuple[str, ...] = ()


@dataclass(frozen=True)
class SearchQuery:
    targets: list[Target]  # empty: search everywhere
    # Each concept lists words of which any one is enough, such as ("tuition", "Gebühren").
    concepts: list[tuple[str, ...]]
    # Words of the question that are not in the list, such as VPD. Searched literally.
    own_words: list[str]
    # Fields of the approved table that the question is about, such as "tuition_non_eu".
    fields: frozenset[str] = frozenset()


@cache
def load_search_config() -> SearchConfig:
    path = CONFIG_DIR / "search.yaml"
    return SearchConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def folded(text: str) -> str:
    """Lower case without accents: WÜRZBURG, Würzburg and wurzburg are the same."""
    text = unicodedata.normalize("NFKD", text.replace("ı", "i").replace("İ", "i").lower())
    return "".join(char for char in text if not unicodedata.combining(char))


def _find(phrase: str, words: list[str], *, name: bool = False) -> set[int]:
    """Positions of the words that match the phrase, each one as a word beginning.

    name: a short word must match exactly. The last word of a longer phrase need not,
    because Turkish endings go there: "yapay zekanın".
    """
    parts = folded(phrase).split()
    exact = {
        part
        for i, part in enumerate(parts)
        if name and len(part) <= _EXACT_UP_TO and (len(parts) == 1 or i < len(parts) - 1)
    }
    found = set()
    for start in range(len(words) - len(parts) + 1):
        window = words[start : start + len(parts)]
        if all(
            word == part if part in exact else word.startswith(part)
            for part, word in zip(parts, window, strict=True)
        ):
            found.update(range(start, start + len(parts)))
    return found


def _find_any(phrases: list[str], words: list[str], **options) -> set[int]:
    return set().union(*(_find(phrase, words, **options) for phrase in phrases))


def _match_lengths(phrases: list[str], words: list[str], **options) -> dict[int, int]:
    """For each matched position, the length of the longest phrase that covers it."""
    lengths: dict[int, int] = {}
    for phrase in phrases:
        for position in _find(phrase, words, **options):
            lengths[position] = max(lengths.get(position, 0), len(phrase))
    return lengths


def understand(question: str) -> SearchQuery:
    config = load_search_config()
    original = _WORD.findall(question)
    words = [folded(word) for word in original]
    # The longer match wins: "Masterarbeit" is a topic although "master" is ignored, and
    # "yüksek lisans" is ignored although "lisans" is a topic.
    topics = _match_lengths([word for term in config.terms for word in term.words], words)
    ignored = _match_lengths(config.ignore, words, name=True)
    used = {position for position, n in ignored.items() if n >= topics.get(position, 0)}

    named = {
        university: _find_any(entry.names, words, name=True)
        for university, entry in config.universities.items()
    }
    cities = {
        university: _find_any(entry.city, words, name=True)
        for university, entry in config.universities.items()
    }
    # "Nürnberg" alone means both of its universities, "FAU Nürnberg" only one.
    if not any(named[university] for university in cities if cities[university]):
        named = {university: named[university] | cities[university] for university in named}
    used |= set().union(*named.values(), *cities.values())

    targets = []
    for university, entry in config.universities.items():
        if not named[university]:
            continue
        meant = []
        for program, names in entry.programs.items():
            if positions := _find_any(names, words, name=True):
                used |= positions
                meant.append(program)
        targets += [
            Target(university, tuple(p for p in entry.programs if p != program))
            for program in meant
        ] or [Target(university)]

    concepts, translated = [], set()
    for term in config.terms:
        if positions := _find_any(term.words, words) - used:
            concepts.append(tuple(term.search))
            translated |= positions
    own_words = [word for i, word in enumerate(original) if i not in used | translated]
    fields = frozenset(key for key, asked in config.fields.items() if _find_any(asked, words))
    return SearchQuery(targets, concepts, list(dict.fromkeys(own_words)), fields)
