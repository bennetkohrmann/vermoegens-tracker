"""Stände (Snapshots) per Stichtag YYYY-MM-DD: anlegen, vorausfüllen, nachtragen, speichern."""
import re
from datetime import date as Date
from typing import Optional

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from .db import get_db

router = APIRouter(prefix="/api")

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def check_date(d: str) -> str:
    try:
        if not DATE_RE.match(d) or Date.fromisoformat(d) > Date.today():
            raise ValueError
    except ValueError:
        raise HTTPException(422, "Ungültiges Datum (YYYY-MM-DD, nicht in der Zukunft)")
    return d


def effective_value(row) -> float:
    if row["value"] is not None:
        return row["value"]
    if row["quantity"] is not None and row["price"] is not None:
        return row["quantity"] * row["price"]
    return 0.0


def list_dates(db) -> list[str]:
    return [r[0] for r in db.execute(
        "SELECT date FROM snap_cash UNION SELECT date FROM snap_position ORDER BY date DESC")]


def exists(db, d: str) -> bool:
    return d in list_dates(db)


def get_snapshot(db, d: str) -> dict:
    cash = {str(r["id"]): None for r in db.execute("SELECT id FROM account WHERE active=1")}
    for r in db.execute("SELECT account_id, cash FROM snap_cash WHERE date=?", (d,)):
        cash[str(r["account_id"])] = r["cash"]
    empty = {"quantity": None, "price": None, "value": None, "price_stale": False}
    positions = {str(r["id"]): dict(empty) for r in db.execute(
        "SELECT p.id FROM position p JOIN account a ON a.id=p.account_id WHERE a.active=1")}
    for r in db.execute("SELECT * FROM snap_position WHERE date=?", (d,)):
        positions[str(r["position_id"])] = {
            "quantity": r["quantity"], "price": r["price"], "value": r["value"],
            "price_stale": bool(r["price_stale"])}
    return {"date": d, "cash": cash, "positions": positions}


def save_snapshot(db, d: str, cash: dict, positions: dict) -> None:
    for acc_id, value in cash.items():
        db.execute("INSERT INTO snap_cash(date, account_id, cash) VALUES (?,?,?) "
                   "ON CONFLICT(date, account_id) DO UPDATE SET cash=excluded.cash",
                   (d, int(acc_id), value))
    for pos_id, p in positions.items():
        db.execute(
            "INSERT INTO snap_position(date, position_id, quantity, price, value, price_stale) "
            "VALUES (?,?,?,?,?,?) ON CONFLICT(date, position_id) DO UPDATE SET "
            "quantity=excluded.quantity, price=excluded.price, value=excluded.value, "
            "price_stale=excluded.price_stale",
            (d, int(pos_id), p.get("quantity"), p.get("price"), p.get("value"),
             int(bool(p.get("price_stale", False)))))
    db.commit()


def create_snapshot(db, d: str) -> dict:
    older = [x for x in list_dates(db) if x < d]
    if older:
        prev = get_snapshot(db, older[0])
        state = get_snapshot(db, d)  # aktive Konten/Positionen als Gerüst
        cash = {k: prev["cash"].get(k) for k in state["cash"]}
        positions = {k: prev["positions"].get(k, v) for k, v in state["positions"].items()}
    else:
        state = get_snapshot(db, d)
        cash, positions = state["cash"], state["positions"]
    save_snapshot(db, d, cash, positions)
    return get_snapshot(db, d)


class PositionValue(BaseModel):
    quantity: Optional[float] = None
    price: Optional[float] = None
    value: Optional[float] = None
    price_stale: bool = False


class SnapshotIn(BaseModel):
    cash: dict[str, Optional[float]] = {}
    positions: dict[str, PositionValue] = {}


@router.get("/snapshots")
def api_list():
    return list_dates(get_db())


@router.post("/snapshots/{d}", status_code=201)
def api_create(d: str):
    db = get_db()
    check_date(d)
    if exists(db, d):
        raise HTTPException(409, "Für dieses Datum gibt es schon einen Stand")
    return create_snapshot(db, d)


@router.get("/snapshots/{d}")
def api_get(d: str):
    db = get_db()
    if not exists(db, check_date(d)):
        raise HTTPException(404, "Kein Stand für dieses Datum")
    return get_snapshot(db, d)


@router.put("/snapshots/{d}")
def api_put(d: str, body: SnapshotIn):
    db = get_db()
    check_date(d)
    save_snapshot(db, d, body.cash, {k: v.model_dump() for k, v in body.positions.items()})
    return get_snapshot(db, d)


@router.delete("/snapshots/{d}", status_code=204)
def api_delete(d: str):
    db = get_db()
    db.execute("DELETE FROM snap_cash WHERE date=?", (d,))
    db.execute("DELETE FROM snap_position WHERE date=?", (d,))
    db.commit()
    return Response(status_code=204)


@router.get("/table")
def api_table():
    """Alle Stände auf einmal für die Tabellen-Ansicht (nur gespeicherte Einträge je Zeile)."""
    db = get_db()
    accounts = [{**dict(r), "active": bool(r["active"])} for r in db.execute("SELECT * FROM account ORDER BY sort, id")]
    positions = [dict(r) for r in db.execute("SELECT * FROM position ORDER BY id")]
    rows = {d: {"date": d, "cash": {}, "positions": {}} for d in sorted(list_dates(db))}
    for r in db.execute("SELECT date, account_id, cash FROM snap_cash"):
        rows[r["date"]]["cash"][str(r["account_id"])] = r["cash"]
    for r in db.execute("SELECT * FROM snap_position"):
        rows[r["date"]]["positions"][str(r["position_id"])] = {
            "quantity": r["quantity"], "price": r["price"], "value": r["value"],
            "price_stale": bool(r["price_stale"])}
    return {"accounts": accounts, "positions": positions, "rows": list(rows.values())}


class MoveIn(BaseModel):
    to: str


@router.post("/snapshots/{d}/move")
def api_move(d: str, body: MoveIn):
    db = get_db()
    to = check_date(body.to)
    if not exists(db, d):
        raise HTTPException(404, "Kein Stand für dieses Datum")
    if to != d and exists(db, to):
        raise HTTPException(409, "Für dieses Datum gibt es schon einen Stand")
    with db:
        db.execute("UPDATE snap_cash SET date=? WHERE date=?", (to, d))
        db.execute("UPDATE snap_position SET date=? WHERE date=?", (to, d))
    return get_snapshot(db, to)
