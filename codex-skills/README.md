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

## QA v6.0

从仓库根目录安装 [35 项技术测试包](qa-v6.txt)。全量包含 56 个目录。旧版 15 项安装选项继续保留。精简名单决定安装哪些目录，目录内容随仓库更新。升级前备份同名目录和私人配置。

```bash
bash codex-skills/scripts/install.sh --qa-v6
```

参见 [新增专项、依赖和验收步骤](V6.md)。安装脚本只复制技能文件，不启用工作流或自动连接业务环境。

## QA v5.1

To install only the [15 QA entries](qa-v5.1.txt), including the shared `core` directory, run the following command from the repository root. Back up matching folders first. This option leaves every other installed skill untouched. If you already have a separate `agent-browser` entry, keep only one active copy.

```bash
bash codex-skills/scripts/install.sh --qa-v5.1
```

- Design cases and compare prototypes with `qa-test-case-design`. Use `test-case-review` for independent review and `test-case-xlsx-generator` for Excel export. The Excel folder retains the name `qa-test-case-xlsx-senshanshan`.
- Plan with `test-strategy` and `qa-test-estimation`. Use `regression-testing` to choose scope and `qa-test-execution` to run it. For `--scope smoke`, tag the selected cases with `smoke` or `冒烟`.
- Use `api-testing` for API scripts, `playwright-cli` for repeatable browser flows, `agent-browser` for exploration and `pm` for defect submission.
- Assess releases with `release-readiness`, track trends with `qa-quality-metrics` and review incidents with `quality-postmortem`.

### Skill migration

Use the new names in Codex prompts. The article detector resolves old names through `manifest.json` aliases. They are not separate installed commands. The installer leaves old folders untouched. Back up any customizations and move retired folders outside the skills directory if upgrading an existing full installation.

| Previous name | Current entry | Retained guidance |
| --- | --- | --- |
| `qa-test-strategy` | `test-strategy` | [Project plan](skills/test-strategy/references/project-plan.md) and `qa-test-estimation` for effort |
| `qa-api-testing` | `api-testing` | [Protocol checks](skills/api-testing/references/protocol-checklist.md) |
| `qa-release-regression` | `regression-testing` | [UAT and rollback](skills/regression-testing/references/release-uat.md), `qa-test-execution` for runs and `release-readiness` for decisions |
| `qa-web-ui-testing` | `qa-test-execution` | [Web UI checklist](skills/qa-test-execution/references/web-checklist.md) |
| `playwright` | `playwright-cli` | [Wrapper script](skills/playwright-cli/scripts/playwright_cli.sh) and [examples](skills/playwright-cli/references/wrapper.md) |

`playwright-interactive` remains a separate REPL workflow. The optional presentation skill has moved to a private repository. With access, install it into a new folder using the following command.

```bash
gh repo clone QA19816-glitch/dashiai-ppt "${CODEX_HOME:-$HOME/.codex}/skills/dashiai-ppt"
```

### Runtime setup

Use a Git checkout with symlink support. Keep the folders together. Execution and Excel share the design skill's wording and classification rules. The installer only copies skills. It does not install browser binaries, Python packages or private configuration.

For Python workflows, activate an environment with Python 3.9+ and the packages needed for the task. The `qa-python` command in the guides denotes that interpreter. Substitute its `python` command if needed.

```bash
python -m pip install PyYAML jsonschema pytest requests 'openpyxl>=3.1,<4'
```

Install the matching CLI for browser tasks. The tested versions are `agent-browser` 0.45.1 and `@playwright/cli` 0.1.27. Keep deployment settings private.

- For [PM](skills/pm/SKILL.md), set `PM_BASE_URL` and verify the workspace or specify `PM_API_WORKSPACE_ID`. Supply a three-part `requirement_path` per defect or configure `PM_API_REQUIREMENT_PATH` as a JSON array. See the [example](skills/pm/references/api-config.example.env).
- For Zentao, configure `ZENTAO_URL`, `ZENTAO_PRODUCT_ID` and `ZENTAO_PROJECT_ID`.
- For Feishu, configure `FEISHU_DOC_OPS` and `FEISHU_OWNER_OPEN_ID`.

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
