"""Validate sanitized stream receipt and consumer event logs."""

import argparse
import json
from pathlib import Path


def check(stream):
    expected = stream["expected_ids"]
    applied = stream["applied_ids"]
    if not expected or len(set(expected)) != len(expected) or not stream["connections"]:
        raise ValueError("invalid expected list or missing connections")
    seen = []
    errors = []
    for index, connection in enumerate(stream["connections"]):
        if index and (not seen or connection.get("resume_after") != seen[-1]):
            errors.append("resume cursor")
        for item in connection["ids"]:
            if item not in seen:
                seen.append(item)
    if seen != expected:
        errors.append("sequence or loss")
    if applied != expected:
        errors.append("business effects")
    protocol = stream["protocol"]
    if protocol not in {"websocket", "sse", "grpc"}:
        raise ValueError("unknown protocol")
    if (
        stream.get("end")
        != {"websocket": 1000, "sse": "complete", "grpc": "OK"}[protocol]
    ):
        errors.append("unexpected termination")
    return dict(
        passed=not errors,
        errors=errors,
        unique=len(seen),
        reconnects=len(stream["connections"]) - 1,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    result = check(json.loads(p.parse_args().capture.read_text()))
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
