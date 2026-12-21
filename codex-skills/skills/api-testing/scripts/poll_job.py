"""Poll a known read-only JSON task resource. Never retry creation."""

import argparse
import json
import sys
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def wait(fetch, seconds, interval):
    if not 0 < seconds <= 3600 or not 0 < interval <= seconds:
        raise ValueError("use a bounded positive timeout and interval")
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        row = fetch(end - time.monotonic())
        if time.monotonic() > end:
            break
        status = row["status"]
        if status in {"succeeded", "failed", "cancelled"}:
            return status
        if status not in {"queued", "running"}:
            raise ValueError("unknown job state")
        time.sleep(max(0, min(interval, end - time.monotonic())))
    raise TimeoutError("no terminal observation")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url")
    p.add_argument("--seconds", type=float, default=30)
    p.add_argument("--interval", type=float, default=1)
    a = p.parse_args()
    url = urlsplit(a.url)
    if (
        url.username
        or url.password
        or url.query
        or url.fragment
        or not url.hostname
        or not (
            url.scheme == "https"
            or url.scheme == "http"
            and url.hostname in {"localhost", "127.0.0.1", "::1"}
        )
    ):
        p.error(
            "choose a read-only HTTPS task path or local fixture without credentials or query"
        )
    opener = build_opener(NoRedirect())

    def fetch(remaining):
        with opener.open(
            Request(a.url, headers={"Accept": "application/json"}), timeout=remaining
        ) as r:
            return json.loads(r.read(1024 * 1024))

    try:
        result = wait(fetch, a.seconds, a.interval)
    except (OSError, ValueError, KeyError, TypeError):
        sys.exit("Blocked: transport, timeout or contract issue")
    print(json.dumps({"status": result}))
    raise SystemExit(0 if result == "succeeded" else 1)
