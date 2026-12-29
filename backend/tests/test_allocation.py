import pytest
from conftest import make_account, make_position

from app.reference import GICS_SECTORS, map_country, map_sector

D = "2026-12-01"


def put(client, positions):
    client.post(f"/api/snapshots/{D}")
    client.put(f"/api/snapshots/{D}", json={"positions": {str(k): {"value": v} for k, v in positions.items()}})


def alloc(client):
    r = client.get("/api/analysis/allocation")
    assert r.status_code == 200
    return r.json()


def weights(db, isin, dim, w):
    for k, v in w.items():
        db.execute("INSERT INTO etf_weight VALUES (?,?,?,?,?,?)", (isin, dim, k, v, "test", "2026-12-01"))
    db.commit()


@pytest.fixture
def broker(client):
    return make_account(client, "TR", "broker")


def test_etf_look_through(client, db, broker):
    etf = make_position(client, broker["id"], isin="IE00B4L5Y983")
    weights(db, "IE00B4L5Y983", "country", {"US": 0.7, "JP": 0.3})
    weights(db, "IE00B4L5Y983", "sector", {"IT": 0.5, "Finanzen": 0.5})
    put(client, {etf["id"]: 1000})
    a = alloc(client)
    assert a["by_country"]["US"] == pytest.approx(700) and a["by_country"]["JP"] == pytest.approx(300)
    assert a["by_sector"]["IT"] == pytest.approx(500)
    assert a["coverage"] == pytest.approx(1.0)
    assert a["weights_as_of"] == {"IE00B4L5Y983": "2026-12-01"}


def test_weights_normalized(client, db, broker):
    etf = make_position(client, broker["id"], isin="X1")
    weights(db, "X1", "country", {"US": 70, "JP": 30})  # Prozent statt Anteil
    put(client, {etf["id"]: 1000})
    assert alloc(client)["by_country"]["US"] == pytest.approx(700)


def test_stock_uses_own_country_sector(client, broker):
    s = make_position(client, broker["id"], type="stock", country="Germany", sector="Industrials")
    put(client, {s["id"]: 500})
    a = alloc(client)
    assert a["by_country"]["DE"] == 500 and a["by_sector"]["Industrie"] == 500
    assert a["by_type"] == {"etf": 0, "stock": 500, "crypto": 0}


def test_crypto_own_category(client):
    acc = make_account(client, "Bitpanda", "crypto")
    c = make_position(client, acc["id"], type="crypto", coin_id="bitcoin")
    put(client, {c["id"]: 200})
    a = alloc(client)
    assert a["by_type"]["crypto"] == 200 and a["by_country"]["Krypto"] == 200 and a["by_region"]["Krypto"] == 200


def test_etf_without_weights_is_unknown(client, broker):
    etf = make_position(client, broker["id"], isin="IE00BK5BQT80")
    put(client, {etf["id"]: 1000})
    a = alloc(client)
    assert a["by_country"]["Unbekannt"] == 1000 and a["coverage"] == 0
    assert a["missing_weights"] == ["IE00BK5BQT80"]


def test_region_split(client, broker):
    us = make_position(client, broker["id"], type="stock", country="US")
    cn = make_position(client, broker["id"], type="stock", country="China")
    put(client, {us["id"]: 300, cn["id"]: 100})
    r = alloc(client)["by_region"]
    assert r["Industrieländer"] == 300 and r["Schwellenländer"] == 100


def test_inactive_and_zero_excluded(client, broker):
    other = make_account(client, "Alt", "broker")
    a = make_position(client, broker["id"], type="stock", country="US")
    z = make_position(client, broker["id"], type="stock", country="JP")
    o = make_position(client, other["id"], type="stock", country="FR")
    put(client, {a["id"]: 100, z["id"]: 0, o["id"]: 50})
    client.patch(f"/api/accounts/{other['id']}", json={"active": False})
    c = alloc(client)["by_country"]
    assert c == {"US": 100}


def test_sectors_always_complete(client, broker):
    s = make_position(client, broker["id"], type="stock", country="US", sector="Technology")
    put(client, {s["id"]: 100})
    by_sector = alloc(client)["by_sector"]
    assert all(sec in by_sector for sec in GICS_SECTORS) and by_sector["Energie"] == 0


def test_map_sector_variants():
    assert {map_sector(x) for x in ["Information Technology", "IT", "Informationstechnologie", "Technology"]} == {"IT"}
    assert map_sector("Quatsch") == "Unbekannt"


def test_map_country_variants():
    assert map_country("Vereinigte Staaten") == map_country("United States") == map_country("us") == "US"
    assert map_country("Korea (Südkorea)") == "KR"
    assert map_country("Atlantis") == "XX"


def test_countries_without_exposure_excludes_held(client, broker):
    s = make_position(client, broker["id"], type="stock", country="US")
    put(client, {s["id"]: 100})
    missing = alloc(client)["countries_without_exposure"]
    assert "US" not in missing and "DE" in missing


def test_empty_allocation(client):
    a = alloc(client)
    assert a["date"] is None and a["total_invested"] == 0 and a["coverage"] is None
