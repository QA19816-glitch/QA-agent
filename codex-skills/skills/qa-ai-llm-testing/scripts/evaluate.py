"""Offline repeat-sample scoring on a labeled, de-identified JSON dataset."""

import argparse
import json
import math
import statistics
from pathlib import Path


def score(rows):
    seen = set()
    samples = {}
    support = []
    recall = []
    passed = []
    cost = 0
    latency = []
    for row in rows:
        key = (row["id"], row["sample"])
        if key in seen or type(row["supported"]) is not bool:
            raise ValueError("duplicate sample or missing human/fact-check label")
        seen.add(key)
        expected = set(row["expected_docs"])
        if not expected or not row["required_terms"] or not row["answer"].strip():
            raise ValueError("expected references, terms and answer required")
        reference = (sorted(expected), sorted(row["required_terms"]))
        if row["id"] in samples and samples[row["id"]] != reference:
            raise ValueError("rubric drift")
        samples[row["id"]] = reference
        recall.append(len(expected & set(row["retrieved"])) / len(expected))
        support.append(row["supported"])
        passed.append(
            row["supported"]
            and recall[-1] == 1
            and all(
                term.casefold() in row["answer"].casefold()
                for term in row["required_terms"]
            )
        )
        if any(not math.isfinite(row[k]) or row[k] < 0 for k in ("cost", "ms")):
            raise ValueError("invalid cost or latency")
        cost += row["cost"]
        latency.append(row["ms"])
    if not rows:
        raise ValueError("no evaluations")
    return dict(
        count=len(rows),
        pass_rate=statistics.mean(passed),
        recall=statistics.mean(recall),
        unsupported_rate=1 - statistics.mean(support),
        cost=cost,
        p95_ms=sorted(latency)[math.ceil(0.95 * len(rows)) - 1],
    ), (seen, samples)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("--baseline", type=Path)
    p.add_argument("--min-pass", type=float, required=True)
    a = p.parse_args()
    if not 0 <= a.min_pass <= 1:
        p.error("invalid threshold")
    cur, keys = score(json.loads(a.results.read_text()))
    out = {
        "current": cur,
        "pass_rate": cur["pass_rate"],
        "passed": cur["pass_rate"] >= a.min_pass,
    }
    if a.baseline:
        prev, other = score(json.loads(a.baseline.read_text()))
        if keys != other:
            p.error("sample IDs or rubric differ")
        out["delta"] = {k: cur[k] - prev[k] for k in cur}
    print(json.dumps(out))
    raise SystemExit(0 if cur["pass_rate"] >= a.min_pass else 1)
