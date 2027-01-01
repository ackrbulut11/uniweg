"""Uses the real e5 model (about 470 MB, downloaded once)."""

import numpy as np
import pytest
from sentence_transformers import SentenceTransformer

from app.rag.chunking import split_text
from app.rag.embeddings import MAX_TOKENS, load_embeddings, load_tokenizer
from app.settings import get_settings


@pytest.fixture(scope="module")
def model_id():
    settings = get_settings()
    return settings.embedding_model, settings.embedding_revision


def test_e5_prefixes_are_applied(model_id):
    embeddings = load_embeddings(*model_id)
    plain = SentenceTransformer(model_id[0], revision=model_id[1], device="cpu")
    query, passage = plain.encode(["query: Frist", "passage: Frist"], normalize_embeddings=True)
    assert np.allclose(embeddings.embed_query("Frist"), query, atol=1e-5)
    assert np.allclose(embeddings.embed_documents(["Frist"])[0], passage, atol=1e-5)
    assert len(query) == 384


def test_no_chunk_exceeds_the_token_limit(model_id):
    tokenizer = load_tokenizer(*model_id)
    text = "Zulassungsvoraussetzungen für das Masterstudium. " * 400 + "x" * 5000
    chunks = split_text(text, tokenizer)
    assert len(chunks) > 1
    assert max(len(tokenizer.encode("passage: " + c)) for c in chunks) <= MAX_TOKENS
