"""Import one trusted, sanitized result batch. Never run tests or submit bugs."""

import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import qa_run_state as state


def require(condition, message):
    if not condition:
        raise ValueError(message)


def junit(raw, mapping):
    root = ET.fromstring(raw)
    require(root.tag in {"testsuite", "testsuites"}, "expected JUnit XML")
    output = []
    for test in root.iter("testcase"):
        name = test.attrib["name"]
        key = test.get("classname", "") + "::" + name
        cid = mapping.get(key, mapping.get(name, name))
        failures = [x.tag for x in test if x.tag in {"failure", "error", "skipped"}]
        require(len(failures) <= 1, "ambiguous JUnit status")
        require(
            not any("flaky" in x.tag.lower() or "rerun" in x.tag.lower() for x in test),
            "split retries into separate runs",
        )
        status = {"failure": "Fail", "error": "Blocked", "skipped": "Skipped"}.get(
            next(iter(failures), None), "Pass"
        )
        output.append(
            {
                "case_id": cid,
                "status": status,
                "duration_seconds": float(test.get("time", 0)),
            }
        )
    for suite in root.iter():
        if suite.tag not in {"testsuite", "testsuites"}:
            continue
        tests = list(suite.iter("testcase"))
        totals = {
            "tests": len(tests),
            "errors": sum(t.find("error") is not None for t in tests),
            "failures": sum(t.find("failure") is not None for t in tests),
            "skipped": sum(t.find("skipped") is not None for t in tests),
        }
        for key, value in totals.items():
            if key in suite.attrib:
                require(int(suite.get(key)) == value, "JUnit totals mismatch")
    return output


def ingest(folder, file, executor, run_id, build, mapping=None):
    manifest = state.read_json(folder / "manifest.json")
    require(
        run_id == manifest["run_id"]
        and build.strip()
        and build == manifest["source_version"],
        "wrong run or build (source.version required)",
    )
    cases = {x["case_id"]: x for x in state.source_cases(folder)}
    raw = file.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if file.suffix.lower() == ".xml":
        rows = junit(raw, mapping or {})
    else:
        batch = json.loads(raw)
        require(
            batch["run_id"] == run_id
            and batch["build"] == build
            and batch["executor"] == executor,
            "wrong batch metadata",
        )
        rows = batch["results"]
    require(isinstance(rows, list) and rows, "empty batch")
    prior = state.load_events(folder)
    latest = state.latest_events(prior)
    additions, seen = [], set()
    for row in rows:
        cid, status = row["case_id"], row["status"]
        require(cid in cases and cid not in seen, "unknown or duplicate case ID")
        seen.add(cid)
        case = cases[cid]
        require(
            case["executor"] == executor
            and case["safety"] == "auto"
            and executor != "manual",
            "only matching auto cases can be imported",
        )
        require(status in state.TERMINAL, "invalid terminal status")
        previous = latest.get(cid, {})
        if previous.get("status") in state.TERMINAL:
            require(
                previous.get("artifact_sha256") == digest
                and previous["status"] == status,
                "conflict with terminal result, use --new-run",
            )
            continue
        duration = float(row.get("duration_seconds", 0))
        require(math.isfinite(duration) and duration >= 0, "invalid duration")
        field = "actual" if status in ("Pass", "Fail") else "reason"
        detail = row.get(
            field, "JUnit " + status if file.suffix.lower() == ".xml" else ""
        )
        require(isinstance(detail, str) and detail.strip(), "missing " + field)
        event = dict(
            case_id=cid,
            executor=executor,
            timestamp=state.now(),
            status=status,
            duration_seconds=duration,
            artifact_sha256=digest,
            evidence=[str(file.resolve())],
        )
        event[field] = detail
        state.reject_sensitive(event)
        additions.append(event)
    state.validate_history(list(cases.values()), prior + additions)
    if additions:
        target = folder / "results.jsonl"
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            original = target.read_bytes()
            tmp.write(original)
            if original and not original.endswith(b"\n"):
                tmp.write(b"\n")
            for event in additions:
                tmp.write((json.dumps(event, ensure_ascii=False) + "\n").encode())
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, target)
    return {"imported": len(additions), "unchanged": len(rows) - len(additions)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("file", type=Path)
    parser.add_argument(
        "--executor", required=True, choices=sorted(state.EXECUTORS - {"manual"})
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--build", required=True)
    parser.add_argument(
        "--map", type=Path, help="JSON JUnit name or classname::name to case ID"
    )
    args = parser.parse_args()
    try:
        mapping = state.read_json(args.map) if args.map else {}
        with state.result_lock(args.folder):
            print(
                json.dumps(
                    ingest(
                        args.folder,
                        args.file,
                        args.executor,
                        args.run_id,
                        args.build,
                        mapping,
                    )
                )
            )
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OSError,
        ET.ParseError,
    ) as exc:
        sys.exit("Import rejected: " + str(exc))
