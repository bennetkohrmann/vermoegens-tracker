"""Auswertungen: Übersicht (Gesamt, Cashquote, Verlauf, Trend) und Durchschau-Aufteilung."""
from collections import defaultdict
from datetime import date as Date, timedelta
from typing import Literal

from fastapi import APIRouter

from .db import get_db
from .reference import CRYPTO, GICS_SECTORS, REGION, UNKNOWN, map_country, map_sector
from .snapshots import effective_value, list_dates

router = APIRouter(prefix="/api/analysis")

DAYS_PER_MONTH = 30.44
RANGES = {"12m": 365, "3y": 3 * 365}


def _ratio(a: float, b: float):
    return a / b if b else None


def snapshot_values(db) -> dict[str, dict]:
    """date -> {cash: {acc: €}, positions: {acc: €}} über alle Stände (auch deaktivierte Konten)."""
    out: dict[str, dict] = defaultdict(lambda: {"cash": defaultdict(float), "positions": defaultdict(float)})
    for r in db.execute("SELECT date, account_id, cash FROM snap_cash"):
        out[r["date"]]["cash"][r["account_id"]] += r["cash"] or 0
    for r in db.execute("SELECT sp.*, p.account_id FROM snap_position sp JOIN position p ON p.id=sp.position_id"):
        out[r["date"]]["positions"][r["account_id"]] += effective_value(r)
    return out


def linear_trend(points: list[tuple[int, float]]) -> list[float]:
    """Kleinste-Quadrate-Gerade über (Tag, Wert); liefert die Geradenwerte an denselben Tagen."""
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    slope = sum((x - mx) * (y - my) for x, y in points) / sxx if sxx else 0.0
    return [my + slope * (x - mx) for x, _ in points]


@router.get("/overview")
def overview(range: Literal["12m", "3y", "all"] = "all"):
    db = get_db()
    snaps = snapshot_values(db)
    if not snaps:
        return {"latest": None, "by_account": [], "history": [], "trend": []}
    dates = sorted(snaps)
    accounts = {r["id"]: dict(r) for r in db.execute("SELECT * FROM account")}

    def totals(d, active_only=False):
        s = snaps[d]
        keep = (lambda a: accounts[a]["active"]) if active_only else (lambda a: True)
        cash = {a: v for a, v in s["cash"].items() if keep(a)}
        pos = {a: v for a, v in s["positions"].items() if keep(a)}
        by_acc = {a: cash.get(a, 0) + pos.get(a, 0) for a in set(cash) | set(pos)}
        return by_acc, sum(cash.values()), sum(pos.values())

    history = []
    for d in dates:
        by_acc, _, _ = totals(d)
        history.append({"date": d, "total": sum(by_acc.values()), "by_account": {str(a): v for a, v in by_acc.items()}})

    if range in RANGES:
        start = (Date.fromisoformat(dates[-1]) - timedelta(days=RANGES[range])).isoformat()
        history = [h for h in history if h["date"] >= start]

    # aktueller Stand wie in der Analyse nur mit aktiven Konten; der Verlauf bleibt vollständig
    latest_by_acc, free_cash, invested = totals(dates[-1], active_only=True)
    total = free_cash + invested
    prev_total = sum(totals(dates[-2], active_only=True)[0].values()) if len(dates) > 1 else None

    trend, avg_growth = [], None
    if len(history) >= 2:
        pts = [(Date.fromisoformat(h["date"]).toordinal(), h["total"]) for h in history]
        trend = [{"date": h["date"], "value": v} for h, v in zip(history, linear_trend(pts))]
        days = pts[-1][0] - pts[0][0]
        avg_growth = (pts[-1][1] - pts[0][1]) / days * DAYS_PER_MONTH if days else None

    return {
        "latest": {
            "date": dates[-1], "total": total, "free_cash": free_cash, "invested": invested,
            "cash_quote": _ratio(free_cash, total), "invested_quote": _ratio(invested, total),
            "delta_abs": None if prev_total is None else total - prev_total,
            "delta_pct": None if prev_total is None else _ratio(total - prev_total, prev_total),
            "avg_monthly_growth": avg_growth,
        },
        "by_account": [
            {"account_id": a, "name": accounts[a]["name"], "type": accounts[a]["type"], "value": v}
            for a, v in sorted(latest_by_acc.items(), key=lambda kv: -kv[1])
        ],
        "history": history,
        "trend": trend,
    }


def _etf_weights(db) -> dict[str, dict]:
    out: dict[str, dict] = defaultdict(lambda: {"country": {}, "sector": {}, "as_of": None})
    for r in db.execute("SELECT * FROM etf_weight"):
        out[r["isin"]][r["dimension"]][r["key"]] = r["weight"]
        out[r["isin"]]["as_of"] = max(filter(None, [out[r["isin"]]["as_of"], r["as_of"]]), default=None)
    for w in out.values():
        for dim in ("country", "sector"):
            s = sum(w[dim].values())
            w[dim] = {k: v / s for k, v in w[dim].items()} if s else {}
    return out


@router.get("/allocation")
def allocation():
    db = get_db()
    dates = list_dates(db)
    by_type = {"etf": 0.0, "stock": 0.0, "crypto": 0.0}
    by_sector = {s: 0.0 for s in GICS_SECTORS}
    by_country: dict[str, float] = defaultdict(float)
    by_region: dict[str, float] = defaultdict(float)
    result = {"date": dates[0] if dates else None, "total_invested": 0.0, "by_type": by_type,
              "by_region": by_region, "by_sector": by_sector, "by_country": by_country,
              "countries_without_exposure": sorted(REGION), "coverage": None,
              "weights_as_of": {}, "missing_weights": []}
    if not dates:
        return result

    weights = _etf_weights(db)
    rows = db.execute(
        "SELECT sp.*, p.type, p.isin, p.country, p.sector FROM snap_position sp "
        "JOIN position p ON p.id=sp.position_id JOIN account a ON a.id=p.account_id "
        "WHERE sp.date=? AND a.active=1", (dates[0],)).fetchall()

    def add_country(iso_or_label: str, value: float):
        by_country[iso_or_label] += value
        by_region[REGION.get(iso_or_label, iso_or_label if iso_or_label in (CRYPTO, UNKNOWN) else "Sonstige")] += value

    total = known = 0.0
    for r in rows:
        v = effective_value(r)
        if v <= 0:
            continue
        total += v
        by_type[r["type"]] += v
        if r["type"] == "crypto":
            add_country(CRYPTO, v)
            by_sector[CRYPTO] = by_sector.get(CRYPTO, 0) + v
            known += v
        elif r["type"] == "etf":
            w = weights.get(r["isin"]) if r["isin"] else None
            if w and w["country"]:
                result["weights_as_of"][r["isin"]] = w["as_of"]
                for iso, share in w["country"].items():
                    add_country(iso if iso in REGION else UNKNOWN, v * share)
                    if iso in REGION:
                        known += v * share
            else:
                add_country(UNKNOWN, v)
                if r["isin"] and r["isin"] not in result["missing_weights"]:
                    result["missing_weights"].append(r["isin"])
            for sec, share in (w["sector"].items() if w and w["sector"] else [(UNKNOWN, 1.0)]):
                by_sector[sec] = by_sector.get(sec, 0) + v * share
        else:
            iso = map_country(r["country"])
            add_country(iso if iso in REGION else UNKNOWN, v)
            if iso in REGION:
                known += v
            sec = map_sector(r["sector"])
            by_sector[sec] = by_sector.get(sec, 0) + v

    result["total_invested"] = total
    result["coverage"] = known / total if total else None
    result["countries_without_exposure"] = sorted(iso for iso in REGION if by_country.get(iso, 0) <= 0)
    return result
