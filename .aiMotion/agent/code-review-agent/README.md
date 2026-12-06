# Code Review Agent

End-to-end evidence-first review agent for servo firmware. Creates immutable snapshots, collects Jira evidence, derives functional traceability, assesses requirements/design/impact/tests, dispatches review lanes, and produces technical advice.

## Scripts

| Script | Gate | Description |
|---|---|---|
| `review_env_check.py` | Gate 0 | Offline environment & toolchain verification |
| `create_review_snapshot.py` | Gate 0 | Create before/after snapshots |
| `extract_commit_jira_refs.py` | Gate 1 | Extract commits & Jira keys from range |
| `collect_jira_requirements.py` | Gate 2 | Collect Jira evidence |
| `create_review_evidence.py` | Gate 3 | Generate evidence package |
| `review_scope.py` | Gate 4 | Functional group mapping |
| `validate_review_findings.py` | Gate 5 | Validate findings against schema |
| `validate_cross_references.py` | Gate 5 | Cross-reference validation |
| `validate_specialist_finding.py` | Gate 5 | Specialist finding validation |
| `review_records.py` | Gate 5 | Review records verification |
| `generate_per_commit_review_docx.py` | Gate 6 | Per-commit × per-dimension summary DOCX (A3 landscape) |
| `generate_review_synthesis_docx.py` | Gate 6 | Synthesis DOCX report with overall assessment, severity summary, dimension summary, findings detail, commits, and recommendations |
| `generate_review_agent_quick_start_ppt.py` | — | Quick-start PPT generation |

## DOCX Generation (Gate 6)

Two scripts produce final DOCX output from the review evidence tree.

### Synthesis Report (`generate_review_synthesis_docx.py`)

Reads findings JSONs and facts/git.json from the evidence tree and produces a comprehensive DOCX with:

1. Overall Assessment
2. Review Identity
3. Severity Summary
4. Dimension Summary Table
5. Critical & Major Findings Detail
6. Commits Reviewed
7. Recommendations

```powershell
py .aiMotion\agent\code-review-agent\scripts\generate_review_synthesis_docx.py `
    --evidence-root C:\Workspace\Github\LXM18H-review\review-evidence `
    --output-root  C:\Workspace\Github\LXM18H-review\LXM18H-review-out
```

### Per-Commit Summary Table (`generate_per_commit_review_docx.py`)

Produces an A3-landscape DOCX with per-commit × per-dimension assessment matrix, cross-commit roll-up, critical findings detail, and Jira status roll-up.

## Templates

| Template | Schema |
|---|---|
| `requirements.template.json` | Requirements finding template |
| `design-and-logic.template.json` | Design & Logic finding template |
| `architecture.template.json` | Architecture finding template |
| `standards.template.json` | Standards finding template |
| `tests.template.json` | Tests finding template |
| `safety-routing.template.json` | Safety routing finding template |

Code Review Agent 是 LXM18H 固件常规功能与设计 Review 的统一入口。它从两个明确的
Git 版本开始，完成快照、提交范围、Jira 证据、功能映射、专项 Review、结果校验和技术建议
汇总。原 Code Review Conductor 已合并到本 Agent，不再作为独立的第二阶段执行器。

相关文件：

- [统一 Agent 契约](code-review-agent.agent.md)
- [审核清单与执行规则](references/review-checklist.md)
- [默认审核忽略清单](references/review-ignore.txt)
- [团队安装与发布指南](references/team-onboarding.md)
- [基本使用方法 PPT](references/Code_Review_Agent_Quick_Start_zh-CN.pptx)
- [确定性 Review 规则目录](rules/README.md)
- [Evidence Skill](../../skill/code-review-evidence/SKILL.md)
- [Jira MCP Skill](../../skill/Jira_mcp/SKILL.md)
- [仓库映射](config/repositories.json)
- [Review 输入 Schema](schemas/review-input.schema.json)
- [Review 证据 Schema](schemas/review-evidence.schema.json)
- [Jira MCP 导出 Schema](schemas/jira-source-export.schema.json)
- [功能组—Jira 映射 Schema](schemas/functional-jira-map.schema.json)
- [功能组—Jira 映射 Prompt](../../prompt/review-functional-jira-mapping.prompt.md)
- [Review Findings Schema](schemas/review-findings.schema.json)
- [Review Synthesis Schema](schemas/review-synthesis.schema.json)

## 0. 团队安装与环境体检

发布时必须保留 `.aiMotion` 下的相对目录结构，并把以下内容作为一个版本交付：

- `agent/code-review-agent`；
- `skill/code-review-evidence`；
- `skill/Jira_mcp`；
- `prompt/review-*.prompt.md`。

团队成员拿到工具后，先在仓库根目录运行离线体检：

```powershell
py .aiMotion\agent\code-review-agent\scripts\review_env_check.py `
  --repository LXM18H
```

该命令检查 Python/Git、可选 Jira 工具、Agent/Skill 交付完整性、仓库映射和 Review 输出
目录隔离，不访问 Jira，也不读取或输出 PAT。完整 Jira、PAT、MCP 配置检查使用：

```powershell
py .aiMotion\agent\code-review-agent\scripts\review_env_check.py --repository LXM18H --jira

# 发布负责人或首次安装时再验证固定版本 MCP 包；首次运行可能需要下载依赖
py .aiMotion\agent\code-review-agent\scripts\review_env_check.py --repository LXM18H --deep
```

只有 `verdict: PASS` 才表示所选检查 profile 全部就绪；`WARN` 可按报告中的 action 修复，
`BLOCK` 时不得开始对应 Review。退出码为 `0=PASS`、`1=WARN`、`2=BLOCK`、
`3=脚本错误`。

共享 `config/repositories.json` 保持团队标准路径。个人路径不同无需改共享文件：复制一份配置，
然后给所有快照命令传 `--config <个人配置>`，或在当前终端设置
`CODE_REVIEW_REPOSITORIES_CONFIG`。详细零到可用流程和发布验收见
[团队安装与发布指南](references/team-onboarding.md)。

## 1. 已确认的 Review 语义

本流程采用以下固定规则：

1. Review 的提交范围是 `before_sha..after_sha` 中的全部 commit。
2. `before_sha` 必须是 `after_sha` 的祖先；否则停止整个 Review。
3. 不要求每个 commit 都包含 Jira key，但整个范围至少要关联一个 Jira。
4. 一个 Review 可以关联多个 Jira；功能组与 Jira 是多对多关系，由 reviewer 根据代码逻辑
   和证据推导，不能简单按文件、commit 或 key 数量一一对应。
5. Jira description、comments 和 attachments 都是需求理解证据，但 authority 不同。
   Comments 和 attachments 默认不是正式需求，必须结合来源、时间、代码逻辑和冲突情况
   进行推理。
6. 最终输出是技术建议，不是 merge/release 决定、风险接受、安全批准或认证结论。

Git commit 的“comment”在此指完整 commit message，包括 subject 和 body。

默认角色为 `Developer`；`--role Reviewer` 额外核查提交中的已有 Code Review 结果。
两种角色均执行完整技术审核。允许一份范围级记录覆盖多个提交，但必须检查全部提交，列出
部分覆盖、未覆盖和无法核实的修改。Reviewer 缺记录时继续技术审核，必报缺口，整体至少为
`CONDITIONAL`；记录缺失本身不判 `FAIL`，其他技术问题导致的 `FAIL/BLOCKED` 保持不变。
记录按实际含义判断，不强制英文模板；只有标题、“已 Review”或裸链接不算充分结果。

新 Review 默认覆盖源仓库相邻的 `<仓库目录名>-review`。证据写入该目录的
`review-evidence`，最终结果写入内部的 `<仓库目录名>-review-out`；本次临时工具和日志
也放在 Review 根下。继续同一运行的后续阶段只更新本阶段产物，不再次整体清空目录。

默认不审核源仓库根目录下 `.aiMotion`、`.claude`、`.github`、`.venv`、`.vscode`、
`Tools`、`ReleaseFiles`、`Test Report` 和 `reference`。新快照运行根据默认模板生成
`<仓库目录名>-review/review-ignore.txt`，每行一个字面路径；大小写不敏感，匹配同名文件或
目录及其后代，名称中的空格保留。`Tools` 不匹配 `ToolsExtra` 或 `src/Tools`，不存在的项
无影响，不支持 glob、绝对路径或越界路径。
使用 UTF-8，允许空行和 `#` 整行注释；这些规则只针对源仓库路径，不按同名条目屏蔽
Review 工作目录中收集到的 Jira 附件或运行产物。

忽略项不进入技术审核、功能映射和 Reviewer 文件覆盖，也不能作为额外影响文件重新审核；
现有规则规范来源仍可只读引用。完整 SHA、提交 message 和 Jira 关联继续保留，最终报告列出
生效规则和实际排除范围。跨忽略边界的重命名保留未排除的一侧，按新增或删除审核。

## 2. 总体流程

```text
repository + before/after ref/SHA + role (Developer 默认)
          |
          v
创建 before/after 不可变快照
          |
          v
验证 SHA 身份和 before -> after 祖先关系
          |
          v
读取 before_sha..after_sha 全部 commit/message
          |
          v
汇总范围级 Jira key 并获取完整 Jira 证据
          |
          v
生成 SHA 绑定的 evidence package
          |
          v
推导功能组 <-> Jira 多对多映射
          |
          v
按复杂度执行 requirements / logic / architecture / standards / tests / safety-routing
Reviewer 同时核查已有 Review 记录及全部提交覆盖
          |
          v
Schema 校验 + synthesis + 技术建议
```

## 3. 输入与硬门禁

必需输入：

```text
repository       仓库标识，例如 LXM18H
before           baseline 分支或 ref
after            candidate 分支或 ref
role             Developer（默认）或 Reviewer
```

推荐同时指定两个完整 40 位 SHA：

```text
before-sha       baseline commit
after-sha        candidate commit
```

仓库路径必须来自明确的 repository mapping。默认使用 `config/repositories.json`；个人工作区
可以用 `--config` 或 `CODE_REVIEW_REPOSITORIES_CONFIG` 选择另一份同结构配置。当前标准映射为：

```text
源仓库:   C:\Workspace\Github\LXM18H
Review:   C:\Workspace\Github\LXM18H-review
Evidence: C:\Workspace\Github\LXM18H-review\review-evidence
Final:    C:\Workspace\Github\LXM18H-review\LXM18H-review-out
```

进入 Jira 和内容 Review 前必须同时满足：

- 两个 ref 能唯一解析；
- SHA pin 是存在的 commit，并可从其声明的 ref 到达；
- `before_sha != after_sha`；
- `git merge-base --is-ancestor <before_sha> <after_sha>` 成功；
- 两个快照 clean、SHA 正确且由源仓库注册；
- `review-input.json` 通过校验。

非祖先关系不再是 warning，而是硬 `BLOCKED`。不得交换 before/after、用 merge-base 替换
输入或改用其他 diff 范围继续 Review。

## 4. 操作步骤

### 步骤 1：创建不可变快照

```powershell
py .aiMotion\agent\code-review-agent\scripts\create_review_snapshot.py `
  --repository LXM18H `
  --before main `
  --before-sha <full-before-sha> `
  --after feature/ref `
  --after-sha <full-after-sha> `
  --role Developer
```

个人配置示例：

```powershell
py .aiMotion\agent\code-review-agent\scripts\create_review_snapshot.py `
  --config C:\Users\<user>\review-tooling\repositories.json `
  --repository LXM18H --before main --before-sha <sha> --after feature/ref --after-sha <sha>
```

输出：

```text
C:\Workspace\Github\LXM18H-review\
  before\
  after\
  review-input.json
  review-run.json
  review-ignore.txt
  review_input\
  review-evidence\
  tools\
  logs\
  tmp\
  LXM18H-review-out\
```

快照命令启动新运行，验证源仓库、SHA 及目标绝对路径后默认覆盖约定 Review 根中的旧内容。
注册快照通过 Git worktree 机制清理；拒绝目录重定向、源仓库重叠和并发修改。不清理旧的外部
`LXM18H-review-evidence` 或其他 worktree。同一运行继续时直接使用已有 `review-input.json`，
不要重新执行快照命令。`review_role`、`run_id`、`evidence_root` 和 `review_output_root`
在运行输入及下游产物中保持一致；操作系统写权限仍按实际环境执行。

旧版输入或证据包若缺少这些运行字段，需要通过快照入口重新建立一轮 Review，不能手工补写
身份字段来复用旧结果。重新建立时适用上述目录覆盖规则。

源 Worktree 中与本次 Review 无关的未提交改动可以记录为 warning，因为快照来自 Git
对象；不得把这些本地改动带入 Review。

### 步骤 2：提取完整提交范围和 Jira 关联

```powershell
py .aiMotion\agent\code-review-agent\scripts\extract_commit_jira_refs.py `
  --review-input C:\Workspace\Github\LXM18H-review\review-input.json
```

提取器必须保存：

- `comparison_mode: linear_range`；
- 已验证的祖先关系；
- 精确的 `before_sha..after_sha` 表达式；
- 范围内每个 commit 的完整 SHA、parent、作者/时间、subject、完整 message 和 Jira keys；
- 全部 Jira key 的去重并集；
- `commits_without_jira_keys` 和相应 warnings。

单个 commit 没有 key 不阻断流程。只有整个范围没有任何 Jira key 时，Jira/requirements
维度才 `BLOCKED`。此时仍可给出明确标注为 partial 的 Git 技术观察，但最终综合状态必须
保持 `BLOCKED`。

步骤 2 对相同 Git 事实具有幂等性：如果新提取结果仅 `generated_at_utc` 不同，提取器会
逐字节复用已有 `commit-jira-index.json`，避免无意义地改变其 SHA-256 并使已收集的 Jira
manifest 失效。如果提交范围、message 或 Jira key 等实际内容发生变化，则必须写入新索引，
并重新执行步骤 3；不得手工修改 manifest 中的 `source_index_sha256` 来伪造绑定。

### 步骤 3：通过 Jira MCP 获取完整证据

优先使用 [Jira MCP Skill](../../skill/Jira_mcp/SKILL.md) 获取每个唯一 key。MCP 输入必须
符合 `schemas/jira-source-export.schema.json`，并证明：

- issue fields 已完整读取；
- comments 已完成分页，声明数量等于实际收集数量；
- attachment listing 完整，声明数量等于实际收集数量；
- export source、Jira base URL 和 UTC 导出时间可追溯。

然后执行原子化收集：

```powershell
py .aiMotion\agent\code-review-agent\scripts\collect_jira_requirements.py `
  --review-input C:\Workspace\Github\LXM18H-review\review-input.json `
  --mcp-issues-json <jira-source-export.json> `
  --mcp-attachments-dir <attachment-directory>
```

MCP 不可用时，优先通过 Skill 的凭据启动器执行 REST fallback：

```powershell
py .aiMotion\skill\Jira_mcp\scripts\collect_review_with_pat.py `
  --review-input C:\Workspace\Github\LXM18H-review\review-input.json
```

`--jira-url` 表示 Jira HTTPS origin（例如 `https://jira.se.com`），不能包含
`/rest/api/2` 或其他 path；REST collector 会自动添加 `/rest/api/2`。相对 issue/comment
请求必须发送到 REST API，绝不能误发到 Jira Web 的 `/issue/...` 路径。

如果收集器报告 `cross-origin`，不得关闭同源校验、允许跨域重定向或把 Authorization header
转发到新 host。先检查 `--jira-url` 是否仅为 origin；然后可通过 Jira Skill 生成符合 schema
的 source envelope，并将已下载的本地附件传给 `--mcp-attachments-dir`。失败的原子收集不得
替换上一份完整产物；继续流程前还必须确认 `jira-manifest.json.source_index_sha256` 等于当前
`commit-jira-index.json` 的实际 SHA-256。

默认行为是读取当前 Windows 用户、本机范围内的 Windows Credential Manager 凭据。首次
运行且凭据不存在时，命令会在用户自己的本地交互终端关闭回显后读取 PAT，先通过
`/myself` 验证 Jira 身份，验证成功后才保存，再启动收集器；以后的 Review 自动复用，不再
重复询问。

需要配置 MCP 客户端时，`setup_mcp.py --target copilot|claude|both` 默认使用
`--credential-source windows`：仓库配置只保存受信任的本地
`jira_mcp_launcher.py` 路径，启动器在运行时读取上述凭据。只有明确需要旧式客户端提示时
才使用 `--credential-source prompt`；两种模式都不会把 PAT 写入仓库配置。

凭据生命周期和收集模式：

```powershell
py .aiMotion\skill\Jira_mcp\scripts\jira_credential.py save
py .aiMotion\skill\Jira_mcp\scripts\jira_credential.py status
py .aiMotion\skill\Jira_mcp\scripts\jira_credential.py verify
py .aiMotion\skill\Jira_mcp\scripts\jira_credential.py refresh
py .aiMotion\skill\Jira_mcp\scripts\jira_credential.py delete

# 本次使用但不保存
py .aiMotion\skill\Jira_mcp\scripts\collect_review_with_pat.py `
  --review-input C:\Workspace\Github\LXM18H-review\review-input.json `
  --session-only
```

`--refresh-credential` 会在新 PAT 在线验证成功后才替换旧凭据；
`--use-environment` 仅用于已由批准的密钥机制注入 `JIRA_PERSONAL_TOKEN` 的场景。这三个
来源选项互斥。禁止在普通聊天、命令参数、仓库 MCP 配置或 Review artifact 中提供 PAT，
也不要用 `setx` 保存。曾经出现在聊天、日志、shell history 或提交文件中的 PAT 必须先在
Jira 撤销，不能再次保存使用。

Windows Credential Manager 主要降低 PAT 因聊天、命令行、仓库文件和明文配置而意外
泄露的风险；它不能防御同一 Windows 用户权限下的恶意进程、管理员、进程内存检查或被
篡改的启动器。怀疑主机或凭据泄露时，应撤销 PAT，并用 `jira_credential.py delete` 清除
本地记录。

证据解释规则：

| 来源 | Review 角色 | 默认 authority |
|---|---|---|
| Jira issue fields | 声明的需求/验收信息 | `REQUIREMENT_EVIDENCE_REQUIRING_REVIEW_INTERPRETATION`；存在状态或版本冲突时不能自动视为最终批准 |
| Jira comments | 讨论、澄清、决策上下文 | `CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE` |
| Jira attachments | 设计、分析、测试或背景材料 | `CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE` |
| Commit message | Jira 关联与实现意图 | 不是正式需求 |
| Code/diff | 实现行为 | 不是需求 authority |
| Reviewer 推理 | 派生假设 | 必须记录前提、confidence 和待确认点 |

不得因为 comment 作者身份、发布时间较新或 attachment 名称看似正式，就自动提升 authority。
若证据矛盾，应同时保留并解释其对 Review 结论的影响。

### 步骤 4：生成 Evidence Package

Jira 收集完成后运行：

```powershell
py .aiMotion\agent\code-review-agent\scripts\create_review_evidence.py `
  --review-input C:\Workspace\Github\LXM18H-review\review-input.json
```

标准结构：

```text
C:\Workspace\Github\LXM18H-review\review-evidence\
  evidence-manifest.json
  changed-files.json
  diff.patch
  facts\
    git.json
    jira-requirements.json
    plan.json
    review-scope.json
    safety-route.json
    standards.json
    symbols.json
    tests.json
  jira-requirements\
  mappings\
    functional-jira-map.json
  findings\
    README.md
```

所有文件必须使用 manifest 中相同的 repository、`before_sha` 和 `after_sha`。Review 开始
后只使用这些固定 SHA，不重新读取移动的 branch tip。

在首次生成证据前可编辑本次根目录的 `review-ignore.txt`。证据包的 `facts/review-scope.json`
冻结规则、清单摘要、实际纳入和排除路径；所有专项先读该文件，再使用已过滤的 diff 和文件清单。
生成后修改清单需重建证据并重新完成映射与审核：

```powershell
py .aiMotion\agent\code-review-agent\scripts\create_review_evidence.py `
  --review-input C:\Workspace\Github\LXM18H-review\review-input.json `
  --replace-existing
```

重建发布新证据前会清除工具生成的旧最终报告，完成专项审核后重新生成。
不得复用旧专项结果或报告；不要重跑快照命令来更新清单，否则新运行会恢复模板默认值。
全部文件变更均被排除时报告 `NO_REVIEWABLE_CHANGES`，不虚构功能组，整体至少为
`CONDITIONAL`，原有硬门槛仍可导致 `BLOCKED`。仅由被忽略提交关联、且没有纳入功能组的
Jira 在汇总中标为不适用并说明范围原因，不把它算成需求已通过。

### 步骤 5：推导功能组与 Jira 映射

Jira facts 为 `READY` 时，Evidence generator 创建状态为
`PENDING_REVIEW_DERIVATION` 的 `mappings/functional-jira-map.json` 模板；Jira
不可用时则创建带原因的 `BLOCKED` 模板。生成器不替 reviewer 猜测业务关系。

Reviewer 必须根据 diff、symbols、caller/callee、commit provenance 和 Jira 内容完成映射：

1. 按一项连贯行为变化建立 functional group，记录名称、目的和描述。
2. 为每组记录 code scope，包括未被忽略的 changed files、symbols、interfaces 和必要依赖。
3. 建立多对多 Jira links；同组可关联多个 Jira，同一 Jira 可解释多个组。
4. 每个 link 的 authority 只能基于证据标记为
   `ISSUE_FIELD`、`COMMENT`、`ATTACHMENT` 或 `INFERENCE`。
5. 写明 rationale，并给出 `HIGH`、`MEDIUM` 或 `LOW` confidence 及其依据。
6. 显式记录纳入范围内 unmapped changed files/behavior，不为追求全覆盖而强行映射。

Commit 上的 Jira key 只是映射种子。最终关系必须经过程序逻辑验证。

当 mapping 为 `READY` 时，所有 specialist lane 都使用它作为共享范围信息。低置信度或未映射
范围不自动阻断全部 Review；能够形成稳定临时设计时，应继续并标记 inference。只有缺少
决定性外部事实、无法形成稳定功能判断时，requirements 才 `BLOCKED`。

### 步骤 6：并行执行六个 Review 维度

开始 specialist Review 前必须运行：

```powershell
py .aiMotion\agent\code-review-agent\rules\validate_rule_catalog.py `
  --repository-root C:\Workspace\Github\LXM18H
```

所有 lane 先读取 `facts/standards.json` 中固化的 rule catalog 版本。`architecture` 和
`design-and-logic` 使用 `MOD-*`；`standards` 使用 `STD-*` 和 `SYN-*`。Finding 必须引用
具体规则 ID；candidate scan 只提供定位线索，未命中也不能声明规范 PASS。

| 维度 | 重点 |
|---|---|
| requirements | 逐 Jira/功能组检查需求清楚、详细、可验收；评估复杂度及设计/影响/测试深度 |
| design-and-logic | 开发方设计证据、设计完整性及需求—设计—代码一致；数据/控制流、状态和边界 |
| architecture | 是否开展影响分析及其详细程度；独立追踪直接/间接影响、模块、接口、task/ISR 和变体 |
| standards | C/C++、MISRA、项目规范、文档和静态分析证据 |
| tests | 分别判断实际执行及覆盖充分性；版本/环境/结果证据、需求/风险场景、边界和回归 |
| safety-routing | 仅保留 `SAFETY_REVIEW_REQUIRED` 路由，不给出安全结论 |

Evidence identity 或祖先关系失败时，不启动任何 lane。Jira 或 mapping 失败时，requirements
标为 `BLOCKED`；仍可并行执行能够仅依赖 Git facts 的 lane，但它们必须说明 mapping 缺失，
最终 synthesis 保持 `BLOCKED`。这是一条明确的受限降级路径，不是完整 Review。

每个功能组必须具有五项 `assessments`：`requirements-quality`、`design-completeness`、
`impact-analysis`、`test-execution`、`test-coverage`。逐项 `checks` 记录清单 ID、
`PASS/GAP/UNKNOWN/NOT_APPLICABLE`、摘要、证据及关联 finding；缺口和未知还需影响和关闭动作。
需求 lane 另输出 B01—B03，设计 lane 输出 C01，规范 lane 输出 C02。无缺陷也保留正向检查，
不能用空 findings 代替“检查过”。缺少材料只能说明未核实，不能断言活动从未开展。

需求评估记录 `complexity` 的等级、理由、风险和 `required_depth.design/impact/tests`；
不能按行数、Jira 字数或附件数量分级，小改动也可能需深度审核。开发方设计/影响分析与
Agent 反向推导分别记录。测试计划、源码存在和一次通过均不能证明所需风险场景已覆盖，
生成时的 `NOT_RUN` 保留原样，外部执行报告另记版本和来源。

Reviewer 读取所有提交 message，核对记录的范围、结果、未关闭项、排除项、版本及后续修改。
非模板记录的语义解释存入 `review-evidence/mappings/review-record-interpretation.json`，
并与原文及 Git 范围交叉验证；无法解释的候选记录保持无法核实。本轮生成的报告不能代替
原本已经存在的审核记录，也不自动修改 Git 历史。

### 步骤 7：校验并汇总技术建议

```powershell
py .aiMotion\agent\code-review-agent\scripts\validate_review_findings.py `
  --evidence C:\Workspace\Github\LXM18H-review\review-evidence `
  --synthesize
```

校验器检查 Schema、SHA、维度、finding ID、evidence、Jira citation、缺失 lane 和 safety
routing、逐项评估和 Reviewer 记录覆盖，将最终 `review-synthesis.json`、`technical-review.md`、
`checklist-results.md` 写入 `C:\Workspace\Github\LXM18H-review\LXM18H-review-out`。
Reviewer 还输出 `review-record-coverage.json`；各专项原始 JSON 留在证据包的 `findings/`。

汇总状态只描述本次技术分析：

| 状态 | 含义 |
|---|---|
| `BLOCKED` | 身份或必要证据不足；可以附带 partial 技术观察 |
| `FAIL` | 存在开放的 Critical/Major 技术问题 |
| `CONDITIONAL` | 无开放 Critical/Major，但仍有修正、重要未知项、独立安全 Review 或 Reviewer 记录缺口 |
| `PASS_WITHIN_SCOPE` | 适用检查证据充分，无未关闭问题或重要未知；Reviewer 的记录覆盖也满足要求 |

这些状态都不是发布或合并批准。`human_attention: RECOMMENDED` 仅表示建议相关人员跟进，
不影响技术报告生成，也不授予任何批准权。

## 5. Requirements 不清晰时的双轨处理

不要把模糊需求直接当成实现正确，也不要立即放弃全部 Review。

轨道 A：提出澄清问题

- 指出缺失、矛盾或可能过时的具体证据；
- 给出受影响的功能组、接口、行为和兼容风险；
- 说明需要谁提供什么事实，以及关闭问题所需的证据。

轨道 B：反向推导临时功能设计

- 从固定 diff、调用关系、状态/数据流和 before/after 行为推导目的；
- 写明输入、输出、不变量、正常/错误行为、状态转换和预期测试；
- 区分 direct evidence、contextual evidence 与 inference；
- 给出 confidence 和合理的替代解释。

推导结果只是 Review 工作假设，不是需求方批准。即使需求仍需澄清，也要继续报告能够从代码
本身确认的逻辑、架构、标准或测试问题。

## 6. 输出要求

最终技术报告至少包含：

- `review_role`、`run_id`、固定 repository、before/after SHA 和 `before..after` 范围；
- `Review 身份`中的 SHA 身份表：baseline 与范围内每个 SHA 的 role、Git author、
  Git committer、时间和 subject；
- 全部 Jira keys，以及没有 key 的 commits；
- 本次生效忽略规则、实际排除路径，以及适用的 `NO_REVIEWABLE_CHANGES` 限制说明；
- 功能组—Jira links、authority、rationale、confidence 和 unmapped scope；
- 逐 Jira/功能组的复杂度、审核深度和五项评估，逐检查 ID 的正向结果、缺口、证据及关闭动作；
- Reviewer 的全部提交记录覆盖明细、未覆盖修改及记录缺口，与技术缺陷分别展示；
- 按严重度排序的 findings；每项必须显示准确的 `related_shas`、由对应 SHA 的
  Git author 自动得到的责任人、证据、影响、建议和关闭证据；
- verified facts 与 reviewer inference 的明确区分；
- `NOT_RUN`、未知项和被阻断的维度；
- `SAFETY_REVIEW_REQUIRED`（如触发）；
- “仅为技术建议，不是 merge/release/safety approval”的明确声明。

责任人不是 reviewer 猜测或手工录入字段。专项 reviewer 只填写 finding 的
`related_shas`；校验器要求这些 SHA 属于已验证范围（只有 `INHERITED_RISK` 可引用
`before_sha`），再从不可变 Git 对象取得 author。Git committer 同时保留在 Review
身份中用于溯源，但责任人策略固定采用 Git author。

## 7. 快速检查清单

```text
[ ] repository、before、after 和可选 SHA pin 已明确
[ ] Developer 默认角色或显式 Reviewer 已记录，run_id 和全部输出路径一致
[ ] 新运行覆盖约定 Review 根，同一运行后续阶段保留本轮证据
[ ] review-ignore.txt 与冻结范围一致；报告明确列出实际跳过路径
[ ] 忽略项未混入功能映射、技术发现或 Reviewer 必需文件覆盖
[ ] SHA pin 可从声明 ref 到达
[ ] before_sha != after_sha
[ ] before_sha 是 after_sha 的祖先
[ ] 快照 clean 且 review-input.json 已验证
[ ] before_sha..after_sha 的全部 commit/message 已收集
[ ] 范围至少有一个 Jira key；无 key commit 仅作为 warning
[ ] Jira fields/comments/attachments 的完整性和 provenance 已验证
[ ] comments/attachments 未被自动当成正式需求
[ ] evidence package 与固定 SHA 完全一致
[ ] rule catalog 已校验，facts/standards.json 固化了 catalog SHA 和规则内容
[ ] 功能组—Jira 多对多映射已推导并记录 confidence
[ ] 所有适用 specialist lane 已完成或明确 BLOCKED
[ ] 逐功能组复杂度、设计/影响深度和五项评估含全部适用检查 ID
[ ] 实际测试执行和覆盖充分性分别有证据或明确缺口
[ ] Reviewer 已核查全部提交，记录缺口至少 CONDITIONAL 且不覆盖其他 FAIL/BLOCKED
[ ] 每个 finding 都有 related_shas 和由 Git author 推导的责任人
[ ] NOT_RUN、inference、mapping gap 和 safety route 已显式报告
[ ] 最终 JSON、技术报告、检查清单及适用的记录覆盖明细已写入 <仓库目录名>-review-out
[ ] Review 身份列出 baseline 和范围内所有 SHA 的 author/committer 身份
[ ] 没有给出 merge、release、风险接受或安全批准
```
