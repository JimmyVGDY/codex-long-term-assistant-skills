# 复审目标、预算与运行时隔离

## 一、目标

多 Agent 复审的目标是独立覆盖关键风险，而不是无上限增加 Reviewer：

> 一次发现、统一归因、集中修复、证据复用、定向复核。

主协调 Agent 负责唯一派发、预算、归并和最终裁决；Reviewer 不修改工作区、不维护共享台账、不继续派生 Agent。

## 二、根任务预算

V8 匹配的 Desktop 增强安装对未指定策略的新任务使用 `desktop-catalog-v3`，信息不足时首选 GPT-6.2 Sol/medium。主 Agent 保持用户选择。Reviewer、Worker、Explorer 按根任务绑定的目录、宿主能力和共享预算派发，自动强度仅限 low/medium/high。旧任务和显式项目选择保持原策略。

从根账本读取实际额度、预留和在途调用。STANDARD 与 STRICT 默认并行最多 3 个，各版本 Astra 共用一个并发名额。历史 V3/V4 只解释原任务，见[派发规则](script-first-routing.md)。

## 四、运行时隔离

TOML 的 `sandbox_mode = "read-only"` 只是配置意图。必须分别记录父会话实际沙箱、Agent 类型确认、受控探针和最终隔离等级：

| 等级 | 定义 | 可报告内容 |
|---|---|---|
| `system-readonly` | 父会话只读或受控探针明确被沙箱拒绝，且 Agent 类型已确认 | 系统隔离复审 |
| `logical-readonly` | 父会话可写，Reviewer 依靠指令不写 | 逻辑只读复审 |
| `self-review` | 实施 Agent 自查 | 不能替代独立复审 |
| `unknown` | 证据不足 | 未验证 |

生产、真实数据、权限安全、资金、库存和不可逆迁移默认采用 `system-readonly`。可写父会话且无 sandbox denied 证据时，只能报告 `logical-readonly`。

受控写入探针只允许在一次性临时 Git 仓库中运行；禁止在正式项目、生产目录、账户主目录或真实数据目录测试。
