---
name: qa-integration-testing
description: "验证组件、服务与真实存储的交互、事务提交、回滚、幂等及多层集成。Use for integration tests with real dependencies."
metadata:
  version: "6.0.0"
---

# 服务集成测试

先画出被测服务、事务边界与外部依赖。对每个场景写入独立标识，核对接口结果和持久化效果。不要连接共享生产数据库。

## 执行

内置 pytest 示例用临时 SQLite 文件，验证正常提交、唯一键冲突后的回滚和库存下限。需要验证引擎差异时，按目标项目已有 Testcontainers 或隔离实例运行相同断言，记录引擎、迁移版本和清理结果。

```bash
python -m pytest -q examples/test_orders.py --junitxml=integration.xml
```

## 验收与交付

对多个服务分别记录关联 ID 和最终状态收敛时间。SQLite 结果不能证明其他数据库的锁、隔离级别或分布式事务正确。

记录构建、用例编号、脱敏证据和结论。执行归属为 integration。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
