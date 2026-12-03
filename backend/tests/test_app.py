from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_is_available():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "/api/auth/register" in schema["paths"]
    assert "/api/documents/upload" in schema["paths"]
    assert "/api/chat/conversations" in schema["paths"]


def test_registration_contract_requires_email():
    response = client.post("/api/auth/register", json={"name": "Test", "password": "123456789012"})
    assert response.status_code == 422
