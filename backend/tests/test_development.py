from datetime import date

import pytest
from conftest import make_account, make_position


def put(client, d, cash=None, positions=None):
    client.post(f"/api/snapshots/{d}")
    client.put(f"/api/snapshots/{d}", json={"cash": cash or {}, "positions": positions or {}})


def dev(client):
    r = client.get("/api/analysis/development")
    assert r.status_code == 200
    return r.json()


def qp(q, p):
    return {"quantity": q, "price": p}


def test_decomposition_sums_to_total_change(client):
    bank = str(make_account(client, "DKB", "bank")["id"])
    etf = str(make_position(client, make_account(client, "TR", "broker")["id"])["id"])
    put(client, "2026-10-31", {bank: 1000}, {etf: qp(10, 100)})
    put(client, "2026-11-30", {bank: 1200}, {etf: qp(12, 110)})
    p = dev(client)["periods"]
    assert len(p) == 1
    p = p[0]
    assert (p["from"], p["to"]) == ("2026-10-31", "2026-11-30")
    assert p["price_effect"] == pytest.approx(100)
    assert p["flows"] == pytest.approx(220)
    assert p["cash_change"] == pytest.approx(200)
    assert p["other"] == pytest.approx(0)


def test_value_only_goes_to_other(client):
    pos = str(make_position(client, make_account(client, "TR", "broker")["id"])["id"])
    put(client, "2026-10-31", positions={pos: {"value": 500}})
    put(client, "2026-11-30", positions={pos: qp(4, 130)})
    p = dev(client)["periods"][0]
    assert p["other"] == pytest.approx(20)
    assert p["price_effect"] == 0 and p["flows"] == 0


def test_movers_sorted(client):
    acc = make_account(client, "TR", "broker")["id"]
    up = str(make_position(client, acc, name="Hoch")["id"])
    down = str(make_position(client, acc, name="Runter")["id"])
    put(client, "2026-10-31", positions={up: qp(1, 100), down: qp(1, 100)})
    put(client, "2026-11-30", positions={up: qp(1, 110), down: qp(1, 95)})
    m = dev(client)["movers"]
    assert [x["name"] for x in m] == ["Hoch", "Runter"]
    assert m[0]["change_pct"] == pytest.approx(0.10)
    assert m[1]["change_pct"] == pytest.approx(-0.05)


def test_mix_shares(client):
    bank = str(make_account(client, "DKB", "bank")["id"])
    etf = str(make_position(client, make_account(client, "TR", "broker")["id"])["id"])
    put(client, "2026-11-30", {bank: 500}, {etf: qp(15, 100)})
    m = dev(client)["mix"][0]
    assert m["etf"] == pytest.approx(0.75)
    assert m["cash"] == pytest.approx(0.25)
    assert m["cash_quote"] == pytest.approx(0.25)
    assert m["stock"] == 0 and m["crypto"] == 0


def test_years(client):
    bank = str(make_account(client)["id"])
    for d, v in (("2025-03-31", 100), ("2025-12-31", 150), ("2026-06-30", 180)):
        put(client, d, {bank: v})
    y = {x["year"]: x for x in dev(client)["years"]}
    assert y[2025]["basis"] == "erster_stand" and y[2025]["delta_abs"] == pytest.approx(50)
    assert y[2026]["basis"] == "vorjahr" and y[2026]["delta_abs"] == pytest.approx(30)
    assert y[2026]["delta_pct"] == pytest.approx(0.2)
    assert y[2026]["running"] is (date.today().year == 2026)
    assert y[2025]["running"] is False


def test_concentration_warning(client):
    acc = make_account(client, "TR", "broker")["id"]
    stock = str(make_position(client, acc, name="Aktie", type="stock")["id"])
    etf = str(make_position(client, acc, name="ETF", type="etf")["id"])
    put(client, "2026-11-30", positions={stock: qp(3, 100), etf: qp(7, 100)})
    c = dev(client)["concentration"]
    assert [x["name"] for x in c["top"]] == ["ETF", "Aktie"]
    assert c["top"][1]["share"] == pytest.approx(0.3)
    assert [w["name"] for w in c["warnings"]] == ["Aktie"]


def test_empty(client):
    d = dev(client)
    assert d["periods"] == [] and d["movers"] == [] and d["mix"] == [] and d["years"] == []
    assert d["concentration"] == {"top": [], "warnings": []}
