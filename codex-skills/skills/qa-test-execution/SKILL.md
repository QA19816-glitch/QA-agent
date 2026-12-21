---
name: qa-test-execution
description: "实际运行冒烟测试、回归测试或已有用例，生成并执行用例，记录运行结果、复核失败、按需提 BUG 并交付执行报告。Execute or resume QA runs and import specialist JUnit/JSON evidence. 仅编写用例、列出回归范围或讨论能否上线时无需启动执行。 支持可见浏览器中的 Web UI、表单、导航、响应式布局和探索测试。"
---

# QA Test Design And Execution

## QA v6

按 [专项执行与结果回传](references/specialists.md) 选择 15 类执行器，筛选自动队列、导入外部 JUnit 或 JSON 结果，按构建汇总。初始化只创建计划，不能据此报告已执行。


For Web UI validation, use the [browser checklist](references/web-checklist.md) with the [execution rules](references/web-execution.md). Redact identifying account data and private evidence before sharing.

Act as the unified QA entry point. Preserve `qa-test-case-design` as the independent design specialist and invoke it when cases must be generated or repaired; never duplicate its design rules in this skill.

## Local configuration

单纯询问哪些用例需要回归时，交给 `regression-testing`。需要运行冒烟、回归或记录测试结果时，由本技能执行。仅评估发布准入时交给 `release-readiness`。执行与设计共用 `scripts/qa_expectation.py`，维护源在相邻的 qa-test-case-design 目录。

Use the installed `qa-python` for Python scripts requiring PyYAML, openpyxl, pytest, requests or jsonschema. The standard run-state scripts also work with system Python 3.9+. Use `test-strategy` for risk planning, `qa-test-estimation` for staffing, `test-case-review` for independent review and `regression-testing` for impact selection when relevant. For release decisions, quality trends and escaped defects consult `release-readiness`, `qa-quality-metrics` and `quality-postmortem` respectively. Preserve source IDs and the PM/Feishu flow below.

## Route The Input

Read [references/design-execution-handoff.md](references/design-execution-handoff.md), then classify input:

- `requirements`: PRD, requirement, story, prototype, API specification, technical note, change list, or defects without execution-ready cases.
- `cases`: stable IDs, explicit preconditions, numbered steps, observable expectations, and priorities already exist.
- `mixed`: requirements and cases both exist.

For Feishu wiki links, resolve the wiki token to its backing docx before reading. Use the helper configured by `FEISHU_DOC_OPS` when available.

## Prepare Cases

### Requirements

1. Invoke `qa-test-case-design` to generate risk-prioritized, traceable, execution-ready cases.
2. Preserve the requested template or use Feishu cards by default. Create one structured handoff matching `assets/case-schema.json`.
3. Validate Feishu cards with the design skill’s `scripts/validate_testcases.py`. For supplied templates, validate the original layout and ID mapping using the design skill’s template rules.
4. Continue automatically into safe execution after validation.

### Existing cases

Validate and normalize them without rewriting valid IDs, steps, expectations, or priorities. Do not invoke case generation when the source is already execution-ready.

### Mixed input

Preserve valid stable IDs. Invoke `qa-test-case-design` only to repair conflicts or add missing coverage; never regenerate the whole suite unnecessarily.

## Classify Safety

Before initialization, classify any unassessed case as blocked and include the missing prerequisite. Never assign auto to manual cases. Assign each case one `safety` value:

- `auto`: safe Web/API or scoped specialist operation in an approved test environment.
- `approval_required`: destructive, production, payment/funds, permission-changing, or irreversible external effect.
- `blocked`: ambiguous expectation, missing environment/account/data, or unsupported executor.

Only run explicitly in-scope cases. For a smoke-only request, map the designated smoke IDs to `tags: ["smoke"]` in the working JSON and initialize with `--scope smoke`. Both smoke and 冒烟 are recognized as exact tags. If the smoke set is unknown, clarify the scope before running. Priority alone does not define membership. For other subsets prepare a separate source containing only selected cases. Check the specialist prerequisites in [v6](references/specialists.md). Automatically execute in-scope `auto` cases. Pause only affected `approval_required` cases. Record `blocked` cases as `Blocked`; never infer their expected results.

## Start Or Resume

Initialize state with the structured handoff:

```bash
python3 scripts/qa_run_state.py init \
  --source cases.json \
  --environment test \
  --input-kind requirements \
  --requirement-source '<source URL or label>' \
  --requirement-fingerprint '<sha256>' \
  --case-document-url '<verified Feishu URL>' \
  --output-root .qa-runs
```

Omit optional requirement or document values for case-first input. Keep a separate versioned source file for each revision. Re-reading a changed source stops the run, including reporting. Restore the original source for the old batch. A matching fingerprint and scope resume the existing run; changed cases create a new run. Use `pending --only-auto` to obtain the safe automatic queue.

## Execute

1. Read [references/execution-rules.md](references/execution-rules.md).
2. Within the selected scope, prioritize smoke/P0 cases unless the user or source specifies another order.
3. Record blocked or skipped cases directly with their reason. For each executable case, mark it `Running`, execute source steps in order, then immediately append one terminal result: `Pass`, `Fail`, `Blocked`, or `Skipped`.
4. For Web, use the visible in-app browser following [Web execution](references/web-execution.md). For reusable scripts, traces or playback consult `playwright-cli`. For explicit exploratory browser sessions consult `agent-browser`. Preserve authentication and use Chinese locale plus Shanghai timezone.
5. For API, use the installed `api-testing` skill and [API execution](references/api-execution.md); verify both transport and business effects and redact secrets.
6. Never simulate unsupported manual execution.

Resume skips terminal cases and reuses generated cases when requirement and case fingerprints match. A rerun uses `init --new-run`; never append a second terminal result to the same run.

## Confirm Failures And File BUGs

Before submitting a BUG, re-read the exact expected result, capture minimal reproducible evidence, reproduce once when safe, and delegate focused duplicate checking plus submission to the PM项目管理平台 skill `pm`.

Use the configured PM API workflow and verified saved-detail response. Determine severity from impact and priority from urgency independently. Persist only verified BUG IDs and URLs. Do not create BUGs for design gaps, `Blocked`, or `Skipped` cases.

## Publish Feishu Deliverables

1. When cases were generated or materially repaired, create a separate Feishu test-case document using `qa-test-case-design` formatting unless the user specified another output. Preserve the requested template.
2. Validate the run with `scripts/validate_execution.py <run-dir>`.
3. Read [references/report-schema.md](references/report-schema.md) and create the Feishu execution report.
4. Put the verified case-document URL in the report and add a report backlink to the case document when supported.
5. Use the configured Feishu recipient (`FEISHU_OWNER_OPEN_ID` or the local default grant) unless the user specifies otherwise. Verify the actual member and permission on each document. Never add unrelated recipients.

Report document creation, linking, and permission results separately. Never claim any external write succeeded without verified API results.

## Safety And Integrity

- Never auto-run destructive, production, payment, bulk-delete, permission-changing, or irreversible cases.
- Never store passwords, tokens, cookies, authorization headers, or personal data in state or evidence.
- Preserve source cases; runtime annotations live only in `.qa-runs/<run-id>/` and Feishu reports.
- A failed BUG or Feishu write must not erase execution results and may be retried without rerunning terminal cases.
