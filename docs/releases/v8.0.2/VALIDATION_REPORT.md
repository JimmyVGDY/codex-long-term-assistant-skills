# V8.0.2 验证报告

[V8.0.2 正式版](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.2)已于 2026-12-16 08:21:31 UTC 公开，标签指向 [a37298ca7251](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/a37298ca7251afc9aafe52220e3073afc621ca10)。

[PR #37](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/pull/37) · [CI](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49726716357) · [master](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738447863) · [Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317)

## 标签构建

| 系统 | 解释器 | 主包通过 / 跳过 | 运行时通过 / 跳过 |
| --- | --- | ---: | ---: |
| Ubuntu | [Python 3.11.18](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654691) | 1439 / 46 | 260 / 6 |
| Ubuntu | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654604) | 1439 / 46 | 260 / 6 |
| Windows | [Python 3.11.9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654567) | 1482 / 3 | 266 / 0 |
| Windows | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654632) | 1483 / 2 | 266 / 0 |

| ZIP | SHA-256 |
| --- | --- |
| [Codex-Skills-V8.0.2-zh-CN.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.2/Codex-Skills-V8.0.2-zh-CN.zip) | `c41b0c70888d41b9defe07386e8270cc418fd5a91e02f839ff5947e6c69785cc` |
| [Codex-Skills-V8.0.2-en.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.2/Codex-Skills-V8.0.2-en.zip) | `e8c1f4e9d8b417018fdf86a407fd819758de26cc9d7561b780f3c55e959a505c` |

## Windows 回归

V8.0.1 在子任务运行时拒绝父工具调用，另一个三任务用例复现了时间戳操作不受支持的错误。回归覆盖结束前两次父调用、迟到的结束事件、重复对账，以及第三个任务先完成时的处理顺序。

在 Windows Python 3.12.9 上，回执、原生 Hook、任务范围和预算共 65 项测试通过。上述本地用例使用隔离数据。此前真实派发结果单独记录在 [V8.0.1 验证报告](../v8.0.1/VALIDATION_REPORT.md)。

## 公开下载与安装验证

两个公开 ZIP 分别与 Windows 和 Linux 构建的文件一致。发行工作流对摘要签名，公开前后均独立核验了来源证明。

Windows Desktop 账户从 V8.0.1 升级后，插件已激活。安装校验、诊断和清点均通过。368 个文件对应的三处摘要一致，10 项 Skill、7 个 Reviewer 和 12 项 Hook 注册齐全。账户配置、密钥环、其他 Hook 和 80 份账本的已有内容均保留。

使用隔离会话数据，已安装的 V8.0.1 Hook 复现了子任务运行时父工具被拒的问题。相同数据在正式安装的 V8.0.2 Hook 上通过全部 13 项检查，包含并发回调和第三个子任务先完成。解析器直接识别原始双行 medium 请求，未重放授权。之前的真实任务仍为已结算状态，没有追加扣记。
