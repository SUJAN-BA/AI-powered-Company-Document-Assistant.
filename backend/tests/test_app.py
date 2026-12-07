import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.security import create_access_token, verify_password


def register(client, email="new.user@example.com", password="secure-test-password"):
    return client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": email, "password": password},
    )


def test_health_and_openapi_contracts(api):
    client, _database = api
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Application is healthy.",
        "data": {"status": "ok"},
    }

    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    assert "/api/auth/register" in paths
    assert "/api/documents/upload" in paths
    assert "/api/chat/conversations" in paths

    upload_ref = paths["/api/documents/upload"]["post"]["requestBody"]["content"]
    assert "multipart/form-data" in upload_ref
    upload_schema = upload_ref["multipart/form-data"]["schema"]
    assert upload_schema["$ref"].endswith("/Body_upload_document_api_documents_upload_post")

    get_document = paths["/api/documents/{document_id}"]["get"]
    document_id = next(parameter for parameter in get_document["parameters"] if parameter["name"] == "document_id")
    assert document_id["in"] == "path"
    assert document_id["required"] is True
    assert document_id["schema"]["pattern"] == "^[a-fA-F0-9]{24}$"

    list_documents = paths["/api/documents/"]["get"]
    query_parameters = {parameter["name"]: parameter for parameter in list_documents["parameters"]}
    assert query_parameters["offset"]["in"] == "query"
    assert query_parameters["offset"]["schema"]["default"] == 0
    assert query_parameters["limit"]["in"] == "query"
    assert query_parameters["limit"]["schema"]["maximum"] == 100

    protected = paths["/api/auth/me"]["get"]
    assert protected["security"] == [{"HTTPBearer": []}]
    assert "HTTPBearer" in schema["components"]["securitySchemes"]

    conversation_path = paths["/api/chat/conversations/{conversation_id}"]["get"]
    conversation_id = next(
        parameter
        for parameter in conversation_path["parameters"]
        if parameter["name"] == "conversation_id"
    )
    assert conversation_id["in"] == "path"
    assert conversation_id["required"] is True
    assert conversation_id["schema"]["pattern"] == "^[a-fA-F0-9]{24}$"

    message_operation = paths[
        "/api/chat/conversations/{conversation_id}/messages"
    ]["post"]
    assert message_operation["requestBody"]["content"]["application/json"]
    assert message_operation["security"] == [{"HTTPBearer": []}]

    for path in (
        "/api/documents/",
        "/api/documents/{document_id}",
        "/api/chat/conversations",
        "/api/chat/conversations/{conversation_id}",
    ):
        for operation in paths[path].values():
            if isinstance(operation, dict) and "responses" in operation:
                assert operation.get("security") == [{"HTTPBearer": []}]


def test_settings_read_project_env_only(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QDRANT_URL", "https://override.invalid")

    settings = Settings()

    assert settings.qdrant_url != "https://override.invalid"
    assert settings.gemini_api_base_url.endswith("/v1beta/models")
    assert settings.embedding_vector_dimension == 384
    assert settings.cors_origins


def test_settings_fail_without_existing_env(tmp_path):
    empty_env = tmp_path / "empty.env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(ValidationError):
        Settings(_env_file=empty_env)


def test_frontend_static_serving_and_api_fallback(monkeypatch, tmp_path, api):
    client, _database = api
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<div id='root'></div>", encoding="utf-8")
    (tmp_path / "assets" / "app.js").write_text("console.log('built');", encoding="utf-8")
    monkeypatch.setattr("app.main.FRONTEND_DIST", tmp_path)

    root = client.get("/")
    assert root.status_code == 200
    assert "id='root'" in root.text

    nested_route = client.get("/dashboard")
    assert nested_route.status_code == 200
    assert "id='root'" in nested_route.text

    asset = client.get("/assets/app.js")
    assert asset.status_code == 200
    assert "console.log" in asset.text

    missing_api = client.get("/api/not-a-route")
    assert missing_api.status_code == 404
    assert missing_api.json()["success"] is False


def test_all_protected_endpoints_reject_missing_bearer(api):
    client, _database = api
    valid_id = "0123456789abcdef01234567"
    protected_requests = [
        ("GET", "/api/auth/me", {}),
        ("POST", "/api/auth/logout", {}),
        ("POST", "/api/documents/upload", {"files": {"file": ("sample.txt", b"x", "text/plain")}}),
        ("GET", "/api/documents/", {}),
        ("GET", f"/api/documents/{valid_id}", {}),
        ("DELETE", f"/api/documents/{valid_id}", {}),
        ("GET", f"/api/documents/{valid_id}/status", {}),
        ("POST", "/api/chat/conversations", {"json": {}}),
        ("GET", "/api/chat/conversations", {}),
        ("GET", f"/api/chat/conversations/{valid_id}", {}),
        ("DELETE", f"/api/chat/conversations/{valid_id}", {}),
        (
            "POST",
            f"/api/chat/conversations/{valid_id}/messages",
            {"json": {"content": "question"}},
        ),
    ]
    for method, path, kwargs in protected_requests:
        response = client.request(method, path, **kwargs)
        assert response.status_code == 401, (method, path, response.text)
        assert response.json()["success"] is False


def test_registration_validation_and_duplicate_email(api):
    client, database = api

    missing = client.post("/api/auth/register", json={"name": "Test"})
    assert missing.status_code == 422
    assert missing.json()["success"] is False
    assert "email" in missing.json()["message"]

    invalid_email = client.post(
        "/api/auth/register",
        json={"name": "Test", "email": "not-an-email", "password": "secure-test-password"},
    )
    assert invalid_email.status_code == 422

    for payload in (
        {"name": "", "email": "empty@example.com", "password": "secure-test-password"},
        {"name": "   ", "email": "blank@example.com", "password": "secure-test-password"},
        {"name": "Test", "email": "empty-password@example.com", "password": ""},
        {"name": "Test", "email": "short@example.com", "password": "short"},
    ):
        assert client.post("/api/auth/register", json=payload).status_code == 422

    response = register(client, "New.User@example.com")
    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["message"] == "Your account has been created successfully."
    assert body["data"]["email"] == "new.user@example.com"
    assert "password_hash" not in body["data"]
    stored = database.users.documents[0]
    assert stored["password_hash"] != "secure-test-password"
    assert verify_password("secure-test-password", stored["password_hash"])

    duplicate = register(client, "NEW.USER@example.com")
    assert duplicate.status_code == 409
    assert duplicate.json()["message"] == "An account with this email address already exists."


def test_login_jwt_me_and_logout(api):
    client, database = api
    registration = register(client)
    user_id = registration.json()["data"]["id"]

    for payload in (
        {"email": "new.user@example.com", "password": "wrong-password"},
        {"email": "missing@example.com", "password": "secure-test-password"},
        {"email": "invalid", "password": "secure-test-password"},
        {"email": "new.user@example.com"},
    ):
        response = client.post("/api/auth/login", json=payload)
        assert response.status_code in (401, 422)
        assert response.json()["success"] is False

    login = client.post(
        "/api/auth/login",
        json={"email": "NEW.USER@example.com", "password": "secure-test-password"},
    )
    assert login.status_code == 200
    assert login.json()["message"] == "Login successful. Welcome back!"
    token = login.json()["data"]["access_token"]
    assert login.json()["data"]["token_type"] == "bearer"

    claims = jwt.decode(
        token,
        get_settings().jwt_secret_key,
        algorithms=[get_settings().jwt_algorithm],
    )
    assert claims["sub"] == user_id
    assert claims["jti"]
    assert claims["exp"] > claims["iat"]
    assert claims["exp"] - claims["iat"] <= 60 * 60 + 5

    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "new.user@example.com"
    assert "password_hash" not in me.json()["data"]

    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Basic wrong"}).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {create_access_token(user_id, expires_minutes=-1)}"},
    ).status_code == 401
    header, payload, signature = token.split(".")
    changed_first_char = "A" if signature[0] != "A" else "B"
    tampered = f"{header}.{payload}.{changed_first_char}{signature[1:]}"
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401

    logout = client.post("/api/auth/logout", headers=headers)
    assert logout.status_code == 200
    assert logout.json()["data"] is None
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert database.revoked_tokens.documents

    database.users.documents[0]["is_active"] = False
    inactive_login = client.post(
        "/api/auth/login",
        json={"email": "new.user@example.com", "password": "secure-test-password"},
    )
    assert inactive_login.status_code == 403
