"""Check a validated QA run before handing evidence to release-readiness."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "qa-test-execution/scripts")
)
from qa_run_state import (
    build_summary,
    latest_events,
    load_events,
    read_json,
    source_cases,
)
from validate_execution import validate


def gate(folder, build, environment, scope):
    manifest = read_json(folder / "manifest.json")
    if not build.strip() or (
        manifest.get("source_version"),
        manifest["environment"],
        manifest["scope"],
    ) != (build, environment, scope):
        raise ValueError("wrong build, environment or scope")
    errors = validate(folder, allow_incomplete=True)
    if errors:
        raise ValueError("invalid evidence or history")
    summary = build_summary(folder)
    latest = latest_events(load_events(folder))
    critical = [
        c["case_id"]
        for c in source_cases(folder)
        if c["priority"] in {"P0", "P1"}
        and latest.get(c["case_id"], {}).get("status") != "Pass"
    ]
    verdict = (
        "fail"
        if summary["Fail"]
        else "incomplete"
        if (
            not summary["total"]
            or summary["pending"]
            or summary["Blocked"]
            or summary["Skipped"]
            or critical
        )
        else "pass"
    )
    return dict(
        verdict=verdict,
        build=build,
        scope=scope,
        critical_not_passed=critical,
        summary=summary,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("--build", required=True)
    p.add_argument("--environment", required=True)
    p.add_argument("--scope", required=True)
    a = p.parse_args()
    try:
        result = gate(a.run, a.build, a.environment, a.scope)
    except (ValueError, OSError, KeyError, TypeError) as e:
        p.exit(2, "Invalid run: " + str(e) + "\n")
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit({"pass": 0, "fail": 1, "incomplete": 2}[result["verdict"]])
