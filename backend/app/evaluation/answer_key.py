"""The answer key: requirement values a person read on the official pages.

    uv run python -m app.evaluation.answer_key

Adds programs that are not in the file yet, with links and empty answers, and shows
how much is filled in. Filled answers are never changed and values are never proposed,
because the key is what the extraction is measured against.
"""

import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

import yaml

from app.catalog import FieldSpec, load_catalog
from app.domain.notation import HINTS, NotationError, parse, plain
from app.domain.values import Strict
from app.settings import ROOT
from app.sources.source_list import Source, load_sources

ANSWER_KEY_DIR = ROOT / "data" / "answer_key"
EITHER = "english_or_german"
MAX_LINKS = 3

HEADER = """\
# Cevap anahtarı: {label} programlarının şartları, resmi sayfadan elle okunmuş hali.
#
# Her alan için linkleri aç, değeri iki noktanın sağına yaz. Yazım örneği her alanın
# üstünde. Programın çıkardığı değerlere bakmadan doldur; ölçüm buna dayanıyor.
#
# Her alana şunlar da yazılabilir:
#   kaynakta yok   linklerde bu bilgi geçmiyor
#   yoruma açık    koşullu, çelişkili ya da tek bir değerle anlatılamıyor
#
# Tarihte kaynak yıl yazmıyorsa yılı boş bırak: 15.07.
# Yaz dönemi tarihi: yaz 15.01.2027
# Kontrol: cd backend, sonra uv run python -m app.evaluation.answer_key
"""


class AnswerKeyError(ValueError):
    pass


@dataclass(frozen=True)
class Expected:
    state: Literal["value", "absent", "ambiguous"]
    value: Strict | None = None
    has_alternative: bool = False


def _specs(degree_level: str) -> list[FieldSpec]:
    return [s for s in load_catalog().degrees[degree_level].fields if not s.optional]


def fields_to_fill(degree_level: str) -> list[str]:
    return [spec.key for spec in _specs(degree_level)]


# --- Writing the empty form


def _links(field: str, program_id: str, sources: list[Source]) -> list[str]:
    university = next(s.university for s in sources if s.program_id == program_id)
    usable = [
        s
        for s in sources
        if s.program_id == program_id or (s.is_university_wide and s.university == university)
    ]
    question = load_catalog().questions.get(field)
    order = question.sources if question else []
    listed = sorted((s for s in usable if s.type in order), key=lambda s: order.index(s.type))
    return [s.url for s in (listed or usable)[:MAX_LINKS]]


def _program_block(program_id: str, degree_level: str, sources: list[Source]) -> str:
    program = next(s for s in sources if s.program_id == program_id)
    blocks = [f"# {'=' * 70}\n# {program.program}, {program.university}\n{program_id}:"]
    keys = fields_to_fill(degree_level)
    for spec in _specs(degree_level):
        lines = [f"# {spec.label}. Örnek: {HINTS[spec.kind]}"]
        lines += [f"# {url}" for url in _links(spec.key, program_id, sources)]
        blocks.append("\n".join(f"  {line}" for line in [*lines, f"{spec.key}:"]))
        if spec.key == "german" and "english" in keys:
            blocks.append(
                "  # İki dil de belge istiyorsa: biri yeterli mi? evet | hayır. Yoksa boş bırak.\n"
                f"  {EITHER}:"
            )
    return "\n\n".join(blocks) + "\n"


def add_missing_programs(path: Path, degree_level: str, sources: list[Source]) -> list[str]:
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    known = yaml.safe_load(content) or {}
    wanted = dict.fromkeys(s.program_id for s in sources if s.degree_level == degree_level)
    missing = [program_id for program_id in wanted if program_id not in known]
    if missing:
        content = content or HEADER.format(label=load_catalog().degrees[degree_level].label)
        content += "".join(f"\n{_program_block(p, degree_level, sources)}" for p in missing)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    return missing


# --- Reading the answers


def _expected(spec: FieldSpec, answer: str) -> Expected | None:
    match plain(answer):
        case "":
            return None
        case "kaynakta yok":
            return Expected("absent")
        case "yoruma açik":
            return Expected("ambiguous")
    return Expected("value", parse(spec.kind, answer, load_catalog().target_intake))


def _needs_certificate(expected: Expected | None) -> bool:
    return bool(expected and expected.value and expected.value.required)


def read_answer_key(path: Path, degree_level: str) -> dict[str, dict[str, Expected | None]]:
    """None marks an answer that is not filled in yet."""
    # BaseLoader keeps everything as text. Otherwise 15.10 would become the number 15.1.
    raw = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader) or {}
    key, problems = {}, []
    for program_id, answers in raw.items():
        unknown = set(answers) - set(fields_to_fill(degree_level)) - {EITHER}
        problems += [f"{program_id}/{field}: böyle bir alan yok" for field in sorted(unknown)]
        entry: dict[str, Expected | None] = {}
        for spec in _specs(degree_level):
            try:
                entry[spec.key] = _expected(spec, answers.get(spec.key, ""))
            except NotationError as error:
                problems.append(f"{program_id}/{spec.key}: {error}")
        both = [entry.get("english"), entry.get("german")]
        if all(map(_needs_certificate, both)):
            either = plain(answers.get(EITHER, ""))
            if either not in ("evet", plain("hayır")):
                problems.append(f"{program_id}/{EITHER}: evet ya da hayır yaz")
            elif either == "evet":
                for field in ("english", "german"):
                    entry[field] = replace(entry[field], has_alternative=True)
        key[program_id] = entry
    if problems:
        raise AnswerKeyError("\n".join(problems))
    return key


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sources = load_sources()
    for degree_level in load_catalog().degrees:
        if not any(s.degree_level == degree_level for s in sources):
            continue
        path = ANSWER_KEY_DIR / f"{degree_level}.yaml"
        for program_id in add_missing_programs(path, degree_level, sources):
            print(f"eklendi: {program_id}")
        try:
            key = read_answer_key(path, degree_level)
        except AnswerKeyError as error:
            sys.exit(f"{path.name} okunamadı:\n{error}")
        for program_id, answers in key.items():
            empty = [field for field, answer in answers.items() if answer is None]
            status = f"boş: {', '.join(empty)}" if empty else "tamam"
            print(f"{program_id:<24} {len(answers) - len(empty):>2}/{len(answers)}  {status}")


if __name__ == "__main__":
    main()
