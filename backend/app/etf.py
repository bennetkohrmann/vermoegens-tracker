"""ETF-Gewichte (Länder/Sektoren): iShares-Produktseite, Datei-Upload (Holdings-CSV oder Vorlage), Handeingabe."""
import csv
import html as htmllib
import io
import json
import re
from collections import defaultdict
from datetime import date as Date
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel

from .db import get_db
from .reference import REGION, map_country, map_sector

router = APIRouter(prefix="/api/etf")

COUNTRY_COLS = {"standort", "location", "land", "country", "countryofrisk", "sitz"}
WEIGHT_COLS = {"gewichtung", "gewichtung%", "weight", "weight%", "anteil", "anteil%", "gewicht", "gewicht%", "%ofnetassets"}
SECTOR_COLS = {"sektor", "sector", "branche", "industry"}


def _col(s: str) -> str:
    return re.sub(r"[^a-z%äöü]", "", s.lower().replace("(%)", "%"))


def parse_number(s: str) -> float:
    s = s.strip().replace("%", "").replace("\xa0", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    return float(s)


def _country_key(raw: str) -> str:
    iso = map_country(raw)
    return iso if iso in REGION else "XX"


def parse_ishares_page(page: str) -> dict:
    """Liest die eingebettete Länder-/Sektoraufteilung ('exposureBreakdowns') einer iShares-Produktseite."""
    m = re.search(r'componentprops="(\{&quot;componentId&quot;:&quot;exposureBreakdowns.*?)"', page)
    if not m:
        raise ValueError("Keine Länder-/Sektordaten auf der Seite gefunden")
    data = json.loads(htmllib.unescape(m.group(1)))["containersByNameMap"]
    c = data["geography"]["subContainersByNameMap"]["countries"]["dataPointsByNameMap"]
    s = data["sector"]["dataPointsByNameMap"]
    country: dict[str, float] = defaultdict(float)
    for code, w in zip(c["code"]["value"], c["fund"]["value"]):
        country[code if code in REGION else "XX"] += w
    sector: dict[str, float] = defaultdict(float)
    for name, w in zip(s["type"]["value"], s["fund"]["value"]):
        sector[map_sector(name)] += w
    as_of = str(c["asOf"]["value"])
    return {"country": dict(country), "sector": dict(sector), "as_of": f"{as_of[:4]}-{as_of[4:6]}-{as_of[6:]}"}


def parse_holdings_csv(text: str) -> dict:
    """Beliebige Holdings-CSV mit Spalten Land/Standort + Gewichtung (+ optional Sektor); Kopfzeilen davor werden übersprungen."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        delim = ";" if line.count(";") > line.count(",") else ","
        header = [_col(h) for h in next(csv.reader([line], delimiter=delim))]
        ci = next((j for j, h in enumerate(header) if h in COUNTRY_COLS), None)
        wi = next((j for j, h in enumerate(header) if h in WEIGHT_COLS), None)
        if ci is not None and wi is not None:
            si = next((j for j, h in enumerate(header) if h in SECTOR_COLS), None)
            break
    else:
        raise ValueError("Format nicht erkannt")
    country: dict[str, float] = defaultdict(float)
    sector: dict[str, float] = defaultdict(float)
    for row in csv.reader(lines[i + 1:], delimiter=delim):
        if len(row) <= max(ci, wi):
            continue
        try:
            w = parse_number(row[wi])
        except ValueError:
            continue
        country[_country_key(row[ci])] += w
        if si is not None and len(row) > si:
            sector[map_sector(row[si])] += w
    if not country:
        raise ValueError("Format nicht erkannt")
    return {"country": dict(country), "sector": dict(sector)}


def parse_simple_csv(text: str) -> dict:
    """Vorlage: dimension;key;weight (dimension = country | sector)."""
    out = {"country": defaultdict(float), "sector": defaultdict(float)}
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    if not rows or [_col(c) for c in rows[0]] != ["dimension", "key", "weight"]:
        raise ValueError("Format nicht erkannt")
    for dim, key, w in (r for r in rows[1:] if len(r) == 3):
        if dim == "country":
            out["country"][_country_key(key)] += parse_number(w)
        elif dim == "sector":
            out["sector"][map_sector(key)] += parse_number(w)
    return {k: dict(v) for k, v in out.items()}


def store_weights(db, isin: str, weights: dict, source: str, as_of: Optional[str] = None) -> dict:
    as_of = as_of or Date.today().isoformat()
    db.execute("DELETE FROM etf_weight WHERE isin=?", (isin,))
    for dim in ("country", "sector"):
        for key, w in weights.get(dim, {}).items():
            if w > 0:
                db.execute("INSERT INTO etf_weight VALUES (?,?,?,?,?,?)", (isin, dim, key, w, source, as_of))
    db.commit()
    return {"isin": isin, "source": source, "as_of": as_of}


def fetch_page(url: str) -> str:
    r = httpx.get(url, follow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return r.text


class SourceIn(BaseModel):
    url: str


class WeightsIn(BaseModel):
    country: dict[str, float] = {}
    sector: dict[str, float] = {}


@router.get("")
def list_etfs():
    db = get_db()
    rows = db.execute(
        "SELECT p.isin, MIN(p.name) AS name, "
        "(SELECT source FROM etf_weight w WHERE w.isin=p.isin LIMIT 1) AS source, "
        "(SELECT MAX(as_of) FROM etf_weight w WHERE w.isin=p.isin) AS as_of, "
        "(SELECT url FROM etf_source s WHERE s.isin=p.isin) AS url "
        "FROM position p WHERE p.type='etf' AND p.isin IS NOT NULL GROUP BY p.isin ORDER BY name").fetchall()
    return [dict(r) for r in rows]


@router.put("/{isin}/source")
def set_source(isin: str, body: SourceIn):
    if not body.url.startswith("https://www.ishares.com/"):
        raise HTTPException(422, "Bitte den Link zur iShares-Produktseite einfügen (https://www.ishares.com/...)")
    db = get_db()
    db.execute("INSERT INTO etf_source VALUES (?,?) ON CONFLICT(isin) DO UPDATE SET url=excluded.url", (isin, body.url))
    db.commit()
    return {"isin": isin, "url": body.url}


@router.post("/{isin}/refresh")
def refresh(isin: str):
    db = get_db()
    row = db.execute("SELECT url FROM etf_source WHERE isin=?", (isin,)).fetchone()
    if not row:
        raise HTTPException(400, "Kein iShares-Link hinterlegt")
    try:
        w = parse_ishares_page(fetch_page(row["url"]))
    except Exception:
        raise HTTPException(502, "Abruf bei iShares fehlgeschlagen – bitte Datei hochladen oder Gewichte eintragen")
    return store_weights(db, isin, w, "iShares", w["as_of"])


@router.post("/{isin}/upload")
async def upload(isin: str, file: UploadFile):
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    for parser in (parse_simple_csv, parse_holdings_csv):
        try:
            return store_weights(get_db(), isin, parser(text), "Datei")
        except ValueError:
            continue
    raise HTTPException(422, "Format nicht erkannt – bitte Vorlage verwenden (dimension;key;weight)")


@router.put("/{isin}/weights")
def manual(isin: str, body: WeightsIn):
    w = {"country": {_country_key(k): v for k, v in body.country.items()},
         "sector": {map_sector(k): v for k, v in body.sector.items()}}
    return store_weights(get_db(), isin, w, "manuell")
