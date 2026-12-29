import pytest
from fastapi.testclient import TestClient

from app import access

LAN = "http://192.168.0.10:8000"


@pytest.fixture
def phone(client):
    from app.main import app
    access._fails.clear()
    yield TestClient(app, base_url=LAN, client=("192.168.0.55", 50000))
    access._fails.clear()


def test_pc_needs_no_code(client):
    assert client.get("/api/accounts").status_code == 200


@pytest.mark.parametrize("path", ["/api/accounts", "/api/table", "/api/analysis/overview", "/docs", "/openapi.json"])
def test_phone_without_code_sees_nothing(phone, path):
    assert phone.get(path).status_code == 401


def test_phone_with_code_can_read_and_write(phone):
    code = access.access_code()
    assert phone.post("/api/login", json={"code": f"{code[:4]} {code[4:]}"}, headers={"Origin": LAN}).status_code == 204
    assert phone.get("/api/accounts").status_code == 200
    assert phone.post("/api/accounts", json={"name": "X", "type": "bank"}, headers={"Origin": LAN}).status_code == 201
    evil = phone.post("/api/accounts", json={"name": "X", "type": "bank"}, headers={"Origin": "https://evil.example"})
    assert evil.status_code == 403


def test_wrong_codes_lock_login(phone):
    for _ in range(access.MAX_FAILS):
        assert phone.post("/api/login", json={"code": "falsch"}).status_code == 401
    assert phone.post("/api/login", json={"code": access.access_code()}).status_code == 429


def test_forged_cookie_rejected(phone):
    phone.cookies.set(access.COOKIE, "x" * 64)
    assert phone.get("/api/accounts").status_code == 401


def test_foreign_domain_pointing_here_rejected(client):
    r = client.get("/api/accounts", headers={"Host": "evil.example:8000"})
    assert r.status_code == 403
