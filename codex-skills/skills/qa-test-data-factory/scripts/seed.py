"""Create isolated fixture bundles. Never overwrite an existing batch."""

import argparse
import json
import random
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def create(root, seed, count):
    if not 1 <= count <= 100000:
        raise ValueError("expected 1..100000 rows")
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(tempfile.mkdtemp(prefix="qa-", dir=root))
    rng = random.Random(seed)
    rows = [
        (f"demo-{i:06d}", rng.randrange(1, 50001), rng.choice(["paid", "refunded"]))
        for i in range(count)
    ]
    with closing(sqlite3.connect(folder / "orders.db")) as db:
        with db:
            db.execute(
                "CREATE TABLE orders(id TEXT PRIMARY KEY,cents INTEGER,status TEXT)"
            )
            db.executemany("INSERT INTO orders VALUES(?,?,?)", rows)
    (folder / "fixture.json").write_text(
        json.dumps(dict(seed=seed, count=count, rows=rows))
    )
    return folder


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--count", type=int, default=20)
    p.add_argument(
        "--ephemeral",
        action="store_true",
        help="self-check and clean this generated batch",
    )
    a = p.parse_args()
    if a.ephemeral:
        a.root.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=a.root) as tmp:
            batch = create(Path(tmp), a.seed, a.count)
            with closing(sqlite3.connect(batch / "orders.db")) as db:
                if db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] != a.count:
                    raise ValueError("invalid fixture size")
        print("fixture verified and cleaned")
    else:
        print(create(a.root, a.seed, a.count))
