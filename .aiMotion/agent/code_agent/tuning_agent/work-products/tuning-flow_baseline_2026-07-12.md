# 整定流程基线（Tuning Flow — Baseline）

> 产出：Tuning Agent（整定流程编排 + 与控制律的调用关系）
> 结构真值依据：`code_architecture_agent/work_product/LXM18H_Structural_GroundTruth_Baseline.md`（补正 D1：ATG=`CPositionCtrl` 成员、辨识/整定挂 `CRtu`）
> 上游控制律依据：`motor_control_agent/work-products/`（电流环 · 速度/位置环 · 观测器 · 惯量辨识 · 刚性/抑振 5 域基线）
> 核对日期：2026-07-12 · 全部声明附 `file:line`。baseline 分类：**legacy**。只读分析。

---

## 0. 三级整定与载体（先读）

| 层级 | skill | 载体/锚点 | 在线辨识 | 说明 |
|---|---|---|---|---|
| **one-touch** | `one-touch-tuning` | `uiStiffnessIndex` → `m_uiStiffTable[32][6]`（`drv.hpp:45`） | 无 | 用户选刚性等级 → 一键展开全环增益 |
| **auto-tuning** | `auto-tuning` | `CRtu` RTAtu 状态机（`drvRtu.cpp:314-433`）+ RLS + 振动检测 + ATG | 有（一次性） | 激励→辨识→刚性爬升→抑振→验证 |
| **adaptive** | `adaptive-tuning` | 同上 + 动态刚性斜坡（`drv.cpp:1366-1385`） | 有（持续） | 运行中连续自适应刚性 |

> Tuning Agent 是**编排者**：本身不含控制律，而是按状态机时序调度上游 5 域控制律（motor_control_agent 已基线化）。

---

## 1. Scope & Skill Path

- **域**：整定流程编排（one-touch / auto / adaptive 三级）。
- **skills**：`one-touch-tuning`、`auto-tuning`、`adaptive-tuning`（tuning_agent）；调用 motor_control 的 `rigidity-setting`/`inertia-identification`/`resonance-suppression`/`auto-tuning-atg`。
- **文件**：`src/DRVT/drvRtu.cpp`（RTAtu + RTVibDet 双状态机）、`src/DRVT/drvposATG.cpp`（ATG 轨迹整形）、`src/DRVT/drv.cpp`（刚性表应用/动态刚性）、`func/DRV/drvInertiaOnline.hpp`（RLS）。

---

## 2. Flow Logic

### 2.1 一键整定（one-touch）

```mermaid
flowchart LR
    SEL["用户选刚性 uiStiffnessIndex"] --> TBL["查 m_uiStiffTable[idx][0..5] drv.hpp:45"]
    TBL --> POS["位置 Kpp"]
    TBL --> SPD["速度 Kpn / TNn"]
    TBL --> FF["前馈 Tau / OSup阻尼"]
```

- 纯静态映射，无在线辨识（`rigidity-vibration-suppression_baseline` §2.1）。惯量比 `uiInertiaRatio` 由用户/默认给定，驱动加速度前馈缩放（速度环基线 §2.3）。

### 2.2 自动整定（auto-tuning）— RTAtu 刚性爬升-回退搜索（`drvRtu.cpp:314-433`）

```mermaid
stateDiagram-v2
    [*] --> Init
    Init --> Start: RLS 惯量就绪 m_bRLSCalInitDone :320
    Start --> Update: 运行态 m_bRunStateAct :337
    Update --> Detect: 触发振动检测 RTVibDet_Init :348
    Detect --> Process: 检出振动 → 刚性−− :375
    Detect --> Update: 稳定≥2周期 → 刚性++ :385-392
    Detect --> Update: 失运行态回退 :360
    Process --> End: 提交刚性 :407
    End --> Idle: 切回 STANDARD 模式 :417-424
    Idle --> [*]
```

**关键机制**：
1. **辨识门**：`Init→Start` 须 `m_bRLSOnlineEnb && m_bRLSCalInitDone`（`:319-323`）—— 惯量辨识（`inertia-identification_baseline`）收敛后方可整定，保证前馈/增益缩放有效。
2. **激励**：ATG（`AdaptiveTrajectoryGuider_pos`, `drvposATG.cpp:49`）对位置参考做二阶低通轨迹整形 + 加速度前馈 `×uiInertiaRatio·0.01`（`:84/100`），提供辨识/检测所需持续激励。
3. **刚性爬升-回退**（`Detect` 态，`:357-405`）：每次刚性变化等 200 ms（`:369`）；
   - 检出振动 `m_bRTVibDetIsOn` → **刚性递减**回退（`m_uiRTAtuStiffDyn--`, `:375`）→ Process 定格；
   - 连续 ≥2 检测周期（`uiVibDetCylicNum<<1`）无振动 → **刚性递增**爬升（`:385`），至 `m_uiRTAtuStiffMax` 封顶（`:395-402`）。
4. **振动检测子机** RTVibDet（`m_uiRTVibDetState`, `:505-660`）：Init→PreCond→DataAcq→Process→End，与自适应陷波 FFT 检测同源（`resonance-suppression`）。
5. **收尾**：`End` 切 `uiTuningMode=RTMODE_STANDARD`（`:417`）→ Idle，整定结果固化为工作刚性。

### 2.3 自适应整定（adaptive）

- 同一 RTAtu 状态机在 `adaptive` 模式下**持续运行**（不切回 STANDARD），配合**动态刚性斜坡** `m_fStiffIndxDyn`（`drv.cpp:1366-1385`）在 `uiDynGainSwTm` 内平滑变刚性 —— 运行中连续跟踪负载/谐振变化而不产生增益阶跃冲击。
- 启停沿触发：`m_uiRTUStiffDynEnb` 上升沿 → `StateRTAtu_Init`（`:304-308`）。

---

## 3. Theoretical Derivation

**假设**：刚性表量纲、`uiVibDetCylicNum`/200 ms 等时序常量为标定值（实映射 TBC）；单/两质量对象。

**爬升-回退搜索的稳定裕度语义**：auto-tuning 沿刚性表（等带宽比方向，见刚性基线 §3）单调升带宽，直到振动检测触发（谐振被激发 = 逼近稳定边界）即回退一档 —— 本质是**在线极值搜索**：把"最高可用带宽"作为目标，用振动出现作为裕度耗尽的可观测代理，回退保留安全余量。200 ms 等待 = 让每档增益的闭环瞬态沉降后再判定，避免把切换瞬态误判为谐振。

**辨识-整定-抑振的时序解耦**：三者严格串行门控 —— 先惯量辨识收敛（PE 激励 + RLS，`inertia-identification` §3）→ 再刚性爬升（增益随辨识惯量缩放）→ 遇谐振启抑振（陷波/抗谐振）。串行保证每级输入有效：增益缩放依赖 J、抑振中心依赖振动检测频率。ATG 提供贯穿全程的平滑激励，其二阶轨迹整形限制 jerk 以免激起非目标模态污染辨识。

**三级递进**：one-touch（开环映射，靠人给惯量）→ auto（一次性闭环辨识 + 搜索，收敛即固化）→ adaptive（持续闭环 + 斜坡切换，跟踪时变对象）。复杂度/鲁棒性递增，实时算力/发散风险随之上升，故 adaptive 需动态刚性斜坡与限幅守卫。

---

## 4. Optimization / Innovation（提案，未改码）

| # | 提案 | 收益 | 代价 | 风险 |
|---|---|---|---|---|
| O1 | 爬升步长自适应（远离边界大步、近边界小步） | 收敛快 + 边界精度↑ | 逻辑 | 中 |
| O2 | 回退档数随振动强度加权（强振多退） | 抗谐振鲁棒 | 需振动幅值量化 | 中 |
| O3 | 辨识置信度（P 迹）作为 Init→Start 门（替代布尔就绪） | 防未收敛即整定 | 暴露 P 迹 | 低 |
| O4 | adaptive 模式加抖动注入维持 PE | 时变对象跟踪↑ | 注入幅值预算 | 中；扰动可感 |
| O5 | 整定全程记录轨迹（刚性/J/振动）供离线复盘 | 可追溯/调试 | NVM/日志 | 低 |

> 时序常量/刚性上限/步长改动经 `motor-control-parameter`；整定输出写回经参数一致性闸门（第 4 步）。

---

## 5. Verification Plan

- **one-touch**：各刚性级映射正确 + 全环增益一致 + 稳定（已在刚性基线 §5）。
- **auto 收敛**：已知台架，验证 Init 门等辨识就绪、刚性爬升至封顶或振动回退、End 固化；测收敛耗时。
- **回退正确性**：人工激谐振，验证检出即降档并定格，不反复抖动。
- **时序解耦**：验证辨识未收敛不进爬升、无振动不启抑振（串行门控生效）。
- **adaptive**：时变负载，验证动态刚性斜坡平滑切换无冲击 + 持续跟踪；长时不发散。
- **激励质量**：ATG 二阶整形限 jerk，验证不激非目标模态污染辨识。
- **SimModel**：两质量 + 变负载模型跑三级整定闭环（`drvSimModel.cpp`）。

---

## 6. Evidence Gaps & Handoffs

- **TBC（时序/阈值）**：`uiVibDetCylicNum`、200 ms 等待、`m_uiRTAtuStiffMax`、`uiDynGainSwTm`、ATG 滤波器系数（`m_cSpdATGLPf2nd`）、`RTMODE_*` 枚举值 —— 需 `p_RTAtu` 参数与 `drvparascal` 核值。
- **上游控制律**：刚性表/增益（`rigidity-vibration-suppression_baseline`）、RLS 惯量（`inertia-identification_baseline`）、振动检测/陷波（`resonance-suppression`）、ATG 轨迹（`auto-tuning-atg`）—— 本流程仅编排，控制律本体见 motor_control_agent 5 域基线。
- **参数写回**：整定结果（`uiStiffnessIndex`/`uiInertiaRatio`/陷波中心）固化到 5 文件一致性 + NVM → 交 **参数一致性闸门（第 4 步）**。
- **模式仲裁**：`uiTuningMode`（STANDARD/adaptive）与驱动状态机 `isInState6`/`m_bRunStateAct` 的耦合、启停沿逻辑触及运行态门控 → 与 Code Architecture Agent 核实调用时序。
- **安全**：整定期间失稳/振动超限的故障响应、`ERR_ATU_*` 错误码、整定与安全状态（STO/Safe State）的互斥 → **交 Function Safety Agent**（整定不得绕过安全门控）。