---
name: qa-contract-testing
description: "核对消费者约定、提供方实际响应、消息字段及跨版本兼容性。Use for consumer contract testing and JSON Schema verification."
metadata:
  version: "6.0.0"
---

# 服务契约兼容验证

消费者定义交互 ID、操作、状态和最小响应约束。提供方独立执行，按版本保存脱敏响应。对同一交互在每个候选版本逐一核验。

## 执行

安装 jsonschema。示例按 Draft 2020-12 验证两个版本。使用消息时将 operation 写成主题与动作，status 约定为消费结果。

```bash
python scripts/verify.py examples/consumer.json examples/provider.json
```

## 验收与交付

先确认预期的提供方版本都已采样。新增可选字段应按契约规则处理。删除消费者需要的字段、类型改变或状态不符应失败。例子是离线验证；已有 Pact 项目继续在提供方 CI 运行 verifier 并保留交互证据。

记录构建、用例编号、脱敏证据和结论。执行归属为 contract。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
