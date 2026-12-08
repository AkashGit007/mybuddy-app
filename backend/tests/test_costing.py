from app.costing import CostSheetIn, calculate

SHEET = {
    "currency": "INR",
    "lines": [{"name": "Fabric", "quantity": "1.5", "unit_cost": "200.00"}],
    "wastage_percent": "10",
    "order_quantity": 100,
    "one_time_costs": "5000.00",
    "selling_price": "999.00",
}


def test_calculation():
    assert calculate(CostSheetIn(**SHEET)) == {
        "unit_cost": "330.00",
        "unit_margin": "669.00",
        "margin_percent": "67.0",
        "total_run_cost": "38000.00",
        "break_even_units": 8,
    }


def test_loss_has_no_break_even():
    result = calculate(CostSheetIn(**{**SHEET, "selling_price": "0"}))
    assert result["break_even_units"] is None and result["margin_percent"] is None


def test_save_read_and_isolation(client, register, auth):
    owner, other = auth(register()), auth(register(email="eve@example.com"))
    ws = client.get("/workspaces", headers=owner).json()
    ws_id = ws[0]["id"] if ws else client.post("/workspaces", json={"name": "A"}, headers=owner).json()["id"]
    brand = client.post(f"/workspaces/{ws_id}/brands", json={"name": "B"}, headers=owner).json()
    url = f"/workspaces/{ws_id}/brands/{brand['id']}/costing"
    assert client.put(url, json=SHEET, headers=owner).status_code == 200
    assert client.get(url, headers=owner).json()["result"]["unit_cost"] == "330.00"
    assert client.get(url, headers=other).status_code == 404
    assert client.put(url, json=SHEET, headers=other).status_code == 404
