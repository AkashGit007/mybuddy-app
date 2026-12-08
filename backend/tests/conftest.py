import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.main import create_app
from app.models import Base

TEST_SECRET = "test-secret-" + "x" * 40


@pytest.fixture
def session_factory():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
def client(session_factory):
    settings = Settings(_env_file=None, jwt_secret=TEST_SECRET)
    with TestClient(create_app(settings, session_factory=session_factory)) as c:
        yield c


@pytest.fixture
def auth():
    def _auth(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    return _auth


@pytest.fixture
def register(client):
    def _register(email="ada@example.com", password="correct-horse-1", workspace_name=None):
        body = {"email": email, "password": password}
        if workspace_name:
            body["workspace_name"] = workspace_name
        response = client.post("/auth/register", json=body)
        assert response.status_code == 201, response.text
        return response.json()["access_token"]

    return _register
