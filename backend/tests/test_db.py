from concurrent.futures import ThreadPoolExecutor

from conftest import make_account

from app.db import get_db


def test_db_is_single_file_for_onedrive_and_versioned(client):
    db = get_db()
    assert db.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    assert db.execute("PRAGMA user_version").fetchone()[0] == 1


def test_foreign_origin_write_rejected(client):
    r = client.post("/api/accounts", json={"name": "X", "type": "bank"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    ok = client.post("/api/accounts", json={"name": "X", "type": "bank"}, headers={"Origin": "http://localhost:8000"})
    assert ok.status_code == 201


def test_parallel_requests_do_not_break_connection(client):
    for i in range(5):
        make_account(client, f"K{i}")

    def work(i):
        db = get_db()
        for n in range(300):
            if i % 2:
                db.execute("UPDATE account SET sort=? WHERE id=1", (n,))
                db.commit()
            else:
                for row in db.execute("SELECT * FROM account ORDER BY id"):
                    dict(row)
        return True

    with ThreadPoolExecutor(8) as ex:
        assert all(ex.map(work, range(8)))
