import pytest

from app.evaluation.retrieval import Hit, Question, QuestionError, load_questions, score

TEXTS = {"a-ki-faq": "Die Frist endet am 15. Juli. Es gibt keine Gebühren.", "b-cs-faq": "TOEFL 80 genügt."}

GOOD = """
- id: t01
  kind: direct
  question: A'da son başvuru ne zaman?
  needs:
    - - {source: a-ki-faq, quote: Die Frist endet am 15. Juli}
"""


def load(tmp_path, text):
    path = tmp_path / "q.yaml"
    path.write_text(text, encoding="utf-8")
    return load_questions(path, TEXTS)


def test_questions_are_loaded(tmp_path):
    [question] = load(tmp_path, GOOD)
    assert question.id == "t01"
    assert question.needs[0][0].source == "a-ki-faq"


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("15. Juli", "16. Juli", "t01.*alıntı"),
        ("a-ki-faq", "a-ki-foo", "t01.*kaynak"),
        ("Die Frist endet am 15. Juli", "Juli", "t01.*kısa"),
    ],
)
def test_wrong_gold_passages_are_found(tmp_path, old, new, message):
    with pytest.raises(QuestionError, match=message):
        load(tmp_path, GOOD.replace(old, new))


def test_same_id_twice_is_an_error(tmp_path):
    with pytest.raises(QuestionError, match="t01"):
        load(tmp_path, GOOD + GOOD)


def question(*needs):
    passages = [[{"source": s, "quote": q} for s, q in need] for need in needs]
    return Question(id="x", kind="direct", question="Soru?", needs=passages)


FRIST, GEBUEHR = ("a-ki-faq", "Die Frist endet"), ("a-ki-faq", "keine Gebühren")
TOEFL = ("b-cs-faq", "TOEFL 80")


def test_any_of_the_alternative_passages_is_enough():
    hits = [Hit("b-cs-faq", "x"), Hit("a-ki-faq", "Es gibt keine  Gebühren.")]
    assert score(question([FRIST, GEBUEHR]), hits) == 2  # found at rank 2


def test_every_need_must_be_met_and_the_last_one_counts():
    hits = [Hit("a-ki-faq", "Die Frist endet am"), Hit("c", ""), Hit("b-cs-faq", "TOEFL 80 genügt")]
    assert score(question([FRIST], [TOEFL]), hits) == 3
    assert score(question([FRIST], [TOEFL]), hits[:2]) is None


def test_same_words_in_another_source_do_not_count():
    assert score(question([TOEFL]), [Hit("a-ki-faq", "TOEFL 80 genügt")]) is None
