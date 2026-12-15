# V8.0.0 验证报告

[V8.0.0 正式版](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.0)已于 2026-12-15 18:04:56 UTC 公开，标签指向 [8dffcc5443d9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/8dffcc5443d91b19116682e8ab34f9070a341c28)。

[PR #34](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/pull/34) · [CI](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49574728426) · [master](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49592798281) · [Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603)

## 标签构建

| 系统 | 解释器 | 主包通过 / 跳过 | 运行时通过 / 跳过 |
| --- | --- | ---: | ---: |
| Ubuntu | [Python 3.11.18](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755438) | 1420 / 45 | 260 / 6 |
| Ubuntu | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755376) | 1420 / 45 | 260 / 6 |
| Windows | [Python 3.11.9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755440) | 1462 / 3 | 266 / 0 |
| Windows | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755528) | 1463 / 2 | 266 / 0 |

四组均无失败。每行代表一个环境，相同用例跨环境重复执行，跳过项单列。

## 公开附件

| 文件 | SHA-256 |
| --- | --- |
| [Codex-Skills-V8.0.0-en.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/Codex-Skills-V8.0.0-en.zip) | `6654182efdb3c6b9182d87652341c4b414777696f2e6cc42b318f5b0fcac8852` |
| [Codex-Skills-V8.0.0-provenance.json](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/Codex-Skills-V8.0.0-provenance.json) | `630df39bb854a98be63a56ef74857fab30a054b6d04dd9bd3b9b43c47815113e` |
| [Codex-Skills-V8.0.0-zh-CN.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/Codex-Skills-V8.0.0-zh-CN.zip) | `d5d85b616a778832f63a665e2d333cc4df48bd14419273eb1223690335d3feac` |
| [SHA256SUMS.txt](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/SHA256SUMS.txt) | `1d25e91555d0e3dd2187006a797363b24f1cdffe2e8b2c40371cf8d104d9795e` |
| [witness-en.json](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/witness-en.json) | `645b36efbd178ac1b6349bdbe0a4b68124ce929f4307ea96e509869cf45f64aa` |
| [witness-zh-CN.json](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/witness-zh-CN.json) | `0f1433d7667e6b83cce66abbf6a1b08e4fc3ea8a6b14770f64d704f2f23d82eb` |

## 开发快照

候选开发阶段在 Windows Python 3.12.9 上运行模型、账本和 Hook 定向套件 75 项，73 项通过、2 项按环境跳过。工程检查和恢复套件运行 36 项，34 项通过、2 项跳过。目录测试覆盖 8 个型号、3 个常规强度与 3 类角色的精确组合。合成测试只证明脚本决策，不证明每个型号的真实账户权限或实际执行。

正式构建和下载结果见上表。

合并候选的定向复核共 117 项，113 项通过、4 项按环境跳过。原工作区的忽略目录曾被旧版语义检查读取。旧版完整测试还遇到 Windows 子进程在恢复空环境变量时丢失临时 Git 配置值的问题。复验隔离了这些由宿主临时注入的设置，未修改用户 Git 配置。

在隔离的 Windows 测试账户目录中，使用 Desktop 自带管理组件安装并验证候选插件。读取器检查匹配，新任务读回 `desktop-catalog-v3`。独立查询当前 Desktop 账户目录时，首次冷启动超时，复查成功，八个型号的 24 个常规强度组合均可映射。该结果不代表已经在新会话中逐项执行真实子任务。

修订候选树在 Windows Python 3.12.9 和 Ubuntu Python 3.12.3 上，两种语言分别双次构建一致，跨系统对应文件字节相同。此次结果绑定开发快照。正式附件以标签签署结果为准。站点修正目录链接后完成严格构建与 57 项文档和发布专项测试。
