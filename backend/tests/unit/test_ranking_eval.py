from collections import Counter

import pytest
from builders import requirement

from app.evaluation.ranking import EXAMPLES, PROFILES, check, load_profiles, programs_from_key

TODAY_RESULTS = check(load_profiles(PROFILES), programs_from_key(EXAMPLES))


def test_there_are_thirty_profiles_and_enough_from_other_universities():
    count = Counter(profile.university == "TAÜ" for profile in load_profiles(PROFILES))
    assert count.total() == 30
    assert count[False] >= 10


@pytest.mark.parametrize("result", TODAY_RESULTS, ids=lambda r: f"{r.profile}-{r.program}")
def test_status_is_the_one_a_person_expects(result):
    if result.expected:
        assert (result.status, result.reason) == (result.expected, result.reason)


def test_passed_deadline_and_missing_facts_never_match():
    by_program = {name: [r.status for r in TODAY_RESULTS if r.program == name] for name in
                  ("ornek-tarihi-gecmis", "ornek-eksik-bilgi")}  # fmt: skip
    assert set(by_program["ornek-tarihi-gecmis"]) == {"eliminated"}
    # The profile without citizenship or certificates is unclear at best, too.
    assert "met" not in by_program["ornek-eksik-bilgi"]


def test_failing_profile_that_matches_is_reported():
    profiles = load_profiles(PROFILES)
    [no_language] = [p for p in profiles if p.about == "Hiç dil belgesi yok"]
    programs = programs_from_key(EXAMPLES)[:1]
    wrong = programs[0].model_copy(
        update={"program_id": "fau-ai", "requirements": [requirement(value={"min_ects": 1})]}
    )
    [result] = check([no_language], [wrong])
    assert result.must_fail and result.status == "met" and result.is_wrong_match
