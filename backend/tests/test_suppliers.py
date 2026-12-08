from tests.test_costing import SHEET

QUOTE = {"name": "Acme", "item": "Trim", "unit_price": "10.00", "currency": "INR",
         "min_order_quantity": 500, "source": "Email quote"}


def test_quote_flows_into_costing_and_is_isolated(client, register, auth):
    owner, other = auth(register()), auth(register(email="eve@example.com"))
    ws = client.get("/workspaces", headers=owner).json()
    ws_id = ws[0]["id"] if ws else client.post("/workspaces", json={"name": "A"}, headers=owner).json()["id"]
    brand = client.post(f"/workspaces/{ws_id}/brands", json={"name": "B"}, headers=owner).json()
    base = f"/workspaces/{ws_id}/brands/{brand['id']}"
    quote = client.post(f"{base}/suppliers", json=QUOTE, headers=owner).json()
    use = f"{base}/suppliers/{quote['id']}/use-in-costing"

    assert client.post(use, json={"quantity": "2"}, headers=owner).status_code == 409
    client.put(f"{base}/costing", json=SHEET, headers=owner)
    for _ in range(2):  # using a quote twice must not duplicate the line
        response = client.post(use, json={"quantity": "2"}, headers=owner)
    assert response.json() == {"below_minimum": True}
    saved = client.get(f"{base}/costing", headers=owner).json()
    assert len(saved["input"]["lines"]) == 2
    assert saved["result"]["unit_cost"] == "352.00"

    assert client.get(f"{base}/suppliers", headers=other).status_code == 404
    assert client.delete(f"{base}/suppliers/{quote['id']}", headers=other).status_code == 404
    assert client.delete(f"{base}/suppliers/{quote['id']}", headers=owner).status_code == 200
    assert client.get(f"{base}/suppliers", headers=owner).json() == []
