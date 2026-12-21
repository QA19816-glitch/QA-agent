---
name: qa-message-queue-testing
description: "验证 Kafka、RabbitMQ 等消息系统的重复投递、分区顺序、幂等消费、死信与最终一致性。Use for MQ checks."
metadata:
  version: "6.0.0"
---

# 消息队列与消费一致性

在隔离主题或队列创建合成事件。先记录生产 ID、业务键和预期顺序，再采集每次投递以及持久化成功后的副作用 ID。只在有顺序保证的键内比较。

## 执行

从同一测试窗口导出 sent、delivered、applied、dead_letters，超时前仍有积压记 Blocked。示例含一条重复投递，业务效果只出现一次。

```bash
python scripts/check_messages.py examples/ledger.json
```

## 验收与交付

核对遗漏、多余、未观测投递、重复副作用、同键顺序和未处理死信。延迟与重试需记录消费时间及水位。此脚本读导出记录，不修改队列或偏移量。

记录构建、用例编号、脱敏证据和结论。执行归属为 mq。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
