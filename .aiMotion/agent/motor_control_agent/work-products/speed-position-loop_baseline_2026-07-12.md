# 速度/位置环算法基线（Speed & Position Loop — Algorithm Baseline）

> 产出：Motor Control Agent（算法本体重构 + 理论推导）
> 结构真值依据：`code_architecture_agent/work_product/LXM18H_Structural_GroundTruth_Baseline.md`
> 上游：`current-loop_baseline_2026-07-12.md`（内环，接收本环输出 `m_fIqRefCtrl`）
> 核对日期：2026-07-12 · 全部声明附 `file:line`。baseline 分类：**legacy**。只读分析。

---

## 1. Scope & Skill Path

- **控制域**：位置环（P + 速度前馈）+ 速度环（PI + DT1 伪微分 + 抗谐振 + 加速度/摩擦前馈 + ARW）。
- **目标**：comprehend + organize + derive。
- **skills**：`position-velocity-loop`（主）；`feedforward-filter`（LeadLag/OSup/参考滤波/前馈）；`mid-freq-vibration`（AntiResSup，仅接口）；`friction-compensation`（仅接口）；ATG 交 `auto-tuning-atg`。
- **文件**：`src/DRVP/drvspdctrltasks.cpp`、`src/DRVP/drvposctrltasks.cpp`（本体）；头 `func/DRV/drvspeedctrl.hpp`、`func/DRV/drvpositionctrl.hpp`；缩放 `drvspdparascal.cpp`/`drvposparascal.cpp`。
- **实例/任务槽**：`CDrive::PosCtrl`（`drv.hpp:450`，250 µs）、`CDrive::SpdCtrl`（`drv.hpp:451`，62.5 µs PI + 250 µs 参考/前馈）。

---

## 2. Algorithm Logic

### 2.1 级联信号流

```mermaid
flowchart LR
    subgraph POS["位置环 250µs (drvposctrltasks.cpp)"]
      PREF["参考: PosRefFilter→AVOSup1/2 :88-101"]
      ATGP["ATG AdaptiveTrajectoryGuider_pos :148"]
      PERR["位置误差 INT32 lPosDif :186 →±64U :245"]
      KPP["P 控制器 m_fKpp·PosDiff :371"]
      SPDFF["速度前馈 SpdPrRef·Co+CiA402 :360"]
      POUT["m_fSpeedPosCtrl [rpm] :371"]
    end
    subgraph SREF["速度参考整形 250µs (drvspdctrltasks.cpp)"]
      OSUP["OSup 过冲抑制 :775"]
      LL["LeadLag :776 → m_fLeadLagOut :778"]
      ACCFF["加速度前馈 ΔLeadLag→filter→×Gain×J :831-882"]
      FRIC["摩擦补偿 Coulomb±/线性 :884-897"]
    end
    subgraph SPI["速度 PI 62.5µs (drvspdctrltasks.cpp)"]
      DT1["DT1 伪微分 PidDT1part :346"]
      ARES["抗谐振 AntiResSup1/2/3 :357-370"]
      IPI["I: Integ+=Ki·in·2 :588"]
      PPI["P: Kp·in·2 + AccFfd + Fric :594"]
      YS["m_fYSpeed=P+I :601"]
      LIM["±IqLim + ARW反算 :606-640"]
      IQREF["m_fIqRefCtrl [A] → 电流环"]
    end
    PREF --> ATGP --> PERR --> KPP --> POUT
    SPDFF --> POUT
    POUT --> OSUP --> LL --> ACCFF
    LL --> FRIC
    LL --> DT1 --> ARES --> IPI --> YS
    PPI --> YS --> LIM --> IQREF
    ACCFF -. AccFfdTerm .-> PPI
    FRIC -. IqFricTerm .-> PPI
```

### 2.2 位置环核心（纯 P + 速度前馈，`drvposctrltasks.cpp:371`）

$$
n_{ref}[k] = K_{pp}\cdot\Delta pos[k] + n_{ff}[k],\qquad
n_{ff}=n_{prof}\,c_{ffd}+n_{feed,CiA402}
$$

- **无积分项**——位置环是纯 P 控制器（`m_fSpeedPosCtrl = m_fKpp·m_lPosDiff + m_fSpdFfdTerm`）。
- 位置误差 `lPosDif` 全程 **INT32**（`:186` 注释：float 23-bit 尾数在大绝对位置会丢精度、需处理回绕），再饱和到 ±64U（`:245-263`）。
- 参考链：`PosRefFilter → PosRefAVOSup1/2`（抗振输出抑制）→ ATG（`theParamRTAtu.uiATGen` 门控，`:148`）。
- 动态 `Kpp`：振动指示 `VIB_CONFIRMED…` 降增益 + 位置稳定&低速切 `SET3`（`:308-355`）。

### 2.3 速度环核心

**62.5 µs PI（`drvspdctrltasks.cpp:588-601`）**，前向欧拉，`×2.0f` 为 IQ23 遗留标度：

$$
I[k]=I[k-1]+2K_i\,u_{pi}[k],\quad
P[k]=2K_p\,u_{pi}[k]+\tau_{acc}+\tau_{fric},\quad
y[k]=P[k]+I[k]
$$

其中 PI 输入 $u_{pi}=e_{spd}+y_{DT1}$：`e_spd = 指令 − 反馈`（`:352`），叠加 DT1 伪微分（`PidDT1part`，`:346`）与抗谐振补偿（`AntiResSup1/2/3.m_fSpdCompRpm`，`:357-370`）。

**参考限幅 + ARW（`:606-640`）**：`m_fYSpeed` 削到 ±IqLim；饱和时反算积分 `m_fSpeedInteg = ±IqLim − m_fSpeedPpart`（back-calculation ARW），并防止积分反向。输出 `m_fIqRefCtrl`。

**250 µs 参考整形与前馈**：
- `OSup`（过冲抑制）→ `LeadLag` → `m_fLeadLagOut`（`:775-778`）。
- 加速度前馈：`ΔLeadLagOut/250µs` → `SpdAccFfd(1)` 滤波 → `×m_fGainAccFfdCurrent×J比`（`:831-840`）→ 限幅 → `m_fAccFfdTerm`；ATG 模式下改用 `getAccFFATG_Float()`（`:846-857`）。
- 摩擦补偿（`:884-897`）：$|n|\ge n_{fc}$ 时 $\pm I_{fric,max}$；过零区线性 $I_{fric,max}\cdot(n/n_{fc})$（Coulomb + 过零线性）。

### 2.4 转矩/限速模式（`CTRL_I_UKZ_MAN|CTRL_CURRT_AXF`，`:71-235`）

独立的限速 PI 分支（`ModeID` 0/1/2），把速度环当作转矩模式下的速度限制器，输出 `m_fIqSpeedLimRef`（叠加到电流参考，见电流环基线 `:814`）。结构与主 PI 不同，含各自的钳位/ARW。

### 2.5 级联接线（已核对）

| 环 | 输出 | 单位 | 消费者 | 锚点 |
|---|---|---|---|---|
| 位置 | `m_fSpeedPosCtrl` (getter `getSpeedRefCtrl`) | rpm | 速度参考 → `OSup/LeadLag` | `drvpositionctrl.hpp:142` |
| 速度 | `m_fIqRefCtrl` (`getIqRefCtrl_Float`) | A | 电流环 `m_fIqRef` | `drvcurrctrltasks.cpp:823/827` |

时序：250 µs 内 `PosCtrl.Task250us → SpdCtrl.Task250us`（参考/前馈），62.5 µs 跑 `SpdCtrl.Task62us`（PI）→ `CurrCtrl.Task62us`。位置更新率 4 kHz、速度 PI 16 kHz——内快外慢时标分离。

---

## 3. Theoretical Derivation

**假设**：(A) 内环（速度对电流、速度对位置）带宽足够高，可视为理想；(B) 机械 `n/τ = 1/(Js)`（转矩→速度积分）、`pos/n = 1/s`（速度→位置积分）；(C) `Kpp/Kp/Ki/J/I_SC/N_SC` 缩放未在源码给出 → 数值带宽 **TBC**。

**位置环（P）**：位置对速度是积分器 `1/s`。纯 P 控制器 $K_{pp}$，内环理想时闭环

$$
\frac{pos}{pos_{ref}}=\frac{K_{pp}}{s+K_{pp}}\ \Rightarrow\ \omega_{pos}\approx K_{pp}
$$

一阶低通，无稳态位置误差需靠**速度前馈**（$c_{ffd}\to1$ 时前馈消除跟随误差），因为纯 P 对斜坡指令有稳态跟随误差 $e_{ss}=v/K_{pp}$。

**速度环（PI on 1/(Js)）**：

$$
\frac{n}{n_{ref}}=\frac{K_p s+K_{i,c}}{Js^2+K_p s+K_{i,c}},\quad
\omega_n=\sqrt{K_{i,c}/J},\ \ 2\zeta\omega_n=K_p/J
$$

其中 $K_{i,c}=2K_i/T_s$（代码 `×2` + 每周期增量）。DT1 伪微分在 $u_{pi}$ 加入相位超前，提高中频相位裕度而不放大高频噪声（相对纯 D）。抗谐振 `AntiResSup` 在反馈路陷波，压掉机械谐振极点对。

**级联分离**：$\omega_{pos}<\omega_{spd}<\omega_{cur}$（250 µs / 62.5 µs / 62.5 µs 采样支撑）。刚性/整定即协调这三者的带宽比（交 `rigidity-setting`）。

**前馈作用**：
- 速度前馈（位置环）：抵消斜坡跟随误差，量级由 `m_fSpdFfdCo` 决定。
- 加速度前馈（速度环）：补偿惯量转矩 $J\dot n$，`×InertiaRatio` 使前馈随辨识惯量缩放（`:838`）——依赖惯量辨识质量（交 `inertia-identification`）。
- 摩擦前馈：补偿库仑摩擦，过零线性段避免符号抖动。

**稳定/数值**：
- 速度积分前向欧拉稳定域要求 $2K_i<1$（含 `×2`），按实际值复核（TBC）。
- ARW 采 back-calculation（`m_fSpeedInteg=±IqLim−Ppart`），比条件积分恢复更快但对 `Ppart` 噪声敏感。
- 位置误差 INT32 是正确工程选择：float 尾数不足以承载大绝对位置。

---

## 4. Optimization / Innovation（提案，未改码）

| # | 提案 | 理论收益 | 代价 | 风险 |
|---|---|---|---|---|
| O1 | 位置环加**加速度前馈直通**（当前仅在速度环）到位置输出，或双前馈整形 | 高动态跟随误差↓ | 需 profile 加速度 | 低 |
| O2 | 速度 DT1 伪微分参数与 AntiResSup 相位在 ωspd 处联合预算 | 避免二者相位叠加吃裕度 | 仅分析 | 低 |
| O3 | 摩擦模型加 **Stribeck + 黏性项**（当前仅 Coulomb+过零线性） | 低速爬行/换向尖峰↓ | 每拍 +几乘 | 中；需摩擦辨识 |
| O4 | ARW 由 back-calc 改**积分器条件冻结+回算混合** | 对 Ppart 噪声更鲁棒 | 逻辑略增 | 中；改积分行为需回归 |

> 数值改动经 `motor-control-parameter`（5 类文件）。惯量比相关改动先过 `inertia-identification` 质量门。

---

## 5. Verification Plan

- **速度环频响**：`CTRL_I_SIN_MAN` 手动模式注入正弦，测 $\omega_{spd}$、$\zeta$，对比二阶预期。
- **位置环阶跃/斜坡**：验证速度前馈把斜坡稳态跟随误差压到 ≈0；关前馈应见 $e_{ss}=v/K_{pp}$。
- **级联分离**：确认 $\omega_{pos}<\omega_{spd}$（填入实际 `Kpp/Kp/Ki/J`）。
- **ARW/限幅**：强制 IqLim 饱和，确认无 windup、恢复无过冲。
- **抗谐振/摩擦**：SimModel（`drvSimModel.cpp`）带机械谐振模型验证 AntiResSup 陷波；低速验证摩擦过零无抖振。

---

## 6. Evidence Gaps & Handoffs

- **TBC（数值）**：`m_fKpp*/m_fKpSpeed*/m_fKiSpeed*/m_fSpdFfdCo/m_fGainAccFfdCurrent/m_fIqFricMax/n_fc` 与 `N_SC/I_SC/P_SI_USR` 缩放、`×2.0f` 标度含义——需 `drv*parascal.cpp` + 参数缺省文件核值。
- **位置→速度参考赋值点**：`m_fSpeedRef` 由位置输出写入的确切行未逐行确认（`OSup.Calc(m_fSpeedRef)` 之前），方向已确认。
- **子模块**：`PidDT1part / OSup / LeadLag / PosRefAVOSup / AntiResSup1/2/3 / SpdAccFfdFilter` 内部实现（`drvfilter.cpp`/`drvAntiResSup.cpp`）未展开 → 交 `feedforward-filter` / `mid-freq-vibration`。
- **ATG**：`AdaptiveTrajectoryGuider_pos/_spd`（`drvposATG.cpp`）为整定/前馈整形，按结构基线 §3.2 交 `auto-tuning-atg`。
- **动态增益/SimModel**：`ATTAlgo`、`m_ParamPassive`、Stiffness-standstill 分支属整定/被动模型 → 交 Tuning Agent。
- **安全边界**：`STATUS_ENABLE` 门控与积分复位触及使能/安全状态 → 相关改动交 Function Safety Agent。