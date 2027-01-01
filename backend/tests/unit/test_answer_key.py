import pytest

from app.catalog import load_catalog
from app.evaluation.answer_key import (
    AnswerKeyError,
    Expected,
    add_missing_programs,
    fields_to_fill,
    read_answer_key,
)
from app.sources.source_list import Source, load_sources


def source(program_id, kind, program="KI", degree="master", university="Uni A"):
    return Source(
        program_id, university, program, degree, ["all"], f"https://a.de/{program_id}/{kind}", kind
    )


SOURCES = [
    source("a-ki", "application_page"),
    source("a-ki", "regulations"),
    source("uni-a", "tuition_page", program="", degree="all"),
    source("uni-b", "tuition_page", program="", degree="all", university="Uni B"),
]


@pytest.fixture
def path(tmp_path):
    return tmp_path / "master.yaml"


def fill(path, **answers):
    text = path.read_text(encoding="utf-8")
    for field, answer in answers.items():
        assert f"  {field}:\n" in text
        text = text.replace(f"  {field}:\n", f"  {field}: {answer}\n")
    path.write_text(text, encoding="utf-8")


def test_new_file_lists_every_field_without_any_value(path):
    assert add_missing_programs(path, "master", SOURCES) == ["a-ki"]
    key = read_answer_key(path, "master")
    assert list(key["a-ki"]) == fields_to_fill("master")
    assert len(fields_to_fill("master")) == 10
    assert set(key["a-ki"].values()) == {None}


def test_links_come_from_the_program_and_its_own_university(path):
    add_missing_programs(path, "master", SOURCES)
    text = path.read_text(encoding="utf-8")
    assert "https://a.de/uni-a/tuition_page" in text
    assert "uni-b" not in text


def test_filled_answers_are_read_and_never_overwritten(path):
    add_missing_programs(path, "master", SOURCES)
    fill(path, min_grade="2,5", total_ects="kaynakta yok", english="yoruma açık")
    assert add_missing_programs(path, "master", SOURCES) == []
    key = read_answer_key(path, "master")["a-ki"]
    assert key["min_grade"].value.max_grade == 2.5
    assert key["total_ects"] == Expected("absent")
    assert key["english"] == Expected("ambiguous")
    assert key["german"] is None


def test_program_added_later_goes_to_the_end(path):
    add_missing_programs(path, "master", SOURCES)
    fill(path, min_grade="2,5")
    assert add_missing_programs(path, "master", [*SOURCES, source("b-cs", "faq")]) == ["b-cs"]
    key = read_answer_key(path, "master")
    assert key["a-ki"]["min_grade"] and key["b-cs"]["min_grade"] is None


def test_either_english_or_german(path):
    add_missing_programs(path, "master", SOURCES)
    fill(path, english="B2", german="DSH-2", english_or_german="evet")
    key = read_answer_key(path, "master")["a-ki"]
    assert key["english"].has_alternative and key["german"].has_alternative


def test_two_languages_need_the_either_or_answer(path):
    add_missing_programs(path, "master", SOURCES)
    fill(path, english="B2", german="DSH-2")
    with pytest.raises(AnswerKeyError, match="english_or_german"):
        read_answer_key(path, "master")


def test_unreadable_answers_are_all_reported_at_once(path):
    add_missing_programs(path, "master", SOURCES)
    fill(path, min_grade="iyi", total_ects="çok")
    with pytest.raises(AnswerKeyError) as error:
        read_answer_key(path, "master")
    assert "min_grade" in str(error.value) and "total_ects" in str(error.value)


def test_every_field_of_the_real_programs_has_a_link(path):
    add_missing_programs(path, "master", load_sources())
    blocks = path.read_text(encoding="utf-8").split("\n\n")
    fields = [b for b in blocks if b.startswith("  # ") and "english_or_german" not in b]
    masters = {s.program_id for s in load_sources() if s.degree_level == "master"}
    assert len(fields) == 10 * len(masters)
    assert all("https://" in block for block in fields)


def test_question_texts_match_the_fields():
    keys = {spec.key for degree in load_catalog().degrees.values() for spec in degree.fields}
    assert set(load_catalog().questions) == keys
