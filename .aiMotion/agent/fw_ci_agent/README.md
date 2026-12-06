# FW-CI-Agent 使用说明

在仓库根目录打开对话，将 [.agent.md 入口](fw-ci-agent.agent.md) 作为文件上下文引用，同时给出 PR、运行链接或待接入工程目录。采用同级 Agent 的文件引用方式时，入口中的相对链接指向本包资源。若客户端通过自定义 Agent 搜索路径发现角色，将本目录纳入项目已有的搜索路径。

**调用示例**：读取 `.aiMotion/agent/fw_ci_agent/fw-ci-agent.agent.md`，诊断指定 PR 的 CI。先关联 PR head 与实际受检 SHA，再分别列出 IAR、C-SPY、必需检查和制品交付的证据。

## 首次使用

1. 在目标项目确认默认分支、可信 Runner、IAR 工程与配置、C-SPY 套件及必测基准。读取 [工作流指南](references/FW-CI-Agent-工作流指南.md) 的配置表与验收清单。
2. 用项目已有的构建和回归脚本真实执行两项验证。由受控的执行器将平台上下文与两项结果映射到 [数据格式](schemas/gate-input.schema.json)。字段来源参见 [门禁规则](rules/gate.md)。
3. 汇总作业使用受信任版本的 [门禁脚本](scripts/test-fw-ci-gate.ps1)。脚本只读输入，在标准输出返回 JSON，并以进程退出码供 Actions 判断。工程工具和上传下载由目标项目的 CI 提供。
4. 用失败提交、修复提交和主分支重验完成接入。审计结果时使用 [证据规则](rules/evidence.md)，将检查是否成功、是否被仓库强制、制品是否已交付分别记录。

## 本地验证包的行为

在本目录使用 PowerShell 7.4 或更高版本运行：

```powershell
pwsh -NoProfile -File ./examples/check-gate.ps1
```

该示例在临时目录中构造测试数据，覆盖通过、断言失败、缺失或跳过、SHA 或运行尝试不符等判定。不需要 IAR、许可证、Runner 或网络，也不会发布 GitHub 检查。真实项目首次接入仍需远端验收。

包内七项 Skill 的调用顺序与职责见 [Agent 入口](fw-ci-agent.agent.md)，设计细节见 [Agent 设计](references/FW-CI-Agent-设计.md)。
