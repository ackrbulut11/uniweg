"""multilingual-e5-small on the CPU, through LangChain's HuggingFaceEmbeddings."""

from functools import cache

from langchain_huggingface import HuggingFaceEmbeddings
from transformers import AutoTokenizer

MAX_TOKENS = 512  # longer input is silently cut by the model


@cache
def load_embeddings(model: str, revision: str | None) -> HuggingFaceEmbeddings:
    # e5 was trained with these prefixes; leaving them out lowers the quality.
    return HuggingFaceEmbeddings(
        model_name=model,
        model_kwargs={"device": "cpu", "revision": revision},
        encode_kwargs={"prompt": "passage: ", "normalize_embeddings": True},
        query_encode_kwargs={"prompt": "query: ", "normalize_embeddings": True},
    )


@cache
def load_tokenizer(model: str, revision: str | None):
    return AutoTokenizer.from_pretrained(model, revision=revision)
