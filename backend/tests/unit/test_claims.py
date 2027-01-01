import pytest

from app.domain.claims import unsupported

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
