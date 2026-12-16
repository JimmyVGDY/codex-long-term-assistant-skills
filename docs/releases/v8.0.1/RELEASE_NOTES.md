# V8.0.1 发行说明

[V8.0.1 正式版](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.1)已于 2026-12-16 05:13:04 UTC 公开，标签指向 [15be23096fca](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/15be23096fcada671ab214dd0245946b77417687)。

- 修复两行精确试用指令在首行带 Markdown 硬换行时无法识别的问题。保留原始用户消息，试用仍限定在原回合和原预算内。
- 当子任务已经创建而结束回调缺失时，父会话可在下一次工具调用或停止时自动核对原生记录。完成后只结算一次，无法确认的结果保持未知。
- Desktop 没有提供完整子任务型号声明时，支持结合当前账户清单与已绑定的内置模型查询，按已批准的精确组合试派。不会自动选用额外强度。
- 任务来源可识别与创建事件和新回合相符的 Desktop 用户目标。自动续跑不创建新额度。

[使用指南](../../V8_ENGINEERING.md) · [验证报告](VALIDATION_REPORT.md) · [审计报告](AUDIT_REPORT.md)
