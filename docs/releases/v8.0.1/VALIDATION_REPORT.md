# V8.0.1 验证报告

[V8.0.1 正式版](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.1)已于 2026-12-16 05:13:04 UTC 公开，标签指向 [15be23096fca](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/15be23096fcada671ab214dd0245946b77417687)。

[PR #36](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/pull/36) · [CI](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49700653299) · [master](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713077134) · [Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071)

## 标签构建

| 系统 | 解释器 | 主包通过 / 跳过 | 运行时通过 / 跳过 |
| --- | --- | ---: | ---: |
| Ubuntu | [Python 3.11.18](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138843512) | 1437 / 46 | 260 / 6 |
| Ubuntu | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138842183) | 1437 / 46 | 260 / 6 |
| Windows | [Python 3.11.9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138842176) | 1480 / 3 | 266 / 0 |
| Windows | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138842201) | 1481 / 2 | 266 / 0 |

| ZIP | SHA-256 |
| --- | --- |
| [Codex-Skills-V8.0.1-zh-CN.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.1/Codex-Skills-V8.0.1-zh-CN.zip) | `387b38d37e8afc3a0f6f9315953a933788228a8800bddec1f1f8b6f806011408` |
| [Codex-Skills-V8.0.1-en.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.1/Codex-Skills-V8.0.1-en.zip) | `1084769c37d6bcca9dd71906b8ab7301934a032b518a0d4a43474694a5d5449e` |

## Windows Desktop 实测

公开下载的六个附件均与草稿一致，两个 ZIP 的来源证明均匹配签署工作流、标签和提交。安装后插件已激活，读回 10 项 Skill、7 个 Reviewer 和 12 项 Hook 注册。账户设置、密钥环和 80 份旧账本的已有内容均保留。

已安装解析器直接识别原始 GPT-6.3 Astra medium 单次试用消息，未重放授权。另派 GPT-6.3 Astra low 子任务读取安装版本、计算解析模块摘要并检查结束模块，返回结果与独立计算一致。Desktop 记录的档位匹配，单次任务完成并自动结算，重复检查未重复扣记。宿主没有提供明确结果，账本保留 UNKNOWN。

子任务运行期间，Windows 父工具曾被误拦两次。临时文件实验确认时间戳接口不支持禁止跟随链接的参数，见 [V8.0.2 修复](../v8.0.2/RELEASE_NOTES.md)。

## 修复前对照

V8.0.0 下，带反斜杠的两行原生消息未匹配。已有创建回执但无子任务关联文件时，对账仍返回等待。三个自动化用例在修复前失败，覆盖硬换行、父会话停止与子任务晚到。修复后使用相同输入复核。

## 验证边界

分别检查原始消息解析、当前回合绑定、权限和预算、创建回执、结束事件与任务结果。拒绝伪造的模型清单、重复输入、错误父会话和不匹配的结束事件。故障注入只证明本地分支。安装与真实子任务需在目标账户另验。

正式版本的构建证据由标签工作流生成。

首轮 Windows 任务暴露了短路径与规范路径的匹配问题。本机使用实际短路径复现失败。修复后先核实目录实体，再用长路径安全的文件操作读取子任务关联、待处理记录和回合选择。
