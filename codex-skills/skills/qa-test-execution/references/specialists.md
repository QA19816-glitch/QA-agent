# 专项执行和结果回传

在 qa-test-execution 目录执行。用例源的 version 写本次构建编号。每批次只对应一个构建和环境。保留原始 case_id，一次运行一个终态。

| executor | 执行入口 |
| --- | --- |
| unit / integration / contract | qa-unit-testing / qa-integration-testing / qa-contract-testing |
| database / mq / realtime | qa-database-automation / qa-message-queue-testing / qa-realtime-protocol-testing |
| mobile | qa-ios-automation 或 android-emulator-qa |
| visual / accessibility | qa-visual-regression 与 qa-compatibility-accessibility-i18n |
| performance / ai / observability | jmeter-performance-testing 或 api-testing 的 k6、qa-ai-llm-testing、qa-observability-testing |

1. 先核对构建、环境、依赖与授权。缺少执行器或数据时记 Blocked。生产变更、支付、压测、设备状态变更遵守各专项审批要求。不得把手工用例改成 auto 以绕过确认。
2. 运行 `python3 scripts/qa_run_state.py pending "$RUN" --only-auto --executor unit`。这只筛选队列。用相应工具运行，分开保存每批脱敏报告，不复用旧文件。
3. 检查结果来源、构建和环境与 manifest.json 一致。JUnit 的 name 默认必须等于 case_id，也可传 --map，优先按 classname::name 映射。XML 本身未必记录构建，必须由 CI 从同一作业提供 run ID 和构建号。仅导入受信任、已脱敏、不会被覆盖的报告。
4. 执行 `python3 scripts/import_results.py "$RUN" "$REPORT" --executor unit --run-id "$RUN_ID" --build "$BUILD"`。支持 JUnit XML 和以下 JSON。JUnit error 保守记作 Blocked，failure 记作 Fail。外部报告路径和摘要用于校验，原文件须保留。导入只处理 auto 用例，人工和审批项走原记录流程。
5. 用 summary 复核分项结果。用 validate_execution.py 核对完整性，再用 qa-ci-cd-testing 判断门禁。完全相同文件可重复导入。冲突或重试须用 init --new-run，保留首轮报告。写入端面向本地 macOS / Linux 文件系统。

```json
{"run_id":"替换为批次编号","build":"build-42","executor":"database","results":[{"case_id":"DB-01","status":"Pass","actual":"两侧各 12 项，金额一致","duration_seconds":0.2}]}
```

Pass、Fail 需要 actual，Blocked、Skipped 需要 reason。只有外部任务的实测结果才能生成报告。脚本退出异常、空样本或依赖缺失均不得记为通过。

## 单项脚本回传

当数据库、契约、消息、流协议、JTL、AI 或链路检查与一个用例严格对应时，先核对脚本退出码和结果中的 passed。输出丢失或异常终止时标记阻塞，禁止生成通过结果。将同批次原始文件留存在受控证据目录。以下命令用新文件名，勿覆盖已导入证据。

```bash
python scripts/pack_check.py "$RUN" "$CHECK_JSON" --case-id "$CASE" --build "$BUILD" > "$REPORT_JSON"
python scripts/import_results.py "$RUN" "$REPORT_JSON" --executor mq --run-id "$RUN_ID" --build "$BUILD"
```

将 mq 替换为实际执行类型。脚本只归档汇总和原始结果摘要，不推断业务用例与报告的归属。汇总文件经导入后会核验内容是否变化。
