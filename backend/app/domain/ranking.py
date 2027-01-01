"""Combines the requirements of each program and orders the programs."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.domain import text
from app.domain.rules import (
    SEVERITY,
    Evidence,
    Outcome,
    Requirement,
    Status,
    applicable_dates,
    evaluate,
)
from app.language import t


class Program(BaseModel):
    program_id: str
    university: str
    program: str
    degree_level: Literal["bachelor", "master", "doctorate"]
    departments: list[str]
    is_example: bool
    requirements: list[Requirement]


class Check(BaseModel):
    field: str
    label: str
    status: Status
    reason: str
    value_text: str
    review_status: str
    note: str | None
    alternative_group: str | None
    evidence: Evidence | None


class Deadline(BaseModel):
    date: date
    is_estimate: bool


class ProgramResult(BaseModel):
    program_id: str
    university: str
    program: str
    is_example: bool
    status: Status
    reason: str
    deadline: Deadline | None
    area_match: bool | None  # None when the profile has no study area
    checks: list[Check]


class CheckChange(BaseModel):
    label: str
    before: Status
    after: Status


class StatusChange(BaseModel):
    program_id: str
    university: str
    program: str
    is_example: bool
    before: Status
    after: Status
    reason: str  # why the program has the status `after`
    checks: list[CheckChange]


def _apply_alternatives(
    requirements: list[Requirement], outcomes: dict[str, Outcome]
) -> dict[str, Outcome]:
    """In an OR group the best member counts for the whole group.

    Only approved members take part. A pending member stays unclear, because the
    grouping itself could be a mistake and both requirements might be needed.
    """
    groups: dict[str, list[Requirement]] = {}
    for req in requirements:
        # A language that is not needed cannot stand in for one that is.
        needed = getattr(req.value, "required", True)
        if req.alternative_group and req.review_status == "approved" and needed:
            groups.setdefault(req.alternative_group, []).append(req)

    result = dict(outcomes)
    for members in groups.values():
        best = min(members, key=lambda r: SEVERITY[outcomes[r.field].status])
        best_status = outcomes[best.field].status
        for req in members:
            own = outcomes[req.field]
            if own.status is best_status:
                continue
            if best_status is Status.MET:
                reason = t("Gerekmiyor, alternatif şart tutuyor: {label}.", label=t(best.label))
            else:
                other = t("Alternatif şart belirsiz: {label}.", label=t(best.label))
                reason = f"{own.reason} {other}"
            result[req.field] = Outcome(best_status, reason)
    return result


def value_text(req: Requirement) -> str:
    if req.review_status == "absent":
        return t("Henüz girilmedi")
    if req.value is None:
        return t("Yoruma açık") if req.ambiguous else t("Kaynakta yok")
    return text.describe(req.kind, req.value)


def _program_reason(status: Status, checks: list[Check]) -> str:
    if not checks:
        return t("Bu program için henüz şart girilmedi.")
    if status is Status.MET:
        return t("Onaylı şartların hepsi tutuyor.")
    deciding = [check for check in checks if check.status is status]
    reason = f"{deciding[0].label}: {deciding[0].reason}"
    others = len(deciding) - 1
    if others:
        more = t("(ve aynı durumda {count} şart daha)", count=others)
        reason = f"{reason.rstrip('.')} {more}."
    return reason


def _nearest_deadline(program: Program, profile, intake: str) -> Deadline | None:
    for req in program.requirements:
        if req.kind == "deadline" and req.review_status != "rejected" and req.value is not None:
            dates = applicable_dates(req.value, profile.is_eu_citizen)
            if not dates:
                return None
            certain = (
                req.review_status == "approved"
                and not req.ambiguous
                and req.value.intake == intake
                and req.value.year_stated
                and len(dates) == 1
            )
            return Deadline(date=min(dates), is_estimate=not certain)
    return None


def _sort_key(result: ProgramResult):
    deadline = result.deadline
    if deadline is None:
        when = (2, date.max)
    else:
        when = (int(deadline.is_estimate), deadline.date)
    return (SEVERITY[result.status], when, result.university, result.program)


def _evaluate_program(program: Program, profile, today: date, intake: str) -> ProgramResult:
    raw = {r.field: evaluate(r, profile, today, intake) for r in program.requirements}
    outcomes = _apply_alternatives(program.requirements, raw)
    checks = [
        Check(
            field=req.field,
            label=t(req.label),
            status=outcomes[req.field].status,
            reason=outcomes[req.field].reason,
            value_text=value_text(req),
            review_status=req.review_status,
            note=req.note and t(req.note),
            alternative_group=req.alternative_group,
            evidence=req.evidence,
        )
        for req in program.requirements
    ]
    # No requirements means nothing is known, which must not look like a match.
    status = max((c.status for c in checks), key=SEVERITY.get, default=Status.UNCLEAR)
    area_match = None
    if profile.study_areas:
        wanted = set(profile.study_areas) | {"all"}
        area_match = not wanted.isdisjoint(program.departments)
    return ProgramResult(
        program_id=program.program_id,
        university=program.university,
        program=program.program,
        is_example=program.is_example,
        status=status,
        reason=_program_reason(status, checks),
        deadline=_nearest_deadline(program, profile, intake),
        area_match=area_match,
        checks=checks,
    )


def rank(programs: list[Program], profile, today: date, intake: str) -> list[ProgramResult]:
    results = [
        _evaluate_program(program, profile, today, intake)
        for program in programs
        if program.degree_level == profile.degree_level
    ]
    return sorted(results, key=_sort_key)


def compare(
    programs: list[Program], now, goal, today: date, intake: str
) -> list[StatusChange]:
    """Programs in which at least one requirement changes if the profile becomes `goal`."""
    before = {r.program_id: r for r in rank(programs, now, today, intake)}
    changes = []
    for after in rank(programs, goal, today, intake):
        old = before[after.program_id]
        checks = [
            CheckChange(label=new.label, before=previous.status, after=new.status)
            for previous, new in zip(old.checks, after.checks, strict=True)
            if previous.status is not new.status
        ]
        if checks:
            changes.append(
                StatusChange(
                    program_id=after.program_id,
                    university=after.university,
                    program=after.program,
                    is_example=after.is_example,
                    before=old.status,
                    after=after.status,
                    reason=after.reason,
                    checks=checks,
                )
            )
    return changes
