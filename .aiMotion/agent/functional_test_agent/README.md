# Functional Test Agent Package

面向 LXM18ME / LXM18H 固件的**独立功能测试 Agent**。它把 AI 固件研发工作流中“Test”逻辑角色具体化，并补齐该角色目前缺失的**测试设计、白盒/黑盒用例、真实源码执行、证据与结论**能力。

## 为什么需要它

工作流文档定义了 Intake、SA、Dev、Review、Test、Release 六个逻辑 Agent，但明确写明：

- 独立功能测试 Agent **暂缓部署**；
- 逻辑 Test Agent 只执行**冻结后的 EVAL**，不负责用例设计，也不修改代码。

现有 `.aiMotion/agent` 中：

| 现有 Agent | 能做什么 | 不能覆盖什么 |
|---|---|---|
| `code_agent`（Dev） | 编码、开发侧 UT、修复 | 独立功能验证、黑盒判据、证据裁决 |
| `code-review-agent` | 代码/测试质量评审、证据包 | 设计并执行功能测试、覆盖率/变异、缺陷复验 |
| `motor_control_agent` | 控制算法领域知识与推导 | 实际执行测试、产生原始证据 |
| `function-safety-agent` | 功能安全评审 | 常规功能测试 |
| 逻辑 Test Agent（文档） | 执行冻结用例 | 未落地；不设计用例、不做白盒/黑盒、不出具 PASS/FAIL |

因此，**现有资产对“功能测试工作流”的覆盖是不完整的**。本 Agent 补齐这条链路。

## 与现有 Agent 的分工

```
SA / 测试负责人        冻结 L2/L3/EVAL 与用例
        │
        ▼
Functional Test Agent  设计用例 → 白盒/黑盒 → 执行 → 证据 → 缺陷包 → 复验 → 结论
        │                                   │
        │                                   └── 缺陷包 → code_agent（Dev）修复
        ▼
测试负责人（人）        确认测量有效、签署最终验收
```

- **不修改生产代码**：发现缺陷后交给 Dev；修复后由本 Agent 在新 SHA 上复验。
- **不修改冻结用例**：缺用例退 SA，不在运行中补题。
- **不批准发布**：结论是建议，最终由测试负责人/批准人签署。

## 包结构

```text
functional_test_agent/
├── functional-test-agent.agent.md   主 Agent（角色、7 个 Gate、规则、禁止项）
├── README.md                        本文件
├── rules/
│   ├── test-design.md               用例设计、追踪矩阵、冻结规则
│   ├── execution-evidence.md        环境固定、证据、覆盖率、变异测试
│   └── defect-handoff.md            缺陷分级、缺陷包、复验、移交
├── schemas/
│   ├── test-plan.schema.json        测试计划结构
│   ├── test-report.schema.json      测试报告结构
│   └── defect.schema.json           缺陷包结构
├── skills/
│   ├── functional-test-design/SKILL.md
│   ├── white-box-testing/SKILL.md
│   └── black-box-testing/SKILL.md
├── scripts/
│   └── run-feature-test.ps1         通用“编译→链接→模拟器→覆盖率→判定”包装
├── references/
│   └── lxm18me.md                   本工程工具链、约束、命令与证据路径
└── examples/
    └── power-of-two/                已执行的编码器 2 的幂判定示例
```

## 输入与输出

**输入**

- 功能/EVAL ID、L2/L3 链接、冻结的通过标准；
- 目标 commit 全 SHA（不是分支名、不是脏工作区）；
- 环境：Host / SIL / HIL，板修订、台架、工具链；
- 范围：哪些源码参与构建、哪些是 `.o`/`.a` 黑盒、FPGA 是否排除；
- 独立性：作者之外的身份执行，测试负责人确认。

**输出**

| 产物 | 内容 |
|---|---|
| `test-plan` | 契约、风险、用例、追踪矩阵、必测项、通过标准 |
| `test-report` | 环境、命令、结果、覆盖率、变异、发现、结论 |
| `defect-*.json` | 严重度、证据、复现、疑似位置、责任人、是否阻塞 |
| `evidence/` | 原始日志、覆盖率、产物哈希、运行号 |
| 结论 | `PASS` / `FAIL` / `BLOCKED` / `INCONCLUSIVE`，必须绑定证据 |

## 七个 Gate

| Gate | 内容 | 退出条件 |
|---|---|---|
| G0 | 受理与独立性 | SHA、环境、冻结标准齐备；否则 `BLOCKED` |
| G1 | 契约与风险 | 输入/输出/边界/错误行为/调用点清楚 |
| G2 | 用例设计 | 追踪矩阵完整，计划被 SA/测试负责人冻结 |
| G3 | 测试环境与 Harness | 真实源码可编译、可复现、变异测试可失败 |
| G4 | 执行 | 必测项全跑，原始日志归档 |
| G5 | 分析与缺陷包 | 失败分类清楚，缺陷包有证据与责任人 |
| G6 | 修复复验 | 新 SHA 上重跑同一套用例，未改题 |
| G7 | 结论 | 通过标准逐项满足，测试负责人确认 |

## 使用方式

在支持自定义 Agent 的宿主中加载 `functional-test-agent.agent.md`，然后给出：

```text
EVAL-ENC-002，目标提交 2ee254b，Cortex-R52 模拟器；
只验证编码器分辨率 2 的幂判定与移位换算；
按 Functional Test Agent 的七个 Gate 执行，先给测试计划，冻结后再执行。
```

或只调用某个 Skill：

- 设计用例：`skills/functional-test-design`
- 白盒/覆盖率/变异：`skills/white-box-testing`
- 黑盒/边界/判据：`skills/black-box-testing`

## 已执行示例

`examples/power-of-two/` 记录了本工程的一次真实执行：

- 被测：`30_DSP_Lib/DSP_MathFunction.c` 的 `Mlib_CheckPowerOf2` / `Mlib_Srhbiton`；
- 环境：IAR Cortex-R52 模拟器 + 真实源码；
- 结果：2631 项用例全过，被测函数覆盖率 100%，变异测试 1528 项失败；
- 发现：位 31 有符号左移未定义行为（已加固，固件哈希不变）；非 2 的幂分辨率静默移位 24（风险观察，未改产品行为）。

详见 `examples/power-of-two/README.md`。

## 与工作流文档的关系

本 Agent 把工作流中“暂缓部署”的独立功能测试职责**先以可执行 Agent 的形式落地**。是否用它替换文档中的逻辑 Test 角色、以及在试点中授予多大权限，由架构师和测试负责人决定；本包不改变现有门禁与批准链。
