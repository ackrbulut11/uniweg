"""Reads the requirements of a program from its sources with a language model.

    uv run python -m app.extraction.run [start of a program id ...]
    uv run python -m app.extraction.run --show-prompt wuerzburg-ki

The model only proposes. Plain Python then checks the quote, checks that the quote
contains the value, and stores the result as 'pending' for review.
"""

import sys
from dataclasses import dataclass, replace
from datetime import date
from typing import Literal

import psycopg
from langchain_core.language_models import BaseChatModel
from psycopg import Connection
from psycopg.rows import dict_row
from pydantic import ValidationError

from app import queries
from app.catalog import FieldSpec, load_catalog
from app.domain.evidence import missing_from_quote
from app.domain.quotes import only_in_rows_of_others, quote_in_source
from app.domain.values import parse_value
from app.extraction.prompt import PROMPT, prompt_input
from app.extraction.schema import Answer, LanguageAnswer, build_schema, to_value
from app.rag.llm import load_chat_model, structured_output, wait_for_quota
from app.requirements import quotes_stand, record_requirement
from app.settings import get_settings

LABELS = {
    "stored": "ALINDI",
    "absent": "YOK",
    "rejected": "REDDEDİLDİ",
    "kept": "KORUNDU",
    "unanswered": "CEVAPSIZ",
}


@dataclass(frozen=True)
class Result:
    field: str
    outcome: Literal["stored", "absent", "rejected", "kept", "unanswered"]
    note: str


@dataclass(frozen=True)
class Candidate:
    """What the model said about one field, after the checks."""

    checked_at: date
    value: dict | None = None
    quote: str | None = None
    source_version_id: int | None = None
    ambiguous: bool = False
    note: str | None = None
    alternative_group: str | None = None
    rejected: bool = False


def _judge(
    spec: FieldSpec, answer: Answer | None, texts: list[dict], program: str
) -> Candidate:
    oldest = min(text["checked_at"] for text in texts)
    if answer is None or not answer.found:
        return Candidate(oldest)

    def reject(reason: str) -> Candidate:
        # ambiguous without a quote: marks a value that failed the checks.
        return Candidate(oldest, ambiguous=True, note=f"Değer alınmadı: {reason}.", rejected=True)

    if not answer.quote:
        return reject("model alıntı vermedi")
    if not answer.source or not 1 <= answer.source <= len(texts):
        return reject("olmayan bir kaynak numarası verildi")
    text = texts[answer.source - 1]
    if not quote_in_source(answer.quote, text["content"]):
        return reject("alıntı kaynak metinde yok")
    try:
        found = to_value(spec.kind, answer, load_catalog().target_intake)
        value = None if found.value is None else parse_value(spec.kind, found.value)
    except ValidationError:
        return reject("değer bu alanın biçimine uymuyor")
    except ValueError as error:
        return reject(str(error))
    missing = [] if value is None else missing_from_quote(value, answer.quote)
    if missing and not found.ambiguous:
        return reject(f"alıntıda geçmiyor: {', '.join(missing)}")
    other_program = only_in_rows_of_others(answer.quote, text["content"], program)
    return Candidate(
        checked_at=text["checked_at"],
        value=None if value is None or missing else value.model_dump(mode="json"),
        quote=answer.quote,
        source_version_id=text["source_version_id"],
        ambiguous=found.ambiguous or other_program,
        note="Alıntı başka bir programın satırından olabilir." if other_program else found.note,
    )


def _not_required(candidate: Candidate) -> bool:
    return candidate.value is not None and not candidate.value["required"]


def _link_alternatives(
    candidates: dict[str, Candidate], answers: dict[str, Answer | None]
) -> dict[str, Candidate]:
    """"English or German" becomes one OR group. If one half could not be read, the
    other must not look like a requirement that stands alone."""
    linked = dict(candidates)
    for field, answer in answers.items():
        other = getattr(answer, "alternative_to", None)
        if not isinstance(answer, LanguageAnswer) or not other or other == field:
            continue
        if other not in candidates or candidates[field].rejected:
            continue
        # In a group, "gerekmiyor" would count as met and waive the other language too.
        if _not_required(candidates[field]) or _not_required(candidates[other]):
            continue
        if candidates[field].value and candidates[other].value:
            for name in (field, other):
                linked[name] = replace(linked[name], alternative_group="language")
        else:
            label = {"english": "İngilizce", "german": "Almanca"}[other]
            note = f"Kaynağa göre bunun yerine {label} de yeterli olabilir; {label} şartı okunamadı."
            linked[field] = replace(linked[field], ambiguous=True, note=note)
    return linked


def _keeps_current(conn: Connection, program_id: str, field: str, new: Candidate) -> bool:
    """A decision of a person stays while the source still says the same."""
    current = queries.get_current_requirement(conn, program_id, field)
    if current is None:
        return False
    if current["quote"] is None:
        stands = new.quote is None and not new.rejected and not current["ambiguous"]
    else:
        stands = quotes_stand(current, queries.list_program_texts(conn, program_id))
    if not stands or current["review_status"] == "pending":
        return False
    return current["review_status"] == "approved" or (
        (current["value"], current["quote"], current["ambiguous"])
        == (new.value, new.quote, new.ambiguous)
    )


def extract_program(conn: Connection, program_id: str, model: BaseChatModel) -> list[Result]:
    program = next(p for p in queries.list_programs(conn) if p["program_id"] == program_id)
    texts = queries.list_program_texts(conn, program_id)
    if not texts:
        raise ValueError(f"{program_id} için metin yok; önce app.sources.fetch ve extract")
    schema = build_schema(program["degree_level"])
    chain = PROMPT | structured_output(model, schema)
    reply = wait_for_quota(chain.invoke, prompt_input(program, texts))

    specs = {s.key: s for s in load_catalog().degrees[program["degree_level"]].fields}
    answers = {key: getattr(reply, key) for key in specs}
    candidates = {key: _judge(specs[key], answers[key], texts, program["program"]) for key in specs}
    results = []
    with conn.transaction():
        for field, new in _link_alternatives(candidates, answers).items():
            if answers[field] is None:  # not the same as found=false
                results.append(Result(field, "unanswered", "model cevap vermedi"))
                continue
            absent = new.quote is None and not new.rejected
            is_new = queries.get_current_requirement(conn, program_id, field) is None
            if absent and specs[field].optional and is_new:
                continue
            keeps = _keeps_current(conn, program_id, field, new)
            requirement_id = record_requirement(
                conn,
                program_id=program_id,
                field=field,
                value=new.value,
                quote=new.quote,
                source_version_id=new.source_version_id,
                checked_at=new.checked_at,
                ambiguous=new.ambiguous,
                note=new.note,
                alternative_group=new.alternative_group,
                origin="llm",
                history_only=keeps,
            )
            if keeps:
                queries.refresh_current_requirement(conn, program_id, field)
                results.append(Result(field, "kept", "önceki karar duruyor"))
            elif new.rejected:
                queries.set_review_status(conn, requirement_id, "rejected")
                results.append(Result(field, "rejected", new.note))
            else:
                results.append(Result(field, "absent" if absent else "stored", new.note or ""))
    return results


def _chosen_programs(conn: Connection, prefixes: list[str]) -> list[dict]:
    programs = [p for p in queries.list_programs(conn) if not p["is_example"]]
    return [p for p in programs if not prefixes or p["program_id"].startswith(tuple(prefixes))]


def extract_all(
    conn: Connection, program_ids: list[str], model: BaseChatModel
) -> dict[str, str]:
    """Each program is stored on its own. Returns the incomplete ones with the reason."""
    incomplete = {}
    for program_id in program_ids:
        print(f"\n{program_id}")
        try:
            results = extract_program(conn, program_id, model)
        except Exception as error:  # a failed call must not stop the other programs
            incomplete[program_id] = f"{type(error).__name__}: {str(error)[:300]}"
            print(f"  HATA  {incomplete[program_id]}")
            continue
        for result in results:
            print(f"  {LABELS[result.outcome]:<11} {result.field:<21} {result.note}")
        unanswered = [result.field for result in results if result.outcome == "unanswered"]
        if unanswered:
            incomplete[program_id] = f"model cevap vermedi: {', '.join(unanswered)}"

    print(f"\n{len(program_ids) - len(incomplete)}/{len(program_ids)} program tamam.")
    if incomplete:
        print("Eksik kalanlar (öncekiler kaydedildi, eski değerler duruyor):")
        for program_id, reason in incomplete.items():
            print(f"  {program_id}: {reason}")
        print(f"Yeniden dene: uv run python -m app.extraction.run {' '.join(incomplete)}")
    return incomplete


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    prefixes = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    settings = get_settings()
    with psycopg.connect(settings.database_url, row_factory=dict_row, autocommit=True) as conn:
        programs = _chosen_programs(conn, prefixes)
        if not programs:
            sys.exit("Bu adla başlayan program yok.")
        if "--show-prompt" in sys.argv:
            for program in programs:
                texts = queries.list_program_texts(conn, program["program_id"])
                print(PROMPT.invoke(prompt_input(program, texts)).to_string())
            return
        chat = load_chat_model(settings, timeout=180)
        if chat.is_fake:
            sys.exit("LLM_API_KEY boş. Sahte modelin cevabı gerçek programlara yazılmaz.")
        incomplete = extract_all(conn, [p["program_id"] for p in programs], chat.model)
    sys.exit(bool(incomplete))


if __name__ == "__main__":
    main()
