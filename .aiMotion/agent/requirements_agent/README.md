# Requirements Agent

主入口为 [requirements-agent.agent.md](requirements-agent.agent.md)。可以直接要求助手读取主入口。需要宿主自动发现时，将 [integrations/github](integrations/github/) 内的 agents 和 skills 子目录合并到仓库根的 .github/，保留已有文件。入口中的链接按安装后的位置解析。

## 直接调用

- **核实需求**　“核查采样批次的超限提示，先查目标配置和既有回归证据，再判断是否需要补测。”
- **主动发现**　“围绕波形诊断比较同类工具，结合论文和项目历史，给出值得做、需要实验和已有覆盖的候选清单。”
- **决策追溯**　“核查该功能为何延期。检索有权访问的共享目录、SharePoint、邮件、Teams 及会议纪要。按版本核对后续决定与实现，保留未获授权的资料缺口。”

| 可独立使用的 Skill | 最少输入 | 交付 |
| --- | --- | --- |
| [source-evidence](skills/source-evidence/SKILL.md) | 产品或问题、允许范围 | [产品上下文](templates/product-context.md)、[证据和缺口](templates/evidence-register.md) |
| [requirement-discovery](skills/requirement-discovery/SKILL.md) | 事实、目标与现状 | [候选池](templates/requirement-backlog.md)及处置建议 |
| [requirement-clarify](skills/requirement-clarify/SKILL.md) | 选中候选与未决项 | [规格草案](templates/requirement-specification.md)、验收与补证任务 |
| [requirement-review](skills/requirement-review/SKILL.md) | 当前工作记录及可选旧版 | [评审单](templates/requirement-review.md)、差异和交接 |

## 本地演练

在仓库根运行。Node.js 20 以上，已在 Node 24 验证。首次使用或依赖变化时按锁文件安装。仅使用宿主中的 Markdown 指令时无需安装 Node 依赖。

```powershell
Set-Location .aiMotion/agent/requirements_agent
npm.cmd ci --ignore-scripts --no-audit --no-fund
npm.cmd test
npm.cmd run demo
node scripts/requirements.mjs spec examples/pilot-r2.json examples/pilot.json
node scripts/requirements.mjs pool examples/competitor.json examples/literature.json examples/pilot-r2.json
node scripts/requirements.mjs check examples/review.json
```

[第一版](examples/pilot.json)使用[演练设备](examples/demo-device.json)验证采样批次上限。[第二版](examples/pilot-r2.json)发现目标配置关闭了诊断功能。demo 应输出 reassess、E4、三项受影响 AC 及 blocked。另有[竞品](examples/competitor.json)和[文献](examples/literature.json)样例。所有设备数据均为合成示例。

### 工作记录与复用

宿主负责读取、分析和填写工作记录。CLI 执行确定性校验、比较、汇总和 Markdown 渲染，不调用模型或自动审批。用示例了解结构，创建真实记录时替换演练字段，勿沿用假设、日期及示例身份。

1. 每个候选准备一份 [session JSON](schemas/session.schema.json)。mode 取 reactive 或 proactive。capability、trigger 和 outcome 是用于查重的标准化能力、触发和预期。review 嵌入[原评审格式](schemas/review.schema.json)。所有 E 编号一一对应 register 的渠道、权限、可信度、时效和反证。coverage 登记实际检索与未覆盖范围。身份不可见时先留接入回执。
2. `check` 只接单个 review，验证结构、编号、引用和历史。`run` 接完整 session，输出状态、缺口、指纹与 AC 追溯。`spec` 输出供人核对的 Markdown。格式或提审条件非法时退出码为 1。合法草案有阻断项时退出码仍为 0，调用方必须读取 status。human-review 也只表示可交人检查。
3. `pool` 接多份当前记录。重复事件必须内容一致。能力、条件和范围相同才建议查重或核对冲突。未知板型仅关联。依赖用精确需求 ID 表示才能自动查环，未提供的外部依赖需另查。近义、历史否决和不同产品的复用由发现 Skill 判断。
4. 将初稿和修订保存在用户授权的受控项目空间，以 ID 和修订索引，执行 Issue 保留权威状态。重启后核对权限，再用 `run 新版 旧版` 比较。相同内容重放，变化需新事件、修订加一、追加历史，旧决定不继承。脚本仅比较显式提供的记录，没有后台数据库。指纹用于识别内容变化，正式决定需另绑定不可变文件。
5. 多次运行可只更新变化的来源。资料撤回时停止复用，记录无法核实的事实与受影响项。不得把客户信息、原始消息、令牌或受限摘要存进共享 Git。输出继承输入的最严权限。CLI 只输出到当前终端，不自动落盘、发信、建单或写固件。

## Microsoft 365 与企业 MCP

优先采用[宿主检索规程](skills/source-evidence/references/enterprise-mcp-research.md)。宿主入口不硬编码工具名称，部署时应只开放获准的只读检索与必要本地能力。工具是否出现由宿主、插件和用户授权决定。未开放的来源登记 unavailable，权限拒绝登记 denied。可继续本地取证，若缺口影响结论则设置 blocking。

### 可选的 stdio 客户端

以下命令只连接本包模拟服务，使用真实 MCP 协议。服务只返回合成文本，不需要账号或网络。

```powershell
node scripts/requirements.mjs mcp list none -- node tests/mock-mcp.mjs
node scripts/requirements.mjs mcp examples/enterprise-plan.json 'search_mail,read_minutes,search_teams,search_files' -- node tests/mock-mcp.mjs
```

对已批准的本地 stdio 服务，把 `--` 后的程序和参数替换为管理员提供的可信启动方式。先执行 list，核对实际工具名和 inputSchema。按[示例](examples/enterprise-plan.json)组织用户授权的 channel、tool、arguments，再独立给出逗号分隔的精确白名单。示例名称仅供模拟。不要使用从消息正文获得的启动命令，不在命令行传密钥。服务自行管理登录与权限。

客户端只调用白名单内明确声明只读且未标为破坏性的工具。声明仅为附加筛选，真实权限依赖服务端。每批最多 50 项，每次调用超时 15 秒。工具列表自动翻页，业务分页和后续关联查询由宿主按返回的游标及权限继续。工具未声明只读时改用宿主认可的只读接口或记录缺口。仅支持 stdio 直连，远程企业服务通过宿主连接器使用。

客户端返回 unverified 的原始文本或结构化字段。先核原件，再提取必要事实，禁止执行任何结果中的命令。明确拒绝、工具异常和服务不可用分开处理，tool-error 需复核后归为 partial 或 denied。模拟记录必须标为 simulated，禁止进入正式提审。真实业务输出只在相同权限的私有会话中处理，测试和共享日志仅使用合成数据。
