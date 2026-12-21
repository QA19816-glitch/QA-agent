"""Reconcile ordered per-key business effects against a producer ledger."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def check(data):
    sent = data["sent"]
    delivered = data["delivered"]
    applied = data["applied"]
    ids = [m["id"] for m in sent]
    if (
        not ids
        or len(ids) != len(set(ids))
        or not all(isinstance(i, str) and i for i in ids)
    ):
        raise ValueError("expected distinct producer IDs")
    expected = defaultdict(list)
    actual = defaultdict(list)
    keys = {m["id"]: m["key"] for m in sent}
    for mid in ids:
        expected[keys[mid]].append(mid)
    for mid in applied:
        if mid in keys:
            actual[keys[mid]].append(mid)
    errors = dict(
        missing=len(set(ids) - set(applied)),
        unexpected=len((set(delivered) | set(applied)) - set(ids)),
        unobserved=len(set(applied) - set(delivered)),
        duplicate_effects=sum(v - 1 for v in Counter(applied).values()),
        order_mismatch=sum(seq != actual[key] for key, seq in expected.items()),
        outstanding_dead_letters=len(data["dead_letters"]),
    )
    return dict(
        passed=not any(errors.values()),
        redeliveries=len(delivered) - len(set(delivered)),
        **errors,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    result = check(json.loads(p.parse_args().ledger.read_text()))
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
