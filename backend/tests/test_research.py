import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.models import ResearchRun, utcnow
from app.research.providers import FakeResearchProvider, ResearchError

BRIEF = {
    "product_category": "activewear",
    "audience_gender": "women",
    "audience_age_min": 18,
    "audience_age_max": 35,
    "audience_region": "Bengaluru",
    "price_tier": "mid_range",
    "budget_amount": "1500000.00",
    "budget_currency": "INR",
    "launch_target": "3_to_6_months",
    "style_keywords": ["minimal"],
    "notes": None,
}


class RecordingProvider(FakeResearchProvider):
    def __init__(self):
        self.briefs = []

    def research(self, brief):
        self.briefs.append(brief)
        return super().research(brief)


class FailingProvider:
    model_name = "failing"

    def __init__(self, exc):
        self.exc = exc

    def research(self, brief):
        raise self.exc


@pytest.fixture
def provider(client):
    p = RecordingProvider()
    client.app.state.research_provider = p
    return p


def make_brand(client, auth, token, with_brief=True, name="Nova"):
    ws = client.get("/workspaces", headers=auth(token)).json()[0]["id"]
    brand = client.post(f"/workspaces/{ws}/brands", json={"name": name}, headers=auth(token)).json()["id"]
    if with_brief:
        r = client.put(f"/workspaces/{ws}/brands/{brand}/brief", json=BRIEF, headers=auth(token))
        assert r.status_code == 200, r.text
    return ws, brand


def url(ws, brand):
    return f"/workspaces/{ws}/brands/{brand}/research"


def test_research_needs_a_brief(client, register, auth, provider):
    token = register()
    ws, brand = make_brand(client, auth, token, with_brief=False)
    response = client.post(url(ws, brand), headers=auth(token))
    assert response.status_code == 409
    assert "brief" in response.json()["detail"].lower()


def test_no_research_yet_is_404(client, register, auth, provider):
    token = register()
    ws, brand = make_brand(client, auth, token)
    assert client.get(url(ws, brand), headers=auth(token)).status_code == 404


def test_run_research_end_to_end(client, register, auth, provider):
    token = register()
    ws, brand = make_brand(client, auth, token)

    started = client.post(url(ws, brand), headers=auth(token))
    assert started.status_code == 202, started.text
    assert started.json()["status"] == "running"

    latest = client.get(url(ws, brand), headers=auth(token))
    assert latest.status_code == 200
    body = latest.json()
    assert body["id"] == started.json()["id"]
    assert body["status"] == "succeeded"
    assert body["provider_model"] == "fake"
    assert body["error"] is None
    assert body["completed_at"] is not None
    assert body["findings"]["summary"].startswith("SAMPLE DATA")
    assert len(body["findings"]["sources"]) >= 1


def test_provider_receives_the_brief(client, register, auth, provider):
    token = register()
    ws, brand = make_brand(client, auth, token, name="Nova Denim")
    client.post(url(ws, brand), headers=auth(token))
    sent = provider.briefs[0]
    assert sent["brand_name"] == "Nova Denim"
    assert sent["product_category"] == "activewear"
    assert sent["launch_budget"] == "1500000.00 INR"
    assert sent["audience_age_range"] == "18 to 35"


def test_expected_failure_is_stored_with_its_message(client, register, auth):
    client.app.state.research_provider = FailingProvider(ResearchError("No usable sources found"))
    token = register()
    ws, brand = make_brand(client, auth, token)
    assert client.post(url(ws, brand), headers=auth(token)).status_code == 202
    body = client.get(url(ws, brand), headers=auth(token)).json()
    assert body["status"] == "failed"
    assert body["error"] == "No usable sources found"
    assert body["findings"] is None


def test_unexpected_failure_does_not_leak_details(client, register, auth):
    client.app.state.research_provider = FailingProvider(RuntimeError("secret-key-sk-123 leaked"))
    token = register()
    ws, brand = make_brand(client, auth, token)
    client.post(url(ws, brand), headers=auth(token))
    body = client.get(url(ws, brand), headers=auth(token)).json()
    assert body["status"] == "failed"
    assert "secret" not in body["error"]
    assert "unexpectedly" in body["error"]


def test_can_run_again_after_finishing(client, register, auth, provider, session_factory):
    token = register()
    ws, brand = make_brand(client, auth, token)
    first = client.post(url(ws, brand), headers=auth(token)).json()["id"]
    second = client.post(url(ws, brand), headers=auth(token))
    assert second.status_code == 202
    assert second.json()["id"] != first
    with session_factory() as db:
        assert len(db.scalars(select(ResearchRun)).all()) == 2
    assert client.get(url(ws, brand), headers=auth(token)).json()["id"] == second.json()["id"]


def test_second_run_blocked_while_one_is_running(client, register, auth, provider, session_factory):
    token = register()
    ws, brand = make_brand(client, auth, token)
    with session_factory() as db:
        db.add(ResearchRun(workspace_id=uuid.UUID(ws), brand_id=uuid.UUID(brand), status="running"))
        db.commit()
    response = client.post(url(ws, brand), headers=auth(token))
    assert response.status_code == 409
    assert "already running" in response.json()["detail"]


def test_stale_running_run_is_expired_and_replaced(client, register, auth, provider, session_factory):
    token = register()
    ws, brand = make_brand(client, auth, token)
    with session_factory() as db:
        db.add(
            ResearchRun(
                workspace_id=uuid.UUID(ws),
                brand_id=uuid.UUID(brand),
                status="running",
                created_at=utcnow() - timedelta(hours=1),
            )
        )
        db.commit()
    assert client.post(url(ws, brand), headers=auth(token)).status_code == 202
    with session_factory() as db:
        statuses = sorted(r.status for r in db.scalars(select(ResearchRun)))
    assert statuses == ["failed", "succeeded"]


def test_stale_run_shown_as_failed_when_read(client, register, auth, provider, session_factory):
    token = register()
    ws, brand = make_brand(client, auth, token)
    with session_factory() as db:
        db.add(
            ResearchRun(
                workspace_id=uuid.UUID(ws),
                brand_id=uuid.UUID(brand),
                status="running",
                created_at=utcnow() - timedelta(hours=1),
            )
        )
        db.commit()
    body = client.get(url(ws, brand), headers=auth(token)).json()
    assert body["status"] == "failed"
    assert "timed out" in body["error"].lower()


def test_research_requires_authentication(client, register, auth, provider):
    token = register()
    ws, brand = make_brand(client, auth, token)
    assert client.post(url(ws, brand)).status_code == 401
    assert client.get(url(ws, brand)).status_code == 401


def test_other_user_cannot_run_or_read_research(client, register, auth, provider):
    ada = register("ada@example.com")
    bob = register("bob@example.com")
    ws, brand = make_brand(client, auth, ada)
    client.post(url(ws, brand), headers=auth(ada))

    assert client.post(url(ws, brand), headers=auth(bob)).status_code == 404
    read = client.get(url(ws, brand), headers=auth(bob))
    assert read.status_code == 404
    assert "SAMPLE" not in read.text
    assert len(provider.briefs) == 1  # Bob's attempt never reached the provider


def test_brand_cannot_be_researched_through_another_workspace(client, register, auth, provider):
    ada = register("ada@example.com")
    ws_a, brand = make_brand(client, auth, ada)
    ws_b = client.post("/workspaces", json={"name": "Second"}, headers=auth(ada)).json()["id"]
    assert client.post(url(ws_b, brand), headers=auth(ada)).status_code == 404
    assert client.get(url(ws_b, brand), headers=auth(ada)).status_code == 404


def test_unconfigured_provider_gives_clear_503(client, register, auth, monkeypatch):
    from app.research import providers

    def unconfigured():
        raise providers.ResearchConfigError("ANTHROPIC_API_KEY is not set")

    monkeypatch.setattr("app.routers.research.build_provider", unconfigured)
    token = register()
    ws, brand = make_brand(client, auth, token)
    response = client.post(url(ws, brand), headers=auth(token))
    assert response.status_code == 503
    assert "ANTHROPIC_API_KEY" in response.json()["detail"]
