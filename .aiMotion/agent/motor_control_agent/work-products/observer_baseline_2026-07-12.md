# 观测器算法基线（Observer — Algorithm Baseline）

> 产出：Motor Control Agent（算法本体重构 + 理论推导）
> 结构真值依据：`code_architecture_agent/work_product/LXM18H_Structural_GroundTruth_Baseline.md`
> 关联：`current-loop_baseline`（DOB/摩擦/弱磁注入 Iq 参考）、`speed-position-loop_baseline`（状态估计供反馈/前馈）
> 核对日期：2026-07-12 · 全部声明附 `file:line`。baseline 分类：**legacy**。只读分析。

---

## 0. 关键结构补正（先读）⚠️

观测器域实为**两族、两层**，结构基线与 `observer` skill 种子表只指向 `CObserver@drvobserver.cpp`，遗漏了经典状态观测器：

| 族 | 载体 | 层 | 职责 |
|---|---|---|---|
| **状态估计**（位置/速度/扰动转矩） | `CEncSpeedObserver` | ENC 层 `func/ENC/EncSpeedObserver.cpp` | 3 态龙贝格观测器 |
| **扰动/摩擦补偿**（注入 Iq 参考） | `CObserver`（编排）+ 子观测器 | DRVT 层 `src/DRVT/drvobserver.cpp` | LESO-DOB + 摩擦 + 弱磁 |

> `CObserver` **不是**经典速度观测器，而是**补偿编排器**：它在 62.5 µs 把 `iqRefCtrl ± DOB_iq ± Friction_iq` 求和后经 `setIqRefFW` 送电流环（`drvobserver.cpp:216-249`）。真正的位置/速度/扰动转矩状态估计在 `CEncSpeedObserver`。

---

## 1. Scope & Skill Path

- **控制域**：观测器（状态估计 + 扰动观测 DOB/LESO + 摩擦观测 + 弱磁编排）。
- **目标**：comprehend + organize + derive。
- **skills**：`observer`（主）；`field-weakening`（`Observer_FW`，仅接口，见电流环基线交接）；`friction-compensation`（`Observer_Friction`，仅接口）。
- **文件**：`src/DRVT/drvobserver.cpp` + `func/DRV/drvobserver.hpp`（编排/DOB/摩擦/弱磁）；`func/ENC/EncSpeedObserver.cpp`（状态观测器）。
- **实例/任务槽**：全局 `theObserver`（`drvobserver.cpp:38`，结构基线 D2）；`Task62us`（`:146`）、`Task250us`（`:257`）、`Task1ms`（`:267`）。`CEncSpeedObserver::Task62us_Float`（`EncSpeedObserver.cpp:103`）由传感/编码器链驱动（`theSensors->Task62us` 内，TBC 精确调用点）。

---

## 2. Algorithm Logic

### 2.1 两族观测器数据流

```mermaid
flowchart LR
    subgraph SE["状态估计 CEncSpeedObserver 62.5µs"]
      INN["新息 f_PosDiff = eps32 − PosDach :126"]
      POSH["位置估计 m_fPosActDach :134"]
      SPDH["速度估计 m_fSpeedActDach :140"]
      TRQH["扰动转矩估计 m_fTorqueStoerDach :145"]
    end
    subgraph COMP["补偿编排 CObserver::Task62us :146"]
      FRIC["摩擦补偿 Observer_Friction :152"]
      DOB["DOB/LESO Observer_DOB :176"]
      FW["弱磁 Observer_FW.CLA_Run :202"]
      SUM["iqSum = iqRefCtrl ± DOB ± Fric :216-243"]
    end
    IQA["Iq_act (转矩电流)"] --> INN
    IQA --> DOB
    INN --> POSH --> SPDH --> TRQH
    SPDH -. 速度反馈/前馈 .-> COMP
    FRIC --> SUM
    DOB --> SUM
    FW --> SUM
    SUM -->|setIqRefFW| CUR["电流环 m_fIqRefFW"]
```

### 2.2 状态观测器 — 3 态龙贝格（`EncSpeedObserver.cpp:124-147`）

机械模型（双积分 + 扰动转矩），离散预测-校正，新息 $e=\varepsilon_{enc}-\hat\theta$：

$$
\begin{aligned}
\hat\theta[k] &= \hat\theta[k\!-\!1] + \hat\omega[k\!-\!1]\,k_\theta - \hat\tau_d[k\!-\!1]\,s_3 + i_q\,s_4 + L_1\,e \\
\hat\omega[k] &= \hat\omega[k\!-\!1] + s_6\,e - \hat\tau_d[k\!-\!1]\,s_7 + i_q\,s_8 \\
\hat\tau_d[k] &= \hat\tau_d[k\!-\!1] + J_{obs}\,s_{10}\,e
\end{aligned}
$$

- 状态：$\hat\theta$=`m_fPosActDach`、$\hat\omega$=`m_fSpeedActDach`、$\hat\tau_d$=`m_fTorqueStoerDach`（扰动/负载转矩）。
- 输入：$i_q$=`m_fObserverIqAct`（转矩电流，PU，`:124`）。
- 观测器增益（L 向量）：`m_fObserverGain1`(L1)、`m_fScaling6`(s6)、`ulSpdObsInertia·m_fScaling10`(s10)。
- 使能：`theParamCtrlGlob.uiSpdObsActive`（`EncSpeedObserver.cpp:80`，值 2 有额外分支 `:184`）。

### 2.3 扰动观测器 — 2 阶 LESO（ADRC 风格，`drvobserver.cpp:2279-2321`）

对速度回路的线性扩张状态观测器，把集总扰动扩张为一个状态 $z$：

$$
\begin{aligned}
e &= \omega_{in} - \hat\omega \\
z[k] &= z[k\!-\!1] + K_0\,e\,T_s \qquad(\text{扩张态：扰动})\\
\hat\omega[k] &= \hat\omega[k\!-\!1] + \big(b\,i_{q,ref} + z + K_1 e\big)T_s \\
i_{q,dob} &= -b^{-1}\,z \ \ \xrightarrow{\text{一阶滤波}}\ i_{q,dob,filt}
\end{aligned}
$$

- 观测器增益 `m_LESO_Gain_K0/K1`；输入增益 `m_GPIO_Coef_biqRef`(b·iqRef)、`m_GPIO_Coef_b_Div`(b⁻¹)；积分步 `m_DOB_integral_Ts`。
- 输出 `m_LESO_Output_Disturbance_iq` 经 `m_DOB_Filter_PrmA/B` 一阶滤波后作为补偿电流。
- 带宽默认 `DOB_W_Bandwidth_Default=1500`（`drvobserver.hpp:300`）。仅 `isInState6()`（运行态）激活（`:172`）。

### 2.4 摩擦观测/补偿 `Observer_Friction`（接口，`drvobserver.hpp:198-227`）

多模型：Stribeck（`Friction_Stribeck_Cal`）、Karnopp（`Friction_KarnoppModel_Cal`）、Mix（`Friction_MixModel_Cal`），前馈式 `FrictionCompensate_ModelFF`。含 CW/CCW 转矩测辨识序列（`m_frictionTrqCWTest[]`）。→ 详见 `friction-compensation` skill。

### 2.5 弱磁 `Observer_FW`（接口，`drvobserver.hpp:65-158`）

电压环（`m_fCoefFwVolKp/Ki`）+ Q 轴电流限制环（`m_fCoefFWQLimitKi`），在 CLA 上跑（`CLA_Run`，`:202`），输出 `FW_CLA_Out.m_fIqRefFW_Filter`。→ 详见 `field-weakening` skill。

---

## 3. Theoretical Derivation

**假设**：观测器/缩放常数（`L1/s3..s10/K0/K1/b/J_obs`）未在源码给出 → 数值极点/带宽 **TBC**；机械模型为刚性单质量。

**龙贝格观测器**：连续机械模型 $\dot x = Ax + Bi_q$，$x=[\theta,\omega,\tau_d]^T$，

$$
A=\begin{bmatrix}0&1&0\\0&0&-1/J\\0&0&0\end{bmatrix},\ 
B=\begin{bmatrix}0\\K_t/J\\0\end{bmatrix},\ 
C=[1\ 0\ 0]
$$

观测器 $\dot{\hat x}=A\hat x+Bi_q+L(\varepsilon-\hat\theta)$，$L=[L_1,s_6,J_{obs}s_{10}]^T$。误差动态 $\dot{\tilde x}=(A-LC)\tilde x$——把扰动转矩当常值（$\dot\tau_d=0$）扩张为第 3 态，故本质是**降阶扩张状态观测器**。极点由 $\det(sI-(A-LC))=0$ 配置，需 $L$ 使三极点在稳定域内且比速度环快（收敛快于被观测动态）。

**LESO/ADRC**：把 $b\,i_q$ 外的一切（负载、参数误差、非线性）集总为总扰动 $f$，扩张态 $z\to f$。2 阶 LESO 误差极点由 $K_0,K_1$ 配置，常用带宽参数化 $K_1=2\omega_o,\ K_0=\omega_o^2$，$\omega_o$≈观测器带宽（默认 1500，单位待定 TBC）。补偿 $i_{q,dob}=-z/b$ 抵消扰动 → 把对象“归一化”为积分链，提升抗扰。带宽越高抗扰越强但放大噪声——经一阶滤波折中。

**噪声-延迟权衡**：状态观测器/LESO 均在校正增益（L 或 K）与噪声灵敏度间折中；增益大→收敛快、抗扰强、但噪声/量化放大，附加相位延迟侵蚀内环裕度。补偿注入点在 Iq 参考（`setIqRefFW`），故 DOB/摩擦相位必须与电流环带宽协调。

**级联位置**：状态观测器为速度/位置环提供更平滑的 $\hat\omega$（降编码器差分噪声）；DOB/摩擦作为**扰动前馈**改善抗扰而非改变标称环增益——与刚性/整定解耦，可独立启停（`uiSpdObsActive`/`m_bDOBCompensateFlg`/`m_bFrictionCompensateFlg`）。

---

## 4. Optimization / Innovation（提案，未改码）

| # | 提案 | 理论收益 | 代价 | 风险 |
|---|---|---|---|---|
| O1 | 状态观测器增益 `L` 显式按带宽参数化（当前散落 scaling 常数） | 可复现整定、极点可视 | 仅重构 param 映射 | 低 |
| O2 | LESO 升 3 阶（含加速度态） | 高动态扰动跟踪↑ | +1 态每拍 | 中；噪声↑需再调滤波 |
| O3 | 状态观测器 $\hat\omega$ 与 DOB 融合（避免二者对同一速度误差重复作用） | 防补偿叠加/相位打架 | 需仲裁逻辑 | 中 |
| O4 | 观测器噪声-延迟预算：把 L/K 引入相位延迟量化进电流环裕度 | 防抗扰增益吃裕度 | 仅分析 | 低 |

> 观测器带宽/增益改动经 `motor-control-parameter`；扰动补偿与惯量 `m_J` 相关须先过 `inertia-identification` 质量门。

---

## 5. Verification Plan

- **状态观测器**：注入编码器噪声，比较 $\hat\omega$ vs 差分速度的噪声/延迟；阶跃负载看 $\hat\tau_d$ 收敛。
- **DOB/LESO**：施加阶跃/斜坡负载扰动，测抗扰恢复时间与残差，开关 DOB 对比；扫 $\omega_o$ 看噪声-抗扰折中。
- **稳定**：确认观测器极点比速度环快且在离散稳定域（填入实际 L/K）。
- **注入协调**：确认 `setIqRefFW` 后 DOB+摩擦叠加不超 IqLim、不与速度环 ARW 打架。
- **SimModel**：`drvSimModel.cpp` 带单质量+扰动模型跑闭环。

---

## 6. Evidence Gaps & Handoffs

- **TBC（数值）**：`m_fObserverGain1/m_fScaling3..10/ulSpdObsInertia`（龙贝格 L 与缩放）、`m_LESO_Gain_K0/K1/m_GPIO_Coef_b*`（LESO）、`m_J`——需 `EncSpeedObserver` 参数与 `drvparascal.cpp` 核值。
- **调用点**：`CEncSpeedObserver::Task62us_Float` 在传感/编码器链的精确调用位置未逐行确认（在 `theSensors->Task62us` 内，TBC）。
- **弱磁**：`Observer_FW`（电压环 + Iq 限制环，CLA）→ 交 `field-weakening`（并见电流环基线 mode 15 交接）。
- **摩擦**：`Observer_Friction`（Stribeck/Karnopp/Mix + 辨识序列）→ 交 `friction-compensation`；与速度环 `m_fIqFricTerm`（前馈式，见速度环基线 §2.3）的**职责重叠**需澄清：一为观测补偿、一为前馈，勿双重补偿。
- **CLA/多核**：`Observer_FW.CLA_Run` 在协处理器执行，共享变量 `volatile` 资格与屏障属结构/实时分析 → 交 Code Architecture Agent。
- **安全边界**：`isInState6/678` 门控与使能耦合触及安全状态 → 相关改动交 Function Safety Agent。