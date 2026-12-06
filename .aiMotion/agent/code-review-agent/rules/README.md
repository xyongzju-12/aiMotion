# Code Review 确定性规则目录

本目录是 Code Review Agent 的规则入口。规则以稳定 ID 表示，Review finding 必须引用实际
适用的规则 ID、代码证据和验证结果，不能只写“违反规范”。

## 文件结构

| 文件 | 内容 |
|---|---|
| `rule-catalog.json` | 机器可读规则、适用范围、验证方式和证据要求 |
| `rule-catalog.schema.json` | catalog 的结构契约 |
| `modularity.md` | 模块职责、生命周期、数据所有权和并发边界 |
| `programming-standard.md` | 格式、命名、文档、禁用机制和工具证据 |
| `syntax-boundaries.md` | C11/C++17、类型、指针、表达式和预处理边界 |
| `validate_rule_catalog.py` | 标准库校验器；检查 ID、字段、正则、来源和文档覆盖 |

## 权威顺序

规则冲突时按以下顺序处理：

1. 对明确功能行为，已验证的 Jira issue field/验收条件优先；comment 和 attachment 默认只作上下文。
2. 格式只以仓库根目录 `.clang-format` 为准。
3. `.github/copilot-instructions.md` 与适用的 `.github/instructions/*.instructions.md`。
4. `.aiMotion/reference_base/Coding_Standard/` 下的正式团队规范和参考实现。
5. 本目录是上述来源面向 Review 的索引和执行契约，不覆盖上游规范。
6. 现有代码惯例只能帮助理解，不能推翻明确规则。

若来源相互矛盾，记录 `EVIDENCE_GAP` 并请求规则所有者澄清；Agent 不得自行选择较宽松版本。

## 检查模式

| mode | 含义 | 允许的结论 |
|---|---|---|
| `TOOL` | 固定命令或流水线证据能给出确定结果 | 只有命令实际执行且范围覆盖本次改动时可记 PASS/FAIL |
| `CANDIDATE_SCAN` | 对新增行做词法候选扫描 | 命中必须查看语法上下文；未命中只是 `NO_CANDIDATE`，不是合规 PASS |
| `REVIEW` | 需要调用关系、状态机、所有权或类型语义判断 | Reviewer 必须给出代码位置和推理链 |

所有 `NOT_RUN` 都是未知，不得转成 PASS。格式化、编译、Coverity、cppcheck 或产品测试的
结果必须保留工具版本、命令、输入 SHA/文件范围和退出码。

## 规则适用与例外

- 默认只检查 `before_sha..after_sha` 的修改行及由修改引出的最小接口/调用上下文。
- 生成代码、第三方代码和工具代码必须先按 catalog 的 `applicability` 判断，不能直接套用固件规则。
- `MUST` 违反且无批准的 deviation evidence 时形成 finding；严重度由实际影响决定，不能仅由规则等级推导。
- `SHOULD` 偏离需要记录理由；没有实际风险时通常是 Observation。
- 基线已有且本次未恶化的问题标记为 `Inherited Risk`，不能伪装成本次新增缺陷。
- MISRA 合规只能由适用规则集与认证/批准的分析证据支持；Agent 的文本扫描不是 MISRA 认证。

## 确定性校验

从仓库根目录运行：

```powershell
py .aiMotion\agent\code-review-agent\rules\validate_rule_catalog.py
```

可保存 JSON 证据：

```powershell
py .aiMotion\agent\code-review-agent\rules\validate_rule_catalog.py `
  --json .review-artifacts\rule-catalog-validation.json
```

退出码：`0=PASS`、`2=BLOCK`、`3=脚本错误`。Catalog 校验通过只证明规则包结构完整，
不代表被 Review 的产品代码符合这些规则。

## Finding 引用示例

```text
Rule: SYN-004
Evidence: after/src/module.cpp:87 uses reinterpret_cast on the changed line
Impact: representation and alignment assumptions are unchecked
Basis: VERIFIED_CODE_DEFECT
Closure: remove the cast and compile the affected target with warnings-as-errors
```