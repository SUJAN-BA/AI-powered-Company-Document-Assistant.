import pytest
from fastapi.testclient import TestClient

from app.core.database import get_database
from app.main import app
from tests.fakes import FakeDatabase


@pytest.fixture
def api():
    database = FakeDatabase()
    app.dependency_overrides[get_database] = lambda: database
    with TestClient(app) as test_client:
        yield test_client, database
    app.dependency_overrides.pop(get_database, None)
