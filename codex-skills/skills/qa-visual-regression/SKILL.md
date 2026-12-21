---
name: qa-visual-regression
description: "对关键页面建立 Playwright 截图基线，比较像素差异，验证跨浏览器布局和键盘交互。Use for visual regression and screenshot diffs."
metadata:
  version: "6.0.0"
---

# 视觉回归与截图差异

先明确批准的浏览器、字体、系统、视口、语言和页面状态。动态时间等无业务意义区域可遮罩，金额、按钮与核心提示需要保留。

## 执行

将 templates/web 完整复制到独立项目，在副本内运行 npm install 和 npx playwright install。模板用拦截的离线订单页。首次执行 npx playwright test --update-snapshots=all --workers=1 并人工审图后保存基线。以下命令在副本内执行。

```bash
npx playwright test --update-snapshots=none --workers=1
```

## 验收与交付

按引擎独立保存截图。差异要同时检查 expected、actual、diff 和交互结果。禁止在回归作业中自动更新基线。不同浏览器或专项导入 JUnit 时按项目和测试分开运行，保留独立结果文件和用例映射。

记录构建、用例编号、脱敏证据和结论。执行归属为 visual 或 accessibility。按 [专项结果约定](../qa-test-execution/references/specialists.md) 回传。样例成功只证明工具可用。
