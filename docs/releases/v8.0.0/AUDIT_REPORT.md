# V8.0.0 审计报告

[V8.0.0 正式版](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.0)已于 2026-12-15 18:04:56 UTC 公开，标签指向 [8dffcc5443d9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/8dffcc5443d91b19116682e8ab34f9070a341c28)。

[PR #34](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/pull/34) · [CI](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49574728426) · [master](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49592798281) · [Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603)

签名前已比对 Windows 与 Ubuntu 两套构建。发布前后分别按仓库、工作流、标签和完整提交核验两个 ZIP 的签名。六个附件经匿名下载，与审核过的草稿逐字节一致。发布后的记录只更新文档，签名制品保留标签内容。

实施前复审识别旧账本读取器替换风险。新增回归确认，不能以已结束为由允许不兼容的运行时覆盖历史账本读取能力。显式卸载与替换分别处理。保留旧目录原始字节，新目录按摘要登记。

项目体检只产生待核实线索。测试对照只核对给定的 JUnit 证据。经验卡不自动启用。模型配置、宿主能力、派发回执和业务质量独立记录。

实现后两项逻辑只读复审覆盖模型路由、目录、体检和证据对照。采纳覆盖状态建议，将扫描完成与未能证明的依赖边界分开。首次复审未覆盖完整安装与发行，不能代替标签工作流或真实宿主验收。
