"""Validate captured interactions against consumer-owned Draft 2020-12 contracts."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator


def verify(contracts, captures):
    keys = [x["id"] for x in contracts]
    if not keys or len(set(keys)) != len(keys) or not captures:
        raise ValueError("empty contract, duplicate ID or no provider evidence")
    providers = {}
    for item in captures:
        key = (item["provider_version"], item["id"])
        if key in providers or item["id"] not in keys:
            raise ValueError("duplicate or unknown interaction")
        providers[key] = item
    errors = []
    for c in contracts:
        Draft202012Validator.check_schema(c["schema"])
        validator = Draft202012Validator(c["schema"])
        for version in sorted({k[0] for k in providers}):
            row = providers.get((version, c["id"]))
            if (
                not row
                or row.get("operation") != c["operation"]
                or row.get("status") != c["status"]
            ):
                errors.append(
                    [version, c["id"], "missing or operation/status mismatch"]
                )
                continue
            for err in validator.iter_errors(row["body"]):
                errors.append([version, c["id"], err.json_path, err.validator])
    return dict(passed=not errors, interactions=len(captures), errors=errors)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("contracts", type=Path)
    p.add_argument("captures", type=Path)
    a = p.parse_args()
    result = verify(
        json.loads(a.contracts.read_text()), json.loads(a.captures.read_text())
    )
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
