# 功能测试报告：编码器分辨率“2 的幂”判定与移位换算

**日期**　2026-12-05
**功能**　`Mlib_CheckPowerOf2()` / `Mlib_Srhbiton()`（`30_DSP_Lib/DSP_MathFunction.c`）
**结论**　**PASS（契约内）**；1 项契约外风险（非 2 的幂分辨率）已记录，未修改产品行为。

---

## 1. 测试对象与契约

| 项 | 内容 |
|---|---|
| 被测源码 | `30_DSP_Lib/DSP_MathFunction.c`（真实工程源码，非副本） |
| 调用点 | `POS_FdbCal.c:191/193`、`ENC_Absolute.c:914/916/2743` |
| 契约 | `x=2^k` 返回 `k`（0..31）；否则返回 `-1`（含 0）；`Mlib_Srhbiton` 返回最低/最高置位位号，0 返回 `-1` |
| 上层语义 | `EncPensShift = log2(EncRev) - log2(EncPens)` |
| 不在范围 | 整机编码器缩放链、中断时序、编码器噪声、硬件异常 |

## 2. 环境

| 项 | 值 |
|---|---|
| 编译器 | IAR `iccarm` 10.10.2.628，Cortex-R52，VFPv5 |
| 运行环境 | IAR `CSpyBat` + `armsim2.dll`（Cortex-R52 模拟器，semihosting） |
| 源码编译 | 使用工程同款宏：`_RENESAS_RZN_`、`ETHERCAT_ENABLE`、`SND_LXM18ME_EN`、`TYPE_AS770`、`CORE_RS_RZN2`、`SYN_APP_BOOT_ENABLE` |
| 头文件路径 | `10_TopSchedule`、`30_DSP_Lib` |
| 测试程序 | `src/test_power_of_two.c` |
| 一键执行 | `run.ps1`（编译 → 链接 → 模拟器运行 → 覆盖率 → 判定） |

## 3. 结果总览

| 运行 | 用例数 | 通过 | 失败 | 覆盖率（被测函数） | 结论 |
|---|---:|---:|---:|---|---|
| 修改前基线 | 2631 | 2631 | 0 | 100% | PASS |
| 加固后复验 | 2631 | 2631 | 0 | 100% | PASS |
| 变异测试 | 2631 | 1103 | **1528** | — | **FAIL（预期）** |

- 通过标准：2631 项全过、被测函数覆盖率 100%、变异测试必须失败、修改后固件重建无回归。
- 结果：四项均满足。

## 4. 白盒证据

`Mlib_Srhbiton` 的 LSB/MSB 五级条件分支全部被显式用例覆盖：

| 分支 | 用例 | 输入 |
|---|---|---|
| LSB +16 | WB-09 | `0x00010000` |
| LSB +8 | WB-10 | `0x00000100` |
| LSB +4 | WB-11 | `0x00000010` |
| LSB +2 | WB-12 | `0x00000004` |
| LSB +1 | WB-13 | `0x00000002` |
| MSB 全链 | WB-14 | `0x80000000` |
| MSB 中段 | WB-15 | `0x00008000` |

C-SPY 覆盖率结果：

```
Module "DSP_MathFunction" coverage: 100.00%
Function "Mlib_CheckPowerOf2" coverage: 100.00%
Function "Mlib_Srhbiton" coverage: 100.00%
```

## 5. 黑盒证据

- 全部 2 的幂（0..31）逐个验证返回值。
- `2^k+1`（k=1..30）必须拒绝。
- 496 组双位组合，同时验证 LSB/MSB 与“非 2 的幂”。
- 1000 个确定性随机值对照独立参考模型 `ref_pow2()`。
- 功能级：`log2(8388608)-log2(131072)=6`、`-log2(262144)=5`、同值差为 0。

## 6. 变异测试（测试集有效性）

在源码副本上注入缺陷：把 `Mlib_CheckPowerOf2` 的幂判定改为恒真（`x == (Uint32)(1<<BitNo)` → `1`）。

| 项 | 结果 |
|---|---|
| 用例总数 | 2631 |
| 失败数 | 1528 |
| 首例 | `BB-02-all-ones`：`0xFFFFFFFF` 期望 -1，实际 0 |
| 判定 | `RESULT: FAIL` |

说明测试集不是“空转”：去掉幂判定后，边界、非幂、双位组合与随机用例都会失败。

## 7. 发现与修改

### F1（已修复）：位 31 的有符号左移未定义行为

- 白盒审查：`x == (Uint32)(1<<BitNo)` 中 `1` 是 `int`，`BitNo=31` 时 `1<<31` 在 C 标准下是未定义行为；目标编译器当前恰好生成 `0x80000000`，所以测试未失败。
- 修改（`DSP_MathFunction.c:555`）：

```diff
-    if( (BitNo >= 0) && (x == (Uint32)(1<<BitNo)) )
+    if( (BitNo >= 0) && (x == ((Uint32)1u << BitNo)) )
```

- 复验：2631/2631 通过，覆盖率仍为 100%。
- 固件重建：`build.ps1` 退出 0；原始镜像 SHA-256 仍为 `F5D0007D…010D40E`，`_as` 仍为 `5634DC93…0FCCFCCC`，**二进制未变**。该修改是标准合规加固，不改变目标行为。

### R1（未修改，契约外风险）：非 2 的幂分辨率会静默产生错误移位

- 用例 `FB-05`：`log2(8388608) - log2(10000) = 23 - (-1) = 24`。
- `Mlib_CheckPowerOf2(10000)` 正确返回 `-1`，但调用层直接做减法，没有校验，最终得到一个看似合法的移位 24。
- 影响：编码器分辨率配置错误时，缩放可能静默错误，而不是报错或拒绝。
- 建议：在参数配置/初始化层增加“分辨率必须为 2 的幂”的校验，或在调用点检查 `-1` 并进入错误处理；具体行为需产品/配置负责人决定。
- 本次未修改调用层，避免在功能测试中改变产品策略。

## 8. 固件影响

| 产物 | 修改前 | 修改后 |
|---|---|---|
| `AS770N_RZN2.bin` | `F5D0007D…010D40E` | `F5D0007D…010D40E`（一致） |
| `LXM18M_V025002_20261205_as.bin` | `5634DC93…0FCCFCCC` | `5634DC93…0FCCFCCC`（一致） |
| `LXM18M_V025002_20261205_a.bin` | 每次随机 | 每次随机（符合工具设计） |

结论：本次唯一源码修改是 F1 的移位加固，**不改变固件二进制**；候选镜像仍有效。

## 9. 证据文件

| 文件 | 内容 |
|---|---|
| `evidence/baseline.stdout.txt` | 修改前 2631 条用例明细 |
| `evidence/after_fix.stdout.txt` | 加固后 2631 条用例明细 |
| `evidence/coverage_before.txt` / `coverage_after.txt` | C-SPY 覆盖率报告 |
| `evidence/mutation.stdout.txt` | 变异测试 1528 条失败明细 |
| `evidence/firmware_rebuild.log` | 加固后固件重建日志与哈希 |
| `evidence/source_diff.txt` | 源码差异 |
| `test-plan.md` | 测试计划与追踪表 |
| `src/test_power_of_two.c` | 测试程序 |
| `run.ps1` | 一键复现脚本 |

## 10. 复现

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File D:\WorkSpace\WorkAi_Local\.feature_test\run.ps1
```

期望输出：

```
SUMMARY total=2631 pass=2631 fail=0
RESULT: PASS
[feature-test] PASS
```

## 11. 结论与限制

- **契约内：PASS**。2631 项检查全过，`Mlib_CheckPowerOf2` 与 `Mlib_Srhbiton` 覆盖率 100%，变异测试证明测试集有效。
- **代码变更**：仅 F1 一处标准合规加固，固件二进制不变。
- **遗留风险**：R1 非 2 的幂分辨率在调用层无防护，需配置/产品层决策。
- **限制**：本测试运行在 Cortex-R52 模拟器，不覆盖真实中断时序、编码器噪声与硬件异常；整机编码器缩放需在台架上补充 HIL 验证。
