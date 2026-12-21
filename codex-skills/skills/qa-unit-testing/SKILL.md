---
name: qa-unit-testing
description: "为函数和组件编写单元测试、Mock 依赖，检查断言、变更行和分支覆盖率。Use for pytest, unit tests and branch coverage."
metadata:
  version: "6.0.0"
---

# 单元测试与覆盖率

从变更函数定位业务不变量，列出成功、边界、异常和依赖失败路径。对时间、随机数和外部调用使用替身，保留被测逻辑。先断言结果，再检查必要副作用。

## 执行

把 examples 复制到临时工作目录。在副本内执行 `python -m coverage run --branch -m pytest -q --junitxml=unit.xml`，再运行 `python -m coverage json`。使用 coverage 和 pytest。

```bash
python scripts/coverage_gate.py "$DIR/coverage.json" pricing.py --lines 90 --branches 80
```

## 验收与交付

覆盖率阈值为演示值，以项目约定替换。使用报告中的生产文件相对路径。核对 missed_branches，零分支显示 null。即使覆盖率达标，断言失败也必须阻断。

记录构建、用例编号、脱敏证据和结论。执行归属为 unit。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
