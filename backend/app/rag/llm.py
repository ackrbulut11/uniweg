"""Chat model chosen by configuration. Without a key, a fake one answers."""

from dataclasses import dataclass

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel, FakeListChatModel

from app.settings import Settings

FAKE_ANSWER = (
    "ÖRNEK CEVAP: API anahtarı olmadığı için bu cümleyi sahte model yazdı. "
    "Sorunla en yakın kaynak parçası bu. [1]"
)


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
