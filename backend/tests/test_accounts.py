from conftest import make_account, make_position


def test_create_and_list_accounts(client):
    r = client.post("/api/accounts", json={"name": "DKB", "type": "bank"})
    assert r.status_code == 201
    accounts = client.get("/api/accounts").json()
    assert len(accounts) == 1
    assert accounts[0]["name"] == "DKB" and accounts[0]["active"] is True


def test_invalid_account_type_rejected(client):
    r = client.post("/api/accounts", json={"name": "X", "type": "sparschwein"})
    assert r.status_code == 422


def test_delete_account_with_history_conflict(client, db):
    a = make_account(client)
    db.execute("INSERT INTO snap_cash(date, account_id, cash) VALUES ('2026-12-16', ?, 1)", (a["id"],))
    db.commit()
    assert client.delete(f"/api/accounts/{a['id']}").status_code == 409
    b = make_account(client, "Leer")
    assert client.delete(f"/api/accounts/{b['id']}").status_code == 204


def test_patch_account_deactivate(client):
    a = make_account(client)
    r = client.patch(f"/api/accounts/{a['id']}", json={"active": False, "name": "Alt"})
    assert r.json()["active"] is False and r.json()["name"] == "Alt"


def test_create_position_under_broker(client):
    a = make_account(client, "Trade Republic", "broker")
    make_position(client, a["id"], name="iShares Core MSCI World", isin="IE00B4L5Y983")
    positions = client.get(f"/api/accounts/{a['id']}/positions").json()
    assert positions[0]["isin"] == "IE00B4L5Y983"
    assert positions[0]["type"] == "etf"
