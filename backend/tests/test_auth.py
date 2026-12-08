from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_register_creates_personal_workspace(client, register, auth):
    token = register("Ada@Example.com")
    workspaces = client.get("/workspaces", headers=auth(token)).json()
    assert len(workspaces) == 1
    assert workspaces[0]["role"] == "owner"
    assert workspaces[0]["name"] == "ada's workspace"


def test_register_uses_given_workspace_name(client, register, auth):
    token = register(workspace_name="  Atelier Nova  ")
    names = [w["name"] for w in client.get("/workspaces", headers=auth(token)).json()]
    assert names == ["Atelier Nova"]


def test_duplicate_email_rejected_case_insensitively(client, register):
    register("ada@example.com")
    response = client.post(
        "/auth/register", json={"email": "ADA@example.com", "password": "correct-horse-1"}
    )
    assert response.status_code == 409


def test_short_password_rejected(client):
    response = client.post("/auth/register", json={"email": "a@b.co", "password": "short"})
    assert response.status_code == 422


def test_invalid_email_rejected(client):
    response = client.post(
        "/auth/register", json={"email": "not-an-email", "password": "correct-horse-1"}
    )
    assert response.status_code == 422


def test_login_success(client, register):
    register("ada@example.com", "correct-horse-1")
    response = client.post(
        "/auth/login", json={"email": "Ada@example.com", "password": "correct-horse-1"}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client, register):
    register("ada@example.com", "correct-horse-1")
    response = client.post(
        "/auth/login", json={"email": "ada@example.com", "password": "wrong-password"}
    )
    assert response.status_code == 401


def test_login_unknown_email_gives_same_error(client):
    response = client.post(
        "/auth/login", json={"email": "nobody@example.com", "password": "whatever-123"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_rejects_bad_token(client, auth):
    assert client.get("/auth/me", headers=auth("garbage")).status_code == 401


def test_me_returns_user(client, register, auth):
    token = register("ada@example.com")
    body = client.get("/auth/me", headers=auth(token)).json()
    assert body["email"] == "ada@example.com"
    assert "password" not in body and "password_hash" not in body


def test_auth_unavailable_without_jwt_secret(session_factory):
    app = create_app(Settings(_env_file=None), session_factory=session_factory)
    response = TestClient(app).post(
        "/auth/register", json={"email": "a@b.co", "password": "correct-horse-1"}
    )
    assert response.status_code == 503


def test_auth_unavailable_without_database():
    app = create_app(Settings(_env_file=None, jwt_secret="x" * 40))
    response = TestClient(app).post(
        "/auth/register", json={"email": "a@b.co", "password": "correct-horse-1"}
    )
    assert response.status_code == 503
