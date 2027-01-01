"""Understands a question well enough to search German and English pages.

The embedding model matches meaning across languages, but a keyword search finds
nothing when the question says "ücret" and the page says "Studiengebühren". A small
list of terms (config/search.yaml) closes that gap without asking a language model.

The question may be in Turkish, German or English, whatever language the site is set to:
the words of all three are always looked up.
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import cache

import yaml
from pydantic import BaseModel

from app.catalog import CONFIG_DIR

_WORD = re.compile(r"[^\W_]+(?:-[^\W_]+)*")
# The Turkish ending of a name: "VPD'den" is VPD, and "den" alone would be a German word.
_ENDING = re.compile(r"(?<=\w)['’`´]\w+")
_I_AM = re.compile(r"\bI['’]m\b")
_NOT = re.compile(r"n['’]t\b")  # "haven't" -> "have not"
_EXACT_UP_TO = 4  # "ki" must not match "kira", nor "fau" match "fauna"
_MAX_GAP = 7  # words that "*" in a phrase may stand for: "when * apply"


class University(BaseModel):
    names: list[str]
    city: list[str] = []
    programs: dict[str, list[str]] = {}


class Term(BaseModel):
    words: list[str]
    search: list[str]


class Overview(BaseModel):
    words: list[str]
    fields: list[str]


class SearchConfig(BaseModel):
    universities: dict[str, University]
    subjects: list[str]
    applicant: list[str]
    ignore: list[str]
    foreign: list[str]
    ignore_if_foreign: list[str]
    terms: list[Term]
    fields: dict[str, list[str]]
    overview: Overview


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
    # The question without the names of universities and programs, for the search by
    # meaning. The names already choose the pages, and there they are on every page.
    topic: str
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
    if " * " in phrase:
        first, second = (_find(part, words, name=name) for part in phrase.split(" * "))
        pairs = [(i, j) for i in first for j in second if 0 < j - i <= _MAX_GAP + 1]
        return {position for pair in pairs for position in pair}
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


def _of_the_applicant(config: SearchConfig, words: list[str]) -> set[int]:
    """Positions of subjects that are not the program: "a bachelor in computer science"."""
    found = _find_any(config.applicant, words, name=True)
    for position in sorted(_find_any(config.subjects, words, name=True)):
        if position - 1 in found:
            found.add(position)
    return found


def _programs_meant(
    entry: University, own: set[int], others: set[int], words: list[str], applicant: set[int]
):
    """Programs of a university that are named, with the positions of their names.

    own, others: where this university and the other ones are named. In "Würzburg KI mi
    Frankfurt Informatik mi?" the second program is not meant for Würzburg.
    """
    found = {
        program: positions
        for program, names in entry.programs.items()
        if (positions := _find_any(names, words, name=True) - applicant)
    }

    def follows_another(positions: set[int]) -> bool:
        before = [i for i in own | others if i < min(positions)]
        return bool(before) and max(before) in others

    # "Würzburg ve Frankfurt Informatik" names the program once for both.
    return {p: i for p, i in found.items() if not follows_another(i)} or found


def understand(question: str) -> SearchQuery:
    config = load_search_config()
    spelled_out = _NOT.sub(" not", _I_AM.sub("I am", question))
    original = _WORD.findall(_ENDING.sub("", spelled_out))
    words = [folded(word) for word in original]
    # The longer match wins: "Masterarbeit" is a topic although "master" is ignored, and
    # "yüksek lisans" is ignored although "lisans" is a topic. In the same way "Notar" and
    # "Notenspiegel" are not about a grade ("not").
    ignore = config.ignore + config.foreign
    if _find_any(config.foreign, words, name=True):
        ignore += config.ignore_if_foreign
    ignored = _match_lengths(ignore, words, name=True)
    single_words = [word for term in config.terms for word in term.words if " " not in word]
    longest = _match_lengths(single_words, words)

    def asked(phrases: list[str]) -> set[int]:
        return {
            position
            for phrase in phrases
            for position in _find(phrase, words)
            if len(phrase) > ignored.get(position, 0)
            and (" " in phrase or len(phrase) >= longest.get(position, 0))
        }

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
    names = set().union(*named.values(), *cities.values())

    applicant = _of_the_applicant(config, words)
    targets = []
    for university, entry in config.universities.items():
        if not named[university]:
            continue
        others = set().union(*(named[other] for other in named if other != university))
        meant = _programs_meant(entry, named[university], others, words, applicant)
        names |= set().union(*meant.values())
        targets += [
            Target(university, tuple(p for p in entry.programs if p != program))
            for program in meant
        ] or [Target(university)]
    if targets:
        names |= _find_any(config.subjects, words, name=True)

    concepts, translated = [], set()
    for term in config.terms:
        if positions := asked(term.words) - names:
            concepts.append(tuple(term.search))
            translated |= positions
    known = names | ignored.keys() | translated
    own_words = [word for i, word in enumerate(original) if i not in known]
    fields = {key for key, phrases in config.fields.items() if asked(phrases)}
    if asked(config.overview.words):
        fields |= set(config.overview.fields)
    rest = " ".join(word for i, word in enumerate(original) if i not in names)
    topic = rest if names and rest else question
    return SearchQuery(targets, concepts, list(dict.fromkeys(own_words)), topic, frozenset(fields))
