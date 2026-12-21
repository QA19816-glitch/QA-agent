"""Evaluate two anonymized, exported health windows without network access."""

import argparse
import json
import math
from pathlib import Path


def compare(data):
    old, new = data["baseline"], data["candidate"]
    if (
        not old["scenario"]
        or old["scenario"] != new["scenario"]
        or old["seconds"] != new["seconds"]
        or not old["seconds"] > 0
    ):
        raise ValueError("unmatched scenario or interval")
    for window in (old, new):
        if not (
            type(window["requests"]) is int
            and window["requests"] > 0
            and type(window["errors"]) is int
            and 0 <= window["errors"] <= window["requests"]
        ):
            raise ValueError("invalid sample size")
        if not math.isfinite(window["p95_ms"]) or window["p95_ms"] < 0:
            raise ValueError("invalid p95")
    rate = new["errors"] / new["requests"]
    delta = rate - old["errors"] / old["requests"]
    increase = new["p95_ms"] - old["p95_ms"]
    limits = data["limits"]
    if not (
        0 <= limits["max_error_rate"] <= 1
        and 0 <= limits["max_error_increase"] <= 1
        and math.isfinite(limits["max_p95_increase_ms"])
        and limits["max_p95_increase_ms"] >= 0
    ):
        raise ValueError("invalid thresholds")
    return dict(
        passed=rate <= limits["max_error_rate"]
        and delta <= limits["max_error_increase"]
        and increase <= limits["max_p95_increase_ms"],
        samples=new["requests"],
        error_rate=rate,
        error_increase=delta,
        p95=new["p95_ms"],
        p95_increase_ms=increase,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("windows", type=Path)
    result = compare(json.loads(p.parse_args().windows.read_text()))
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
