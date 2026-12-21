---
name: qa-test-data-factory
description: "构造可重复、隔离的合成订单数据、固定种子样本和临时数据库，管理测试批次清理。Use for test fixture generation."
metadata:
  version: "6.0.0"
---

# 测试数据工厂

用合成数据代替真实客户信息。按批次创建私有目录，记录种子、条数、字段版本和生命周期。不同并行任务不得共用可写文件。

## 执行

输出一个新目录，含 fixture.json 和 orders.db。相同种子与条数可复现相同业务键和金额。附加 --ephemeral 会在临时目录自检并自动清理。

```bash
python scripts/seed.py "$TMPDIR" --seed 42 --count 20
```

## 验收与交付

持久样本由调用方在测试结束时清理本批目录。不得清空共享目录。根据目标验证增加边界数据，明示每个变体与预期结果。

记录构建、用例编号、脱敏证据和结论。执行归属为 作为测试准备，交给实际执行器。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
