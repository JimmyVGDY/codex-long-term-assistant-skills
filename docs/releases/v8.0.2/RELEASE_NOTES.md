# V8.0.2 发行说明

[V8.0.2 正式版](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.2)已于 2026-12-16 08:21:31 UTC 公开，标签指向 [a37298ca7251](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/a37298ca7251afc9aafe52220e3073afc621ca10)。

- 修复 Windows 子任务尚在执行时父工具被误拦的问题。单条待处理记录只读检查，多条记录在原有锁内轮转。
- 子任务未结束时保留预占，核验结束事件后只结算一次。

[使用指南](../../V8_ENGINEERING.md) · [验证报告](VALIDATION_REPORT.md) · [审计报告](AUDIT_REPORT.md)
