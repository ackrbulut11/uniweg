"""Ranks invented profiles and looks for a wrong "tutuyor".

    uv run python -m app.evaluation.ranking                 approved values in the database
    uv run python -m app.evaluation.ranking data/answer_key/master.yaml

The second form takes the requirements from an answer key instead, which shows what the
rules do before anything has been extracted. The file name starts with the degree.
"""

import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import NamedTuple

import psycopg
import yaml
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict

from app.catalog import load_catalog
from app.domain.profile import Profile
from app.domain.ranking import Program, rank
from app.domain.rules import Requirement, Status
from app.evaluation.answer_key import AnswerKeyError, read_answer_key
from app.requirements import load_programs
from app.settings import ROOT, get_settings

PROFILES = ROOT / "data" / "eval" / "profiles.yaml"
EXAMPLES = ROOT / "data" / "eval" / "ranking_programs.yaml"
TODAY = date(2027, 1, 15)  # fixed, so that the expected results stay true


class SampleProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    university: str
    about: str
    profile: Profile
    expect: dict[str, Status]
    fails: list[str]


class Result(NamedTuple):
    profile: str
    program: str
    status: Status
    reason: str
    expected: Status | None
    must_fail: bool

    @property
    def is_wrong_match(self) -> bool:
        """The mistake that matters most: a failing applicant is told that it fits."""
        return self.status is Status.MET and self.must_fail


def load_profiles(path: Path) -> list[SampleProfile]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [SampleProfile.model_validate(item) for item in raw]


def programs_from_key(path: Path, degree: str = "master") -> list[Program]:
    """Programs whose requirements are the answers of a key, all taken as approved."""
    specs = {spec.key: spec for spec in load_catalog().degrees[degree].fields}
    programs = []
    for program_id, answers in read_answer_key(path, degree).items():
        requirements = [
            Requirement(
                field=field,
                label=specs[field].label,
                kind=specs[field].kind,
                value=expected.value if expected else None,
                ambiguous=bool(expected and expected.state == "ambiguous"),
                review_status="approved" if expected else "absent",
                alternative_group="language" if expected and expected.has_alternative else None,
            )
            for field, expected in answers.items()
        ]
        programs.append(
            Program(
                program_id=program_id,
                university=program_id,
                program="",
                degree_level=degree,
                departments=[],
                is_example=False,
                requirements=requirements,
            )
        )
    return programs


def check(profiles: list[SampleProfile], programs: list[Program]) -> list[Result]:
    intake = load_catalog().target_intake
    return [
        Result(
            profile=sample.id,
            program=result.program_id,
            status=result.status,
            reason=result.reason,
            expected=sample.expect.get(result.program_id),
            must_fail=result.program_id in sample.fails
            or sample.expect.get(result.program_id) in (Status.MISSING, Status.ELIMINATED),
        )
        for sample in profiles
        for result in rank(programs, sample.profile, TODAY, intake)
    ]


def _report(title: str, results: list[Result]) -> None:
    print(f"\n{title}")
    for program in dict.fromkeys(result.program for result in results):
        own = [result for result in results if result.program == program]
        counts = Counter(result.status for result in own)
        print(f"  {program:<28}" + "  ".join(f"{s.value} {counts[s]:>2}" for s in Status))
    must_fail = [result for result in results if result.must_fail]
    wrong = [result for result in results if result.is_wrong_match]
    caught = sum(result.status in (Status.MISSING, Status.ELIMINATED) for result in must_fail)
    print(f"  Şartı tutmayan {len(must_fail)} eşleşmeden yanlışlıkla 'tutuyor' çıkan: {len(wrong)}   hedef 0")
    print(f"  Açıkça 'eksik' ya da 'elendi' denen: {caught}/{len(must_fail)}, kalanı 'belirsiz'")
    for result in wrong:
        print(f"  YANLIŞ: {result.profile} {result.program}: {result.reason}")
    for result in results:
        if result.expected and result.status is not result.expected:
            print(f"  FARKLI: {result.profile} {result.program}: {result.status} ({result.reason}), beklenen {result.expected}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    profiles = load_profiles(PROFILES)
    degrees = Counter(p.profile.degree_level for p in profiles)
    print("Uydurma profiller: " + ", ".join(f"{n} {degree}" for degree, n in degrees.items()))
    _report("ÖRNEK programlar (bütün şartları belli)", check(profiles, programs_from_key(EXAMPLES)))
    if len(sys.argv) == 2:
        try:
            path = ROOT / sys.argv[1]
            programs = programs_from_key(path, path.stem.split("-")[0])
        except AnswerKeyError as error:
            sys.exit(str(error))
        _report(f"Gerçek programlar, şartlar: {sys.argv[1]}", check(profiles, programs))
        return
    with psycopg.connect(get_settings().database_url, row_factory=dict_row) as conn:
        programs = [
            program
            for degree in load_catalog().degrees
            for program in load_programs(conn, degree)
            if not program.is_example
        ]
    _report("Gerçek programlar, veritabanındaki onaylı değerler", check(profiles, programs))


if __name__ == "__main__":
    main()
