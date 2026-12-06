# 惯量辨识算法基线（Inertia Identification — Algorithm Baseline）

> 产出：Motor Control Agent（算法本体 + 理论推导）
> 结构真值依据：`code_architecture_agent/work_product/LXM18H_Structural_GroundTruth_Baseline.md`（补正 D1：`CRtu` 实时整定单元）
> 关联：`speed-position-loop_baseline`（`×InertiaRatio` 加速度前馈随辨识缩放）、`observer_baseline`（`m_J`）、下游刚性/整定
> 核对日期：2026-07-12 · 全部声明附 `file:line`。baseline 分类：**legacy**。只读分析。

---

## 1. Scope & Skill Path

- **控制域**：在线惯量辨识（含黏滞摩擦 Bm、负载转矩 Tload 联合辨识）。
- **目标**：comprehend + organize + derive。
- **skill**：`inertia-identification`（主）。
- **文件**：`src/DRVT/drvInertiaOnline.cpp` + `func/DRV/drvInertiaOnline.hpp`。
- **载体/结构补正**：辨识器 `CInertiaOnlineIden InertiaIdenOnline` 是 **`CRtu` 的成员**（`Rtu.InertiaIdenOnline`，`drvRtu.cpp:96`），由 RTAtu 实时整定状态机驱动 —— 印证结构基线 D1（ATG/惯量辨识挂在实时整定链，非独立类）。
- **任务槽**（`drvRtu.cpp`）：
  - `RLS_DataCollect_Task62usNew()` @ `:127`（62.5 µs 采集 + 微分跟踪 + 窗口平均）
  - `RLS_Cal_Task1msNew()` @ `:716`（1 ms 递推）
  - `RLS_IdentOuput_Task1msNew()` @ `:717`（1 ms 输出/滤波/仲裁）
  - `RLS_InitNew()` @ `:96`（初始化）

---

## 2. Algorithm Logic

### 2.1 数据流

```mermaid
flowchart TB
    subgraph C["采集 62.5µs RLS_DataCollect :76"]
      TD1["速度跟踪微分器 ω̂,ω̇̂ :88-90"]
      TD2["电流跟踪微分器 îq :113-115"]
      TEM["电磁转矩 Tem=Kt·îq :116"]
      AVG["窗口平均 ×RecCollectCnt :139-142"]
    end
    subgraph R["递推 1ms RLS_Cal :164"]
      GATE["激励门 |acc|>2000 且 |ω|>10 :200"]
      RLS["3参数RLS θ=[J,Bm,Tload] :225-232"]
      GUARD["失败守卫 J/Bm 越界→重置 :235-241"]
    end
    subgraph O["输出 1ms RLS_IdentOuput :298"]
      AVGJ["多级平均 DisplayCnt/AvgCnt :348-352"]
      JUMP["突变抑制 ChangeValue :357"]
      OUT["m_ulInertiaFinal 惯量比"]
    end
    C --> AVG --> R --> GATE --> RLS --> GUARD --> O
```

### 2.2 采集与跟踪微分（62.5 µs，`:76-158`）

- 原始信号：`getSpeedEncRawMachine_Float`→rad/s（`:84-85`）、`getIqAct_Float`（`:110`），可选滑动平均 `MecOmegaMA/IqMA/SpdRefMA`。
- **2 阶跟踪微分器**（求 $\dot\omega$、$\dot i_q$，`Rin`=带宽增益）：
  $$\hat x \mathrel{+}= \dot{\hat x}\,\Delta t,\qquad \dot{\hat x}\mathrel{+}= (-2R_{in}\dot{\hat x} - R_{in}^2(\hat x - x))\,\Delta t$$
  即临界阻尼二阶滤波兼微分（`:88-90` 速度、`:113-115` 电流）。
- 电磁转矩 $T_{em}=K_t\,\hat i_q$（`m_fMotKt`，`:116/59`）。
- 采集计数 `m_fRecCollectCnt` 随速度分段（0.003125 / 0.00625 / 0.001，`:122-133`），窗口末做均值 `*Avg`（`:139-142`）供 1 ms 递推。

### 2.3 3 参数递归最小二乘（1 ms，`:164-296`）

**回归模型**（运动方程）：
$$T_{em} = J\,\dot\omega + B_m\,\omega + T_{load}$$

- 回归向量 $\varphi=[\dot{\hat\omega}_{avg},\ \hat\omega_{avg},\ 1]^T$（`fInput1/2/3`，`:203-205`）。
- 参数 $\hat\theta=[J,\ B_m,\ T_{load}]^T$（`m_fCoefJ/m_fCoefBm/m_fCoefTload`）。
- **RLS 递推**（遗忘因子 $\lambda=0.998$，`:169`）：
  $$
  \begin{aligned}
  K &= \frac{P\varphi}{\lambda + \varphi^T P\varphi} &&(\text{增益 } m_fGain1..3,\ :218-224)\\
  \varepsilon &= T_{em,avg} - \varphi^T\hat\theta &&(\text{预测误差 fYerr},\ :226)\\
  \hat\theta &\mathrel{+}= K\varepsilon &&(:228-230)\\
  P &\leftarrow \frac{1}{\lambda}(I - K\varphi^T)P &&(\text{协方差 3×3},\ :243-283)
  \end{aligned}
  $$
- **协方差初值** $P_0=\text{diag}(10^3)$（`:179-187`），参数初值 0。
- **激励门**：仅 $|\dot\omega_{avg}|>2000$ 且 $|\hat\omega_{avg}|>10$ 才更新（PE 持续激励条件，`:200`）——避免静止/匀速下病态辨识。
- **失败守卫**：$J>10^9$ / $J<10^{-6}$ / $B_m>1$ / $B_m<0$ 任一触发 → `m_uiCalcCnt=0` 复位重启（`:235-241`）。
- 原始惯量 $J_{raw}=CoefJ\times10^7$（`m_ulInertiaRaw`，`:285`），记录 min/max 统计。

### 2.4 输出仲裁与平滑（1 ms，`:298+`）

- 更新速度模式 `m_uiUpdateMode`（VERY_SLOW/SLOW/FAST → `m_uiInertiaAvgCnt` 32/12/4/1，`:307-314`）。
- 入口指示器 `m_uiRlsEntryIndicator==63`（6 位全真：迭代有效 + J/Bm 正且在界内 + 未更新，`:317-323`）才累加 `m_fInertiaValueSum`。
- 多级平均：`DisplayCnt≥30`→更新标志；`≥15`→算 `m_fInertiaValueAvg`（`:348-352`）。
- **突变抑制** `m_fChangeValue = |ΔAvg|·MotInertiaRec·1e-6`（`:357`）—— 惯量比相对电机惯量的归一变化，用于抑制阶跃跳变（防整定振荡）。

---

## 3. Theoretical Derivation

**假设**：$K_t$ 由铭牌 `uiContStallTorque` 折算（`:59`，实值 TBC）；单质量刚性；跟踪微分器 `Rin`/`DelTm1` 数值 **TBC**。

**可辨识性**：模型对参数线性，$T_{em}=\varphi^T\theta$。RLS 收敛需**持续激励（PE）**：回归子 $\varphi$ 张成 3 维——需加/减速（$\dot\omega\ne0$）+ 非零转速（$\omega\ne0$）+ 常值项。激励门 $|\dot\omega|,|\omega|$ 双阈即工程化 PE 判据；匀速时 $\dot\omega\to0$，J 与 Bm/Tload 退相关 → 故门禁。

**遗忘因子** $\lambda=0.998$：等效记忆窗 $\approx 1/(1-\lambda)=500$ 步（500 ms@1 ms）。折中——小 $\lambda$ 跟踪变负载快但噪声敏感；此处偏保守（慢变负载）。

**联合辨识优势**：同时估 $B_m,T_{load}$ 把黏滞/负载从 J 中解耦，避免匀加速下把 $B_m\omega+T_{load}$ 误并入 $J\dot\omega$ 造成偏差。协方差 $P$ 反映各参数不确定度，增益 $K$ 自动按信息量分配修正。

**跟踪微分器**：临界阻尼二阶 $\ddot{\hat x}+2R_{in}\dot{\hat x}+R_{in}^2\hat x = R_{in}^2 x$，带宽 $\omega_n=R_{in}$，同时输出 $\hat x,\dot{\hat x}$ 且抑制差分噪声——优于一阶差分求 $\dot\omega$。

**下游耦合**：$J_{est}$/惯量比驱动速度环加速度前馈 `×InertiaRatio`（速度环基线 §2.3）与刚性/带宽整定。故辨识质量（收敛、突变抑制）直接决定前馈精度与整定稳定 —— 输出仲裁的多级平均 + 突变抑制正为此设。

---

## 4. Optimization / Innovation（提案，未改码）

| # | 提案 | 理论收益 | 代价 | 风险 |
|---|---|---|---|---|
| O1 | 激励门阈值（2000/10）参数化 + 随量程自适应 | 低速/小惯量场景可辨识窗↑ | param 映射 | 中；阈值过松→病态 |
| O2 | $\lambda$ 自适应（变负载时临时减小） | 变载跟踪↑ | 逻辑 + 数值稳定守卫 | 中 |
| O3 | 协方差重置门（P 迹超限重注入）替代整体 CalcCnt 复位 | 保留已收敛信息、防抖 | 逻辑 | 低 |
| O4 | 辨识不确定度（P 迹）作为质量门输出给整定 | 整定按置信度放行 | 仅暴露信号 | 低 |

> 惯量/阈值改动经 `motor-control-parameter`；作为刚性/整定上游，输出须先过质量门方可驱动前馈缩放。

---

## 5. Verification Plan

- **收敛**：已知台架惯量做阶跃激励，测 $J_{est}$ 收敛时间/稳态误差；扫 $\lambda$ 看跟踪-噪声折中。
- **PE 边界**：匀速/静止下确认不更新（门禁生效）；临界加速度验证阈值。
- **联合辨识**：加人工黏滞/负载，验证 $B_m,T_{load}$ 分离、J 不被污染。
- **鲁棒**：注入编码器噪声/转矩纹波，看突变抑制与失败守卫是否防跳变/发散。
- **下游闭环**：把 $J_{est}$ 接入加速度前馈，测跟踪误差改善与整定稳定。
- **SimModel**：`drvSimModel.cpp` 单质量 + 黏滞 + 负载模型跑辨识闭环。

---

## 6. Evidence Gaps & Handoffs

- **TBC（数值）**：`m_fMotKt`（Kt 折算，`:59`）、跟踪微分器 `Rin`/`DelTm1`、`m_fRecCollectCnt` 分段阈、`Rout`（`:301`）、初值 `3.5e6f`（`:56-57`）、缩放 `1e7/1e6`—— 需 `drvparascal` 与电机数据核值。
- **RTAtu 耦合**：辨识器由 `CRtu` RTAtu 状态机（`m_uiRTAtuState`，结构基线 D1）门控启停 —— 精确进入/退出时序与 ATG（`drvposATG.cpp`）激励协同 → 交 **整定流程基线（第 3 步 / tuning_agent）**。
- **输出去向**：`m_ulInertiaFinal`/惯量比如何写回 `ulInertiaSystem`(`p_user_struct`)/`uiInertiaRatio`(`p_RTAtu_struct`) 及是否触发参数一致性 5 文件同步 → 交 **参数一致性闸门（第 4 步）**。
- **摩擦重叠**：此处 $B_m$（黏滞，辨识用）与 `Observer_Friction`（库仑/Stribeck 补偿）、速度环 `m_fIqFricTerm` 三处摩擦语义需统一台账 → 交 `friction-compensation` + 观测器基线 §6。
- **安全**：辨识越界错误 `ERR_ATU_INE_OUT_OF_RANGE`（`errcodes.h:127`）与状态机联动触及故障响应 → 交 Function Safety Agent。