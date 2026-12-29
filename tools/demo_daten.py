"""Füllt eine LEERE Vermögens-App mit erfundenen Demo-Daten (13 Stände über ein Jahr).

Aufruf:  python tools/demo_daten.py [http://localhost:8001]
Nur gegen die Test-App verwenden, nie gegen deine echten Daten (Port 8000).
"""
import json
import random
import sys
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001").rstrip("/")


def api(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        txt = r.read()
        return json.loads(txt) if txt else None


if api("GET", "/api/snapshots"):
    sys.exit("Abbruch: Die App enthält schon Stände. Demo-Daten nur in eine leere App laden.")

# Konten: (Name, Typ, Startguthaben)
BANKEN = [("Girokonto Demo-Bank", 3200), ("Tagesgeld Beispielbank", 12000), ("Notgroschen", 5000)]
DEPOTS = ["Depot Musterbroker", "Depot Zweitbroker"]

# Positionen: (Depot-Index, Name, Typ, ISIN, Land, Sektor, Stück, Startkurs, Kursanstieg pro Monat)
POSITIONEN = [
    (0, "Demo All-World ETF", "etf", "XX0000000001", None, None, 180, 110.0, 0.009),
    (0, "Demo Emerging Markets ETF", "etf", "XX0000000002", None, None, 400, 28.0, 0.004),
    (1, "Beispiel Software AG", "stock", "XX0000000003", "DE", "IT", 25, 140.0, 0.012),
    (1, "Muster Pharma Inc.", "stock", "XX0000000004", "US", "Gesundheit", 40, 85.0, 0.003),
]
KRYPTO = [("Bitcoin", "bitcoin", 0.15, 58000.0, 0.02), ("Ethereum", "ethereum", 2.0, 2400.0, 0.01)]

# Durchschau für die Demo-ETFs (Anteile in %)
GEWICHTE = {
    "XX0000000001": {"country": {"US": 62, "JP": 6, "GB": 4, "CN": 3, "FR": 3, "DE": 2.5, "IN": 2, "CA": 3, "XX": 14.5},
                     "sector": {"IT": 25, "Finanzen": 16, "Gesundheit": 11, "Industrie": 11, "Zyklischer Konsum": 10,
                                "Kommunikation": 8, "Basiskonsum": 6, "Energie": 4, "Grundstoffe": 4, "Versorger": 3, "Immobilien": 2}},
    "XX0000000002": {"country": {"CN": 27, "IN": 19, "TW": 18, "KR": 10, "BR": 5, "SA": 4, "ZA": 3, "MX": 2, "XX": 12},
                     "sector": {"IT": 23, "Finanzen": 22, "Zyklischer Konsum": 13, "Kommunikation": 9, "Industrie": 7,
                                "Grundstoffe": 6, "Basiskonsum": 5, "Energie": 5, "Gesundheit": 4, "Versorger": 3, "Immobilien": 3}},
}

# Stände: Monatsende Dez 2025 bis Nov 2026, dazu heute
DATEN = ["2025-12-31", "2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31", "2026-06-30",
         "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30", "2026-12-16"]

random.seed(7)  # jedes Mal dieselben Zahlen
banken = [(api("POST", "/api/accounts", {"name": n, "type": "bank"})["id"], start) for n, start in BANKEN]
depots = [api("POST", "/api/accounts", {"name": n, "type": "broker"})["id"] for n in DEPOTS]
krypto_konto = api("POST", "/api/accounts", {"name": "Krypto-Wallet", "type": "crypto"})["id"]

pos = []  # (id, Stück, Startkurs, Anstieg, Schwankung)
for depot, name, typ, isin, land, sektor, stueck, kurs, anstieg in POSITIONEN:
    p = api("POST", f"/api/accounts/{depots[depot]}/positions",
            {"name": name, "type": typ, "isin": isin, "country": land, "sector": sektor, "currency": "EUR"})
    pos.append((p["id"], stueck, kurs, anstieg, 0.04))
for name, coin, stueck, kurs, anstieg in KRYPTO:
    p = api("POST", f"/api/accounts/{krypto_konto}/positions", {"name": name, "type": "crypto", "coin_id": coin})
    pos.append((p["id"], stueck, kurs, anstieg, 0.12))

for isin, w in GEWICHTE.items():
    api("PUT", f"/api/etf/{isin}/weights", w)

for i, d in enumerate(DATEN):
    api("POST", f"/api/snapshots/{d}")
    cash = {str(acc): round(start + i * 350 + random.uniform(-400, 400), 2) for acc, start in banken}
    werte = {}
    for pid, stueck, kurs, anstieg, schwankung in pos:
        menge = stueck + (i // 3) * stueck * 0.05  # Sparplan: alle 3 Monate 5 % mehr Stück
        preis = kurs * (1 + anstieg) ** i * (1 + random.uniform(-schwankung, schwankung))
        werte[str(pid)] = {"quantity": round(menge, 8), "price": round(preis, 2)}
    api("PUT", f"/api/snapshots/{d}", {"cash": cash, "positions": werte})

print(f"Fertig: {len(DATEN)} Stände, {len(banken) + len(depots) + 1} Konten, {len(pos)} Positionen in {BASE}")
