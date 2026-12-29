from datetime import date
from pathlib import Path

import pytest
from conftest import make_account, make_position

from app import etf

FIX = Path(__file__).parent / "fixtures"
ISIN = "IE00B4L5Y983"

HOLDINGS_CSV = """iShares Core MSCI World UCITS ETF
Fondspositionen per,"14.Dez.2026"
\xa0
Emittententicker,Name,Sektor,Anlageklasse,Marktwert,Gewichtung (%),Standort,Börse
"NVDA","NVIDIA CORP","IT","Aktien","1.000,00","5,50","Vereinigte Staaten","NASDAQ"
"AAPL","APPLE INC","IT","Aktien","900,00","4,50","Vereinigte Staaten","NASDAQ"
"7203","TOYOTA","Zyklische Konsumgüter","Aktien","100,00","1,00","Japan","Tokyo"
"""


def test_parse_ishares_page_fixture():
    w = etf.parse_ishares_page((FIX / "ishares_page.html").read_text(encoding="utf-8"))
    assert w["country"]["US"] == pytest.approx(72.17, abs=0.01)
    assert sum(w["country"].values()) == pytest.approx(100, abs=0.5)
    assert w["sector"]["IT"] == pytest.approx(27.26)
    assert "Finanzen" in w["sector"]
    assert w["as_of"] == "2026-12-14"


def test_parse_holdings_csv():
    w = etf.parse_holdings_csv(HOLDINGS_CSV)
    assert w["country"] == pytest.approx({"US": 10.0, "JP": 1.0})
    assert w["sector"] == pytest.approx({"IT": 10.0, "Zyklischer Konsum": 1.0})


def test_parse_simple_csv():
    w = etf.parse_simple_csv("dimension;key;weight\ncountry;US;60\ncountry;Deutschland;40\nsector;Technology;100\n")
    assert w["country"] == {"US": 60.0, "DE": 40.0} and w["sector"] == {"IT": 100.0}


def test_upload_detects_format(client):
    r = client.post(f"/api/etf/{ISIN}/upload", files={"file": ("h.csv", HOLDINGS_CSV.encode("utf-8"))})
    assert r.status_code == 200 and r.json()["source"] == "Datei"


def test_upload_unknown_format_422(client):
    r = client.post(f"/api/etf/{ISIN}/upload", files={"file": ("x.csv", b"foo,bar\n1,2\n")})
    assert r.status_code == 422
    assert "Vorlage" in r.json()["detail"]


def test_manual_weights_replace_old(client, db):
    client.put(f"/api/etf/{ISIN}/weights", json={"country": {"US": 50, "JP": 50}, "sector": {}})
    client.put(f"/api/etf/{ISIN}/weights", json={"country": {"DE": 100}, "sector": {"IT": 100}})
    rows = db.execute("SELECT dimension, key, source, as_of FROM etf_weight WHERE isin=?", (ISIN,)).fetchall()
    assert {(r["dimension"], r["key"]) for r in rows} == {("country", "DE"), ("sector", "IT")}
    assert all(r["source"] == "manuell" and r["as_of"] == date.today().isoformat() for r in rows)


def test_refresh_from_stored_url(client, monkeypatch):
    html = (FIX / "ishares_page.html").read_text(encoding="utf-8")
    monkeypatch.setattr(etf, "fetch_page", lambda url: html)
    client.put(f"/api/etf/{ISIN}/source", json={"url": "https://www.ishares.com/de/x"})
    r = client.post(f"/api/etf/{ISIN}/refresh")
    assert r.status_code == 200 and r.json()["as_of"] == "2026-12-14"


def test_refresh_without_url_400(client):
    assert client.post(f"/api/etf/{ISIN}/refresh").status_code == 400


def test_list_etfs_shows_status(client):
    acc = make_account(client, "TR", "broker")
    make_position(client, acc["id"], name="World", isin=ISIN)
    client.put(f"/api/etf/{ISIN}/weights", json={"country": {"US": 100}, "sector": {}})
    etfs = client.get("/api/etf").json()
    assert etfs == [{"isin": ISIN, "name": "World", "source": "manuell",
                     "as_of": date.today().isoformat(), "url": None}]
