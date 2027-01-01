"""Uses the real e5 model (about 470 MB, downloaded once)."""

import numpy as np
import pytest
from sentence_transformers import SentenceTransformer

from app.rag.chunking import split_text
from app.rag.embeddings import MAX_TOKENS, load_embeddings, load_tokenizer
from app.rag.index import _embedded_text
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


def test_no_embedded_text_exceeds_the_token_limit(model_id):
    tokenizer = load_tokenizer(*model_id)

    def count(text):
        return len(tokenizer.encode(text, add_special_tokens=False, verbose=False))

    origin = {"university": "Goethe-Universität Frankfurt", "program": "Informatik (M.Sc.)"}
    heading = "## " + "Zulassungsvoraussetzungen " * 30
    text = f"{heading}\n\n" + "Nachweis der Sprachkenntnisse. " * 400 + "x" * 5000
    chunks = split_text(text, count)
    assert len(chunks) > 1
    embedded = ["passage: " + _embedded_text(origin, chunk) for chunk in chunks]
    assert max(len(tokenizer.encode(text)) for text in embedded) <= MAX_TOKENS
