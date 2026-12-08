import uuid
from datetime import datetime

import pytest
from sqlalchemy import select

from app.models import BrandBrief

VALID = {
    "product_category": "activewear",
    "audience_gender": "women",
    "audience_age_min": 18,
    "audience_age_max": 35,
    "audience_region": "Bengaluru",
    "price_tier": "mid_range",
    "budget_amount": "1500000.00",
    "budget_currency": "INR",
    "launch_target": "3_to_6_months",
    "style_keywords": ["minimal", "earthy"],
    "notes": "Sustainable fabrics preferred.",
}


def naive(timestamp: str) -> datetime:
    """SQLite returns naive datetimes and Postgres aware ones; compare without the timezone."""
    return datetime.fromisoformat(timestamp).replace(tzinfo=None)


def setup_brand(client, auth, token, name="Nova Denim"):
    ws = client.get("/workspaces", headers=auth(token)).json()[0]["id"]
    brand = client.post(f"/workspaces/{ws}/brands", json={"name": name}, headers=auth(token)).json()
    return ws, brand["id"]


def brief_url(ws, brand):
    return f"/workspaces/{ws}/brands/{brand}/brief"


def test_no_brief_yet_is_404(client, register, auth):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    assert client.get(brief_url(ws, brand), headers=auth(token)).status_code == 404


def test_save_then_read_brief(client, register, auth):
    token = register()
    ws, brand = setup_brand(client, auth, token)

    saved = client.put(brief_url(ws, brand), json=VALID, headers=auth(token))
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["brand_id"] == brand
    assert body["budget_amount"] == "1500000.00"
    assert body["style_keywords"] == ["minimal", "earthy"]

    fetched = client.get(brief_url(ws, brand), headers=auth(token))
    assert fetched.status_code == 200
    without_time = {k: v for k, v in body.items() if k != "updated_at"}
    assert {k: v for k, v in fetched.json().items() if k != "updated_at"} == without_time


def test_budget_is_stored_as_integer_minor_units(client, register, auth, session_factory):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    client.put(brief_url(ws, brand), json={**VALID, "budget_amount": "1234.56"}, headers=auth(token))
    with session_factory() as db:
        row = db.scalar(select(BrandBrief))
        assert row.budget_minor == 123456
        assert isinstance(row.budget_minor, int)
        assert str(row.workspace_id) == ws


def test_saving_again_updates_the_same_brief(client, register, auth, session_factory):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    first = client.put(brief_url(ws, brand), json=VALID, headers=auth(token)).json()
    second = client.put(
        brief_url(ws, brand),
        json={**VALID, "price_tier": "premium", "audience_age_max": 45},
        headers=auth(token),
    )
    assert second.status_code == 200
    body = second.json()
    assert body["id"] == first["id"]
    assert body["price_tier"] == "premium"
    assert body["audience_age_max"] == 45
    assert naive(body["updated_at"]) >= naive(first["updated_at"])
    with session_factory() as db:
        assert len(db.scalars(select(BrandBrief)).all()) == 1


def test_style_keywords_are_cleaned(client, register, auth):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    response = client.put(
        brief_url(ws, brand),
        json={**VALID, "style_keywords": ["  Minimal ", "minimal", "", "EARTHY"]},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["style_keywords"] == ["minimal", "earthy"]


def test_notes_are_optional(client, register, auth):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    payload = {k: v for k, v in VALID.items() if k != "notes"}
    response = client.put(brief_url(ws, brand), json=payload, headers=auth(token))
    assert response.status_code == 200
    assert response.json()["notes"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"audience_age_min": 40, "audience_age_max": 30},
        {"audience_age_min": -1},
        {"audience_age_max": 101},
        {"budget_amount": "0"},
        {"budget_amount": "-5"},
        {"budget_amount": "10.123"},
        {"budget_currency": "JPY"},
        {"product_category": "spaceships"},
        {"audience_gender": "other"},
        {"price_tier": "cheap"},
        {"launch_target": "tomorrow"},
        {"audience_region": "   "},
        {"style_keywords": [f"k{i}" for i in range(11)]},
        {"style_keywords": ["x" * 41]},
        {"notes": "n" * 2001},
    ],
)
def test_invalid_brief_rejected(client, register, auth, change):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    response = client.put(brief_url(ws, brand), json={**VALID, **change}, headers=auth(token))
    assert response.status_code == 422
    assert client.get(brief_url(ws, brand), headers=auth(token)).status_code == 404


def test_missing_required_field_rejected(client, register, auth):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    payload = {k: v for k, v in VALID.items() if k != "budget_amount"}
    assert client.put(brief_url(ws, brand), json=payload, headers=auth(token)).status_code == 422


def test_brief_requires_authentication(client, register, auth):
    token = register()
    ws, brand = setup_brand(client, auth, token)
    assert client.get(brief_url(ws, brand)).status_code == 401
    assert client.put(brief_url(ws, brand), json=VALID).status_code == 401


def test_unknown_brand_is_404(client, register, auth):
    token = register()
    ws, _ = setup_brand(client, auth, token)
    missing = brief_url(ws, uuid.uuid4())
    assert client.get(missing, headers=auth(token)).status_code == 404
    assert client.put(missing, json=VALID, headers=auth(token)).status_code == 404


def test_other_user_cannot_read_or_change_a_brief(client, register, auth):
    ada = register("ada@example.com")
    bob = register("bob@example.com")
    ws, brand = setup_brand(client, auth, ada)
    client.put(brief_url(ws, brand), json=VALID, headers=auth(ada))

    read = client.get(brief_url(ws, brand), headers=auth(bob))
    assert read.status_code == 404
    assert "Bengaluru" not in read.text

    write = client.put(
        brief_url(ws, brand), json={**VALID, "audience_region": "Hacked"}, headers=auth(bob)
    )
    assert write.status_code == 404
    assert client.get(brief_url(ws, brand), headers=auth(ada)).json()["audience_region"] == "Bengaluru"


def test_brand_cannot_be_reached_through_another_workspace(client, register, auth):
    """Same user, two workspaces: a brand id from workspace A must not work under workspace B."""
    ada = register("ada@example.com")
    ws_a, brand = setup_brand(client, auth, ada)
    ws_b = client.post("/workspaces", json={"name": "Second Label"}, headers=auth(ada)).json()["id"]
    client.put(brief_url(ws_a, brand), json=VALID, headers=auth(ada))

    assert client.get(brief_url(ws_b, brand), headers=auth(ada)).status_code == 404
    assert client.put(brief_url(ws_b, brand), json=VALID, headers=auth(ada)).status_code == 404
    assert client.get(f"/workspaces/{ws_b}/brands/{brand}", headers=auth(ada)).status_code == 404


def test_brand_detail_endpoint(client, register, auth):
    ada = register("ada@example.com")
    bob = register("bob@example.com")
    ws, brand = setup_brand(client, auth, ada, name="Nova Denim")
    own = client.get(f"/workspaces/{ws}/brands/{brand}", headers=auth(ada))
    assert own.status_code == 200
    assert own.json()["name"] == "Nova Denim"
    assert client.get(f"/workspaces/{ws}/brands/{brand}", headers=auth(bob)).status_code == 404


def test_briefs_are_separate_per_brand(client, register, auth):
    token = register()
    ws, first = setup_brand(client, auth, token, name="One")
    second = client.post(f"/workspaces/{ws}/brands", json={"name": "Two"}, headers=auth(token)).json()["id"]
    client.put(brief_url(ws, first), json=VALID, headers=auth(token))
    assert client.get(brief_url(ws, second), headers=auth(token)).status_code == 404
