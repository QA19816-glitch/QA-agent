"""Compare attempts in caller-supplied order for the same source and environment."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "qa-test-execution/scripts")
)
from qa_run_state import latest_events, load_events, read_json, source_cases


def compare(folders):
    runs = [read_json(f / "manifest.json") for f in folders]
    if (
        len(folders) < 2
        or len({r["fingerprint"] for r in runs}) != 1
        or len({r["run_id"] for r in runs}) != len(folders)
    ):
        raise ValueError(
            "use at least two distinct runs of the same revision, scope and environment"
        )
    if [m["started_at"] for m in runs] != sorted(m["started_at"] for m in runs):
        raise ValueError("use chronological order")
    history = [latest_events(load_events(f)) for f in folders]
    changes = []
    for case in source_cases(folders[0]):
        cid = case["case_id"]
        seq = [h.get(cid, {}).get("status", "pending") for h in history]
        if "Pass" in seq and "Fail" in seq:
            changes.append(dict(case_id=cid, attempts=seq, first=seq[0], last=seq[-1]))
    return {
        "runs": len(runs),
        "suspected_flaky": changes,
        "recovered": sum(c["first"] == "Fail" and c["last"] == "Pass" for c in changes),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", type=Path, nargs="+")
    print(json.dumps(compare(p.parse_args().runs)))
