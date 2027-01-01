from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import queries
from app.api.dependencies import Db, require_local
from app.domain.notation import HINTS
from app.domain.ranking import value_text
from app.domain.rules import Quote
from app.language import t
from app.requirements import RejectedValue, correct_requirement, to_requirement

router = APIRouter(prefix="/review", dependencies=[Depends(require_local)])


class ReviewItem(BaseModel):
    requirement_id: int
    program_id: str
    university: str
    program: str
    is_example: bool
    field: str
    label: str
    hint: str  # how to type a value of this kind
    value_text: str
    is_absent: bool  # the source does not state the requirement
    quote: str | None
    url: str | None
    more_evidence: list[Quote]
    checked_at: date
    note: str | None
    alternatives: list[str]  # labels of the other members of the OR group
    review_status: Literal["pending", "approved", "rejected"]


class Decision(BaseModel):
    review_status: Literal["pending", "approved", "rejected"]


class Correction(BaseModel):
    value: str
    quote: str | None = None
    separate: bool = False  # not an alternative to another requirement


@router.get("")
def list_items(conn: Db) -> list[ReviewItem]:
    programs = {p["program_id"]: p for p in queries.list_programs(conn)}
    rows = queries.list_current_requirements(conn)
    parsed = [to_requirement(r, programs[r["program_id"]]["degree_level"]) for r in rows]
    items = []
    for row, req in zip(rows, parsed, strict=True):
        alternatives = [
            t(other.label)
            for other_row, other in zip(rows, parsed, strict=True)
            if req.alternative_group
            and other_row["program_id"] == row["program_id"]
            and other.alternative_group == req.alternative_group
            and other.field != req.field
        ]
        program = programs[row["program_id"]]
        items.append(
            ReviewItem(
                **{k: row[k] for k in ReviewItem.model_fields.keys() & row.keys() - {"note"}},
                **{k: program[k] for k in ("university", "program", "is_example")},
                label=t(req.label),
                note=req.note and t(req.note),
                hint=f"{HINTS[req.kind]} | kaynakta yok | yoruma açık",
                value_text=value_text(req),
                is_absent=req.value is None and not req.ambiguous,
                alternatives=alternatives,
            )
        )
    return items


@router.post("/{requirement_id}", status_code=204)
def decide(requirement_id: int, decision: Decision, conn: Db) -> None:
    if not queries.set_review_status(conn, requirement_id, decision.review_status):
        raise HTTPException(404, t("Bu kayıt yok ya da yerine yenisi geldi. Sayfayı yenile."))


@router.post("/{program_id}/{field}/correction", status_code=204)
def correct(program_id: str, field: str, correction: Correction, conn: Db) -> None:
    try:
        correct_requirement(
            conn, program_id, field, correction.value, correction.quote, correction.separate
        )
    except RejectedValue as error:
        raise HTTPException(422, str(error)) from error
