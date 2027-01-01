"""Wording for values in the language of the request. No decisions are made here."""

from datetime import date
from decimal import Decimal

from app.catalog import load_catalog
from app.language import language, t

# Turkish in every language: the checks of quotes and answers look for these names.
MONTHS = (
    "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
)


def number(value: Decimal | int) -> str:
    text = format(Decimal(value), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text if language() == "en" else text.replace(".", ",")


def euros(value: Decimal | int) -> str:
    return t("{amount} €", amount=number(value))


def day(value: date) -> str:
    return t("{day} {month} {year}", day=value.day, month=t(MONTHS[value.month - 1]), year=value.year)


def day_of_year(value: date) -> str:
    return t("{day} {month}", day=value.day, month=t(MONTHS[value.month - 1]))


def day_for_audience(entry) -> str:
    match entry.audience:
        case "eu":
            return t("AB vatandaşları: {day}", day=day(entry.date))
        case "non_eu":
            return t("AB dışı: {day}", day=day(entry.date))
    return day(entry.date)


def intake(code: str) -> str:
    year, _, season = code.partition("-")
    if season == "winter":
        return t("{years} kış dönemi", years=f"{year}/{(int(year) + 1) % 100:02d}")
    return t("{year} yaz dönemi", year=year)


def subject_area(key: str) -> str:
    return t(load_catalog().subject_areas.get(key, key))


def certificate(cert) -> str:
    match cert.test:
        case "testdaf":
            return t(
                "TestDaF (okuma {reading}, dinleme {listening}, yazma {writing}, konuşma {speaking})",
                **cert.model_dump(exclude={"test"}),
            )
        case "dsh":
            return f"DSH-{cert.level}"
        case "cefr":
            return t("{level} belgesi", level=cert.level)
        case "ielts":
            return f"IELTS {number(cert.overall)}"
        case "toefl_ibt_120":
            return t("TOEFL iBT {total} (0-120 ölçeği)", total=cert.total)
        case "toefl_ibt_6":
            return t("TOEFL iBT {total} (1-6 ölçeği)", total=number(cert.total))


def year_note(value) -> str:
    return "" if value.year_stated else f" {t('(kaynakta yıl yazmıyor)')}"


def describe(kind: str, value) -> str:
    """The requirement value as one line."""
    match kind:
        case "grade":
            if value.max_grade is None:
                return t("Not sınırı yok")
            return t("En fazla {grade}", grade=number(value.max_grade))
        case "language":
            if not value.required:
                return t("Şart değil")
            return f" {t('veya')} ".join(certificate(cert) for cert in value.accepted)
        case "ects":
            return t("En az {needed} AKTS", needed=value.min_ects)
        case "subject_ects":
            if not value.areas:
                return t("Alan bazlı alt sınır yok")
            return ", ".join(f"{subject_area(a.area)} {a.min_ects}" for a in value.areas)
        case "tuition":
            if not value.charged:
                return t("Ücretsiz")
            if value.eur_per_semester is None:
                return t("Ücretli")
            return t("Dönem başına {amount}", amount=euros(value.eur_per_semester))
        case "start_date" | "deadline":
            if value.type == "rolling":
                return t("Sürekli başvuru")
            dates = ", ".join(day_for_audience(entry) for entry in value.entries)
            return f"{dates} ({intake(value.intake)}){year_note(value)}"
        case "uni_assist":
            match value.uni_assist, value.vpd:
                case True, True:
                    return t("uni-assist ve VPD gerekli")
                case False, True:
                    return t("VPD gerekli")
                case True, False:
                    return t("uni-assist üzerinden")
            return t("Doğrudan üniversiteye")
        case "early_application":
            if not value.allowed:
                return t("Diploma gerekli")
            if value.min_ects is None:
                return t("Diploma çıkmadan başvurulabilir")
            return t("En az {needed} AKTS ile başvurulabilir", needed=value.min_ects)
        case "availability":
            return t("Başvuruya açık") if value.open else t("Kapandı")
        case "text":
            return t(value.text)
