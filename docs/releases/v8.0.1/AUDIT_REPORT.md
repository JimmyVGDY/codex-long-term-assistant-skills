# V8.0.1 审计报告

[V8.0.1 正式版](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.1)已于 2026-12-16 05:13:04 UTC 公开，标签指向 [15be23096fca](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/15be23096fcada671ab214dd0245946b77417687)。

- 输入规则只处理紧邻一次性试用标记的单个硬换行。用户目标需同时匹配宿主创建事件和新回合，不能直接授权派发。
- 子任务索引仅提供位置提示。只读查询限定父会话、角色和任务名。原生头、账本身份、预占时间、工作区和回合不匹配时保留待对账状态。
- 旧账本与已有终态不可改写。没有明确业务结论时，费用结算与成功判定独立处理。恢复不启动新模型、不清空预算。
- 恢复路径保留兼容读取器、旧安装备份及独立的原生验收步骤。升级后先核对注册、脚本与 Hook，再检查实际任务。
