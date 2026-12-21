---
name: qa-ios-automation
description: "在 Xcode 和 iOS Simulator 中运行 XCUITest，验证启动、导航和前后台恢复。Use for iOS simulator UI automation."
metadata:
  version: "6.0.0"
---

# iOS 原生自动化

确认测试用 Xcode、目标系统、专用模拟器、工作区、共享方案和 UI Test target。按应用的 accessibilityIdentifier 调整 examples/LaunchTests.swift，再加入测试 target。

## 执行

使用 xcrun simctl list devices booted 确认专用设备已启动，目标输出路径必须尚不存在。脚本只运行指定模拟器的既有 scheme，不启动或重置其他设备。

```bash
bash scripts/ios_smoke.sh App.xcworkspace AppUITests "$UDID" output.xcresult
```

## 验收与交付

用 Xcode 打开 xcresult 核对实际测试数、断言、截图及失败记录。没有 Xcode、设备或执行了零用例应记 Blocked。相机、推送和生物识别需另做真机验证。

记录构建、用例编号、脱敏证据和结论。执行归属为 mobile。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
