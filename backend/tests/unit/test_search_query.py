import pytest

from app.catalog import load_catalog
from app.rag.query import Target, load_search_config, understand
from app.sources.source_list import SOURCES_CSV, load_sources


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
    listed = load_sources() + load_sources(SOURCES_CSV.parent / "pilot" / "sources.csv")
    sources = [s for s in listed if not s.is_university_wide]
    config = load_search_config()
    assert set(config.universities) == {s.university for s in sources}
    for name, university in config.universities.items():
        programs = {s.program_id for s in sources if s.university == name}
        # Needed as soon as a university has a second program (step B9).
        assert set(university.programs) == (programs if len(programs) > 1 else set())


def test_master_is_not_mistaken_for_bachelor():
    assert "Bachelor" not in terms("yüksek lisans başvurusu")
    assert "Bachelor" in terms("lisans notum")


WUE, FAU, UTN = "Universität Würzburg", "FAU Erlangen-Nürnberg", "UTN Nürnberg"
DARMSTADT, FRANKFURT = "TU Darmstadt", "Goethe-Universität Frankfurt"
KASSEL, SAARLAND = "Universität Kassel", "Universität des Saarlandes"
ALL = {"min_grade", "english", "german", "total_ects", "subject_ects"}
ECTS = {"total_ects", "subject_ects"}
WHEN = {"application_start", "application_deadline"}


@pytest.mark.parametrize(
    ("question", "expected", "fields"),
    [
        ("Welche Note brauche ich für Würzburg?", [WUE], {"min_grade"}),
        ("Welchen Notendurchschnitt verlangt die FAU?", [FAU], {"min_grade"}),
        ("Was ist die schlechteste deutsche Note, die reicht?", [], {"min_grade"}),
        ("Reicht IELTS 6,5 für die TU Darmstadt?", [DARMSTADT], {"english"}),
        ("Welche Abschlussnote wird verlangt?", [], {"min_grade"}),
        ("Wird der TOEFL akzeptiert?", [], {"english"}),
        ("Welches Deutschzertifikat brauche ich in Frankfurt?", [FRANKFURT], {"german"}),
        ("Welche Sprachnachweise verlangt die Uni Kassel?", [KASSEL], {"english", "german"}),
        ("Bis wann muss ich mich in Kassel bewerben?", [KASSEL], {"application_deadline"}),
        ("Wann muss ich mich an der FAU spätestens bewerben?", [FAU], {"application_deadline"}),
        ("Wann endet die Bewerbungsfrist?", [], {"application_deadline"}),
        ("Ab wann kann ich mich an der UTN bewerben?", [UTN], WHEN),
        ("Wie hoch sind die Studiengebühren in Würzburg?", [WUE], {"tuition_non_eu"}),
        ("Was kostet das Studium für Nicht-EU-Bürger an der FAU?", [FAU], {"tuition_non_eu"}),
        ("Wie hoch ist der Semesterbeitrag?", [], set()),
        ("Brauche ich eine VPD für Nürnberg?", [UTN, FAU], {"uni_assist"}),
        ("Ist die VPD in Würzburg nötig oder nicht notwendig?", [WUE], {"uni_assist"}),
        ("Kann ich mich ohne Abschluss in Würzburg bewerben?", [WUE], {"early_application"}),
        ("Kann ich mich vor dem Abschluss bewerben?", [], {"early_application"}),
        ("Ich bin noch nicht fertig mit dem Bachelor, was nun?", [], {"early_application"}),
        ("Wie viele ECTS in Mathematik verlangt Darmstadt?", [DARMSTADT], ECTS),
        ("Welche Voraussetzungen gibt es in Darmstadt?", [DARMSTADT], ALL),
        ("Welche Unterlagen muss ich in Frankfurt einreichen?", [FRANKFURT], set()),
        ("Muss ein Notar die Kopien beglaubigen?", [], set()),
        ("Reicht ein Notenspiegel?", [], set()),
        ("Braucht man für Kassel ein Motivationsschreiben?", [KASSEL], set()),
        ("In welcher Sprache wird in Saarbrücken unterrichtet?", [SAARLAND], set()),
        ("Wie lange dauert der Master in Kassel?", [KASSEL], set()),
        ("Gibt es in Deutschland Stipendien?", [], set()),
        ("Kann ich mich in Kassel jetzt noch bewerben oder ist es geschlossen?", [KASSEL], {"availability"}),
    ],
)
def test_german_question(question, expected, fields):
    understood = understand(question)
    assert [target.university for target in understood.targets] == expected
    assert understood.fields == fields


@pytest.mark.parametrize(
    ("question", "expected", "fields"),
    [
        ("What grade do I need for Würzburg?", [WUE], {"min_grade"}),
        ("Is a GPA of 2.7 enough for FAU?", [FAU], {"min_grade"}),
        ("Is IELTS 6.5 enough for TU Darmstadt?", [DARMSTADT], {"english"}),
        ("Do they accept TOEFL?", [], {"english"}),
        ("Which German certificate do I need in Frankfurt?", [FRANKFURT], {"german"}),
        ("What are the language requirements in Kassel?", [KASSEL], {"english", "german"}),
        ("What is the application deadline in Kassel?", [KASSEL], {"application_deadline"}),
        ("When do I have to apply to FAU at the latest?", [FAU], {"application_deadline"}),
        ("When can I apply to UTN?", [UTN], WHEN),
        ("How high are the tuition fees in Würzburg?", [WUE], {"tuition_non_eu"}),
        ("What does it cost for non-EU students at FAU?", [FAU], {"tuition_non_eu"}),
        ("Which universities in Germany are free?", [], {"tuition_non_eu"}),
        ("How high is the semester contribution?", [], set()),
        ("Do I need a VPD for Nuremberg?", [UTN, FAU], {"uni_assist"}),
        ("I'm not sure whether I need uni-assist.", [], {"uni_assist"}),
        ("Can I apply to Würzburg before graduation?", [WUE], {"early_application"}),
        ("I haven't graduated yet, is that a problem?", [], {"early_application"}),
        ("I'm not an EU citizen", [], set()),
        ("Is the winter semester fine, for example?", [], set()),
        ("Is there an application fee?", [], set()),
        ("I have not graduated yet. Can I apply to FAU?", [FAU], {"early_application"}),
        ("Can I apply without my degree certificate?", [], {"early_application"}),
        ("How many ECTS in mathematics does Darmstadt require?", [DARMSTADT], ECTS),
        ("How many credits do I need?", [], ECTS),
        ("What are the admission requirements in Darmstadt?", [DARMSTADT], ALL),
        ("Which documents do I have to submit to Goethe University?", [FRANKFURT], set()),
        ("Do I need notarised copies, or not?", [], set()),
        ("Is a motivation letter needed for Kassel?", [KASSEL], set()),
        ("In which language is the programme at Saarland University taught?", [SAARLAND], set()),
        ("How long does the master's in Kassel take?", [KASSEL], set()),
        ("Please note that I am not an EU citizen. Is there a scholarship?", [], set()),
        ("Are applications to Kassel still open?", [KASSEL], {"availability"}),
    ],
)
def test_english_question(question, expected, fields):
    understood = understand(question)
    assert [target.university for target in understood.targets] == expected
    assert understood.fields == fields


@pytest.mark.parametrize(
    ("question", "fields"),
    [
        # These words have another meaning in German or English.
        ("Minimum not kaç?", {"min_grade"}),
        ("Bachelor of Science için not şartı ne?", {"min_grade"}),
        ("Würzburg Üniversitesi minimum not kaç?", {"min_grade"}),
        ("Universität Kassel için minimum not kaç?", {"min_grade"}),
        ("Hangi universite en dusuk not istiyor?", {"min_grade"}),
        ("Süre ne kadar?", set()),
        ("Katkı payı ne kadar?", set()),
        ("Noter onayı gerekli mi?", set()),
    ],
)
def test_turkish_words_keep_their_meaning(question, fields):
    assert understand(question).fields == fields


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Wie lange dauert der Master?", "Regelstudienzeit"),
        ("How long is the programme?", "Regelstudienzeit"),
        ("Süre ne kadar?", "Regelstudienzeit"),
        ("Welche Unterlagen brauche ich?", "documents"),
        ("Which documents are needed?", "Unterlagen"),
        ("Brauche ich ein Motivationsschreiben?", "motivation"),
        ("Do I need a motivation letter?", "Motivationsschreiben"),
        ("In welcher Sprache wird unterrichtet?", "language of instruction"),
        ("In which language is it taught?", "Unterrichtssprache"),
        ("Muss ich die Kopien beglaubigen lassen?", "certified"),
    ],
)
def test_german_and_english_words_find_pages_in_the_other_language(question, expected):
    assert expected in terms(question)


@pytest.mark.parametrize(
    "question",
    [
        "Was ist die VPD und wie kann ich sie bekommen?",
        "What is the VPD and how do I get it?",
        "Do I need the VPD or not? I am not sure.",
    ],
)
def test_empty_words_of_german_and_english_are_not_searched(question):
    found = {term.lower() for term in terms(question)}
    assert found <= {"vpd", "sie", "bekommen", "get"}


@pytest.mark.parametrize(
    "question",
    [
        "Is a bachelor in computer science enough for Würzburg?",
        "How many ECTS in computer science does Würzburg require?",
        "Reicht mein Bachelorabschluss in Informatik für Würzburg?",
        "Wie viele ECTS in Informatik verlangt Würzburg?",
    ],
)
def test_subject_of_the_applicant_is_not_the_program(question):
    assert understand(question).targets == [Target(WUE)]
    assert understand("Master in Informatik, Würzburg").targets == [Target(WUE, ("wuerzburg-ki",))]
