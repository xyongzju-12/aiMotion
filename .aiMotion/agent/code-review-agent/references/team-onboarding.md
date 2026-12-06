# Code Review Agent 团队安装与发布指南

本指南用于把 Code Review Agent 及其 Jira 工具链从“文件已复制”推进到“可重复验证地就绪”。
所有检查脚本只使用 Python 标准库；PAT 不得进入仓库、命令行、日志或聊天记录。

## 1. 发布包边界

以下目录必须保持相对位置并一起发布：

```text
.aiMotion/
├── agent/code-review-agent/
├── skill/code-review-evidence/
├── skill/Jira_mcp/
└── prompt/review-*.prompt.md
```

不要只复制 Agent。缺少 `Jira_mcp` 会使 Jira 证据阶段无法运行；缺少
`code-review-evidence` 会使证据构建说明不完整。示例 Jira 附件不是运行时必需文件，
不得把真实项目附件或 PAT 打进发布包。

## 2. 支持的本机工具

| 工具 | 用途 | 要求 |
|---|---|---|
| Python | 所有确定性脚本 | 3.11 或更高 |
| Git | SHA、祖先关系、worktree、diff | 必需 |
| uv/uvx | 固定版本 Atlassian MCP server | Jira MCP 必需 |
| curl | Jira REST 手工诊断 | Jira 工具链建议安装 |
| Windows Credential Manager | 当前用户 PAT 持久化 | Windows 默认安全路径 |

安装工具后打开新终端，使 PATH 更新。内部 MCP 包必须从文档指定的 Artifactory PyPI
镜像获取，不要把公共 PyPI 作为团队标准路径。

## 3. 个人仓库映射

默认映射在 `config/repositories.json`。若本机路径不同，复制该文件到个人目录并只修改：

```json
{
  "schema_version": "1.0",
  "repositories": {
    "LXM18H": {
      "repository_path": "D:\\Workspace\\LXM18H",
      "review_root": "D:\\Workspace\\LXM18H-review",
      "remote": "origin"
    }
  }
}
```

`review_root` 必须是源仓库相邻的 `<仓库目录名>-review`，本例为
`D:\Workspace\LXM18H-review`。证据位于其内部 `review-evidence`，最终结果位于
`LXM18H-review-out`。新 Review 默认覆盖约定 Review 根中的旧内容，不能配置为任意其他目录。
选择配置有两种方式：

```powershell
# 每条命令显式指定，最容易审计
py .aiMotion\agent\code-review-agent\scripts\review_env_check.py `
  --config D:\review-tooling\repositories.json --repository LXM18H

# 或仅为当前终端设置默认值；不要使用 setx 写永久配置
$env:CODE_REVIEW_REPOSITORIES_CONFIG = 'D:\review-tooling\repositories.json'
```

快照脚本接受同一个 `--config` 参数。配置文件不包含秘密，可按团队规则保存在个人工具目录。

## 4. 从零到可用

在产品仓库根目录依次执行：

```powershell
# A. 离线检查交付完整性、Python/Git 和仓库映射
py .aiMotion\agent\code-review-agent\scripts\review_env_check.py `
  --repository LXM18H

# B. 检查 Jira 网络、PAT 和 MCP 客户端配置
py .aiMotion\agent\code-review-agent\scripts\review_env_check.py `
  --repository LXM18H --jira

# C. 只在首次安装或发布验收时验证固定版本 MCP 包
py .aiMotion\agent\code-review-agent\scripts\review_env_check.py `
  --repository LXM18H --deep
```

若尚无 PAT，在用户自己的可见终端运行隐藏输入流程：

```powershell
py .aiMotion\skill\Jira_mcp\scripts\jira_credential.py save
py .aiMotion\skill\Jira_mcp\scripts\setup_mcp.py --target both
py .aiMotion\skill\Jira_mcp\scripts\jira_credential.py verify
```

然后重新执行 `review_env_check.py --jira`。若 PAT 曾出现在聊天、命令行、日志或提交文件中，
必须在 Jira 撤销并重新创建，不能继续复用。

创建快照时使用 `--role Developer`（默认）或 `--role Reviewer`。快照入口启动新运行并覆盖
旧 Review 内容；收集、生成证据和汇总阶段继续使用已有 `review-input.json`，不能再次调用
快照入口来继续同一运行。需要保留诊断 JSON 时，在已建立的本次 Review 根下使用
`--json D:\Workspace\LXM18H-review\logs\review-env.json`，避免将运行产物留在源仓库。

Reviewer 缺少 Git Review 记录时仍完成技术审核，记录缺口使原本可通过的结果变为
`CONDITIONAL`，不单独判 `FAIL`，并保留其他原因导致的 `FAIL/BLOCKED`。一份明确的范围级
记录可以覆盖多个提交，但必须逐提交核实范围及后续修改。完整规则见
[review-checklist.md](review-checklist.md)。

分发包还必须包含 `references/review-ignore.txt` 默认模板。新快照运行会在 Review 根下生成
本次同名清单，默认排除 `.aiMotion`、`.claude`、`.github`、`.venv`、`.vscode`、`Tools`、
`ReleaseFiles`、`Test Report` 和 `reference`。清单按源仓库根相对字面路径匹配，大小写
不敏感，允许空格，不匹配相似名称或其他层级；不存在的条目不影响运行。

团队成员可在生成证据前修改本次根清单。生成后若修改，必须使用证据命令的
`--replace-existing` 重建并重新审核；保留 SHA/提交清单，通过 `facts/review-scope.json`
核对生效规则及实际排除路径。不得把忽略目录通过附加影响检查重新纳入；规范来源只读引用
仍然允许。详细语义和全排除场景见审核清单第 2.1 节。

## 5. 就绪含义

| Profile | 命令 | PASS 的含义 |
|---|---|---|
| `offline` | 默认 | 工具文件完整，Python/Git 和所选仓库映射可用 |
| `jira` | `--jira` | offline 条件成立，且 Jira 网络、PAT、MCP 配置通过 |
| `jira-deep` | `--deep` | jira 条件成立，且 `uvx` 可运行固定版本 MCP 包 |

`WARN` 表示工具仍可能部分可用，但发布负责人应处理报告中的 action；`BLOCK` 表示不能开始
该 profile 对应的工作。JSON 输出是机器可读环境证据，不包含 PAT。

## 6. 发布负责人验收

发布前至少完成：

1. 在一个干净的临时副本中运行 offline profile，确认缺文件会得到 `BLOCK`。
2. 在已授权的企业网络环境运行 `--deep`，确认固定 MCP 包仍可解析。
3. 运行 Agent 与 Jira Skill 的全部 pytest；不得只运行单个修复测试。
4. 运行 `rules\validate_rule_catalog.py --repository-root <配置中的源仓库路径>`，确认规则来源、ID、正则和文档一致；工具目录与产品仓库分离时，规则来源仍以实际产品仓库核验。
5. 分别运行两个 Skill 的 `quick_validate.py`。
6. 搜索发布包，确认不存在 PAT、Authorization header、个人 Jira 导出或真实附件。
7. 记录 Agent、两个 Skill、规则 catalog、MCP 包版本和测试结果；它们作为同一发布单元交付。
8. 验证 Developer 默认值、Reviewer 范围记录和缺口聚合，以及新运行覆盖、同一运行继续、
   嵌套证据和最终结果目录。检查五项评估及逐条清单包含正向结果和可追溯缺口。

推荐回归命令：

工具位于独立目录时，先显式指定规则来源集成测试所用的真实产品仓库。该变量仅用于测试，
不会跳过来源文件存在性校验；与产品仓库合并安装时可省略：

```powershell
$env:CODE_REVIEW_TEST_SOURCE_ROOT = 'C:\Workspace\Github\LXM18H'
```

```powershell
uv run --no-project --with pytest pytest .aiMotion\agent\code-review-agent\tests -q
uv run --no-project --with pytest pytest .aiMotion\skill\Jira_mcp\tests -q
```

企业环境需要依赖下载时，为 `uv` 命令增加 Jira Skill 中记录的内部 `--index-url`。

## 7. 故障定位顺序

1. `distribution.*`：发布包不完整，先重新复制，不能靠修改脚本绕过。
2. `python.version` / `tool.git`：安装工具并打开新终端。
3. `config.*` / `repository.*`：使用个人 mapping；不要修改 SHA 或跳过源仓库校验。
4. `network.*`：确认 VPN、代理和 `.se.com` 的 `NO_PROXY` 规则。
5. `pat.*`：在本机隐藏输入中保存或刷新 Bearer PAT。
6. `mcp.*`：重建配置、Reload VS Code 或重启 Claude，再做 live query。

更详细的 Jira 故障处理见
[troubleshooting.md](../../../skill/Jira_mcp/references/troubleshooting.md)。
