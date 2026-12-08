import uuid


def own_workspace_id(client, auth, token):
    return client.get("/workspaces", headers=auth(token)).json()[0]["id"]


def test_member_can_create_and_list_brands(client, register, auth):
    token = register("ada@example.com")
    ws = own_workspace_id(client, auth, token)
    created = client.post(
        f"/workspaces/{ws}/brands", json={"name": "Nova Denim"}, headers=auth(token)
    )
    assert created.status_code == 201
    assert created.json()["category"] == "fashion"
    brands = client.get(f"/workspaces/{ws}/brands", headers=auth(token)).json()
    assert [b["name"] for b in brands] == ["Nova Denim"]


def test_other_user_cannot_read_workspace_brands(client, register, auth):
    ada = register("ada@example.com")
    bob = register("bob@example.com")
    ada_ws = own_workspace_id(client, auth, ada)
    client.post(f"/workspaces/{ada_ws}/brands", json={"name": "Secret Line"}, headers=auth(ada))

    response = client.get(f"/workspaces/{ada_ws}/brands", headers=auth(bob))
    assert response.status_code == 404
    assert "Secret Line" not in response.text


def test_other_user_cannot_write_to_workspace(client, register, auth):
    ada = register("ada@example.com")
    bob = register("bob@example.com")
    ada_ws = own_workspace_id(client, auth, ada)

    response = client.post(
        f"/workspaces/{ada_ws}/brands", json={"name": "Intruder"}, headers=auth(bob)
    )
    assert response.status_code == 404
    assert client.get(f"/workspaces/{ada_ws}/brands", headers=auth(ada)).json() == []


def test_workspace_list_only_shows_own(client, register, auth):
    ada = register("ada@example.com")
    bob = register("bob@example.com")
    ada_ids = {w["id"] for w in client.get("/workspaces", headers=auth(ada)).json()}
    bob_ids = {w["id"] for w in client.get("/workspaces", headers=auth(bob)).json()}
    assert ada_ids and bob_ids and ada_ids.isdisjoint(bob_ids)


def test_created_workspace_belongs_to_creator_only(client, register, auth):
    ada = register("ada@example.com")
    bob = register("bob@example.com")
    created = client.post("/workspaces", json={"name": "Second Label"}, headers=auth(ada))
    assert created.status_code == 201
    new_id = created.json()["id"]
    assert client.get(f"/workspaces/{new_id}/brands", headers=auth(ada)).status_code == 200
    assert client.get(f"/workspaces/{new_id}/brands", headers=auth(bob)).status_code == 404


def test_brands_require_authentication(client, register, auth):
    ws = own_workspace_id(client, auth, register("ada@example.com"))
    assert client.get(f"/workspaces/{ws}/brands").status_code == 401


def test_unknown_workspace_is_404_and_bad_id_is_422(client, register, auth):
    token = register("ada@example.com")
    assert client.get(f"/workspaces/{uuid.uuid4()}/brands", headers=auth(token)).status_code == 404
    assert client.get("/workspaces/not-a-uuid/brands", headers=auth(token)).status_code == 422


def test_empty_brand_name_rejected(client, register, auth):
    token = register("ada@example.com")
    ws = own_workspace_id(client, auth, token)
    response = client.post(f"/workspaces/{ws}/brands", json={"name": "   "}, headers=auth(token))
    assert response.status_code == 422
