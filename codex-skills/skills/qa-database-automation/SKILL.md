---
name: qa-database-automation
description: "对比迁移、同步、ETL 或订单处理前后的只读数据库快照，核对行数、金额、状态和缺失键。Use for SQL reconciliation."
metadata:
  version: "6.0.0"
---

# 数据库自动对账

确定权威数据源、时间水位、主键、过滤规则、币种与金额最小单位。对齐快照后执行，避免把同步延迟误判为丢数。

## 执行

脚本仅以只读模式打开两个本地 SQLite 快照，适合小型脱敏样本。用相邻 qa-test-data-factory 用相同 seed 生成两个独立目录即可验证通过路径。

```bash
python scripts/reconcile.py "$LEFT/orders.db" "$RIGHT/orders.db" --table orders --key id --amount cents --status status
```

## 验收与交付

左侧为预期。missing 是右侧缺失数，extra 是新增数。逐键比对可发现总额相等但错配的情况。空表、重复键与非整数金额要求先修复输入。其他引擎先用项目只读导出适配快照。

记录构建、用例编号、脱敏证据和结论。执行归属为 database。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
