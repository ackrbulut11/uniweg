import pytest

from app.catalog import load_catalog
from app.rag.query import Target, load_search_config, understand
from app.sources.source_list import load_sources


def universities(question):
    return [target.university for target in understand(question).targets]


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Würzburg'da son başvuru ne zaman?", ["Universität Würzburg"]),
        ("wurzburgda basvuru", ["Universität Würzburg"]),
        ("WÜRZBURG başvuru", ["Universität Würzburg"]),
        ("FAU'nun ücreti ne kadar?", ["FAU Erlangen-Nürnberg"]),
        ("Fauna bölümü var mı?", []),
        ("Darmstadt mı Frankfurt mu?", ["TU Darmstadt", "Goethe-Universität Frankfurt"]),
        ("Nürnberg'de ücret var mı?", ["UTN Nürnberg", "FAU Erlangen-Nürnberg"]),
        ("Hangi program ücretsiz?", []),
        ("UTN Nürnberg son başvuru", ["UTN Nürnberg"]),
        ("FAU Nürnberg mi Würzburg mu?", ["Universität Würzburg", "FAU Erlangen-Nürnberg"]),
        ("Goethe Üniversitesi başvuru", ["Goethe-Universität Frankfurt"]),
        ("Goethe-Universität başvuru", ["Goethe-Universität Frankfurt"]),
        # A language certificate, not the university.
        ("Goethe-Zertifikat B2 geçerli mi?", []),
        ("Würzburg Goethe Zertifikat kabul ediyor mu?", ["Universität Würzburg"]),
    ],
)
def test_university_named_in_the_question(question, expected):
    assert universities(question) == expected


def test_naming_one_program_leaves_the_other_one_out():
    informatik = Target("Universität Würzburg", ("wuerzburg-ki",))
    ki = Target("Universität Würzburg", ("wuerzburg-informatik",))
    assert understand("Würzburg Informatik notu").targets == [informatik]
    assert understand("Würzburg yapay zekâ notu").targets == [ki]
    assert understand("Würzburg notu").targets == [Target("Universität Würzburg", ())]
    # A comparison of two programs of one university needs passages of both.
    assert understand("Würzburg KI ile Informatik farkı").targets == [ki, informatik]
    assert understand("Würzburg informatik ile yapay zekanın farkı").targets == [ki, informatik]
    # Here the word describes the applicant's degree, not the program.
    graduate = "Würzburg'a bilgisayar mühendisliği mezunu başvurabilir mi?"
    assert understand(graduate).targets == [Target("Universität Würzburg", ())]


def test_program_name_belongs_to_the_university_named_before_it():
    ki = Target("Universität Würzburg", ("wuerzburg-informatik",))
    informatik = Target("Universität Würzburg", ("wuerzburg-ki",))
    frankfurt = Target("Goethe-Universität Frankfurt")
    assert understand("Würzburg yapay zeka mı Frankfurt Informatik mi?").targets == [ki, frankfurt]
    assert understand("Frankfurt Informatik mi Würzburg KI mi?").targets == [ki, frankfurt]
    # Named once for both sides.
    for question in ["Würzburg ve Frankfurt Informatik", "Informatik: Würzburg mu Frankfurt mu?"]:
        assert understand(question).targets == [informatik, frankfurt]


def terms(question):
    understood = understand(question)
    return [term for concept in understood.concepts for term in concept] + understood.own_words


def test_turkish_words_become_german_and_english_terms():
    found = terms("En geç ne zaman başvurmalıyım?")
    assert {"Bewerbungsfrist", "deadline", "Bewerbung"} <= set(found)
    assert "Studiengebühren" not in found


def test_translations_of_one_word_are_one_concept():
    understood = understand("VPD ücreti")
    assert len(understood.concepts) == 1
    assert understood.own_words == ["VPD"]


def test_words_without_turkish_letters_are_understood():
    assert set(terms("ucret")) == set(terms("ücret"))


def test_terms_of_the_documents_are_searched_as_they_are():
    assert {"VPD", "TestDaF", "uni-assist"} <= set(terms("VPD ve TestDaF uni-assist'e mi?"))


def test_names_and_empty_words_are_not_searched():
    found = {term.lower() for term in terms("Würzburg Informatik master için nasıl VPD?")}
    assert found == {"vpd"}


def test_name_of_the_program_is_not_searched_in_the_pages_of_its_university():
    # There it is on every page and would push the pages about the topic down.
    assert terms("UTN AI & Robotics için VPD") == ["VPD"]
    assert terms("Frankfurt Informatik VPD") == ["VPD"]
    # Without a university it is what the question is about.
    assert {"AI", "VPD"} <= set(terms("AI programları için VPD"))


def test_turkish_ending_after_an_apostrophe_is_not_a_word():
    # "den" and "in" are German words that occur everywhere.
    assert understand("TestDaF'ın ve VPD’den").own_words == ["TestDaF", "ve", "VPD"]


@pytest.mark.parametrize(
    ("question", "topic"),
    [
        ("Würzburg'da yapay zekâ için VPD gerekli mi?", "için VPD gerekli mi"),
        ("FAU AI ile Darmstadt ücret farkı", "ile ücret farkı"),
        ("VPD nedir?", "VPD nedir?"),
        ("Würzburg Informatik", "Würzburg Informatik"),  # nothing else is left
    ],
)
def test_topic_is_the_question_without_the_names(question, topic):
    assert understand(question).topic == topic


@pytest.mark.parametrize("word", ["Masterarbeit", "Abschlussarbeit", "tez"])
def test_thesis_is_a_topic_although_master_is_ignored(word):
    assert {"Masterarbeit", "Abschlussarbeit", "thesis"} <= set(terms(f"FAU'da {word} kaç ay?"))


def test_no_term_is_swallowed_by_the_ignored_words():
    for term in load_search_config().terms:
        for word in term.words:
            assert tuple(term.search) in understand(word).concepts, word


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("FAU'nun ücreti ne kadar?", {"tuition_non_eu"}),
        ("En geç ne zaman başvurmalıyım?", {"application_deadline"}),
        ("VPD gerekli mi?", {"uni_assist"}),
        ("Kaç AKTS lazım?", {"total_ects", "subject_ects"}),
        ("Yurt var mı?", set()),
    ],
)
def test_question_names_the_fields_of_the_approved_table(question, expected):
    assert understand(question).fields == expected


def test_listed_fields_exist():
    known = {spec.key for degree in load_catalog().degrees.values() for spec in degree.fields}
    assert set(load_search_config().fields) <= known


def test_every_listed_university_and_program_exists():
    sources = [s for s in load_sources() if not s.is_university_wide]
    config = load_search_config()
    assert set(config.universities) == {s.university for s in sources}
    for name, university in config.universities.items():
        programs = {s.program_id for s in sources if s.university == name}
        # Needed as soon as a university has a second program (step B9).
        assert set(university.programs) == (programs if len(programs) > 1 else set())


def test_master_is_not_mistaken_for_bachelor():
    assert "Bachelor" not in terms("yüksek lisans başvurusu")
    assert "Bachelor" in terms("lisans notum")
