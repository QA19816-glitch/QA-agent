# Codex QA Skills

This folder records the Codex skills exported from a local QA-focused Codex setup.
Share this folder or repository link with another Codex user so they can install the same skill set.

## What Is Included

- QA strategy, test case design, requirement-to-test-point extraction, and traceability skills.
- Web UI, API, mobile, Android emulator, performance, security, compatibility, i18n, data, release, production inspection, and observability QA skills.
- Feishu/Lark document workflow guidance.
- Zentao defect workflow guidance.
- Playwright, PDF, JMeter, and web article extraction helper skills.

See [MANIFEST.md](MANIFEST.md) for the full list.

## QA v5.1

To install only the [15 QA entries](qa-v5.1.txt), including the shared `core` directory, run the following command from the repository root. Back up matching folders first. This option leaves every other installed skill untouched. If you already have a separate `agent-browser` entry, keep only one active copy.

```bash
bash codex-skills/scripts/install.sh --qa-v5.1
```

- Design cases and compare prototypes with `qa-test-case-design`. Use `test-case-review` for independent review and `test-case-xlsx-generator` for Excel export. The Excel folder retains the name `qa-test-case-xlsx-senshanshan`.
- Plan with `test-strategy` and `qa-test-estimation`. Use `regression-testing` to choose scope and `qa-test-execution` to run it. For `--scope smoke`, tag the selected cases with `smoke` or `冒烟`.
- Use `api-testing` for API scripts, `playwright-cli` for repeatable browser flows, `agent-browser` for exploration and `pm` for defect submission.
- Assess releases with `release-readiness`, track trends with `qa-quality-metrics` and review incidents with `quality-postmortem`.

### Runtime setup

Use a Git checkout with symlink support. Keep the folders together. Execution and Excel share the design skill's wording and classification rules. The installer only copies skills. It does not install browser binaries, Python packages or private configuration.

For Python workflows, activate an environment with Python 3.9+ and the packages needed for the task. The `qa-python` command in the guides denotes that interpreter. Substitute its `python` command if needed.

```bash
python -m pip install PyYAML jsonschema pytest requests 'openpyxl>=3.1,<4'
```

Install the matching CLI for browser tasks. The tested versions are `agent-browser` 0.45.1 and `@playwright/cli` 0.1.27. Set `PM_BASE_URL` privately before using PM, and configure `FEISHU_DOC_OPS` and `FEISHU_OWNER_OPEN_ID` locally for Feishu integration. No machine-specific paths or browser profiles are needed in Git.

### Sources

Local adaptations use [fishzjp/qa-skills](https://github.com/fishzjp/qa-skills/tree/9651c12c9757300d3a2845e2acd17c2fa2e17fb4), [petrkindlmann/qa-skills](https://github.com/petrkindlmann/qa-skills/tree/5087a3461d49da76b1e794d9b0bfbd23f38dc75b), [Kokxi/qa-test-skills](https://github.com/Kokxi/qa-test-skills/tree/573a0de222a6e1dfbee29e5fe989d2cf00c7b295), [Microsoft Playwright CLI](https://github.com/microsoft/playwright-cli/tree/d699ce8a1bab86b75e25caf3c465b821b1ca24a1) and [Vercel agent-browser](https://github.com/vercel-labs/agent-browser/tree/v0.45.1). The manual design resources incorporate [Saleem's checklists](https://github.com/saleem-daqa/qa-test-case-generation/tree/4b799d32bda75e8f314811823bd4884369c27d17). Excel export uses [Senshanshan's workbook skill](https://github.com/senshanshan/codex-qa-test-case-xlsx-skill/tree/1f6c6fa679b6c326b0fad9209941076073307448).

## Install the full bundle

From the repository root:

```bash
bash codex-skills/scripts/install.sh
```

By default this copies the bundled skills into:

```bash
~/.codex/skills
```

To install into another Codex home:

```bash
CODEX_HOME=/path/to/.codex bash codex-skills/scripts/install.sh
```

## Notes

- Credentials are not included. Feishu/Lark, Zentao, browser sessions, and project-specific helper scripts must be configured locally by each user.
- Existing skills with the same folder names are replaced during installation.
- System skills under `~/.codex/skills/.system` are intentionally not exported.
- These skills are plain text workflows and helper scripts. Review them before installing in a shared or production environment.
