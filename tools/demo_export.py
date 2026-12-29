"""Speichert die Antworten der Test-App mit Demo-Daten für die Online-Demo (frontend/src/demo.json).

Aufruf:  python tools/demo_export.py [http://localhost:8001]
Bricht ab, wenn die App andere Konten als die erfundenen aus demo_daten.py enthält.
"""
import json
import sys
import urllib.request
from pathlib import Path

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001").rstrip("/")
DEMO = {"Girokonto Demo-Bank", "Tagesgeld Beispielbank", "Notgroschen", "Depot Musterbroker", "Depot Zweitbroker", "Krypto-Wallet"}


def get(path):
    with urllib.request.urlopen(BASE + path) as r:
        return json.load(r)


accounts = get("/api/accounts")
if {a["name"] for a in accounts} != DEMO:
    sys.exit("Abbruch: Das sind nicht (nur) die Demo-Konten. Echte Daten werden nie exportiert.")

paths = ["/api/accounts", "/api/table", "/api/etf", "/api/analysis/overview", "/api/analysis/allocation", "/api/analysis/development"]
paths += [f"/api/analysis/overview?range={r}" for r in ("12m", "3y", "all")]
paths += [f"/api/accounts/{a['id']}/positions" for a in accounts]
out = Path(__file__).parent.parent / "frontend/src/demo.json"
out.write_text(json.dumps({p: get(p) for p in paths}, ensure_ascii=False), encoding="utf-8")
print(f"{len(paths)} Antworten in {out.name}, {out.stat().st_size // 1024} KB")
