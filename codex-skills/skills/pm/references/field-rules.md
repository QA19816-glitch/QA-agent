# PM Field Rules

Read this reference before creating or editing a PM BUG.

## Field Mapping

| PM field | Rule |
| --- | --- |
| `title` | Treat user shorthand as a core fact and rewrite it as `module/object + trigger or state + observable abnormal result`; one leading `【Codex自动化】`; concise; no invented cause/scope, timestamp, run ID, random suffix, or second bracketed scope marker. Preserve wording only when the user explicitly requires an exact title. |
| `requirement_id` | Auto-select only one unique high-confidence match supported by project scope and defect evidence; ask when ambiguous |
| `bug_type` | Infer from evidence; otherwise keep the platform default `code_error` |
| `severity_key` | Select from the impact matrix below; never default mechanically |
| `priority`, `priority_key` | Select from urgency below; keep both values aligned |
| `due_date` | `null` unless explicitly provided |
| `found_environment` | Hard default: if the user did not provide a real environment, always use the exact value `test`; never leave blank or inherit a stale/form default. Preserve an explicitly provided actual environment. |
| `operating_system` | Actual environment evidence only |
| `browser` | Actual environment evidence only |
| `assignee_user_id` | `null` unless explicitly provided |
| `reproduction_steps` | TipTap JSON rich text containing `[步骤]`, `[实际结果]`, and `[预期结果]`; each heading and numbered item must be its own paragraph; embed uploaded image evidence as image nodes below `证据截图` |
| `actual_result` | Never store multiple numbered items here because the PM UI collapses them horizontally. Keep a single observed line, or for multi-item details store `详见上方“复现步骤”中的[实际结果]竖列明细。`; keep the complete details as vertical TipTap paragraphs in `reproduction_steps` |
| `expected_result` | Never store multiple numbered items here because the PM UI collapses them horizontally. Keep a single expected line, or for multi-item details store `详见上方“复现步骤”中的[预期结果]竖列明细。`; keep the complete details as vertical TipTap paragraphs in `reproduction_steps` |
| `reproduction_materials` | Platform-returned material URLs only; image materials must also render inline in `reproduction_steps`, never as download-only evidence |

## Requirement Association

Confirm the workspace and three-part requirement path from evidence. Pass the path in `requirement_path` or configure `PM_API_REQUIREMENT_PATH` privately. Only set `PM_API_REQUIREMENT_ID` alongside its matching path and workspace.

Use these signals together:

- explicit project set, project, requirement name, requirement link, or scope supplied by the user;
- affected function and business module;
- title, minimum reproduction path, actual result, and expected result;
- requirement project, version, module, title, description, and acceptance scope;
- screenshots, logs, test cases, or requirement documents that establish ownership.

Automatically associate a requirement only when one candidate is uniquely supported, its project scope matches, its functional meaning matches the defect, and no other candidate is comparably plausible. Generic words such as `测试`, `优化`, `登录`, or `异常` are never sufficient by themselves.

Stop and ask the user to choose when candidates are tied, cross-project, weakly supported, or cannot be distinguished from the available facts. Never choose the first item, newest item, most recently used item, form default, or superficially most similar title.

Before submission, verify the displayed project set/project/requirement path. After submission, re-read the saved detail and confirm the persisted requirement is identical. Repair and re-check any missing or mismatched value; otherwise report the submission as incomplete.

### Found environment hard rule

If no actual environment is stated in the defect evidence, set `found_environment` to the exact value `test` unconditionally. Do not ask a follow-up question merely because the environment is unspecified, and do not rely on whatever value the form happens to show. Before reporting success, re-read the saved BUG and verify the persisted value is `test` (unless the user explicitly supplied another environment).

## Severity

Severity measures impact, not scheduling.

| Key | Label | Use when |
| --- | --- | --- |
| `p0` | 致命 | Core service is unavailable; serious data destruction; major security, money, or compliance risk; broad impact with no viable workaround |
| `p1` | 严重 | A core business flow is blocked; key functionality is broadly unavailable; many users or a key business goal are affected; no effective workaround |
| `p2` | 一般 | A non-core or local function is wrong or impaired; scope is limited; an acceptable workaround exists |
| `p3` | 轻微 | Copy, styling, minor interaction, or a rare edge case is affected without changing the main result or blocking the core flow |

Before selecting a level, assess affected users/data, core-flow blockage, data/money/security risk, frequency, and workaround availability. Ask the user if these facts remain insufficient.

## Priority

Priority measures repair urgency and is independent of severity.

| Key | Label | Use when |
| --- | --- | --- |
| `urgent` | 紧急 | Release blocking, active core incident, security/data/money risk, or immediate containment is required |
| `high` | 高 | Current-iteration core goal or important business flow is materially affected, or a high-frequency user problem needs priority repair |
| `medium` | 中 | Ordinary limited-impact defect with a workaround; normal iteration scheduling is acceptable |
| `low` | 低 | Minor experience issue, rare edge case, or optimization suitable for later backlog |

Do not mechanically bind the two dimensions. Valid combinations can include `p0 / high` for rare but destructive risk and `p3 / high` for a high-frequency minor experience defect.

## Reproduction Template

```text
[步骤]
1. <minimum deterministic step>
2. <trigger>

[实际结果]
1. <observed result>

[预期结果]
1. <expected behavior>
```

Serialize this template as TipTap JSON. Every heading and numbered item must be
an independent paragraph. The PM detail page collapses plain-text line breaks in
the independent result fields. Therefore, never put multiple numbered items in
`actual_result` or `expected_result`; for multi-item sections, use one reference
sentence there and keep the complete vertical detail only in `reproduction_steps`.

When a screenshot is available, upload it only after selecting the requirement,
then embed the platform-returned image URL below a `证据截图` heading in the
reproduction rich text. Verify on the saved detail page that the image renders
inline with non-zero dimensions. Do not add a separate visible filename or
caption.
