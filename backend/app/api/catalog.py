from fastapi import APIRouter

from app import queries
from app.api.dependencies import Db
from app.catalog import load_catalog
from app.domain import text

router = APIRouter()


@router.get("/catalog")
def catalog(conn: Db) -> dict:
    """What the profile form and the map need, all from config/."""
    data = load_catalog()
    counts = queries.count_programs_by_degree(conn)
    return {
        "intake_label": text.intake(data.target_intake),
        "degrees": [
            {"key": key, "label": spec.label, "program_count": counts.get(key, 0)}
            for key, spec in data.degrees.items()
        ],
        "subject_areas": data.subject_areas,
        "study_fields": data.study_fields,
        "grade_systems": data.grade_systems,
        "home_universities": data.home_universities,
        "cities": data.cities,
        "university_cities": data.university_cities,
    }
