"""Measures whether the search finds the passages that answer a question.

    uv run python -m app.evaluation.retrieval data/eval/retrieval_tuning.yaml
    uv run python -m app.evaluation.retrieval --check data/eval/retrieval_tuning.yaml

The second form only checks that the expected passages are really in the sources.

Each question lists what an answer needs. A need is a list of passages of which any
one is enough; a comparison of two programs has two needs.
"""

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, NamedTuple

import psycopg
import yaml
from langchain_core.retrievers import BaseRetriever
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, ConfigDict, Field

from app import queries
from app.domain.quotes import quote_in_source
from app.settings import ROOT, get_settings
from app.sources.source_list import load_sources

MIN_QUOTE = 8


class QuestionError(ValueError):
    pass


class GoldPassage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str  # key from data/sources.csv, such as wuerzburg-ki-regulations
    quote: str


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    kind: Literal["direct", "turkish_german", "compare"]
    question: str = Field(min_length=3, max_length=500)
    needs: list[list[GoldPassage]] = Field(min_length=1)


class Hit(NamedTuple):
    source: str
    content: str


def load_questions(
    path: Path, texts: dict[str, str], model: type[Question] = Question
) -> list[Question]:
    """Every gold passage must really be in the text of its source."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    questions = [model.model_validate(item) for item in raw]
    problems, seen = [], set()
    for question in questions:
        if question.id in seen:
            problems.append(f"{question.id}: bu id iki kez kullanılmış")
        seen.add(question.id)
        for passage in (p for need in question.needs for p in need):
            if passage.source not in texts:
                problems.append(f"{question.id}: kaynak yok: {passage.source}")
            elif len(passage.quote) < MIN_QUOTE:
                problems.append(f"{question.id}: çok kısa: {passage.quote}")
            elif not quote_in_source(passage.quote, texts[passage.source]):
                problems.append(f"{question.id}: alıntı {passage.source} içinde yok: {passage.quote}")
    if problems:
        raise QuestionError("\n".join(problems))
    return questions


def score(question: Question, hits: Sequence[Hit]) -> int | None:
    """Rank at which everything the answer needs has been found, or None."""
    ranks = []
    for need in question.needs:
        rank = next(
            (
                rank
                for rank, hit in enumerate(hits, start=1)
                if any(p.source == hit.source and quote_in_source(p.quote, hit.content) for p in need)
            ),
            None,
        )
        if rank is None:
            return None
        ranks.append(rank)
    return max(ranks)


def source_texts(conn: Connection) -> dict[str, str]:
    """Current text of each listed source, by source key."""
    keys = {source.url: source.key for source in load_sources()}
    return {
        keys[row["url"]]: row["content"]
        for row in queries.list_current_texts(conn)
        if row["url"] in keys
    }


# What each part of the search adds. The last one is what the app uses.
VARIANTS = {
    "yalnızca vektör": {"use_keywords": False, "use_targets": False},
    "+ kelime araması": {"use_targets": False},
    "+ üniversite seçimi": {"use_keywords": False},
    "hepsi": {},
}


def evaluate(questions: list[Question], retriever: BaseRetriever) -> list[int | None]:
    keys = {source.url: source.key for source in load_sources()}
    return [
        score(
            question,
            [
                Hit(keys.get(doc.metadata["url"], ""), f"{doc.metadata['heading']}\n{doc.page_content}")
                for doc in retriever.invoke(question.question)
            ],
        )
        for question in questions
    ]


def _report(questions: list[Question]) -> None:
    from app.rag.embeddings import load_embeddings
    from app.rag.retriever import HybridRetriever

    settings = get_settings()
    embeddings = load_embeddings(settings.embedding_model, settings.embedding_revision)
    kinds = list(dict.fromkeys(question.kind for question in questions))
    print(f"{'':<22}{'Hit@5':>8}{'MRR':>7}{'modele giden':>14}" + "".join(f"{kind:>16}" for kind in kinds))
    with ConnectionPool(
        settings.database_url, min_size=1, kwargs={"row_factory": dict_row}
    ) as pool:
        for name, options in VARIANTS.items():
            ranks = evaluate(
                questions, HybridRetriever(pool=pool, embeddings=embeddings, **options)
            )
            found = [rank is not None and rank <= 5 for rank in ranks]
            mrr = sum(1 / rank for rank in ranks if rank) / len(ranks)
            # A comparison sends up to 10 passages to the model, 5 for each side.
            sent = f"{sum(rank is not None for rank in ranks)}/{len(ranks)}"
            line = f"{name:<22}{sum(found):>5}/{len(found)}{mrr:>7.2f}{sent:>14}"
            for kind in kinds:
                own = [f for f, question in zip(found, questions, strict=True) if question.kind == kind]
                line += f"{f'{sum(own)}/{len(own)}':>16}"
            print(line)
    missed = [q for q, rank in zip(questions, ranks, strict=True) if rank is None]
    if "--details" in sys.argv:
        for question in missed:
            print(f"bulunamadı: {question.id} {question.question}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    names = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if len(names) != 1:
        sys.exit(__doc__)
    with psycopg.connect(get_settings().database_url, row_factory=dict_row) as conn:
        texts = source_texts(conn)
    try:
        questions = load_questions(ROOT / names[0], texts)
    except QuestionError as error:
        sys.exit(str(error))
    if "--check" in sys.argv:
        print(f"{len(questions)} soru, hepsinin alıntısı kaynakta")
    else:
        _report(questions)


if __name__ == "__main__":
    main()
