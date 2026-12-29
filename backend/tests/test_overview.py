import pytest
from conftest import make_account, make_position


def put(client, d, cash=None, positions=None):
    client.post(f"/api/snapshots/{d}")
    client.put(f"/api/snapshots/{d}", json={"cash": cash or {}, "positions": positions or {}})


def ov(client, range="all"):
    r = client.get(f"/api/analysis/overview?range={range}")
    assert r.status_code == 200
    return r.json()


def test_empty_overview(client):
    o = ov(client)
    assert o["latest"] is None and o["history"] == [] and o["trend"] == []


def test_cash_quote(client):
    bank = make_account(client, "DKB", "bank")
    broker = make_account(client, "TR", "broker")
    pos = make_position(client, broker["id"])
    put(client, "2026-12-01", {str(bank["id"]): 2000, str(broker["id"]): 500},
        {str(pos["id"]): {"quantity": 75, "price": 100}})
    l = ov(client)["latest"]
    assert l["total"] == 10000 and l["free_cash"] == 2500 and l["invested"] == 7500
    assert l["cash_quote"] == pytest.approx(0.25) and l["invested_quote"] == pytest.approx(0.75)
    assert l["delta_abs"] is None


def test_delta_vs_previous(client):
    bank = make_account(client)
    put(client, "2026-11-01", {str(bank["id"]): 10000})
    put(client, "2026-12-01", {str(bank["id"]): 10500})
    l = ov(client)["latest"]
    assert l["delta_abs"] == 500 and l["delta_pct"] == pytest.approx(0.05)


def test_trend_linear_on_real_time_axis(client):
    bank = make_account(client)
    # ungleiche Abstände: 10 Tage, dann 20 Tage; Wert wächst 10 €/Tag
    put(client, "2026-11-01", {str(bank["id"]): 100})
    put(client, "2026-11-11", {str(bank["id"]): 200})
    put(client, "2026-12-01", {str(bank["id"]): 400})
    o = ov(client)
    assert [round(t["value"], 6) for t in o["trend"]] == [100, 200, 400]
    assert o["latest"]["avg_monthly_growth"] == pytest.approx(300 / 30 * 30.44)


def test_range_12m_limits_history(client):
    bank = make_account(client)
    for d in ["2025-06-01", "2025-11-01", "2026-06-01", "2026-12-01"]:
        put(client, d, {str(bank["id"]): 1})
    assert [h["date"] for h in ov(client, "12m")["history"]] == ["2026-06-01", "2026-12-01"]
    assert len(ov(client, "all")["history"]) == 4


def test_total_zero_no_division(client):
    bank = make_account(client)
    put(client, "2026-12-01", {str(bank["id"]): 0})
    l = ov(client)["latest"]
    assert l["cash_quote"] is None and l["invested_quote"] is None


def test_deactivated_account_excluded_from_latest_but_kept_in_history(client):
    bank = make_account(client, "DKB", "bank")
    old = make_account(client, "Alt", "bank")
    put(client, "2026-12-01", {str(bank["id"]): 300, str(old["id"]): 700})
    client.patch(f"/api/accounts/{old['id']}", json={"active": False})
    o = ov(client)
    assert o["latest"]["total"] == 300
    assert [a["name"] for a in o["by_account"]] == ["DKB"]
    assert o["history"][0]["total"] == 1000


def test_by_account(client):
    bank = make_account(client, "DKB", "bank")
    put(client, "2026-12-01", {str(bank["id"]): 300})
    o = ov(client)
    assert o["by_account"] == [{"account_id": bank["id"], "name": "DKB", "type": "bank", "value": 300}]
    assert o["history"][0]["by_account"] == {str(bank["id"]): 300}
