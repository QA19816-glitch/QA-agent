"""Render an offline Markdown dashboard, one row per batch in supplied order."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "qa-test-execution/scripts")
)
from qa_run_state import build_summary, latest_events, load_events, read_json


def cell(x):
    return str(x).replace("|", "/").replace("\n", " ").replace("<", "&lt;")


def report(folders, defects=None):
    lines = [
        "# QA 执行趋势",
        "",
        "| 构建 | 环境 | 范围 | 批次 | 总数 | 通过 | 失败 | 阻塞 | 跳过 | 待完成 | 执行通过率 | 关联缺陷 |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    seen = set()
    for folder in folders:
        m = read_json(folder / "manifest.json")
        s = build_summary(folder)
        if s["run_id"] in seen:
            raise ValueError("duplicate batch")
        seen.add(s["run_id"])
        bugs = {
            v["bug_id"]
            for v in latest_events(load_events(folder)).values()
            if v.get("bug_id")
        }
        rate = "—" if s["pass_rate"] is None else str(s["pass_rate"]) + "%"
        values = [
            m["source_version"],
            m["environment"],
            m["scope"],
            s["run_id"],
            s["total"],
            s["Pass"],
            s["Fail"],
            s["Blocked"],
            s["Skipped"],
            s["pending"],
            rate,
            len(bugs),
        ]
        lines.append("| " + " | ".join(map(cell, values)) + " |")
    lines.extend(
        [
            "",
            "执行通过率为通过数除以通过与失败之和。重跑分行展示。只比较相同范围和环境。",
        ]
    )
    if defects is not None:
        ids = [d["id"] for d in defects]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate defect IDs")
        lines.extend(["", "## 输入缺陷分布", ""])
        for key in ("severity", "module", "status"):
            counts = Counter(d[key] for d in defects)
            lines.append(
                "- "
                + key
                + "　"
                + "，".join(f"{cell(k)} {v}" for k, v in sorted(counts.items()))
            )
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", type=Path, nargs="+")
    p.add_argument("--defects", type=Path)
    a = p.parse_args()
    print(report(a.runs, json.loads(a.defects.read_text()) if a.defects else None))
