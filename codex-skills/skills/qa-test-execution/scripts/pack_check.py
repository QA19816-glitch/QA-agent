"""Wrap an observed single-check JSON result for import_results.py."""

import argparse
import hashlib
import json
from pathlib import Path

import qa_run_state as state


def pack(folder, report, case_id, build):
    manifest = state.read_json(folder / "manifest.json")
    if not build.strip() or manifest["source_version"] != build:
        raise ValueError("source version mismatch")
    cases = {c["case_id"]: c for c in state.source_cases(folder)}
    case = cases[case_id]
    if case["safety"] != "auto" or case["executor"] not in {
        "database",
        "contract",
        "mq",
        "realtime",
        "performance",
        "observability",
        "ai",
    }:
        raise ValueError("unsupported single-check input")
    raw = report.read_bytes()
    check = json.loads(raw)
    if not isinstance(check, dict) or type(check.get("passed")) is not bool:
        raise ValueError("expected an explicit Boolean passed field")
    fields = {
        "database": "amount_mismatch",
        "contract": "interactions",
        "mq": "duplicate_effects",
        "realtime": "reconnects",
        "performance": "p95",
        "ai": "pass_rate",
        "observability": "checked",
    }
    if fields[case["executor"]] not in check:
        raise ValueError("check does not match executor")
    counts = {
        k: v
        for k, v in check.items()
        if k
        in {
            "passed",
            "p95",
            "error_rate",
            "interactions",
            "samples",
            "checked",
            "unique",
            "left",
            "right",
            "amount_mismatch",
            "status_mismatch",
            "duplicate_effects",
            "missing",
            "extra",
            "order_mismatch",
            "reconnects",
            "pass_rate",
        }
        and type(v) in (int, float, bool)
    }
    item = {
        "case_id": case_id,
        "status": "Pass" if check["passed"] else "Fail",
        "actual": json.dumps(counts, sort_keys=True, allow_nan=False),
    }
    return {
        "build": build,
        "run_id": manifest["run_id"],
        "executor": case["executor"],
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "results": [item],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("--case-id", required=True)
    p.add_argument("--build", required=True)
    a = p.parse_args()
    print(json.dumps(pack(a.folder, a.report, a.case_id, a.build)))
