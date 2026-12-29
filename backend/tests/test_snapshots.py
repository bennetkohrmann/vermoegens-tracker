from conftest import make_account, make_position

from app.snapshots import effective_value


def setup_basic(client):
    bank = make_account(client, "DKB", "bank")
    broker = make_account(client, "TR", "broker")
    pos = make_position(client, broker["id"], name="World", isin="IE00B4L5Y983")
    return bank, broker, pos


def fill(client, date, bank, pos, cash=1000, qty=10, price=100):
    client.post(f"/api/snapshots/{date}")
    r = client.put(f"/api/snapshots/{date}", json={
        "cash": {str(bank["id"]): cash},
        "positions": {str(pos["id"]): {"quantity": qty, "price": price}},
    })
    assert r.status_code == 200


def test_first_snapshot_is_empty(client):
    bank, broker, pos = setup_basic(client)
    r = client.post("/api/snapshots/2026-12-16")
    assert r.status_code == 201
    s = r.json()
    assert s["cash"][str(bank["id"])] is None
    assert s["positions"][str(pos["id"])]["quantity"] is None


def test_next_snapshot_prefilled_from_previous(client):
    bank, broker, pos = setup_basic(client)
    fill(client, "2026-11-16", bank, pos)
    s = client.post("/api/snapshots/2026-12-16").json()
    assert s["cash"][str(bank["id"])] == 1000
    p = s["positions"][str(pos["id"])]
    assert p["quantity"] == 10 and p["price"] == 100


def test_backfill_before_oldest_is_empty_and_leaves_later_untouched(client):
    bank, broker, pos = setup_basic(client)
    fill(client, "2026-12-16", bank, pos)
    s = client.post("/api/snapshots/2026-11-16").json()
    assert s["cash"][str(bank["id"])] is None
    later = client.get("/api/snapshots/2026-12-16").json()
    assert later["cash"][str(bank["id"])] == 1000


def test_backfill_between_prefills_from_older(client):
    bank, broker, pos = setup_basic(client)
    fill(client, "2026-10-01", bank, pos, cash=500)
    fill(client, "2026-12-01", bank, pos, cash=900)
    s = client.post("/api/snapshots/2026-11-01").json()
    assert s["cash"][str(bank["id"])] == 500


def test_snapshot_exists_conflict(client):
    setup_basic(client)
    assert client.post("/api/snapshots/2026-12-16").status_code == 201
    assert client.post("/api/snapshots/2026-12-16").status_code == 409


def test_invalid_dates(client):
    for bad in ["2026-13-01", "26-12-01", "2026-12", "2999-01-01"]:
        assert client.post(f"/api/snapshots/{bad}").status_code == 422, bad


def test_list_snapshots_desc(client):
    setup_basic(client)
    for d in ["2026-10-01", "2026-12-01", "2026-11-01"]:
        client.post(f"/api/snapshots/{d}")
    assert client.get("/api/snapshots").json() == ["2026-12-01", "2026-11-01", "2026-10-01"]


def test_position_added_later_appears_in_existing_snapshot(client):
    bank, broker, pos = setup_basic(client)
    client.post("/api/snapshots/2026-12-16")
    new = make_position(client, broker["id"], name="Apple", type="stock")
    s = client.get("/api/snapshots/2026-12-16").json()
    assert str(new["id"]) in s["positions"]


def test_delete_snapshot(client):
    setup_basic(client)
    client.post("/api/snapshots/2026-12-16")
    assert client.delete("/api/snapshots/2026-12-16").status_code == 204
    assert client.get("/api/snapshots").json() == []


def test_effective_value():
    assert effective_value({"value": 500, "quantity": 2, "price": 3}) == 500
    assert effective_value({"value": None, "quantity": 2, "price": 3}) == 6
    assert effective_value({"value": None, "quantity": None, "price": None}) == 0
