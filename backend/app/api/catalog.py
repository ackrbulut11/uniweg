from fastapi import APIRouter

from app import queries
from app.api.dependencies import Db
from app.catalog import load_catalog
from app.domain import text
from app.language import t

router = APIRouter()


@router.get("/catalog")
def catalog(conn: Db) -> dict:
    """What the profile form and the map need, all from config/."""
    data = load_catalog()
    counts = queries.count_programs_by_degree(conn)
    return {
        "intake_label": text.intake(data.target_intake),
        "degrees": [
            {"key": key, "label": t(spec.label), "program_count": counts.get(key, 0)}
            for key, spec in data.degrees.items()
        ],
        "subject_areas": {key: t(label) for key, label in data.subject_areas.items()},
        "study_fields": {key: t(label) for key, label in data.study_fields.items()},
        "grade_systems": [s.model_copy(update={"label": t(s.label)}) for s in data.grade_systems],
        "home_universities": data.home_universities,
        "cities": data.cities,
        "university_cities": data.university_cities,
    }
