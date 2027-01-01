from datetime import UTC, datetime

import pytest
from langchain_core.language_models import FakeListChatModel
from langchain_core.runnables import RunnableLambda
from pydantic import ValidationError

from app.evaluation import answers
from app.evaluation.answers import (
    EvalQuestion,
    Record,
    agreement,
    human_sheet,
    judge,
    measure,
    report,
)
from app.rag.ask import Answer, Passage

NEED = [[{"source": "a-ki-faq", "quote": "Die Frist endet am 15. Juli"}]]


def question(number=1, kind="direct", **changes):
    data = {"id": f"q{number:02}", "kind": kind, "question": "Son gün?", "answer": "15 Temmuz"}
    data["needs"] = [] if kind == "not_in_documents" else NEED
    return EvalQuestion.model_validate(data | changes)


def record(number=1, kind="direct", **changes):
    data = {"id": f"q{number:02}", "kind": kind, "question": "?", "found": True, "rank": 1}
    data |= {"lines": ["A. [1]", "B. [1]"], "unsupported": [], "sources": "[1] x", "removed": 0}
    return Record.model_validate(data | changes)


def test_only_questions_without_an_answer_have_no_passage():
    with pytest.raises(ValidationError):
        question(kind="not_in_documents", needs=NEED)
    with pytest.raises(ValidationError):
        question(kind="direct", needs=[])


def test_report_counts_what_the_targets_are_about():
    records = [
        record(1),
        record(2, rank=6, unsupported=[2]),
        record(3, rank=None, found=False, lines=[], unsupported=[]),
        record(4, "not_in_documents", rank=None, found=False, lines=[], unsupported=[]),
        record(5, "not_in_documents", rank=None),
    ]
    numbers = report(records)
    assert (numbers.hit_at_5, numbers.searchable) == (1, 3)
    # 6 lines were shown, one of them without support.
    assert (numbers.supported_lines, numbers.judged_lines) == (5, 6)
    assert (numbers.refused, numbers.unanswerable) == (1, 2)
    # "bulamadım" although the documents have the answer
    assert numbers.wrongly_refused == 1


class Judge(FakeListChatModel):
    """Stands in for a model that fills a schema."""

    verdict: list[int] = []

    def with_structured_output(self, schema, **_):
        return RunnableLambda(lambda _prompt: schema(unsupported=self.verdict))


def test_judge_gives_the_numbers_of_the_unsupported_lines():
    assert judge(Judge(responses=[""], verdict=[2, 2, 9]), ["A", "B"], "[1] text") == [2]


def _answer(found=True):
    passage = Passage(
        number=1, content="Die Frist endet am 15. Juli", url="https://example.org", university="A",
        program="KI", heading="Frist", page=None, is_example=False,
        fetched_at=datetime(2027, 1, 1, tzinfo=UTC), cited=True, value_text="15 Temmuz",
    )  # fmt: skip
    return Answer(
        found=found, answer="15 Temmuz. [1]" if found else None, removed_claims=1,
        fake_model=False, conflicts=[], passages=[passage],
    )  # fmt: skip


def test_measure_keeps_what_a_person_needs_to_check_the_answer():
    result = measure(question(), _answer(), rank=1, judge_lines=lambda lines, sources: [1])
    assert (result.lines, result.unsupported, result.removed) == (["15 Temmuz. [1]"], [1], 1)
    assert "Onaylı değer: 15 Temmuz" in result.sources
    assert "Die Frist endet am 15. Juli" in result.sources


def test_nothing_is_judged_when_nothing_was_answered():
    def fail(*_):
        raise AssertionError("no request should be spent")

    assert measure(question(), _answer(found=False), rank=1, judge_lines=fail).unsupported == []


def test_person_scores_twenty_answers_without_seeing_the_verdict():
    records = [record(n, unsupported=[1]) for n in range(1, 31)] + [record(40, found=False)]
    sheet = human_sheet(records)
    assert len(sheet) == 20
    assert "unsupported" not in str(sheet)
    assert sheet[0]["lines"][0]["supported"] is None
    assert human_sheet(records) == sheet


def test_agreement_between_person_and_judge():
    records = [record(1, unsupported=[2]), record(2)]
    sheet = human_sheet(records)
    for entry in sheet:
        for line in entry["lines"]:
            line["supported"] = True
    # The person accepts all 4 lines, the judge 3 of them.
    assert agreement(sheet, records) == (4, 3, 4)


def test_scores_of_a_person_are_never_overwritten(tmp_path, monkeypatch):
    path = tmp_path / "human_check.yaml"
    monkeypatch.setattr(answers, "HUMAN_SHEET", path)
    answers.write_human_sheet([record(1)])
    answers.write_human_sheet([record(2)])  # nothing scored yet, so it may be replaced
    assert "q02" in path.read_text(encoding="utf-8")

    scored = path.read_text(encoding="utf-8").replace("supported: null", "supported: true", 1)
    path.write_text(scored, encoding="utf-8")
    answers.write_human_sheet([record(3)])
    assert path.read_text(encoding="utf-8") == scored
    with pytest.raises(SystemExit):
        answers.refuse_to_replace_scored_answers()


def test_empty_cells_are_not_counted_as_an_opinion():
    assert agreement(human_sheet([record(1)]), [record(1)]) == (0, 0, 0)
