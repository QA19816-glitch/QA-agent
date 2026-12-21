"""Offline regression suite for the Codex QA v6 bundle."""

import importlib.util
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "skills"
EXEC = S / "qa-test-execution"
Q = EXEC / "scripts/qa_run_state.py"
IMPORT = EXEC / "scripts/import_results.py"
GATE = S / "qa-ci-cd-testing/scripts/gate.py"
sys.path.insert(0, str(EXEC / "scripts"))
import qa_run_state as state


def module(name):
    path = S / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def run(script, *args, rc=0):
    r = subprocess.run(
        [sys.executable, "-B", script, *args],
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert r.returncode == rc, (r.stdout, r.stderr)
    return r.stdout + (r.stderr if rc else "")


def save(path, data):
    path.write_text(json.dumps(data))
    return path


def fixture(executor="unit"):
    data = json.loads((EXEC / "assets/example-cases.json").read_text())
    data["cases"] = [
        dict(
            data["cases"][0],
            case_id="A",
            executor=executor,
            safety="blocked" if executor == "manual" else "auto",
            safety_reason="fixture",
        )
    ]
    return data


def start(tmp, data, *extra):
    src = save(tmp / "cases.json", data)
    resp = run(
        Q,
        "init",
        "--source",
        src,
        "--environment",
        "test",
        "--output-root",
        tmp / "runs",
        *extra,
    )
    return Path(json.loads(resp)["run_dir"])


def ingest(folder, file, *args, rc=0):
    return run(
        IMPORT,
        folder,
        file,
        "--run-id",
        folder.name,
        "--build",
        "1.0",
        "--executor",
        "unit",
        *args,
        rc=rc,
    )


def gate(folder, rc):
    return json.loads(
        run(
            GATE,
            folder,
            "--build",
            "1.0",
            "--environment",
            "test",
            "--scope",
            "all",
            rc=rc,
        )
    )


@pytest.mark.parametrize("executor", sorted(state.EXECUTORS))
def test_executor_schema_and_queue(tmp_path, executor):
    data = fixture(executor)
    jsonschema.validate(
        data, json.loads((EXEC / "assets/case-schema.json").read_text())
    )
    folder = start(tmp_path, data)
    pending = json.loads(
        run(Q, "pending", folder, "--only-auto", "--executor", executor)
    )
    assert len(pending["cases"]) == (0 if executor == "manual" else 1)


def test_install_inventory():
    rows = json.loads((ROOT / "manifest.json").read_text())["skills"]
    assert len(rows) == len(set(x["name"] for x in rows)) == 56
    keys = {x.get("directory", x["name"]) for x in rows}
    assert keys == {
        p.name for p in S.iterdir() if p.is_dir() and not p.name.startswith(".")
    }
    legacy = set((ROOT / "qa-v5.1.txt").read_text().split())
    current = set((ROOT / "qa-v6.txt").read_text().split())
    assert len(legacy) == 15 and len(current) == 35 and legacy < current < keys
    for row in rows:
        p = S / row.get("directory", row["name"]) / "SKILL.md"
        meta = yaml.safe_load(p.read_text().split("---", 2)[1])
        assert (
            meta["name"] == row["name"]
            and meta["description"].strip() == row["description"]
        )
    assert len(state.EXECUTORS) == 15
    assert yaml.safe_load((S / "qa-ci-cd-testing/templates/qa-v6.yml").read_text())[
        "jobs"
    ]["offline"]
    ET.parse(S / "jmeter-performance-testing/examples/local-smoke.jmx")


def test_import_gate_and_evidence(tmp_path):
    f = start(tmp_path, fixture())
    assert gate(f, 2)["verdict"] == "incomplete"
    src = tmp_path / "pass.xml"
    src.write_text(
        '<testsuites><testsuite><testcase classname="Demo" name="test_login" time="0.5"/></testsuite></testsuites>'
    )
    mapping = save(tmp_path / "map.json", {"Demo::test_login": "A"})
    assert json.loads(ingest(f, src, "--map", mapping))["imported"] == 1
    assert json.loads(ingest(f, src, "--map", mapping))["unchanged"] == 1
    assert gate(f, 0)["summary"]["by_executor"]["unit"] == {"Pass": 1}
    src.write_text("<testsuite/>")
    assert "证据内容已变化" in run(EXEC / "scripts/validate_execution.py", f, rc=1)
    run(GATE, f, "--build", "1.0", "--environment", "test", "--scope", "all", rc=2)


@pytest.mark.parametrize(
    "problem",
    [
        "duplicate",
        "unknown",
        "wrong_build",
        "wrong_run",
        "wrong_executor",
        "empty",
        "invalid_status",
        "secret",
        "wrong_scope",
        "nan",
    ],
)
def test_atomic_rejection(tmp_path, problem):
    f = start(tmp_path, fixture())
    row = dict(case_id="A", status="Pass", actual="observed 1")
    batch = dict(build="1.0", run_id=f.name, executor="unit", results=[row])
    if problem == "duplicate":
        batch["results"].append(row)
    if problem == "unknown":
        batch["results"].append(dict(row, case_id="unknown"))
    if problem == "wrong_build":
        batch["build"] = "older"
    if problem == "wrong_run":
        batch["run_id"] = "another"
    if problem == "wrong_executor":
        batch["executor"] = "api"
    if problem == "empty":
        batch["results"] = []
    if problem == "invalid_status":
        row["status"] = "unknown"
    if problem == "secret":
        row["actual"] = "password=fixture"
    if problem == "nan":
        row["duration_seconds"] = "NaN"
    if problem == "wrong_scope":
        run(
            GATE, f, "--build", "1.0", "--environment", "test", "--scope", "smoke", rc=2
        )
    else:
        ingest(f, save(tmp_path / "report.json", batch), rc=1)
    assert not (f / "results.jsonl").read_text()


@pytest.mark.parametrize("safety", ["blocked", "approval_required"])
def test_import_safety(tmp_path, safety):
    data = fixture()
    data["cases"][0]["safety"] = safety
    f = start(tmp_path, data)
    xml = tmp_path / "r.xml"
    xml.write_text('<testsuite><testcase name="A"/></testsuite>')
    ingest(f, xml, rc=1)
    assert not (f / "results.jsonl").read_text()


@pytest.mark.parametrize(
    "tag,status,code",
    [("error", "Blocked", 2), ("skipped", "Skipped", 2), ("failure", "Fail", 1)],
)
def test_junit_result(tmp_path, tag, status, code):
    f = start(tmp_path, fixture())
    xml = tmp_path / "r.xml"
    xml.write_text(f'<testsuite><testcase name="A"><{tag}/></testcase></testsuite>')
    ingest(f, xml)
    assert gate(f, code)["summary"][status] == 1


def test_reruns_and_dashboard(tmp_path):
    f = start(tmp_path, fixture())
    xml = tmp_path / "fail.xml"
    xml.write_text('<testsuite><testcase name="A"><failure/></testcase></testsuite>')
    ingest(f, xml)
    second = start(tmp_path, fixture(), "--new-run")
    batch = dict(
        build="1.0",
        run_id=f.name,
        executor="unit",
        results=[dict(case_id="A", status="Pass", actual="1")],
    )
    ingest(f, save(tmp_path / "pass.json", batch), rc=1)
    batch["run_id"] = second.name
    ingest(second, save(tmp_path / "pass.json", batch))
    assert gate(second, 0)["verdict"] == "pass"
    assert gate(f, 1)["verdict"] == "fail"
    result = json.loads(
        run(S / "qa-automation-engineering/scripts/retries.py", f, second)
    )
    assert result["recovered"] == 1
    defects = save(
        tmp_path / "bugs.json",
        [dict(id="X", module="checkout", severity="P1", status="open")],
    )
    dashboard = run(
        S / "qa-quality-metrics/scripts/dashboard.py", f, second, "--defects", defects
    )
    assert "100.0%" in dashboard and "checkout" in dashboard and f.name in dashboard


def test_data_and_db(tmp_path):
    import sqlite3

    seed = module("qa-test-data-factory/scripts/seed.py")
    db = module("qa-database-automation/scripts/reconcile.py")
    a, b = [seed.create(tmp_path, 17, 5) / "orders.db" for i in range(2)]

    def load(p):
        return db.load(p, "orders", "id", "cents", "status")

    assert a != b and db.compare(load(a), load(b))["passed"]
    with sqlite3.connect(b) as cn:
        cn.execute("UPDATE orders SET cents=cents+1 WHERE rowid=1")
        cn.execute("UPDATE orders SET cents=cents-1 WHERE rowid=2")
    changes = db.compare(load(a), load(b))
    assert (
        not changes["passed"]
        and changes["amount_mismatch"] == 2
        and changes["delta_cents"] == 0
    )


def test_contracts():
    folder = S / "qa-contract-testing"
    verify = module("qa-contract-testing/scripts/verify.py").verify
    c, r = [
        json.loads((folder / f"examples/{n}.json").read_text())
        for n in ["consumer", "provider"]
    ]
    assert verify(c, r)["passed"]
    del r[-1]["body"]["cents"]
    assert not verify(c, r)["passed"]


def test_mq():
    check = module("qa-message-queue-testing/scripts/check_messages.py").check
    data = json.loads((S / "qa-message-queue-testing/examples/ledger.json").read_text())
    assert check(data)["passed"] and check(data)["redeliveries"] == 1
    assert not check(dict(data, applied=["a", "a", "b", "c"]))["passed"]
    assert not check(dict(data, applied=["b", "a", "c"]))["passed"]


def test_protocol():
    check = module("qa-realtime-protocol-testing/scripts/check_stream.py").check
    s = json.loads(
        (S / "qa-realtime-protocol-testing/examples/stream.json").read_text()
    )
    assert check(s)["passed"]
    s["connections"][1]["resume_after"] = 1
    assert not check(s)["passed"]


def test_poll():
    wait = module("api-testing/scripts/poll_job.py").wait
    responses = iter(["queued", "running", "succeeded"])
    assert wait(lambda remaining: dict(status=next(responses)), 1, 0.001) == "succeeded"
    with pytest.raises(TimeoutError):
        wait(lambda _: dict(status="running"), 0.005, 0.001)


def test_jtl(tmp_path):
    path = tmp_path / "run.jtl"
    path.write_text("elapsed,label,success\n1,item,true\n401,item,false\n")
    tool = S / "jmeter-performance-testing/scripts/jtl_gate.py"
    args = [path, "--max-p95", "400", "--max-error", "0", "--baseline", path]
    stats = json.loads(run(tool, *args, rc=1))
    assert stats["p95"] == 401 and stats["error_rate"] == 0.5
    path.write_text("elapsed,label,success\n1,item,true\n")
    assert json.loads(run(tool, *args))["passed"]


def test_ai():
    src = S / "qa-ai-llm-testing/examples/eval.json"
    tool = S / "qa-ai-llm-testing/scripts/evaluate.py"
    out = json.loads(run(tool, src, "--min-pass", "0.5", "--baseline", src))
    assert out["current"]["unsupported_rate"] == 0.5 and not any(out["delta"].values())
    run(tool, src, "--min-pass", "1", rc=1)


def test_observability():
    check = module("qa-observability-testing/scripts/correlate.py").correlate
    x = json.loads((S / "qa-observability-testing/examples/trace.json").read_text())
    assert check(x)["passed"]
    assert check(dict(x, spans=[]))["gaps"] == {"OBS-1": ["span"]}


def test_browser_matrix():
    matrix = module("qa-compatibility-accessibility-i18n/scripts/matrix.py")
    assert len(matrix.projects(["zh-CN", "ar", "ar"])) == 12


def test_coverage():
    check = module("qa-unit-testing/scripts/coverage_gate.py").evaluate
    report = dict(
        files={
            "price": dict(
                summary=dict(
                    num_statements=5,
                    covered_lines=5,
                    num_branches=2,
                    covered_branches=1,
                ),
                missing_lines=[],
                missing_branches=[[1, 3]],
            )
        }
    )
    assert not check(report, ["price"], 100, 80)["price"]["passed"]


def test_exported_windows():
    check = module("qa-production-inspection/scripts/compare_window.py").compare
    data = json.loads(
        (S / "qa-production-inspection/examples/windows.json").read_text()
    )
    assert check(data)["passed"]
    data["candidate"]["errors"] = 100
    assert not check(data)["passed"]
    data["candidate"]["requests"] = 0
    with pytest.raises(ValueError):
        check(data)


def test_check_to_gate(tmp_path):
    f = start(tmp_path, fixture("mq"))
    report = tmp_path / "ledger-result.json"
    report.write_text(
        run(
            S / "qa-message-queue-testing/scripts/check_messages.py",
            S / "qa-message-queue-testing/examples/ledger.json",
        )
    )
    batch = tmp_path / "batch.json"
    batch.write_text(
        run(
            EXEC / "scripts/pack_check.py",
            f,
            report,
            "--case-id",
            "A",
            "--build",
            "1.0",
        )
    )
    run(IMPORT, f, batch, "--executor", "mq", "--run-id", f.name, "--build", "1.0")
    assert gate(f, 0)["summary"]["by_executor"]["mq"] == {"Pass": 1}


def test_xml_totals(tmp_path):
    f = start(tmp_path, fixture())
    xml = tmp_path / "r.xml"
    xml.write_text('<testsuite tests="2" errors="1"><testcase name="A"/></testsuite>')
    ingest(f, xml, rc=1)
    assert not (f / "results.jsonl").read_text()
