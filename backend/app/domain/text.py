"""Turkish wording for values. No decisions are made here."""

from datetime import date
from decimal import Decimal

from app.catalog import load_catalog

MONTHS = (
    "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
)
AUDIENCES = {"all": "", "eu": "AB vatandaşları: ", "non_eu": "AB dışı: "}


def number(value: Decimal | int) -> str:
    text = format(Decimal(value), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def day(value: date) -> str:
    return f"{value.day} {MONTHS[value.month - 1]} {value.year}"


def intake(code: str) -> str:
    year, _, season = code.partition("-")
    if season == "winter":
        return f"{year}/{(int(year) + 1) % 100:02d} kış dönemi"
    return f"{year} yaz dönemi"


def subject_area(key: str) -> str:
    return load_catalog().subject_areas.get(key, key)


def certificate(cert) -> str:
    match cert.test:
        case "testdaf":
            return (
                f"TestDaF (okuma {cert.reading}, dinleme {cert.listening}, "
                f"yazma {cert.writing}, konuşma {cert.speaking})"
            )
        case "dsh":
            return f"DSH-{cert.level}"
        case "cefr":
            return f"{cert.level} belgesi"
        case "ielts":
            return f"IELTS {number(cert.overall)}"
        case "toefl_ibt_120":
            return f"TOEFL iBT {cert.total} (0-120 ölçeği)"
        case "toefl_ibt_6":
            return f"TOEFL iBT {number(cert.total)} (1-6 ölçeği)"


def year_note(value) -> str:
    return "" if value.year_stated else " (kaynakta yıl yazmıyor)"


def describe(kind: str, value) -> str:
    """The requirement value as one line."""
    match kind:
        case "grade":
            return "Not sınırı yok" if value.max_grade is None else f"En fazla {number(value.max_grade)}"
        case "language":
            if not value.required:
                return "Şart değil"
            return " veya ".join(certificate(cert) for cert in value.accepted)
        case "ects":
            return f"En az {value.min_ects} AKTS"
        case "subject_ects":
            if not value.areas:
                return "Alan bazlı alt sınır yok"
            return ", ".join(f"{subject_area(a.area)} {a.min_ects}" for a in value.areas)
        case "tuition":
            if not value.charged:
                return "Ücretsiz"
            if value.eur_per_semester is None:
                return "Ücretli"
            return f"Dönem başına {number(value.eur_per_semester)} €"
        case "start_date" | "deadline":
            if value.type == "rolling":
                return "Sürekli başvuru"
            dates = ", ".join(AUDIENCES[e.audience] + day(e.date) for e in value.entries)
            return f"{dates} ({intake(value.intake)}){year_note(value)}"
        case "uni_assist":
            if value.vpd:
                return "uni-assist ve VPD gerekli" if value.uni_assist else "VPD gerekli"
            return "uni-assist üzerinden" if value.uni_assist else "Doğrudan üniversiteye"
        case "early_application":
            if not value.allowed:
                return "Diploma gerekli"
            if value.min_ects is None:
                return "Diploma çıkmadan başvurulabilir"
            return f"En az {value.min_ects} AKTS ile başvurulabilir"
        case "availability":
            return "Başvuruya açık" if value.open else "Kapandı"
        case "text":
            return value.text
