"""Integration tests use a separate database on the docker compose server."""

import os

import psycopg
import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models import FakeListChatModel
from psycopg import sql
from psycopg.rows import dict_row

from app.main import create_app
from app.migrate import migrate
from app.rag.chunking import Chunk
from app.rag.index import index_sources
from app.rag.llm import ChatModel
from app.seed_examples import seed_examples
from app.settings import get_settings

# Another name lets two test runs go on at the same time.
TEST_DB = os.environ.get("TEST_DB", "uniweg_test")


@pytest.fixture(scope="session")
def admin_url():
    url = get_settings().database_url
    try:
        psycopg.connect(url).close()
    except psycopg.OperationalError as error:
        pytest.exit(f"Database is not reachable, run 'docker compose up -d --wait'.\n{error}", 2)
    return url


@pytest.fixture
def empty_database(admin_url):
    """Recreates the test database for each test, so tests cannot affect each other."""
    name = sql.Identifier(TEST_DB)
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        conn.execute(sql.SQL("CREATE DATABASE {}").format(name))
    yield get_settings().model_copy(update={"postgres_db": TEST_DB})
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))


@pytest.fixture
def settings(empty_database):
    migrate(empty_database.database_url)
    return empty_database


@pytest.fixture
def conn(settings):
    with psycopg.connect(settings.database_url, row_factory=dict_row, autocommit=True) as c:
        yield c


@pytest.fixture
def embeddings():
    return DeterministicFakeEmbedding(size=384)


@pytest.fixture
def make_client(settings, conn, embeddings):
    """A client on the example data, with a chat model that gives a fixed answer."""
    seed_examples(conn)
    index_sources(conn, embeddings, lambda text: [Chunk("", part, None) for part in text.split("\n\n")])
    clients = []

    def make(answer="Cevap. [1]", client=("127.0.0.1", 50000), base_url="http://localhost"):
        chat = ChatModel(FakeListChatModel(responses=[answer]), is_fake=True)
        app = create_app(settings, embeddings=embeddings, chat=chat)
        test_client = TestClient(app, client=client, base_url=base_url)
        test_client.__enter__()
        clients.append(test_client)
        return test_client

    yield make
    for test_client in clients:
        test_client.__exit__(None, None, None)
