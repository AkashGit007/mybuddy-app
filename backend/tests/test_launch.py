from tests.test_costing import SHEET


def test_checklist_and_isolation(client, register, auth):
    owner, other = auth(register()), auth(register(email="eve@example.com"))
    ws = client.get("/workspaces", headers=owner).json()
    ws_id = ws[0]["id"] if ws else client.post("/workspaces", json={"name": "A"}, headers=owner).json()["id"]
    brand = client.post(f"/workspaces/{ws_id}/brands", json={"name": "B"}, headers=owner).json()
    base = f"/workspaces/{ws_id}/brands/{brand['id']}"
    assert not any(i["done"] for i in client.get(f"{base}/launch", headers=owner).json())

    client.put(f"{base}/costing", json=SHEET, headers=owner)
    body = {"done": ["photos_ready", "brief"]}
    items = client.put(f"{base}/launch", json=body, headers=owner).json()
    assert {i["id"] for i in items if i["done"]} == {"margin", "photos_ready"}

    assert client.get(f"{base}/launch", headers=other).status_code == 404
    assert client.put(f"{base}/launch", json=body, headers=other).status_code == 404
