# LXM18H 结构真值基线（Structural Ground-Truth Baseline）

> 产出：Code Architecture Agent（只读结构分析，逐条锚定 `src/`）
> 用途：作为 **Motor Control Agent** 与 **Tuning Agent** 共同引用的 ground truth。
> 两个代理各自的 “Verified … Map（seed）” 只是种子；本文件是**已核对**版本。
> 核对日期：2026-07-12 · 核对基准：当前 `src/` 工作区。
> 规则：所有条目附 `file:line`；行号会随迭代漂移，引用前请复核。

---

## 0. 本次核对结论（先读）

- ✅ 三环级联、任务周期拓扑、成员实例、参数族——**与种子表一致**，行号已锚定。
- ⚠️ **修正 1：ATG 不是独立类。** `AdaptiveTrajectoryGuider_pos` 是 `CPositionCtrl` 的**成员方法**（`src/DRVT/drvposATG.cpp:49`），由 `theParamRTAtu` 驱动；不是 `CRtu` 的一部分，也没有独立的 `CAtg` 类。
- ⚠️ **修正 2：`theObserver` 是全局指针，不是 `CDrive` 成员。** 定义 `src/DRVT/drvobserver.cpp:38`，声明 `drvobserver.hpp:386`；调用方式是 `theObserver->TaskNNus()`，与 `PosCtrl./SpdCtrl./CurrCtrl.` 的成员调用不同。
- ⚠️ **补充 3：参数不是单文件。** 每个参数族是 `Struct / Defaults / Objects` 三元组（`param_user.h`）+ 生成的 access/objects/defaults 头（`INCLUDE/gen/`, `INCLUDE/p_*_C317.h`）。`motor-control-parameter` skill 的锚点应扩展到这些文件。

---

## 1. 任务周期拓扑（已核对调用顺序）

调度粘合层：`CDrive::TaskNNus()` @ `src/DRVT/drvtaskcycle.cpp`。
每个控制模块都有定点/浮点双胞胎（`USE_DRV_FLOAT` → `TaskNNus_Float()` vs `TaskNNus()`）。

| 任务 | 周期 | 入口 `file:line` | 已核对调用顺序（`file:line`） |
|---|---|---|---|
| `Task62us` | 62.5 µs | `drvtaskcycle.cpp:47` | `theSensors->Task62us`(99/101) → `Rtu.Task62us`(105) → `SpdCtrl.Task62us`(116/118) → `theObserver->Task62us`(126) → `CurrCtrl.Task62us`(135/137) |
| `Task125us` | 125 µs | `drvtaskcycle.cpp:148` | `Rtu.Task125us`(156)（FFT 数据采样） |
| `Task250us` | 250 µs | `drvtaskcycle.cpp:162` | `theSensors->Task250usPart1`(190) → `Rtu.Task250us`(192) → 模式仲裁(203-232) → `PosCtrl.Task250us`(268/270) → `SpdCtrl.Task250us`(282/284) → `theObserver->Task250us`(292) → `CurrCtrl.Task250us`(300/302) → `theSensors->Task250usPart2`(315) → `theMonitoring->Task250us`(323) |
| `Task1ms` | 1 ms | `drvtaskcycle.cpp:339` | `theSensors->Task1ms`(351) → `Rtu.Task1ms`(353) → `theMonitoring->Task1ms`(356) → `CurrCtrl.Task1ms`(360/362) → `Task1msParaSwitch`(365) |
| `TaskMainLoop` | 后台 | `drvtaskcycle.cpp:475` | `theMonitoring->TaskMainLoop`(480) → `Statem.TaskMainLoop`(482) → `theSensors->TaskMainLoop`(484) → `Rtu.TaskMainLoop`(486) |

**关键事实（供两代理引用）**
- 电流环与速度环**都在 62.5 µs** 运行；位置环**仅在 250 µs** 运行。→ 频率嵌套：位置(250) ⊃ 速度(62.5/250) ⊃ 电流(62.5/250)。
- `Rtu` 分布在 **62.5 / 125 / 250 µs / 1 ms / MainLoop** 全部任务槽——整定/振动检测跨周期，重逻辑在慢任务。
- 250 µs 内先做 AXF→DRV 模式仲裁（`uiOpmRequest` → `m_uiCtrlReg`，`drvtaskcycle.cpp:203-232`），电流控制模式下**跳过**位置环（`drvtaskcycle.cpp:262`）。
- `Task62us` 无位置环、无 Monitoring；`Task250us` 才闭合位置环并上报 `FromDrvCtrl.lPosAct`。

---

## 2. 控制模块锚点表（已核对 类 / 实例 / 文件 / 任务槽）

`CDrive` 成员实例声明 @ `src/LXM16D_PLUS/func/DRV/drv.hpp:449-454`。

| 控制域 | 类 | 实例 | 实现 `.cpp` | 头文件 | 任务槽 | 调用形式 |
|---|---|---|---|---|---|---|
| 状态机 | `CStatem` | `Statem` (drv.hpp:449) | `src/DRVT/drvstatem.cpp` | `func/DRV/…` | 1ms / Main | 成员 |
| 位置环 | `CPositionCtrl` | `PosCtrl` (drv.hpp:450) | `src/DRVP/drvposctrltasks.cpp` (+`drvposparascal.cpp`) | `func/DRV/drvpositionctrl.hpp` | 250 µs | 成员 |
| 速度环 | `CSpeedCtrl` | `SpdCtrl` (drv.hpp:451) | `src/DRVP/drvspdctrltasks.cpp` (+`drvspdparascal.cpp`) | `func/DRV/drvspeedctrl.hpp` | 62.5 / 250 µs | 成员 |
| 电流环 | `CCurrentCtrl` | `CurrCtrl` (drv.hpp:452) | `src/DRVC/drvcurrctrltasks.cpp` (+`drvcurrparascal.cpp`) | `func/DRV/drvcurrentctrl.hpp` | 62.5 / 250 µs / 1 ms | 成员 |
| 换向辨识 | `CDrvWakeShake` | `WakeShake` (drv.hpp:453) | `src/DRVT/drvWakeAndShake.cpp` | `func/DRV/…` | 由状态机触发 | 成员 |
| 实时整定 | `CRtu` | `Rtu` (drv.hpp:454) | `src/DRVT/drvRtu.cpp` | `drvRtu.hpp` | 62.5/125/250 µs/1ms/Main | 成员 |
| 观测器 | `CObserver` | `theObserver` **(全局)** | `src/DRVT/drvobserver.cpp:38` | `func/DRV/drvobserver.hpp:386` | 62.5 / 250 µs | **全局指针 `->`** |
| 弱磁 | `CObserver_Fluxweaken` | 观测器内 | `src/DRVT/Observer_FluxWeaken.cpp` | — | 经电流环 | 内含 |

**子模块归属（种子表已述，此处未逐一复核行号，标记 TBC）**：`CurrCtrl` 内含 `Notch1/2`、`ANotch1/2`、`CurrPT1`、`PWM(CPWM)`；`SpdCtrl` 内含 `AntiResSup1/2/3`；`theObserver` 内含 `Observer_FW`。

---

## 3. 整定 / ATG 锚点（含关键修正）

整定相关代码分属**两个不同载体**，两代理需据此划清边界：

### 3.1 `CRtu` —— 实时整定 / 振动检测状态机
- 文件：`src/DRVT/drvRtu.cpp`；任务方法 `Task62us`(123) / `Task1ms`(131) / `Task125us`(183) / `Task250us`(190) / `TaskMainLoop`(209)。
- 两套状态机（枚举成员）：
  - `m_uiRTAtuState`：`StateRTAtu_Init→Start→Update→Detect→Process→End→Idle`（`drvRtu.cpp:312-429`）。
  - `m_uiRTVibDetState`：`StateRTVibDet_Init…`（`drvRtu.cpp:506+`），振动检测子状态。
- 门控证据：`Detect→Process` 依赖运行标志 `m_bRunStateAct` 与 `ANotchFilt.m_bAdpNotchIsSet`（`drvRtu.cpp:527`）。

### 3.2 ATG —— **`CPositionCtrl` 的方法，不是独立类** ⚠️
- 入口：`VOID CPositionCtrl::AdaptiveTrajectoryGuider_pos(...)` @ `src/DRVT/drvposATG.cpp:49`（`#if CFG_ATGMODEEN`）。
- 由 `theParamRTAtu` 驱动：`uiATGmode`（`drvposATG.cpp:63`）、`uiInertiaRatio`（`drvposATG.cpp:84`）。
- 内部用位置环自带的滤波器成员（`m_cSpdATGLPf2nd[]`、`m_cAccATGLPf2nd[]`）做轨迹整形 + 加速度前馈。

> **对两代理的含义**：把 “ATG 状态机” 归到 `CRtu` 是**错误**的。ATG（轨迹整形/前馈）在位置环内；`CRtu`（在线辨识/振动检测/整定编排）是独立成员。`auto-tuning-atg`（MCA）与 `auto-tuning`（Tuning Agent）重构 ATG 时，应分别锚定 `drvposATG.cpp`（整形/前馈，CPositionCtrl 方法）与 `drvRtu.cpp`（辨识/检测状态机，CRtu）。

---

## 4. 参数族锚点（补充 3 的展开）

运行时按**直接全局解引用**读取（legacy baseline），无 A/B 锁存。声明 @ `src/LXM16D_PLUS/INCLUDE/param_user.h`。

| 参数族 | 运行时结构 | 三元组（Struct / Defaults / Objects） | 备注 |
|---|---|---|---|
| 全局控制参 | `theParamCtrlGlob` (param_user.h:55) | `…Defaults` / `…Objects`（param_user.h:56-57） | 增益/前馈/弱磁等 |
| 参数集(×3) | `theParamCtrlSet[3]` (param_user.h) | `…Defaults` / `…Objects` | SET0/1/2 切换 |
| 扩展控制参 | `theParamCtrlE` | `…Defaults` / `…Objects` | — |
| 实时整定参 | `theParamRTAtu` | `…Defaults` / `…Objects` | **驱动 ATG / Rtu** |

**生成/定义文件（`motor-control-parameter` skill 锚点应扩展至此）**
- 对象定义：`INCLUDE/p_ctrlglob_objects_C317.h`（`theParamCtrlGlobObjects`）。
- 默认值：`INCLUDE/p_ctrlglob_defaults_C317.h`（`theParamCtrlGlobDefaults`）。
- Access/index：`INCLUDE/gen/paramaccess_drive_C317.h`（如 `CTRLG_KPIQ_ACCESSDATA` → `theParamCtrlGlob.uiKpIqUsr`）。
- 缩放：`CParascal` @ `src/DRVT/drvparascal.cpp` + 各域 `drv*parascal.cpp`（DRVC/DRVP）。
- R/W：`src/DRVT/drvparam.cpp`。

> 一次参数改动需同步：Objects（`p_*_objects`）+ Defaults（`p_*_defaults`）+ struct 字段（`param_user.h`）+ access/index（`paramaccess_*`）+ 缩放（`*parascal.cpp`），单位与控制推导一致。

---

## 5. 相对种子表的差异（Deltas）

| # | 种子表说法 | 已核对事实 | 影响 |
|---|---|---|---|
| D1 | “ATG methods in drvRtu.cpp / drvposATG.cpp（CRtu, ATG）” | ATG = `CPositionCtrl::AdaptiveTrajectoryGuider_pos`（drvposATG.cpp:49），与 `CRtu` 分离 | MCA `auto-tuning-atg`、Tuning `auto-tuning` 边界须据此重画 |
| D2 | 观测器列为 DRV 成员 `theObserver` | 是**全局指针**（drvobserver.cpp:38 / hpp:386），`->` 调用 | dependency-tracer 与实时预算分析需按全局对象处理 |
| D3 | 参数锚点＝`param_user.h` + `drvparascal.cpp` | 实为 Struct/Defaults/Objects 三元组 + `gen/paramaccess_*` | `motor-control-parameter` 一致性检查须覆盖 5 类文件 |
| D4 | 电流环任务槽“Task62us, Task250us” | 还有 **`Task1ms`**（`CurrCtrl.Task1ms` @ drvtaskcycle.cpp:360/362） | 电流环慢任务分支不可遗漏 |

---

## 6. 证据缺口（Evidence Gaps）

- 子模块行号未逐一复核：`CurrCtrl` 的 `Notch1/2 / ANotch1/2 / CurrPT1 / PWM`、`SpdCtrl` 的 `AntiResSup1/2/3`、`theObserver` 的 `Observer_FW`（标记 **TBC**，需 `module-analyzer` 补锚）。
- `m_fIqRefCtrl`（速度环→电流环）最终交付点为 setter 还是主动读取，未逐行确认（模块级方向已确认）。
- `CRtu` 各状态的收敛/停止判据与最坏整定时长未展开（属 Tuning Agent `auto-tuning` 推导范围）。
- `WakeShake` 由状态机触发的时序未展开（属状态机时序分析）。

---

## 7. 引用方式（供下游代理）

- **Motor Control Agent**：把第 1、2、4 节作为结构真值；重构 ATG 时用第 3.2 节锚点；任何数值改动按第 4 节 5 类文件走 `motor-control-parameter`。
- **Tuning Agent**：把第 3 节作为整定载体划分依据——`one-touch/auto` 锚 `drvposATG.cpp`(整形/前馈) 与 `drvRtu.cpp`(辨识/检测)；`adaptive` 锚 `drvAdaptiveNotchFilt.cpp / drvInertiaOnline.cpp / drvAntiResSup.cpp`。
- 每次使用前按各条 `file:line` 复核；行号漂移以源码为准。

---
*本产物由只读结构分析生成；不提出代码改动，不做安全认证判断。安全相关问题交 Function Safety Agent，算法本体交 Motor Control Agent。*