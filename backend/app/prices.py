"""Kurse (Yahoo Finance, CoinGecko), Wechselkurse und Ticker-Suche. Nach außen gehen nur Ticker/ISIN/Coin-IDs."""
from datetime import date as Date, timedelta

import httpx
from fastapi import APIRouter, HTTPException

from .db import get_db
from .snapshots import check_date, exists, get_snapshot

router = APIRouter(prefix="/api")


def normalize_currency(price: float, currency: str) -> tuple[float, str]:
    # London-Kurse kommen in Pence
    if currency in ("GBp", "GBX"):
        return price / 100, "GBP"
    return price, currency


def _close_on(ticker: str, on: Date) -> float:
    import yfinance as yf
    hist = yf.Ticker(ticker).history(start=on - timedelta(days=7), end=on + timedelta(days=1))
    if hist.empty:
        raise RuntimeError(f"Kein Kurs für {ticker}")
    return float(hist["Close"].iloc[-1])


def fetch_quote(ticker: str, on: Date) -> tuple[float, str]:
    """Schlusskurs am letzten Handelstag bis einschließlich `on`, mit Währung."""
    import yfinance as yf
    currency = yf.Ticker(ticker).fast_info["currency"]
    return normalize_currency(_close_on(ticker, on), currency)


def fetch_fx(currency: str, on: Date) -> float:
    """EUR pro 1 Einheit `currency`."""
    if currency == "EUR":
        return 1.0
    return _close_on(f"{currency}EUR=X", on)


def fetch_crypto_eur(coin_ids: list[str], on: Date) -> dict[str, float]:
    base = "https://api.coingecko.com/api/v3"
    if on >= Date.today():
        r = httpx.get(f"{base}/simple/price", params={"ids": ",".join(coin_ids), "vs_currencies": "eur"}, timeout=15)
        r.raise_for_status()
        return {k: v["eur"] for k, v in r.json().items() if "eur" in v}
    out = {}
    for cid in coin_ids:
        r = httpx.get(f"{base}/coins/{cid}/history", params={"date": on.strftime("%d-%m-%Y")}, timeout=15)
        r.raise_for_status()
        out[cid] = r.json()["market_data"]["current_price"]["eur"]
    return out


def yahoo_search(query: str) -> list[dict]:
    import yfinance as yf
    return yf.Search(query, max_results=10).quotes


def search_ticker(isin: str) -> list[dict]:
    """Ticker zu einer ISIN. Symbole aus der ISIN selbst (z. B. IE00….SG) liefern bei Yahoo keine Kurse und fallen weg;
    fehlt ein deutsches Listing, wird zusätzlich nach dem Fondsnamen gesucht."""
    quotes = yahoo_search(isin)
    if quotes and not any(q["symbol"].endswith(".DE") for q in quotes):
        name = quotes[0].get("longname") or quotes[0].get("shortname")
        if name:
            quotes += yahoo_search(name)
    seen, res = set(), []
    for q in quotes:
        sym = q["symbol"]
        if sym.upper().startswith(isin.upper()) or sym in seen:
            continue
        seen.add(sym)
        res.append({"ticker": sym, "name": q.get("longname") or q.get("shortname") or sym,
                    "exchange": q.get("exchDisp") or q.get("exchange", "")})
    # Xetra/deutsche Listings (EUR) zuerst
    return sorted(res, key=lambda q: (not q["ticker"].endswith(".DE"), not q["ticker"].endswith((".F", ".MU", ".SG"))))


def ticker_info(ticker: str) -> dict:
    import yfinance as yf
    info = yf.Ticker(ticker).info
    return {"name": info.get("longName") or info.get("shortName"), "country": info.get("country"),
            "sector": info.get("sector"), "currency": info.get("currency")}


def refresh_snapshot_prices(db, d: str) -> dict:
    on = Date.fromisoformat(d)
    snap = get_snapshot(db, d)
    pos_rows = {str(r["id"]): r for r in db.execute("SELECT * FROM position")}
    todo = {pid: p for pid, p in snap["positions"].items() if p["value"] is None and pid in pos_rows}
    updated, stale = 0, []

    crypto = {pid: pos_rows[pid]["coin_id"] for pid in todo if pos_rows[pid]["type"] == "crypto" and pos_rows[pid]["coin_id"]}
    try:
        crypto_prices = fetch_crypto_eur(sorted(set(crypto.values())), on) if crypto else {}
    except Exception:
        crypto_prices = {}

    fx_cache: dict[str, float] = {}
    for pid, p in todo.items():
        row = pos_rows[pid]
        try:
            if row["type"] == "crypto":
                price = crypto_prices[row["coin_id"]]
            else:
                if not row["ticker"]:
                    raise RuntimeError("kein Ticker")
                raw, cur = fetch_quote(row["ticker"], on)
                if cur not in fx_cache:
                    fx_cache[cur] = fetch_fx(cur, on)
                price = raw * fx_cache[cur]
            p["price"], p["price_stale"] = price, False
            updated += 1
        except Exception:
            p["price_stale"] = True
            stale.append(int(pid))
    # Nur Kursspalten schreiben: Eingaben, die während des Abrufs gespeichert wurden, bleiben erhalten
    for pid, p in todo.items():
        db.execute(
            "INSERT INTO snap_position(date, position_id, price, price_stale) VALUES (?,?,?,?) "
            "ON CONFLICT(date, position_id) DO UPDATE SET price=excluded.price, price_stale=excluded.price_stale "
            "WHERE snap_position.value IS NULL",
            (d, int(pid), p["price"], int(p["price_stale"])))
    db.commit()
    return {"updated": updated, "stale": stale}


@router.post("/snapshots/{d}/prices")
def api_refresh(d: str):
    db = get_db()
    if not exists(db, check_date(d)):
        raise HTTPException(404, "Kein Stand für dieses Datum")
    return refresh_snapshot_prices(db, d)


@router.get("/prices/search")
def api_search(isin: str):
    try:
        return search_ticker(isin.strip())
    except Exception:
        raise HTTPException(502, "Suche bei Yahoo Finance fehlgeschlagen")


@router.get("/prices/info")
def api_info(ticker: str):
    try:
        return ticker_info(ticker.strip())
    except Exception:
        raise HTTPException(502, "Stammdaten bei Yahoo Finance nicht abrufbar")
