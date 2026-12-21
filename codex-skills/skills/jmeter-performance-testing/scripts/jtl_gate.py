"""Assess CSV JTL (elapsed in ms). Compare equivalent load profiles only."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path


def analyze(path):
    elapsed = []
    failures = Counter()
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            ms = int(row["elapsed"])
            ok = row["success"].lower()
            if ms < 0 or ok not in {"true", "false"}:
                raise ValueError("invalid JTL sample")
            elapsed.append(ms)
            if ok == "false":
                failures[row["label"]] += 1
    if not elapsed:
        raise ValueError("empty JTL")
    elapsed.sort()
    n = len(elapsed)
    stats = {f"p{q}": elapsed[math.ceil(q * n / 100) - 1] for q in [50, 95, 99]}
    return dict(
        samples=n,
        error_rate=sum(failures.values()) / n,
        failed_labels=dict(failures),
        **stats,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jtl", type=Path)
    p.add_argument("--baseline", type=Path)
    p.add_argument("--max-p95", type=int, required=True)
    p.add_argument("--max-error", type=float, required=True)
    p.add_argument("--max-increase-ms", type=int)
    a = p.parse_args()
    if (
        not 0 <= a.max_error <= 1
        or a.max_p95 < 0
        or a.max_increase_ms is not None
        and not a.baseline
    ):
        p.error("invalid thresholds or missing baseline")
    r = analyze(a.jtl)
    ok = r["p95"] <= a.max_p95 and r["error_rate"] <= a.max_error
    if a.baseline:
        prior = analyze(a.baseline)
        r["delta_p95_ms"] = r["p95"] - prior["p95"]
        r["delta_error_rate"] = r["error_rate"] - prior["error_rate"]
        if a.max_increase_ms is not None:
            ok = ok and r["delta_p95_ms"] <= a.max_increase_ms
    print(json.dumps(dict(passed=ok, **r)))
    raise SystemExit(0 if ok else 1)
