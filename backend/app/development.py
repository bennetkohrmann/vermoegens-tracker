"""Entwicklung über die Zeit: Zuwachs zerlegt, Gewinner/Verlierer, Mischung, Jahre, Klumpenrisiko."""
from collections import defaultdict
from datetime import date as Date

from fastapi import APIRouter

from .db import get_db
from .snapshots import effective_value

router = APIRouter(prefix="/api/analysis")

WARN_SHARE = 0.10  # Einzelaktie/Coin über 10 % des Vermögens
WARN_TYPES = ("stock", "crypto")


def _has_qp(v) -> bool:
    return v is not None and v["value"] is None and v["quantity"] is not None and v["price"] is not None


@router.get("/development")
def development():
    db = get_db()
    accounts = {r["id"]: dict(r) for r in db.execute("SELECT * FROM account")}
    positions = {r["id"]: dict(r) for r in db.execute("SELECT * FROM position")}
    cash: dict[str, dict[int, float]] = defaultdict(dict)
    pos: dict[str, dict[int, dict]] = defaultdict(dict)
    for r in db.execute("SELECT * FROM snap_cash"):
        cash[r["date"]][r["account_id"]] = r["cash"] or 0
    for r in db.execute("SELECT * FROM snap_position"):
        pos[r["date"]][r["position_id"]] = dict(r)
    dates = sorted(set(cash) | set(pos))

    def total(d):
        return sum(cash[d].values()) + sum(effective_value(v) for v in pos[d].values())

    periods = []
    for d0, d1 in zip(dates, dates[1:]):
        pe = fl = other = 0.0
        for pid in set(pos[d0]) | set(pos[d1]):
            a, b = pos[d0].get(pid), pos[d1].get(pid)
            if _has_qp(a) and _has_qp(b):
                pe += a["quantity"] * (b["price"] - a["price"])
                fl += (b["quantity"] - a["quantity"]) * b["price"]
            else:
                other += (effective_value(b) if b else 0) - (effective_value(a) if a else 0)
        periods.append({"from": d0, "to": d1, "price_effect": pe, "flows": fl,
                        "cash_change": sum(cash[d1].values()) - sum(cash[d0].values()), "other": other})

    movers = []
    for pid, p in positions.items():
        priced = [(d, pos[d][pid]["price"]) for d in dates if _has_qp(pos[d].get(pid))]
        if len(priced) >= 2 and priced[0][1]:
            movers.append({"position_id": pid, "name": p["name"], "type": p["type"],
                           "first_date": priced[0][0], "last_date": priced[-1][0],
                           "change_pct": priced[-1][1] / priced[0][1] - 1})
    movers.sort(key=lambda m: m["change_pct"], reverse=True)

    mix = []
    for d in dates:
        t = total(d)
        by = {"etf": 0.0, "stock": 0.0, "crypto": 0.0}
        for pid, v in pos[d].items():
            by[positions[pid]["type"]] += effective_value(v)
        c = sum(cash[d].values())
        share = (lambda x: x / t) if t else (lambda x: 0.0)
        mix.append({"date": d, **{k: share(v) for k, v in by.items()}, "cash": share(c),
                    "cash_quote": c / t if t else None})

    years = []
    last_of_year = {}
    for d in dates:
        last_of_year[int(d[:4])] = d
    prev_total = None
    for y in sorted(last_of_year):
        d = last_of_year[y]
        t = total(d)
        if prev_total is None:
            base, basis = total(next(x for x in dates if int(x[:4]) == y)), "erster_stand"
        else:
            base, basis = prev_total, "vorjahr"
        years.append({"year": y, "date": d, "total": t, "delta_abs": t - base,
                      "delta_pct": (t - base) / base if base else None, "basis": basis,
                      "running": y == Date.today().year})
        prev_total = t

    top, warnings = [], []
    if dates:
        d = dates[-1]
        active = {a for a, acc in accounts.items() if acc["active"]}
        vals = {pid: effective_value(v) for pid, v in pos[d].items() if positions[pid]["account_id"] in active}
        t = sum(v for a, v in cash[d].items() if a in active) + sum(vals.values())
        for pid, v in sorted(vals.items(), key=lambda kv: kv[1], reverse=True)[:5]:
            if v <= 0:
                continue
            p = positions[pid]
            entry = {"position_id": pid, "name": p["name"], "type": p["type"], "value": v, "share": v / t if t else 0}
            top.append(entry)
            if p["type"] in WARN_TYPES and entry["share"] > WARN_SHARE:
                warnings.append({"name": p["name"], "share": entry["share"]})

    return {"periods": periods, "movers": movers, "mix": mix, "years": years,
            "concentration": {"top": top, "warnings": warnings}}
