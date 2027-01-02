import logging
import math
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from langchain_core.exceptions import ModelRateLimitError
from pydantic import BaseModel, StringConstraints

from app.language import t
from app.rag.ask import Answer, ask
from app.rag.facts import approved_facts
from app.rag.llm import MAX_WAIT_SECONDS, read_quota
from app.rag.score_filter import answer_by_score

router = APIRouter()
logger = logging.getLogger(__name__)


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


def explain(error: Exception) -> str:
    """Only fixed sentences: provider messages can repeat the question."""
    if not isinstance(error, ModelRateLimitError):
        return t("Model şu an cevap veremedi, yoğun olabilir. Biraz sonra tekrar dene.")
    quota = read_quota(error)
    if not quota.is_daily:
        return t("Bir dakikalık soru hakkı doldu. 1 dakika sonra tekrar dene.")
    opens = t("Yarın yeniden dene.")
    # A delay of seconds cannot be meant for the quota of a day.
    if quota.seconds is not None and quota.seconds > MAX_WAIT_SECONDS:
        hours = math.ceil(quota.seconds / 3600)
        opens = (
            t("Yaklaşık 1 saat sonra yeniden açılır.")  # singular in German and English
            if hours == 1
            else t("Yaklaşık {hours} saat sonra yeniden açılır.", hours=hours)
        )
    return f"{t('Bugünkü ücretsiz soru hakkı doldu.')} {opens}"


@router.post("/ask")
def ask_question(body: AskRequest, request: Request) -> Answer:
    try:
        with request.app.state.pool.connection() as conn:
            if listed := answer_by_score(conn, body.question):
                return listed
        retriever, chat = request.app.state.get_rag()

        def find_facts(question: str):
            with request.app.state.pool.connection() as conn:
                return approved_facts(conn, question)

        return ask(body.question, retriever, chat, find_facts)
    except Exception as error:
        # Only the type, for the same reason as in explain().
        logger.error("ask failed: %s", type(error).__name__)
        raise HTTPException(503, explain(error)) from None
