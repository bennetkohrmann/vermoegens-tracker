from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from .db import get_db

router = APIRouter(prefix="/api")


class AccountIn(BaseModel):
    name: str
    type: Literal["bank", "broker", "crypto"]


class AccountPatch(BaseModel):
    name: Optional[str] = None
    active: Optional[bool] = None
    sort: Optional[int] = None


class PositionIn(BaseModel):
    name: str
    type: Literal["etf", "stock", "crypto"]
    isin: Optional[str] = None
    ticker: Optional[str] = None
    coin_id: Optional[str] = None
    country: Optional[str] = None
    sector: Optional[str] = None
    currency: Optional[str] = None


class PositionPatch(BaseModel):
    name: Optional[str] = None
    isin: Optional[str] = None
    ticker: Optional[str] = None
    coin_id: Optional[str] = None
    country: Optional[str] = None
    sector: Optional[str] = None
    currency: Optional[str] = None


def _account(row) -> dict:
    d = dict(row)
    d["active"] = bool(d["active"])
    return d


def _get_account(db, account_id: int) -> dict:
    row = db.execute("SELECT * FROM account WHERE id=?", (account_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Konto nicht gefunden")
    return _account(row)


@router.get("/accounts")
def list_accounts():
    rows = get_db().execute("SELECT * FROM account ORDER BY sort, id").fetchall()
    return [_account(r) for r in rows]


@router.post("/accounts", status_code=201)
def create_account(body: AccountIn):
    db = get_db()
    cur = db.execute("INSERT INTO account(name, type) VALUES (?, ?)", (body.name, body.type))
    db.commit()
    return _get_account(db, cur.lastrowid)


@router.patch("/accounts/{account_id}")
def patch_account(account_id: int, body: AccountPatch):
    db = get_db()
    _get_account(db, account_id)
    for field, value in body.model_dump(exclude_none=True).items():
        db.execute(f"UPDATE account SET {field}=? WHERE id=?", (value, account_id))
    db.commit()
    return _get_account(db, account_id)


@router.delete("/accounts/{account_id}", status_code=204)
def delete_account(account_id: int):
    db = get_db()
    _get_account(db, account_id)
    has_history = db.execute(
        "SELECT 1 FROM snap_cash WHERE account_id=? UNION "
        "SELECT 1 FROM snap_position sp JOIN position p ON p.id=sp.position_id WHERE p.account_id=?",
        (account_id, account_id),
    ).fetchone()
    if has_history:
        raise HTTPException(409, "Konto hat Historie – bitte deaktivieren statt löschen")
    db.execute("DELETE FROM position WHERE account_id=?", (account_id,))
    db.execute("DELETE FROM account WHERE id=?", (account_id,))
    db.commit()
    return Response(status_code=204)


@router.get("/accounts/{account_id}/positions")
def list_positions(account_id: int):
    rows = get_db().execute("SELECT * FROM position WHERE account_id=? ORDER BY id", (account_id,)).fetchall()
    return [dict(r) for r in rows]


@router.post("/accounts/{account_id}/positions", status_code=201)
def create_position(account_id: int, body: PositionIn):
    db = get_db()
    _get_account(db, account_id)
    fields = body.model_dump()
    cols = ", ".join(fields)
    cur = db.execute(
        f"INSERT INTO position(account_id, {cols}) VALUES (?, {', '.join('?' * len(fields))})",
        (account_id, *fields.values()),
    )
    db.commit()
    return dict(db.execute("SELECT * FROM position WHERE id=?", (cur.lastrowid,)).fetchone())


@router.patch("/positions/{position_id}")
def patch_position(position_id: int, body: PositionPatch):
    db = get_db()
    if not db.execute("SELECT 1 FROM position WHERE id=?", (position_id,)).fetchone():
        raise HTTPException(404, "Position nicht gefunden")
    for field, value in body.model_dump(exclude_unset=True).items():
        db.execute(f"UPDATE position SET {field}=? WHERE id=?", (value, position_id))
    db.commit()
    return dict(db.execute("SELECT * FROM position WHERE id=?", (position_id,)).fetchone())
