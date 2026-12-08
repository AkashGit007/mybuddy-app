SPEC = {"product_name": "Tee", "fabric": "Cotton 180 GSM", "colours": "Black", "sizes": "S, M, L"}


def test_design_save_checklist_and_isolation(client, register, auth):
    owner, other = auth(register()), auth(register(email="eve@example.com"))
    ws = client.get("/workspaces", headers=owner).json()
    ws_id = ws[0]["id"] if ws else client.post("/workspaces", json={"name": "A"}, headers=owner).json()["id"]
    brand = client.post(f"/workspaces/{ws_id}/brands", json={"name": "B"}, headers=owner).json()
    base = f"/workspaces/{ws_id}/brands/{brand['id']}"

    assert client.get(f"{base}/design", headers=owner).status_code == 404
    assert client.put(f"{base}/design", json=SPEC, headers=owner).status_code == 200
    assert client.get(f"{base}/design", headers=owner).json()["fabric"] == SPEC["fabric"]
    items = client.get(f"{base}/launch", headers=owner).json()
    assert "design" in {i["id"] for i in items if i["done"]}
    assert client.get(f"{base}/design", headers=other).status_code == 404
    assert client.put(f"{base}/design", json=SPEC, headers=other).status_code == 404
