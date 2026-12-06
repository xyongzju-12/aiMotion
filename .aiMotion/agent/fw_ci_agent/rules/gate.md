# 门禁输入与退出语义

可信汇总作业接收三个独立文件：平台适配器产生 context，受控 IAR 和 C-SPY 作业分别产生 build 和 regression。在调用脚本前，由平台核对两项作业结论和数据来源；取消或跳过不能重用旧报告。运行身份取自平台，构建与回归分别记录实际 checkout HEAD。验证器使用 [JSON Schema](../schemas/gate-input.schema.json) 检查组合后的对象。

| 字段 | 来源与含义 |
|---|---|
| context.identity | 期望的仓库、事件、受检 SHA、运行 ID、尝试编号、构建配置。运行 ID 用字符串保存。PR 使用该轮测试合并 SHA。 |
| context.authorized | 受信任的平台来源检查结果。未授权时在调度 Runner 之前结束。 |
| context.suite、expected_assertions、mandatory_cases | 项目版本化的必测基准，由可信配置提供。mandatory_cases 是必测用例组，循环中多次断言可归属同一组。 |
| build / regression 的 identity | 各执行器实际观测值。完整匹配 context 才能汇总。原始 head/base、分支、运行链接和工具信息保存在外层证据包。 |
| status、exit_code | 执行器传递真实状态与工具退出码。无法启动、跳过或取消时传对应状态，退出码可为 null。 |
| build.image_sha256、image_bytes | 成功构建后对本轮非空镜像测量的摘要和字节数。 |
| regression.suite、passed_cases、total、passed、failed | 从本轮唯一终结摘要及逐组结果解析，组通过要求组内全部必测断言执行。报告缺失或矛盾时不可记为成功。 |

在 PowerShell 7.4+ 的可信步骤中执行：

```powershell
pwsh -NoProfile -File ./scripts/test-fw-ci-gate.ps1 -ContextPath context.json -BuildPath build.json -RegressionPath regression.json
```

退出码 0 表示两项验证通过；1 表示已识别失败的构建或回归；2 表示来源、身份、数据或执行状态不足以通行。将非零码原样传回 CI。脚本负责检查输入一致性，远端作业身份、日志真实性及实际制品摘要由上游适配器和下载核验保证。
