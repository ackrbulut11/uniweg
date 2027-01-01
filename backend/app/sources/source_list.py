"""Reads data/sources.csv, the only list of pages the app may download."""

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from app.catalog import load_catalog
from app.settings import ROOT

SOURCES_CSV = ROOT / "data" / "sources.csv"
_NAME = re.compile(r"[a-z0-9]+([-_][a-z0-9]+)*")  # keys become file names


@dataclass(frozen=True)
class Source:
    program_id: str  # for university-wide pages a name such as uni-wuerzburg
    university: str
    program: str
    degree_level: str  # "all" for university-wide pages
    departments: list[str]
    url: str
    type: str

    @property
    def key(self) -> str:
        return f"{self.program_id}-{self.type}"

    @property
    def is_university_wide(self) -> bool:
        return self.degree_level == "all"


def _problem(source: Source) -> str | None:
    catalog = load_catalog()
    url = urlsplit(source.url)
    if not (_NAME.fullmatch(source.program_id) and _NAME.fullmatch(source.type)):
        return "program_id and type may only contain a-z, 0-9, - and _"
    if source.degree_level not in {*catalog.degrees, "all"}:
        return f"unknown degree_level {source.degree_level!r}"
    if not source.university:
        return "university is empty"
    if source.is_university_wide == bool(source.program):
        return "program must be set, except for degree_level 'all'"
    unknown = set(source.departments) - set(catalog.study_fields) - {"all"}
    if unknown or not source.departments:
        return f"unknown departments {sorted(unknown)}"
    if url.scheme != "https" or not url.hostname:
        return "url must start with https://"
    return None


def load_sources(path: Path = SOURCES_CSV) -> list[Source]:
    sources: list[Source] = []
    keys, urls, programs = set(), set(), {}
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            row["departments"] = [d.strip() for d in row["departments"].split(";") if d.strip()]
            source = Source(**row)
            identity = (source.university, source.program, source.degree_level, source.departments)
            problem = _problem(source)
            if source.key in keys:
                problem = f"{source.key} is listed twice"
            elif source.url in urls:
                problem = "this url is listed twice"
            elif programs.setdefault(source.program_id, identity) != identity:
                problem = f"{source.program_id} is described differently in another line"
            if problem:
                raise ValueError(f"{path.name} line {reader.line_num}: {problem}")
            keys.add(source.key)
            urls.add(source.url)
            sources.append(source)
    return sources
