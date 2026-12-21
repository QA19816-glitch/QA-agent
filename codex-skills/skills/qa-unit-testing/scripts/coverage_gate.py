"""Gate branch-aware coverage.py JSON for selected production modules."""

import argparse
import json
from pathlib import Path


def evaluate(report, modules, lines, branches):
    if not modules or not all(0 <= t <= 100 for t in [lines, branches]):
        raise ValueError("select modules and use 0..100 thresholds")
    out = {}
    for name in modules:
        item = report["files"][name]
        s = item["summary"]
        if not s["num_statements"]:
            raise ValueError("no executable statements")
        line_pct = 100 * s["covered_lines"] / s["num_statements"]
        count = s["num_branches"]
        branch_pct = 100 * s["covered_branches"] / count if count else None
        out[name] = dict(
            lines=round(line_pct, 2),
            branches=None if branch_pct is None else round(branch_pct, 2),
            missed=item["missing_lines"],
            missed_branches=item["missing_branches"],
            passed=line_pct >= lines and (branch_pct is None or branch_pct >= branches),
        )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", type=Path)
    p.add_argument("modules", nargs="+")
    p.add_argument("--lines", required=True, type=float)
    p.add_argument("--branches", required=True, type=float)
    a = p.parse_args()
    rows = evaluate(json.loads(a.report.read_text()), a.modules, a.lines, a.branches)
    print(json.dumps(rows))
    raise SystemExit(0 if all(x["passed"] for x in rows.values()) else 1)
