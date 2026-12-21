"""Reconcile two read-only SQLite snapshots in integer minor units."""

import argparse
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path


def load(path, table, key, amount, status):
    for field in (table, key, amount, status):
        if not re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]*", field):
            raise ValueError("unsupported identifier")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        cols = {x[1] for x in db.execute(f'PRAGMA table_info("{table}")')}
        if not {key, amount, status} <= cols:
            raise ValueError("missing reconciliation columns")
        rows = {}
        for k, cents, state in db.execute(
            f'SELECT "{key}","{amount}","{status}" FROM "{table}"'
        ):
            if (
                k is None
                or not str(k).strip()
                or k in rows
                or type(cents) is not int
                or state is None
            ):
                raise ValueError("null, duplicate key or non-integer amount")
            rows[k] = (cents, state)
        if not rows:
            raise ValueError("empty snapshot")
        return rows


def compare(left, right):
    return dict(
        left=len(left),
        right=len(right),
        missing=len(left.keys() - right.keys()),
        extra=len(right.keys() - left.keys()),
        amount_mismatch=sum(
            left[k][0] != right[k][0] for k in left.keys() & right.keys()
        ),
        status_mismatch=sum(
            left[k][1] != right[k][1] for k in left.keys() & right.keys()
        ),
        delta_cents=sum(v[0] for v in right.values())
        - sum(v[0] for v in left.values()),
        passed=left == right,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    for k, v in dict(table="orders", key="id", amount="cents", status="status").items():
        p.add_argument("--" + k, default=v)
    a = p.parse_args()
    result = compare(
        *(load(path, a.table, a.key, a.amount, a.status) for path in (a.left, a.right))
    )
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
