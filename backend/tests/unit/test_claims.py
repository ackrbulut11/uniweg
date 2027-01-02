import pytest

from app.domain.claims import unsupported
from app.language import use_language

DEADLINE = "Bewerbungsschluss ist der 15. Juli. Bewerbungen sind ab 01.04. möglich."


@pytest.mark.parametrize(
    ("claim", "source"),
    [
        ("Son gün 15 Temmuz.", DEADLINE),
        ("Başvuru 1 Nisan'da açılır.", DEADLINE),
        ("Son gün 15.07.", DEADLINE),
        ("Dönem ücreti 4.000 €.", "The tuition fees amount to 4,000 euros."),
        ("En düşük not 2,5.", "a grade of 2.5 or better"),
        ("İngilizce için C1 gerekir.", "Englisch auf dem Niveau C1"),
        ("Program 4 dönem sürer.", "Die Regelstudienzeit beträgt vier Semester."),
        ("2026/2027 kış dönemi.", "winter semester 2026/27"),
        ("Her bölümden TDN 4.", "mit mindestens TDN4 in allen Teilen"),
        ("VPD gerekir.", "VPD required"),
        ("1 Haziran - 15 Temmuz arası.", "Winter term: 01.06.-15.07."),
        ("Son başvuru Nisan 2027 sonu.", "at the end of April 2027"),
    ],
)
def test_claim_that_the_source_supports(claim, source):
    assert unsupported(claim, source) == []


@pytest.mark.parametrize(
    ("claim", "source", "missing"),
    [
        ("Son gün 15 Haziran.", DEADLINE, ["Haziran"]),
        ("Son gün 31 Temmuz.", DEADLINE, ["31"]),
        ("Son gün 15.06.", DEADLINE, ["15.06."]),
        ("Ücret 1.500 €.", "The tuition fees amount to 4,000 euros.", ["1.500"]),
        ("C1 gerekir.", "Englisch auf dem Niveau B2", ["C1"]),
        ("Son başvuru 15 Haziran.", "Winter term: 01.06.-15.07.", ["15 Haziran"]),
        ("Son başvuru 15.06.", "Winter term: 01.06.-15.07.", ["15.06."]),
        ("2027 için geçerli.", "bis 27. Juli", ["2027"]),
        # The digits of 2,5 are not the numbers 2 and 5.
        ("En az 5 belge.", "Note 2,5", ["5"]),
    ],
)
def test_claim_with_a_number_or_date_of_its_own(claim, source, missing):
    assert unsupported(claim, source) == missing


PERIOD = "Applications are open from 1 June to 15 July 2027. IELTS 6.5 or CEFR level B2."
FRIST = "Bewerbungszeitraum: 1. Juni bis 15. Juli 2027. Gesamtnote 2,5, Englisch B2."
SUPPORTED = [
    ("Die Frist endet am 15. Juli 2027.", PERIOD),
    ("Die Frist endet am 15.07.2027.", PERIOD),
    ("Die Bewerbung ist vom 1. Juni bis 15. Juli 2027 möglich.", PERIOD),
    ("Die Frist endet im Juli 2027.", "Son başvuru: 15 Temmuz 2027"),
    ("Die Bewerbung beginnt am 1. März.", "Applications open on March 1."),
    ("Du brauchst mindestens IELTS 6,5 oder B2.", PERIOD),
    ("Die Gebühr beträgt 1.500 € pro Semester.", "Tuition fees are €1,500 per semester."),
    ("Die Gebühr beträgt 1500 €.", "Die Gebühren betragen 1.500 Euro."),
    ("Die Regelstudienzeit beträgt vier Semester.", "The programme takes 4 semesters."),
    ("The deadline is 15 July 2027.", FRIST),
    ("The deadline is July 15, 2027.", FRIST),
    ("The deadline is the 15th of July.", FRIST),
    ("The deadline is 2027-07-15.", FRIST),
    ("The deadline is 15/07/2027.", FRIST),
    ("Apply by Sept. 15.", "Bewerbungsschluss: 15. September"),
    ("The deadline is 15 May 2027.", "Son başvuru 15 Mayıs 2027"),
    ("A grade of 2.5 and English at B2 are required.", FRIST),
    ("You need IELTS 6.5 with at least 5.5 in each part.", "IELTS 6,5, keine Note unter 5,5"),
    ("The fee is 1,500 € per semester.", "1.500 Euro pro Semester"),
    ("The fee is 1500 €.", "1.500 Euro pro Semester"),
    ("The programme takes two years.", "Dauer: 2 Jahre"),
    # The verb, not the month.
    ("Applicants with TestDaF 4 may apply.", "Mit TestDaF 4 ist die Bewerbung möglich."),
]
UNSUPPORTED = [
    # The right day with a wrong month, also when that month is elsewhere in the source.
    ("Die Frist endet am 15. August 2027.", PERIOD),
    ("Die Frist endet am 15. Juni 2027.", PERIOD),
    ("Die Frist endet am 15.06.2027.", PERIOD),
    ("Die Frist endet im März 2027.", PERIOD),
    ("Die Frist endet am 31. Juli 2027.", PERIOD),
    ("Die Frist endet am 15. Juli 2026.", PERIOD),
    ("Du brauchst IELTS 7,0.", PERIOD),
    ("Du brauchst Englisch auf C1.", PERIOD),
    ("Die Gebühr beträgt 1.500 €.", "Tuition fees are €3,000 per semester."),
    ("Die Regelstudienzeit beträgt vier Semester.", "The programme takes 3 semesters."),
    ("The deadline is 15 August 2027.", FRIST),
    ("The deadline is August 15, 2027.", FRIST),
    ("The deadline is 15 June 2027.", FRIST),
    ("The deadline is June 15, 2027.", FRIST),
    ("The deadline is the 15th of June.", FRIST),
    ("The deadline is 2027-06-15.", FRIST),
    ("The deadline is 15/06/2027.", FRIST),
    ("The deadline is July 31, 2027.", FRIST),
    ("The deadline is July 15, 2026.", FRIST),
    ("Apply by Aug. 15.", "Bewerbungsschluss: 15. September"),
    ("The deadline is in May 2027.", "You may apply until 15 July 2027."),
    ("A grade of 2.3 is required.", FRIST),
    ("English at C1 is required.", FRIST),
    ("The fee is 1,500 €.", "3.000 Euro pro Semester"),
    ("The programme takes three years.", "Dauer: 2 Jahre"),
    ("Son gün 15.06.2027.", FRIST),
    ("Son gün 15 Ağustos 2027.", PERIOD),
]


@pytest.mark.parametrize("language", ["tr", "de", "en"])
def test_dates_numbers_and_levels_are_checked_in_every_language(language):
    # The language of the request must not matter: the sources mix all three.
    with use_language(language):
        assert [(claim, source) for claim, source in SUPPORTED if unsupported(claim, source)] == []
        assert [(claim, source) for claim, source in UNSUPPORTED if not unsupported(claim, source)] == []


def test_only_the_wrong_part_is_named():
    assert unsupported("The deadline is 15 August 2027.", FRIST) == ["August"]
    assert unsupported("Die Frist endet am 15. Juni 2027.", FRIST) == ["15 Haziran"]


@pytest.mark.parametrize("apostrophe", ["'", "’"])
def test_turkish_suffix_is_no_number(apostrophe):
    # "ten" is a suffix here, not the English number.
    assert unsupported(f"VPD uni-assist{apostrophe}ten alınır", "VPD von uni-assist") == []
    assert unsupported("You need ten credits", "VPD von uni-assist") == ["ten"]
