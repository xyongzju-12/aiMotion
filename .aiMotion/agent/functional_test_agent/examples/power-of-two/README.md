# 示例：编码器分辨率“2 的幂”判定与移位换算

本示例展示 Functional Test Agent 的完整执行结果，可作为新功能的模板。

## 功能与选择理由

- 被测：`30_DSP_Lib/DSP_MathFunction.c` 的 `Mlib_CheckPowerOf2()` 与 `Mlib_Srhbiton()`。
- 调用点：`POS_FdbCal.c:191/193`、`ENC_Absolute.c:914/916/2743`，用于计算编码器缩放移位。
- 选择理由：源码构建、纯逻辑、无硬件依赖、非安全关键、契约清晰。

## 按 Gate 对应

| Gate | 本示例的产物 |
|---|---|
| G0 受理 | 目标 SHA、IAR 版本、模拟器环境、独立性说明 |
| G1 契约 | `test-plan.md` 第 1 节 |
| G2 设计 | `test-plan.md` 第 3 节，2631 个用例，追踪表 |
| G3 Harness | `test_power_of_two.c` + `sim.icf`，真实源码编译 |
| G4 执行 | 2631/2631 通过；覆盖率 100% |
| G5 分析 | F1 未定义行为加固；R1 非 2 的幂风险 |
| G6 复验 | 加固后同一套用例通过；固件哈希不变 |
| G7 结论 | `test-report.md`：契约内 PASS |

## 结果摘要

| 项 | 值 |
|---|---|
| 用例数 | 2631 |
| 通过 / 失败 | 2631 / 0 |
| 被测函数覆盖率 | `Mlib_CheckPowerOf2` 100%，`Mlib_Srhbiton` 100% |
| 变异测试 | 1528 项失败（证明测试集有效） |
| 源码修改 | `((Uint32)1u << BitNo)`，固件二进制不变 |
| 遗留风险 | 非 2 的幂分辨率静默得到 shift 24，需配置层校验 |

## 文件

| 文件 | 内容 |
|---|---|
| `test-plan.md` | 契约、风险、用例、追踪、通过标准 |
| `test-report.md` | 执行结果、覆盖率、变异、发现、结论 |
| `test_power_of_two.c` | 测试程序（真实源码外部编译） |
| `sim.icf` | Cortex-R52 模拟器链接配置 |

原始日志与覆盖率在 `.feature_test/evidence/`；一键复现：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File D:\WorkSpace\WorkAi_Local\.feature_test\run.ps1
```

## 可复用的做法

1. 先写契约与风险，再写用例；每个分支都要有名字。
2. 编译真实源码，不复制函数体。
3. 覆盖率与变异测试成对出现：覆盖率证明“跑到”，变异证明“能抓到”。
4. 白盒发现的未定义行为即使当前不触发，也应记录并最小加固。
5. 契约外风险单独列为 Observation，不混入 PASS/FAIL。
