"""The profile arrives in the request body, is used once and is not stored or logged."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.dependencies import Db, Today
from app.catalog import load_catalog
from app.domain.profile import Profile
from app.domain.ranking import ProgramResult, StatusChange, compare, rank
from app.domain.rules import rounded_grade
from app.domain.values import TestDaF
from app.requirements import load_programs

router = APIRouter()


class RankRequest(BaseModel):
    profile: Profile


class RankResponse(BaseModel):
    german_grade: str | None
    programs: list[ProgramResult]


class WhatIfRequest(BaseModel):
    profile: Profile
    testdaf: TestDaF


class WhatIfResponse(BaseModel):
    changes: list[StatusChange]


@router.post("/rank")
def rank_programs(body: RankRequest, conn: Db, today: Today) -> RankResponse:
    profile = body.profile
    return RankResponse(
        german_grade=profile.grade and str(rounded_grade(profile.grade.to_german())),
        programs=rank(
            load_programs(conn, profile.degree_level), profile, today, load_catalog().target_intake
        ),
    )


@router.post("/rank/testdaf")
def testdaf_what_if(body: WhatIfRequest, conn: Db, today: Today) -> WhatIfResponse:
    goal = body.profile.model_copy(update={"german": body.testdaf})
    programs = load_programs(conn, body.profile.degree_level)
    return WhatIfResponse(
        changes=compare(programs, body.profile, goal, today, load_catalog().target_intake)
    )
