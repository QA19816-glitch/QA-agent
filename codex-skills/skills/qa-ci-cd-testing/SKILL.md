---
name: qa-ci-cd-testing
description: "为 PR、夜间回归和发布构建配置 GitHub Actions、JUnit 归档与 QA 质量门禁。Use for CI/CD testing and release checks."
metadata:
  version: "6.0.0"
---

# 持续集成与质量门禁

用相邻 qa-test-execution 的批次做输入。确认版本、环境、范围与当前构建一致。按执行结果决定是否阻断，保留原始工件。

## 执行

templates/qa-v6.yml 是本技能仓库的离线回归示例。复制到仓库根 .github/workflows/ 并经维护者审核后才会启用。业务流水线先运行自身测试，保留测试进程退出码，再导入结果和执行下方检查。

```bash
python scripts/gate.py "$RUN" --build "$BUILD" --environment test --scope smoke
```

## 验收与交付

返回 0 表示本范围全过，1 表示有失败，2 表示未完成或证据无效。跳过、阻塞和漏跑均不放行。此处是严格示例，风险豁免与最终发布由 release-readiness 单独审议。

记录构建、用例编号、脱敏证据和结论。执行归属为 由此入口汇总其他专项。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
