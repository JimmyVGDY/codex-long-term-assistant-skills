# Desktop V8 工程指南

从需求开始。普通开发只读相关代码、调用方和测试。需要接管、评估架构或调查回归时，再选择下面的工具。它们供 Desktop 助手内部管理与验证使用。基础安装仍提供十个 Skill，增强能力需要匹配的插件缓存、账户运行时和 Hook。

## 模型选择

增强安装首次为新任务选择 `desktop-catalog-v3`。项目指定的策略和已存在的任务各自保留原摘要。主会话模型由用户选择。根任务预算、账户模型清单和子 Agent 精确可用组合共同限制派发。

| 工作 | 候选 |
| --- | --- |
| 定位、机械处理 | GPT-6 Luna low |
| 结构化提取 | GPT-6 Luna high |
| 普通工作或信息不足 | GPT-6.2 Sol medium |
| 复杂实现 | GPT-6.2 Sol high |
| 图像与界面理解 | GPT-6.1 Terra medium |
| 跨域裁决、复杂工程 | GPT-6.3 Astra medium、high |

目录共八个型号，每个登记 low、medium、high。GPT-6.2 Astra、GPT-6.1 Sol 和 GPT-6 Sol、Astra 仍可按可用性选取。自动派发不使用 xhigh、max、ultra 或 persistent。规划单位不代表实际费用。型号可见、工具接受、账本结算和任务质量分别核实。

可在请求首行写 `task_kind=visual`、`task_kind=complex_engineering`、`task_kind=complex_implementation` 或 `task_kind=structured_extraction`。明确指定组合使用 `model=gpt-6.3-astra reasoning_effort=medium`。组合被排除或预算不足时保留请求并说明原因，不能静默替换。缺少原生证据时可按[模型策略](MODEL_ROUTING_AND_COST_POLICY.md)授权单次尝试。新版本不可用时，先预览后为未来任务切回已验证策略。更换读取器前检查活动和历史账本的可读性。

## 选择检查范围

在源码根目录使用下列内部入口。示例中的路径均指经过授权的本地输入。输出报告存放在目标仓库之外。

~~~text
python scripts/cp-runtime.py project-inspect --repo-path <repo> --mode quick
python scripts/cp-runtime.py project-inspect --repo-path <repo> --mode standard --deferred-id ISSUE-7
python scripts/cp-runtime.py project-inspect --repo-path <repo> --mode deep
~~~

快速模式只检查 Git 清单与标记。标准模式最多读 250 个源码文件、4 MiB。深度模式最多读 1600 个文件、24 MiB，并查看最近 30 次提交与入口文档变化。超限、动态导入、外部消费者和未解析别名保留未知。相同文件、迁移版本重复、环境变量差异、JS/TS 静态依赖环和渲染层引入服务端模块均为复核线索。不能凭行数定风险或删除疑似未使用的实现。暂缓编号来自调用方，分析结果无写入权限。

## 缺陷对照

在隔离环境运行相同的聚焦测试和正常对照，保留两份 UTF-8 JUnit XML。先在旧版修复前记录预期断言失败，再在相同仓库的修复版本核验。测试脚本保持不变。下列命令中的路径和用例名应按实际替换。

~~~text
python scripts/cp-runtime.py fix-observation --repo <repo> --profile <profile> --task fix-1 --test-file <test> --report <old.xml> --case Cart::total --control Cart::empty --marker WRONG_SUM
python scripts/cp-runtime.py fix-observation --repo <repo> --profile <profile> --task fix-1 --test-file <test> --report <new.xml> --case Cart::total --control Cart::empty --marker WRONG_SUM --before <before.json> --artifact <artifact>
~~~

将第一条命令的 JSON 原样保存到外部 `before.json`。核对报告来自对应命令与环境。检查器读取最多 2 MiB 的报告和测试文件，制品上限 64 MiB。摘要只用于内容比对，不能证明报告真实来源、制品已部署或功能已生效。无法安全复现时保留限制和其他证据。

## 恢复与经验

`resume` 在存在可比基线时报告提交增减、变更路径数、工作区改动和有界文件样例。有路径交集的显式证据优先重验。缺少交集不会恢复过期结论。旧基线含未提交内容或历史分叉时只提供部分解释。持续工作、中断和重试沿用同一任务预算，先对账再继续。

经审核的项目知识可通过 `knowledge-candidate --card <card.json>` 附加六个字段。类别可选 pattern、decision、incident、regression 或 static-check。提供适用条件、限制、摘要和已晋升的项目投影。卡片只生成待审候选，跨项目验证、敏感内容审核和实施授权各自独立。

~~~json
{"symptom":"分页重复","cause":"排序键不唯一","guard":"增加稳定次序","counterexample":"唯一序号已排序","verification":"同时间戳跨页检验","expires_when":"分页协议改变"}
~~~

体验对照通过 `scripts/ux-benchmark.py` 导入同一场景和环境的结构化观察。分别统计首次响应、Skill 数量、重复读取量、重试、重复确认、工具次数及返工。缺失值保持未知，不能从退出码推断业务效果。

## V8.0.1 精确试用和自动对账

两行作为同一条消息发送。第一行末尾单个反斜杠形成的 Markdown 硬换行也可识别。引用、重复选择、冲突或否定表达不能代替本人指令。

~~~text
model=gpt-6.3-astra reasoning_effort=medium
试用所选精确档位一次
~~~

若宿主没有声明子任务精确组合，可将已绑定父会话中近期的内置 `list_agent_models` 调用及其同回合返回与完整账户清单取交集。在已批准的组合中按预算试派，覆盖等级仍为部分。清单不能代替用户授权或增加额度。格式未知或证据不足时沿用保守路径。派发参数不能证明服务端实际模型身份。

创建回执存在但缺失结束通知时，父会话可在下一次工具调用或停止时核对。Desktop 的本地索引只提供候选文件位置。核对原账本、父会话、角色、仓库、预占时间与原生转录中的唯一回合。索引不可用或证据歧义时保留在途状态并继续对账，不重复派发。只有结束证据而无明确结果时，账本结果仍为 `UNKNOWN`，业务结果须独立验证。

## V8.0.2 等待子任务时的父工具调用

子任务未结束时保留预占。Windows 父会话可以继续调用工具。存在多项待处理记录时，Hook 在锁内轮转检查，核对结束证据后只结算一次。
