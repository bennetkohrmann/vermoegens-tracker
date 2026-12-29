from conftest import make_account, make_position


def test_table_rows_ascending_with_stored_values_only(client):
    bank = make_account(client, "DKB", "bank")["id"]
    client.post("/api/snapshots/2026-11-30")
    client.post("/api/snapshots/2026-10-31")
    client.put("/api/snapshots/2026-11-30", json={"cash": {str(bank): 1000}})
    broker = make_account(client, "TR", "broker")["id"]
    pos = make_position(client, broker)["id"]
    t = client.get("/api/table").json()
    assert [r["date"] for r in t["rows"]] == ["2026-10-31", "2026-11-30"]
    assert t["rows"][1]["cash"][str(bank)] == 1000
    assert str(pos) not in t["rows"][0]["positions"]
    assert {p["id"] for p in t["positions"]} == {pos}


def test_table_includes_inactive_accounts(client):
    acc = make_account(client)["id"]
    client.patch(f"/api/accounts/{acc}", json={"active": False})
    t = client.get("/api/table").json()
    assert t["accounts"][0]["active"] is False


def test_move_snapshot(client):
    bank = make_account(client)["id"]
    client.post("/api/snapshots/2026-11-30")
    client.put("/api/snapshots/2026-11-30", json={"cash": {str(bank): 700}})
    r = client.post("/api/snapshots/2026-11-30/move", json={"to": "2026-11-28"})
    assert r.status_code == 200
    assert client.get("/api/snapshots").json() == ["2026-11-28"]
    assert r.json()["cash"][str(bank)] == 700


def test_move_to_taken_date_conflicts(client):
    bank = make_account(client)["id"]
    for d, v in (("2026-10-31", 1), ("2026-11-30", 2)):
        client.post(f"/api/snapshots/{d}")
        client.put(f"/api/snapshots/{d}", json={"cash": {str(bank): v}})
    r = client.post("/api/snapshots/2026-11-30/move", json={"to": "2026-10-31"})
    assert r.status_code == 409
    assert client.get("/api/snapshots/2026-10-31").json()["cash"][str(bank)] == 1
    assert client.get("/api/snapshots/2026-11-30").json()["cash"][str(bank)] == 2


def test_move_future_and_missing(client):
    make_account(client)
    client.post("/api/snapshots/2026-11-30")
    assert client.post("/api/snapshots/2026-11-30/move", json={"to": "2999-01-01"}).status_code == 422
    assert client.post("/api/snapshots/2026-01-01/move", json={"to": "2026-01-02"}).status_code == 404
