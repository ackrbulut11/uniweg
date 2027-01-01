"""Loads the files in config/. Nothing here talks to the database."""

import csv
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from app.domain.values import VALUE_MODELS

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


class FieldSpec(BaseModel):
    key: str
    label: str
    kind: str
    optional: bool = False


class FieldQuestion(BaseModel):
    """What to look for in the sources, and the source types that usually state it."""

    ask: str
    sources: list[str]


class DegreeSpec(BaseModel):
    label: str
    draft: bool
    fields: list[FieldSpec]


class GradeSystem(BaseModel):
    id: str
    label: str
    best: float
    passing: float


class Department(BaseModel):
    name: str
    study_fields: list[str]


class HomeUniversity(BaseModel):
    id: str
    name: str
    short_name: str
    grade_system: str
    total_ects: int
    departments: list[Department]


class City(BaseModel):
    lat: float
    lon: float


class Catalog(BaseModel):
    target_intake: str
    subject_areas: dict[str, str]
    study_fields: dict[str, str]
    degrees: dict[str, DegreeSpec]
    questions: dict[str, FieldQuestion]
    grade_systems: list[GradeSystem]
    home_universities: list[HomeUniversity]
    cities: dict[str, City]
    university_cities: dict[str, str]

    def field(self, degree_level: str, key: str) -> FieldSpec:
        for spec in self.degrees[degree_level].fields:
            if spec.key == key:
                return spec
        raise KeyError(f"{degree_level} has no field {key!r}")


def _yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _departments(home_university_id: str) -> list[Department]:
    grouped: dict[str, list[str]] = {}
    with (CONFIG_DIR / "department_areas.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["home_university_id"] == home_university_id:
                grouped.setdefault(row["department"], []).append(row["study_field"])
    return [Department(name=name, study_fields=fields) for name, fields in grouped.items()]


@cache
def load_catalog() -> Catalog:
    universities = [
        HomeUniversity(**data, departments=_departments(data["id"]))
        for data in map(_yaml, sorted((CONFIG_DIR / "home_universities").glob("*.yaml")))
    ]
    catalog = Catalog(
        **_yaml(CONFIG_DIR / "degrees.yaml"),
        questions=_yaml(CONFIG_DIR / "extraction.yaml"),
        grade_systems=_yaml(CONFIG_DIR / "grade_systems.yaml"),
        home_universities=universities,
        **_yaml(CONFIG_DIR / "cities.yaml"),
    )
    for degree in catalog.degrees.values():
        for spec in degree.fields:
            if spec.kind not in VALUE_MODELS:
                raise ValueError(f"unknown field kind {spec.kind!r} for {spec.key!r}")
    return catalog
