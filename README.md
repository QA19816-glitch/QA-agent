# QA-agent 技能仓库

面向 QA 团队，覆盖测试计划、用例设计与评审、接口与 Web 测试、缺陷跟踪和上线评估。

| 目录 | 内容 |
| --- | --- |
| [Codex 技能](./codex-skills/) | [15 项 QA 精简包](./codex-skills/qa-v5.1.txt)、[35 项技术测试包](./codex-skills/V6.md) 和 [56 项完整清单](./codex-skills/MANIFEST.md) |
| [Claude Code 技能](./claude-skills/) | Claude Code 安装说明与测试工具 |

## 安装

从仓库根目录运行。安装会替换目标下的同名目录，请先备份自定义内容。Codex 精简包包含共享规则，建议一起安装。

```bash
# Codex QA v6 技术测试包
bash codex-skills/scripts/install.sh --qa-v6

# 仅需 15 项时改用 v5.1 精简包
bash codex-skills/scripts/install.sh --qa-v5.1

# 如需全部 Codex 技能，改用以下命令
bash codex-skills/scripts/install.sh

# Claude Code
bash claude-skills/scripts/install.sh all
```

升级前请查看 [Codex 旧名称对照表](./codex-skills/README.md#skill-migration) 与 [运行配置](./codex-skills/README.md#runtime-setup)。PM 工作区和需求、禅道地址和项目、飞书身份均由使用者在本地配置。请勿提交个人配置和运行凭据。

演示文稿技能 `dashiai-ppt` 已迁出。获授权的用户可从独立私有仓库安装，详见 [迁移说明](./codex-skills/README.md#skill-migration)。
