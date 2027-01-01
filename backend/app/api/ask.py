import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from app.rag.ask import Answer, ask
from app.rag.facts import approved_facts

router = APIRouter()
logger = logging.getLogger(__name__)


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


@router.post("/ask")
def ask_question(body: AskRequest, request: Request) -> Answer:
    try:
        retriever, chat = request.app.state.get_rag()

        def find_facts(question: str):
            with request.app.state.pool.connection() as conn:
                return approved_facts(conn, question)

        return ask(body.question, retriever, chat, find_facts)
    except Exception as error:
        # Only the type: provider messages can repeat the question.
        logger.error("ask failed: %s", type(error).__name__)
        raise HTTPException(
            503, "Şu anda cevap üretilemiyor. Model kotası dolmuş olabilir, biraz sonra dene."
        ) from None
