"""Correlate sanitized case, request, structured log, span and metric exports."""

import argparse
import json
from pathlib import Path


def correlate(batch):
    cases = batch["cases"]
    if not cases or len({r["case_id"] for r in cases}) != len(cases):
        raise ValueError("missing cases or duplicate IDs")
    gaps = {}
    for c in cases:
        trace = c["trace_id"]
        if not trace or not c["request_id"] or not c["services"]:
            raise ValueError("missing trace, request or services")
        logs = [
            x
            for x in batch["logs"]
            if x["request_id"] == c["request_id"] and x["trace_id"] == trace
        ]
        spans = [x for x in batch["spans"] if x["trace_id"] == trace]
        metrics = [
            x
            for x in batch["metrics"]
            if x["window"] == c["window"] and x["name"] == c["metric"]
        ]
        missing = []
        if not logs:
            missing.append("log")
        if set(c["services"]) - {x["service"] for x in spans}:
            missing.append("span")
        if not metrics:
            missing.append("metric")
        if c.get("alert") and not any(
            x["name"] == c["alert"] and x["window"] == c["window"]
            for x in batch.get("alerts", [])
        ):
            missing.append("alert")
        if missing:
            gaps[c["case_id"]] = missing
    return {"passed": not gaps, "checked": len(cases), "gaps": gaps}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("batch", type=Path)
    result = correlate(json.loads(p.parse_args().batch.read_text()))
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
