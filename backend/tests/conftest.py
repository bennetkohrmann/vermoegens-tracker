import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("VT_DB_PATH", str(tmp_path / "test.db"))
    from app.main import app
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 50000)) as c:
        yield c


@pytest.fixture
def db(client):
    from app.db import get_db
    return get_db()


def make_account(client, name="DKB", type="bank"):
    return client.post("/api/accounts", json={"name": name, "type": type}).json()


def make_position(client, account_id, **kw):
    body = {"name": "Pos", "type": "etf", **kw}
    return client.post(f"/api/accounts/{account_id}/positions", json=body).json()
