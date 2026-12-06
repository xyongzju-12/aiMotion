# 电流环算法基线（Current Loop — Algorithm Baseline）

> 产出：Motor Control Agent（算法本体重构 + 理论推导）
> 结构真值依据：`code_architecture_agent/work_product/LXM18H_Structural_GroundTruth_Baseline.md`
> 核对日期：2026-07-12 · 全部声明附 `file:line`；行号会漂移，引用前复核。
> baseline 分类：**legacy**（`virtual init/start` + `TaskNNus`，直接全局参数解引用）。只读分析，不改代码。

---

## 1. Scope & Skill Path

- **控制域**：电流环（FOC dq 电流 PI + 解耦 + 反电势前馈 + 电压限幅 + SVPWM）。
- **目标**：comprehend + organize + derive（建立可复核基线，暂不改动）。
- **skills**：`current-loop-control`（主）；`feedforward-filter`（Iq 参考滤波链）；`field-weakening`（电压受限时 Id 调节，仅标注接口）。
- **文件**：`src/DRVC/drvcurrctrltasks.cpp`（本体）、`src/LXM16D_PLUS/func/DRV/drvcurrentctrl.hpp`（契约）、`src/DRVC/drvcurrparascal.cpp`（缩放）。
- **实例/任务槽**：`CDrive::CurrCtrl`（`drv.hpp:452`）；主计算在 `Task62us_Float`（`drvcurrctrltasks.cpp:572`，62.5 µs）。定点孪生 `Task62us`（`:52`）由 `USE_DRV_FLOAT` 门控。`Task250us*` 为空壳（`:1153`），`Task1ms*` 处理慢分支。

---

## 2. Algorithm Logic

### 2.1 信号流（62.5 µs，Task62us_Float）

```mermaid
flowchart LR
    subgraph IN["输入 (file:line)"]
      SPD["速度 rpm<br/>getSpeedActCtrlLoopNoInvDir_Float :585"]
      IQA["Iq_act A :586"]
      IDA["Id_act A :587"]
      IQREF["Iq 参考<br/>SpdCtrl.getIqRefCtrl_Float :823/827"]
    end
    subgraph SAT["饱和增益 :640-695"]
      GC["m_fGainCo 查表 m_pfCrtSat[] :646-654"]
      KP["Kp*=GainCo :656-657"]
      KI["Ki*=GainCo :692-693"]
    end
    subgraph FF["前馈/解耦/EMF :698-733"]
      R["欧姆压降 IdR/IqR :718-719"]
      DEC["交叉耦合 ωLdId/ωLqIq :721-724"]
      EMF["反电势 PxEMF·speed :725"]
      FT["IdFFTerm=IdR-ωLqIq :731<br/>IqFFTerm=IqR+ωLdId+EMF :732"]
    end
    subgraph FILT["Iq 参考滤波链 :969-987"]
      AN["ANotch1/2 :970-971"]
      N["Notch1/2 :972-977"]
      PT1["CurrPT1 :982"]
    end
    subgraph VLIM["预测电压限幅(降 Iq 设定) :845-957"]
      PRED["预测 Ud/Uq :922-928"]
      CUT["|U|²>1.2·Ulim² → 削 Iq :930-955"]
    end
    subgraph PI["dq PI 调节器 :2181-2231"]
      IPART["Integ += Ki·dif"]
      PPART["Ppart = Kp·dif"]
      Y["YId/YIq = P + I + FF"]
    end
    subgraph ARW["圆限幅 + 抗饱和 VoltageCtrl_Float :1984-2158"]
      CIRC["|Y|²>Ulim² → 分轴优先削幅"]
      FRZ["积分冻结/回算(P,I 同号)"]
    end
    subgraph OUT["输出 :1114-1160"]
      PARK["dq→αβ 外推角 :1112-1123"]
      SVPWM["PWM.svpwmgen_calc_Float :1148"]
      UPD["Update_PWM_tripPhase_Float :1155/1159"]
    end
    SPD --> FF
    IQA --> SAT --> FF --> FT
    IQREF --> FILT --> VLIM --> PI
    FT --> PI --> ARW --> OUT
```

### 2.2 核心方程（缺省模式 case 0/15，`drvcurrctrltasks.cpp:2224-2230`）

位置式 PI + 前馈，前向欧拉积分（`Ki` 已含采样周期）：

$$
\begin{aligned}
u_{d}[k] &= K_{p,d}\,e_{d}[k] + I_{d}[k] + u_{d,ff}[k], \quad I_{d}[k]=I_{d}[k-1]+K_{i,d}\,e_{d}[k] \\
u_{q}[k] &= K_{p,q}\,e_{q}[k] + I_{q}[k] + u_{q,ff}[k], \quad I_{q}[k]=I_{q}[k-1]+K_{i,q}\,e_{q}[k]
\end{aligned}
$$

前馈/解耦（PU 域，`:718-732`）：

$$
u_{d,ff}=R\,i_d-\omega_e L_q i_q,\qquad
u_{q,ff}=R\,i_q+\omega_e L_d i_d+e_{emf},\qquad
e_{emf}=\psi_{PM}\,\omega_{mech,pu}
$$

饱和增益（`:646-693`）：$K_{p}^{sat}=g_{co}\,K_p$、$K_{i}^{sat}=g_{co}\,K_i$，$g_{co}$ 由 $|i_q|/I_0$ 查表 `m_pfCrtSat[0..4]` 线性插值得到（差分电感饱和补偿）。

### 2.3 状态 / 输入 / 输出（单位）

| 量 | 符号 | 单位 | 锚点 |
|---|---|---|---|
| Iq/Id 反馈 | `f_IqAct/f_IdAct` | A | `:586-587` |
| Iq 参考 | `m_fIqRef` | A | `:814-827` |
| 速度 | `fSpeedActRpm` | rpm | `:585` |
| 积分状态 | `m_fIqInteg/m_fIdInteg` | PU 电压 | `:2202/2198` |
| PI 输出 | `m_fYIq/m_fYId` | PU 电压 | `:2204/2200` |
| 限幅后 | `m_fYIqOut/m_fYIdOut` | PU 电压 | `VoltageCtrl_Float` |
| αβ 电压 | `m_fUalfa/m_fUbeta` | PU | `:1122-1123` |

PU 换算常量：`I_SC`（电流）、`N_SC`（速度）、`U_USR_SC`（电压）。离散步长 $T_s=62.5\,\mu s$。

### 2.4 参考来源与优先级（`:801-830`）

W&S / 手动电流 / 手动 Ukz / 正弦手动（`CTRL_WAKES|CTRL_I_MAN|CTRL_I_UKZ_MAN|CTRL_I_SIN_MAN`，`:801`）> AXF 电流模式（`CTRL_CURRT_AXF`，`:814`）> 弱磁 `m_fIqRefFW`（`CFG_OBS_FLUXWEAKEN`）> 速度环 `SpdCtrl.getIqRefCtrl_Float()`（`:823/827`，含 `m_uiInvDir` 反向）。

---

## 3. Theoretical Derivation

**假设**：(A) 前馈解耦理想 → d/q 解耦为两个独立一阶回路；(B) 单轴被控对象 $G(s)=\dfrac{1}{R+sL}$；(C) 反电势/交叉耦合作为已测前馈/扰动被抵消；(D) 电机常数 $R,L_d,L_q,\psi_{PM}$ 与 PU 缩放**未在源码给出 → 数值带宽标 TBC**。

连续 PI：$C(s)=K_p+\dfrac{K_{i,c}}{s}$，其中离散↔连续关系 $K_{i,c}=K_i/T_s$（代码 `m_fKiIq` 为每周期增量）。

**零极点对消整定**：取积分时间 $T_i=\dfrac{K_p}{K_{i,c}}=\dfrac{L}{R}$，PI 零点抵消对象极点 $-R/L$，则

$$
\frac{i(s)}{i_{ref}(s)}=\frac{\omega_c}{s+\omega_c},\qquad \omega_c=\frac{K_p}{L}\;\text{(PU 一致时)}
$$

即闭环退化为一阶低通，带宽 $\omega_c$。相位裕度在理想对消下 $\approx 90^\circ$。

**数字延迟**：计算延迟 1 拍 + PWM 更新 ≈ 0.5 拍，合计 $\approx 1.5T_s$。附加相位 $\varphi_d\approx-1.5\,\omega_c T_s$。代码用**外推电角度** `getEpsEExtra_Float()`（`:1112`）补偿部分旋转延迟。要求 $\omega_c T_s \ll 1$ 保证裕度：若目标 $\omega_c\le 2\pi\cdot1\text{kHz}$，则 $\omega_c T_s\approx0.39$，附加相位 $\approx-34^\circ$（TBC，取决于实际 $K_p$）。

**稳定/鲁棒**：
- 前向欧拉积分稳定域要求 $K_{i,c}T_s=K_i<2$（单轴），需按实际 `m_fKiIq` 复核（TBC）。
- 饱和增益 $g_{co}\in[\,]$ 随 $i_q$ 降低有效 $K_p,K_i$，在大电流下同步下调带宽——保持相对裕度但降低绝对带宽。
- 抗饱和（`VoltageCtrl_Float`）：电压矢量超圆时分轴优先削幅，并在 P、I 同号时冻结/回算积分（`:2043/2113`），防止 windup。这是**条件积分**式 ARW，非反算增益式。

---

## 4. Optimization / Innovation（提案，未改码）

| # | 提案 | 理论收益 | 实时/数值代价 | 风险 |
|---|---|---|---|---|
| O1 | 用**复矢量/前馈精确解耦**替代当前近似 ω·L 项 | 高速下 d/q 解耦残差↓，带宽可提 | +少量乘加/拍 | 低；需 Ld/Lq 准确 |
| O2 | ARW 改**反算式 back-calculation**（Tt=√(Ti·Td)） | 饱和恢复更平滑，超调↓ | 每轴 +1 乘 | 中；改积分行为需回归 |
| O3 | 积分离散化改 **Tustin** | 相位延迟↓，裕度↑ | 需存前一拍误差 | 低 |
| O4 | 滤波链相位预算显式化（ANotch→Notch→PT1 串联相位在 ωc 处求和） | 避免滤波吃掉裕度 | 仅分析 | 低 |

> 任一数值改动须经 `motor-control-parameter`，覆盖 Objects/Defaults/struct/access/缩放 5 类文件（见结构基线第 4 节）。

---

## 5. Verification Plan

- **频响**：注入 Iq 阶跃/正弦（代码已有 `CTRL_I_SIN_MAN` 手动带宽模式，`:993-1016`，`SineGenerator_Float`），测闭环带宽与相位裕度，对比对消整定预期一阶响应。
- **SimModel**：`src/DRVP/drvSimModel.cpp` 跑 d/q 阶跃，验证解耦（q 阶跃不应在 d 产生持续偏差）。
- **饱和/ARW**：强制电压受限，确认 `VoltageCtrl_Float` 削幅后无积分 windup、恢复无过冲。
- **裕度复核**：确认 $K_i<2$、$\omega_c T_s$ 在预算内（填入实际 `m_fKpIq/m_fKiIq` 后）。

---

## 6. Evidence Gaps & Handoffs

- **TBC（数值）**：`m_fKpIq/m_fKiIq/m_fPxLd/m_fPxLq/m_fPxEMF/m_fInvId0`、`I_SC/N_SC/U_USR_SC` 缩放、`m_pfCrtSat[]` 饱和表——均未在本文件给出，需 `drvcurrparascal.cpp` + 参数缺省文件核值。
- **弱磁交接**：`m_uiCurrentCtlMode==15` 走 `theObserver->Observer_FW.VoltageCtrl_Float`（`:1079`）→ 交 `field-weakening` skill。
- **电流预测模式**：`m_uiCurrentCtlMode 1..8`（`:2172-2215`，DBMPC/预测）为独立算法族，本基线仅覆盖 case 0/15，其余标注待专项重构。
- **子模块行号**：`Notch1/2 ANotch1/2 CurrPT1 PWM` 内部实现（`drvfilter.cpp`/`drvpwm.cpp`）未展开——交 `feedforward-filter` 与结构基线 TBC。
- **安全边界**：使能/W&S 门控（`STATUS_ENABLE`、`Statem.m_ulEnableDisableState`，`:1093`）触及安全状态 → 任何改动交 Function Safety Agent。