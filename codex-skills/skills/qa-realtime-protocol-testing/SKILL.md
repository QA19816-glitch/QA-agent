---
name: qa-realtime-protocol-testing
description: "测试 WebSocket、SSE 和 gRPC 流的连接、重连游标、消息有序性、重复处理与终止状态。Use for streaming protocol checks."
metadata:
  version: "6.0.0"
---

# 实时与流式协议测试

先确认协议、事件序号、恢复游标、保活时限和预期终止语义。按连接导出收到的事件，将业务真正处理的序号独立保存。

## 执行

用 pytest、websockets 15+ 与 grpcio 运行 `python -m pytest -q examples/test_loopback.py`，测试只绑定本机回环。再按 examples/stream.json 核验有限流记录。

```bash
python scripts/check_stream.py examples/stream.json
```

## 验收与交付

对 WebSocket 核对关闭码，SSE 检查 Last-Event-ID，gRPC 核对最终状态。当前模板约定按最后序号恢复，允许重复到达但禁止重复业务效果。无限流需先定义观察窗口。

记录构建、用例编号、脱敏证据和结论。执行归属为 realtime。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
