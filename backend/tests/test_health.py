from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def make_client(**overrides) -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, **overrides)))


def test_health_returns_ok():
    response = make_client().get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == Settings(_env_file=None).app_version


def test_health_reports_environment():
    body = make_client(environment="staging").get("/health").json()
    assert body["environment"] == "staging"


def test_cors_allows_configured_origin():
    client = make_client(cors_origins="http://localhost:3000")
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_blocks_other_origin():
    client = make_client(cors_origins="http://localhost:3000")
    response = client.get("/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_cors_origin_list_parsing():
    settings = Settings(_env_file=None, cors_origins=" http://a.test , http://b.test ,")
    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]


def test_database_url_has_no_default():
    assert Settings(_env_file=None).database_url is None
