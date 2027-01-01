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

from app.language import t
from app.settings import Settings

MAX_TRIES = 3
DEFAULT_WAIT_SECONDS = 60
MAX_WAIT_SECONDS = 300


class UnusableReply(Exception):
    """The model replied, but the reply is empty, blocked or cut off."""


@dataclass(frozen=True)
class ChatModel:
    model: BaseChatModel
    is_fake: bool


class _FakeModel(FakeListChatModel):
    """Says in the language of the request that there is no real model."""

    responses: list[str] = []

    def _call(self, *_args, **_kwargs) -> str:
        return t(
            "ÖRNEK CEVAP: API anahtarı olmadığı için bu cümleyi sahte model yazdı. "
            "Sorunla en yakın kaynak parçası bu. [1]"
        )


def load_chat_model(settings: Settings, timeout: int = 30) -> ChatModel:
    key = settings.llm_api_key.get_secret_value()
    if not key:
        return ChatModel(_FakeModel(), is_fake=True)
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


@dataclass(frozen=True)
class Quota:
    """What a refused request says about the quota that is used up."""

    seconds: int | None  # until the next try, if the error names it
    is_daily: bool  # does not come back while we wait


def read_quota(error: ModelRateLimitError) -> Quota:
    """Google names the quota and the delay only inside the error text:
    'quotaId': 'GenerateRequestsPerDay...', 'retryDelay': '37s'"""
    delay = re.search(r"retryDelay\W+(\d+(?:\.\d+)?)s", str(error))
    seconds = math.ceil(float(delay[1])) if delay else None
    is_long = seconds is not None and seconds > MAX_WAIT_SECONDS
    return Quota(seconds, is_daily="PerDay" in str(error) or is_long)


def wait_for_quota[T](call: Callable[..., T], *args) -> T:
    """Calls again when the quota of the minute is used up. Only for commands: a web
    request must fail at once instead."""
    for attempt in range(1, MAX_TRIES + 1):
        try:
            return call(*args)
        except ModelRateLimitError as error:
            quota = read_quota(error)
            if quota.is_daily or attempt == MAX_TRIES:
                raise
            seconds = DEFAULT_WAIT_SECONDS if quota.seconds is None else quota.seconds
            print(f"  Kota doldu, {seconds} saniye bekleniyor ({attempt}/{MAX_TRIES})", flush=True)
            sleep(seconds)
