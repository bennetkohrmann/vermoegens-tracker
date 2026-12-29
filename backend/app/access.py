"""Zugang vom Handy im WLAN: Am PC selbst ist alles offen, andere Geräte brauchen einmal den Zugangscode."""
import hashlib
import hmac
import ipaddress
import secrets
import socket
import time
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .db import db_path

router = APIRouter(prefix="/api")

COOKIE = "vt_zugang"
MAX_FAILS, LOCK_SECONDS = 5, 15 * 60
_fails: list[float] = []


def access_code() -> str:
    file = db_path().parent / "zugangscode.txt"
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"{secrets.randbelow(10**8):08d}", encoding="utf-8")
    return file.read_text(encoding="utf-8").strip()


def _token() -> str:
    return hmac.new(access_code().encode(), b"vermoegens-tracker", hashlib.sha256).hexdigest()


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _is_this_pc(request: Request) -> bool:
    return request.client is not None and _is_ip(request.client.host) and ipaddress.ip_address(request.client.host).is_loopback


async def guard(request: Request, call_next):
    # Nur localhost oder IP-Adressen: sperrt fremde Domains, die auf diesen PC umgeleitet werden (DNS-Rebinding)
    host = request.url.hostname or ""
    if host != "localhost" and not _is_ip(host):
        return JSONResponse({"detail": "Unbekannte Adresse"}, status_code=403)
    # Fremde Webseiten im selben Browser dürfen keine Daten ändern
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origin and urlparse(origin).hostname not in ("localhost", "127.0.0.1", host):
        return JSONResponse({"detail": "Nur von der App selbst erlaubt"}, status_code=403)
    path = request.url.path
    protected = path.startswith(("/api", "/docs", "/redoc", "/openapi.json")) and path != "/api/login"
    if protected and not _is_this_pc(request) and not hmac.compare_digest(request.cookies.get(COOKIE, "").encode(), _token().encode()):
        return JSONResponse({"detail": "Bitte Zugangscode eingeben"}, status_code=401)
    return await call_next(request)


class LoginIn(BaseModel):
    code: str


@router.post("/login", status_code=204)
def login(body: LoginIn, response: Response):
    now = time.monotonic()
    _fails[:] = [t for t in _fails if now - t < LOCK_SECONDS]
    if len(_fails) >= MAX_FAILS:
        raise HTTPException(429, "Zu viele falsche Versuche. Bitte in 15 Minuten noch einmal.")
    if not hmac.compare_digest(body.code.replace(" ", "").encode(), access_code().encode()):
        _fails.append(now)
        raise HTTPException(401, "Der Code stimmt nicht. Er steht im Fenster von handy.bat am PC.")
    _fails.clear()
    response.set_cookie(COOKIE, _token(), max_age=365 * 24 * 3600, httponly=True, samesite="strict")


def lan_ip() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))  # UDP: verschickt nichts, verrät nur die eigene WLAN-Adresse
        return s.getsockname()[0]


if __name__ == "__main__":
    code = access_code()
    print(f"  Adresse fuers Handy:  http://{lan_ip()}:8000")
    print(f"  Zugangscode:          {code[:4]} {code[4:]}")
