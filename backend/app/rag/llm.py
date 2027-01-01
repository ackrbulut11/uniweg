"""Chat model chosen by configuration. Without a key, a fake one answers."""

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from time import sleep

from langchain.chat_models import init_chat_model
from langchain_core.exceptions import ModelRateLimitError
from langchain_core.language_models import BaseChatModel, FakeListChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable
from pydantic import BaseModel

from app.settings import Settings

FAKE_ANSWER = (
    "ÖRNEK CEVAP: API anahtarı olmadığı için bu cümleyi sahte model yazdı. "
    "Sorunla en yakın kaynak parçası bu. [1]"
)

MAX_TRIES = 3
DEFAULT_WAIT_SECONDS = 60
MAX_WAIT_SECONDS = 300


class UnusableReply(Exception):
    """The model replied, but the reply is empty, blocked or cut off."""


@dataclass(frozen=True)
class ChatModel:
    model: BaseChatModel
    is_fake: bool


def load_chat_model(settings: Settings, timeout: int = 30) -> ChatModel:
    key = settings.llm_api_key.get_secret_value()
    if not key:
        return ChatModel(FakeListChatModel(responses=[FAKE_ANSWER]), is_fake=True)
    model = init_chat_model(
        settings.llm_model,
        model_provider=settings.llm_provider,
        api_key=key,
        temperature=0,
        timeout=timeout,
        max_retries=2,
    )
    return ChatModel(model, is_fake=False)


def complete_reply(reply: AIMessage) -> AIMessage:
    """Raises if the model did not finish. LangChain itself returns such a reply as text."""
    reason = reply.response_metadata.get("normalized_finish_reason", "stop")
    if reason != "stop":
        raise UnusableReply(f"model cevabını tamamlamadı ({reason})")
    if not reply.text.strip():
        raise UnusableReply("model boş cevap verdi")
    return reply


def structured_output(model: BaseChatModel, schema: type[BaseModel]) -> Runnable:
    """A model that fills the schema. Cut off JSON is an error: the parser would close
    it silently, and 2.5 could become 2."""

    def checked(result: dict):
        complete_reply(result["raw"])
        if result["parsing_error"]:
            raise result["parsing_error"]
        return result["parsed"]

    return model.with_structured_output(schema, method="json_schema", include_raw=True) | checked


def wait_for_quota[T](call: Callable[..., T], *args) -> T:
    """Calls again when the quota of the minute is used up. Only for commands: a web
    request must fail at once instead."""
    for attempt in range(1, MAX_TRIES + 1):
        try:
            return call(*args)
        except ModelRateLimitError as error:
            seconds = _retry_delay(str(error))
            # The quota of a day does not come back while we wait.
            used_up = "PerDay" in str(error) or seconds > MAX_WAIT_SECONDS
            if used_up or attempt == MAX_TRIES:
                raise
            print(f"  Kota doldu, {seconds} saniye bekleniyor ({attempt}/{MAX_TRIES})", flush=True)
            sleep(seconds)


def _retry_delay(message: str) -> int:
    """Google names the delay only inside the error text: 'retryDelay': '37s'"""
    delay = re.search(r"retryDelay\W+(\d+(?:\.\d+)?)s", message)
    return math.ceil(float(delay[1])) if delay else DEFAULT_WAIT_SECONDS
