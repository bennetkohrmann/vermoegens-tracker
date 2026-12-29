import pytest
from conftest import make_account, make_position

from app import prices

D = "2026-12-16"


@pytest.fixture
def setup(client):
    bank = make_account(client, "DKB", "bank")
    broker = make_account(client, "TR", "broker")
    etf = make_position(client, broker["id"], name="World", ticker="EUNL.DE")
    client.post(f"/api/snapshots/{D}")
    client.put(f"/api/snapshots/{D}", json={"positions": {str(etf["id"]): {"quantity": 10, "price": 100}}})
    return etf


def test_refresh_converts_usd_to_eur(client, setup, monkeypatch):
    monkeypatch.setattr(prices, "fetch_quote", lambda t, on: (200.0, "USD"))
    monkeypatch.setattr(prices, "fetch_fx", lambda c, on: 0.9)
    r = client.post(f"/api/snapshots/{D}/prices").json()
    assert r["updated"] == 1
    p = client.get(f"/api/snapshots/{D}").json()["positions"][str(setup["id"])]
    assert p["price"] == pytest.approx(180.0) and p["price_stale"] is False


def test_refresh_failure_keeps_last_price_and_flags_stale(client, setup, monkeypatch):
    def boom(t, on):
        raise RuntimeError("offline")
    monkeypatch.setattr(prices, "fetch_quote", boom)
    r = client.post(f"/api/snapshots/{D}/prices")
    assert r.status_code == 200 and r.json()["stale"] == [setup["id"]]
    p = client.get(f"/api/snapshots/{D}").json()["positions"][str(setup["id"])]
    assert p["price"] == 100 and p["price_stale"] is True


def test_manual_value_positions_skipped(client, setup, monkeypatch):
    client.put(f"/api/snapshots/{D}", json={"positions": {str(setup["id"]): {"value": 5000}}})
    called = []
    monkeypatch.setattr(prices, "fetch_quote", lambda t, on: called.append(t) or (1.0, "EUR"))
    client.post(f"/api/snapshots/{D}/prices")
    assert called == []


def test_crypto_uses_coingecko(client, monkeypatch):
    acc = make_account(client, "Bitpanda", "crypto")
    btc = make_position(client, acc["id"], name="Bitcoin", type="crypto", coin_id="bitcoin")
    client.post(f"/api/snapshots/{D}")
    client.put(f"/api/snapshots/{D}", json={"positions": {str(btc["id"]): {"quantity": 0.5}}})
    monkeypatch.setattr(prices, "fetch_crypto_eur", lambda ids, on: {"bitcoin": 80000.0})
    client.post(f"/api/snapshots/{D}/prices")
    p = client.get(f"/api/snapshots/{D}").json()["positions"][str(btc["id"])]
    assert p["price"] == 80000.0


def test_search_drops_isin_symbols_and_finds_xetra_by_name(monkeypatch):
    results = {
        "IE00BK5BQT80": [{"symbol": "IE00BK5BQT80.SG", "longname": "Vanguard FTSE All-World UCITS ETF", "exchDisp": "Stuttgart"},
                         {"symbol": "VWRA.L", "longname": "Vanguard FTSE All-World UCITS ETF", "exchDisp": "London"}],
        "Vanguard FTSE All-World UCITS ETF": [{"symbol": "VWCE.DE", "longname": "Vanguard FTSE All-World UCITS ETF", "exchDisp": "XETRA"},
                                              {"symbol": "VWRA.L", "longname": "Vanguard FTSE All-World UCITS ETF", "exchDisp": "London"}],
    }
    monkeypatch.setattr(prices, "yahoo_search", lambda q: results.get(q, []))
    assert [h["ticker"] for h in prices.search_ticker("IE00BK5BQT80")] == ["VWCE.DE", "VWRA.L"]


def test_gbp_pence_converted():
    assert prices.normalize_currency(1234.0, "GBp") == (12.34, "GBP")


def test_refresh_keeps_edits_made_during_fetch(client, setup, monkeypatch):
    from app.db import get_db
    from app.snapshots import save_snapshot

    def slow_quote(t, on):  # Nutzer tippt neue Stückzahl, während der Kurs geholt wird
        save_snapshot(get_db(), D, {}, {str(setup["id"]): {"quantity": 25, "price": 100}})
        return (120.0, "EUR")
    monkeypatch.setattr(prices, "fetch_quote", slow_quote)
    client.post(f"/api/snapshots/{D}/prices")
    p = client.get(f"/api/snapshots/{D}").json()["positions"][str(setup["id"])]
    assert p["quantity"] == 25 and p["price"] == pytest.approx(120.0)
