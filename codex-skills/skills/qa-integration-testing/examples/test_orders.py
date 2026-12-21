"""Service boundary + a disposable real SQLite database. No network calls."""

import sqlite3
from contextlib import closing

import pytest


@pytest.fixture
def db(tmp_path):
    with closing(sqlite3.connect(tmp_path / "integration.db")) as conn:
        conn.executescript("""
            CREATE TABLE inventory (id INTEGER PRIMARY KEY, qty INTEGER CHECK(qty>=0));
            INSERT INTO inventory VALUES(1,2);
            CREATE TABLE orders (ref TEXT PRIMARY KEY, qty INTEGER CHECK(qty>0));
        """)
        yield conn


def reserve(conn, ref, qty):
    with conn:
        conn.execute("UPDATE inventory SET qty=qty-? WHERE id=1", (qty,))
        conn.execute("INSERT INTO orders VALUES(?,?)", (ref, qty))


def test_commit_and_duplicate_rollback(db):
    reserve(db, "A", 1)
    with pytest.raises(sqlite3.IntegrityError):
        reserve(db, "A", 1)
    assert db.execute("SELECT qty FROM inventory").fetchone() == (1,)
    assert db.execute("SELECT ref,qty FROM orders").fetchall() == [("A", 1)]


def test_inventory_limit(db):
    with pytest.raises(sqlite3.IntegrityError):
        reserve(db, "B", 3)
    assert db.execute("SELECT qty FROM inventory").fetchone() == (2,)
    assert db.execute("SELECT COUNT(*) FROM orders").fetchone() == (0,)
