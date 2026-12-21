---
name: core
description: "供其他 QA 技能按需读取的共享方法、规则和脚本依赖，不作为独立任务入口。Shared QA resources only."
license: MIT
metadata:
  version: "0.10.2"
  display-name: "QA 共享知识库"
  publisher: fishzjp/qa-skills
---

# qa-skills 共享知识库（core）

本机的 `api-testing`、`regression-testing`、`test-case-review` 与 `test-strategy` 按需引用本目录。参考文档中的上游扩展名称仅说明其来源，实际调用以本机各技能入口为准。

## 共享文档

| 文件 | 内容 |
|------|------|
| `evidence.md` | 证据分级标准（E0–E4）与状态标注 |
| `risk-model.md` | 风险评级模型（评级强制挂证据） |
| `executability.md` | 用例可执行性硬标准（8 条，一票否决项） |
| `testing-principles.md` | 测试原则 |
| `case-format.md` | 用例编号与格式规范 |
| `coverage.md` | 覆盖评估口径 |
| `schema-extraction.md` | schema.yaml 抽取规则 |
| `clarify-pattern.md` | 澄清检查点模式 |
| `test-type-matrix.md` | 类型决策矩阵（十轴全轴必答） |
| `triage.md` | 失败分流规范（四分类判定树 + G/S 信号 + 反吞没条款，失败 ≥3 条触发） |
| `pipeline-integration.md` | 流水线集成与非交互运行约定（⏸ 检查点降级、产物落盘、退出码语义、CI 触发分层与失败回流） |
| `report-template.md` | 测试报告模板 |
| `methods/*.md` | 设计方法细则（边界 / 数据驱动 / 权限 / 状态机）与执行层造数模式（数据工厂） |
| `scripts/*.py` | Schema 校验器、类型信号扫描器、用例红线检查器、报告机读摘要校验器、探索笔记校验器、Bug 条目校验器、回归清单校验器、基准确定性评分运行器（benchmark_run） |
