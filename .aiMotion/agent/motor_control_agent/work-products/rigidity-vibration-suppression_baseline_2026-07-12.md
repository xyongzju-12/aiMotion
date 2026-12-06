# 刚性/前馈-抑振算法基线（Rigidity, Feedforward & Vibration Suppression — Baseline）

> 产出：Motor Control Agent（算法本体 + 理论推导）
> 结构真值依据：`code_architecture_agent/work_product/LXM18H_Structural_GroundTruth_Baseline.md`
> 关联：`inertia-identification_baseline`（惯量→增益调度）、`speed-position-loop_baseline`（AntiResSup1/2/3 注入）、`current-loop_baseline`（Iq 参考陷波链）、下游第 3 步整定流程
> 核对日期：2026-07-12 · 全部声明附 `file:line`。baseline 分类：**legacy**。只读分析。

---

## 0. 本域三支（先读）

刚性/抑振域含三条相对独立的支路，分别对应三个 skill：

| 支路 | 载体 | skill | 作用 |
|---|---|---|---|
| **刚性→增益映射** | `m_uiStiffTable[32][6]` 等常量表（`drv.hpp:45`） | `rigidity-setting` | 单一刚性等级 → 全环增益一致展开 |
| **自适应陷波（高频谐振）** | `CAdaptiveNotchFilt`（`drvAdaptiveNotchFilt.cpp`） | `resonance-suppression` | FFT 峰值检测 → 定位/更新陷波 |
| **抗谐振/中频抑振** | `CAntiResSup`（`drvAntiResSup.cpp`） | `mid-freq-vibration` | 速度观测带通 → 反相注入速度补偿 |

---

## 1. Scope & Skill Path

- **控制域**：刚性等级映射 + 前馈/滤波配置 + 谐振抑制（高频陷波 + 中频抗谐振）。
- **目标**：comprehend + organize + derive。
- **skills**：`rigidity-setting`、`resonance-suppression`、`mid-freq-vibration`（各主一支）；`feedforward-filter`（增益表中的前馈时间常数项）。
- **文件**：`func/DRV/drv.hpp`（刚性表）、`src/DRVT/drv.cpp`（表应用/动态刚性）、`src/DRVT/drvAdaptiveNotchFilt.cpp`+`.hpp`、`src/DRVT/drvAntiResSup.cpp`+`.hpp`。

---

## 2. Algorithm Logic

### 2.1 刚性→增益映射（`drv.hpp:45-124`, `drv.cpp:1340-1420`）

- **刚性表**：`m_uiStiffTable[32][6]`——32 个刚性等级，每级 6 列：`{KPp(位置P), TNn(速度积分时间), KPn(速度P), Taunref, Tauiref, Osup_Damp}`（列义见 `m_uiStiffTable_1X` 注释 `drv.hpp:120`）。
  - 单调趋势：等级↑ → `KPp`↑（22→3125）、`TNn`↓（16000→71）、`KPn`↓——即带宽随等级单调升高，速度积分时间随之缩短。
  - 备表：`m_uiStiffTable2[32][3]`（精定位、大积分时间，`:80`）、`m_uiStiffTable3`（零速降噪，`:113`）、`m_uiStiffTable_1X`（`:117`，含前馈 Tau 列）。
- **索引来源**：`m_uiStiffTableIndx = Rtu.getRTUStiffness()`（实时整定态，`drv.cpp:1351`）或 `theParamRTAtu.uiStiffnessIndex`（静态/one-touch，`:1356`）。
- **动态刚性（Dynamic Gain）**：`m_uiStiffIndxDyn` 在 `uiDynGainStiffness` 阈上按 `uiDynGainSwTm` 斜坡切换（`drv.cpp:1366-1385`）——运行中平滑变刚性防增益阶跃冲击。

```mermaid
flowchart LR
    IDX["刚性索引 uiStiffnessIndex / getRTUStiffness :1351"]
    DYN["动态刚性斜坡 m_fStiffIndxDyn :1366-1385"]
    TBL["查表 m_uiStiffTable[idx][0..5] drv.hpp:45"]
    G["位置Kpp / 速度Kpn,TNn / 前馈Tau"]
    IDX --> DYN --> TBL --> G
    G --> POS["位置环 Kpp"]
    G --> SPD["速度环 Kp/Ki"]
    G --> FF["前馈/OSup 阻尼"]
```

### 2.2 自适应陷波 — FFT 峰值追踪（`drvAdaptiveNotchFilt.cpp`）

- **采样**（125 µs `Task125us`, `:91`）：取 `SpdCtrl.getLeadLagOutput_Float()`，经 10 Hz LPF（`m_fAnotchLpfCoef`）+ 100 Hz 高通（`m_cANotchDataHPf` biquad, `:70-76`）提取振动分量差分 `m_fANotchSpeedAcc`。
- **状态机** `m_uiAdpNotchState`：`PreCond0`（notch1→notch2 间 512 ms 稳定等待，`:118`）→ `PreCond`（速度稳定检测：位置模式 `fAccFeed≤1000`、速度模式 `|Acc|≤0.125/N_SC`，稳定 10 ms 进采集，`:150-186`）→ `DataAcq`（填 `RFFTin1Buff[RFFT_SIZE]`）→ FFT。
- **FFT 峰值检测**：`fpu_rfft.h` 实 FFT → `RFFTmagBuff[RFFT_SIZE/2+1]` 幅值谱 → 搜 `m_ifRFFTMagMax`/`m_ulRFFTFreqMax`（谐振频率）→ 置陷波中心。双通道（notch1/notch2）分两趟。
- **陷波施加**：置入电流环 Iq 参考陷波链 `ANotch1/2`（见电流环基线 §2 `:970-971`）。

### 2.3 抗谐振/中频抑振（`CAntiResSup::Calc_Float`, `drvAntiResSup.cpp:113-200`）

- **降阶速度观测器**（预测-校正，`:170-174`）：
  $$\hat\omega[k]=\hat\omega[k\!-\!1] + \underbrace{i_q\,c_{iq\to\omega}}_{\text{机械模型}} + \underbrace{g_{obs}(\omega_{enc}-\hat\omega)}_{\text{校正}}$$
  机械模型系数 $c_{iq\to\omega}=K_t T_s/J_{final}$（`m_fSpdObsIq2SpdCoef`, `:63-65`），观测增益 `m_fSpdObsGain`（随谐振频率 `m_uiResFreq` 缩放, `:52`），饱和 ±10000 rpm（`:180-193`）。
- **带通提取谐振**：观测误差 $e=\omega_{enc}-\hat\omega$ 经 **HPF→LPF**（中心 `m_fHpfFreqFinal/m_fLpfFreqFinal ≈ ResFreq×0.05`, `:58-59`）带通出谐振分量，可加 `SupplementHpf` 第二支（`:186-190`）。
- **反相注入**：$\omega_{comp}=c_{comp}\cdot\text{LPF}+c_{supp}\cdot\text{SuppHPF}$（`:184-190`），限幅后作为速度补偿 `m_IqSpdComp`/`m_fSpdCompRpm` 注入速度环（速度环基线 §2.2 AntiResSup1/2/3, `:357-370`）。

---

## 3. Theoretical Derivation

**假设**：刚性表为标定常量（物理量纲需 `drvparascal` 折算，实映射 **TBC**）；两质量谐振模型；`m_fMotKt`/`Rin`/观测增益数值 **TBC**。

**刚性→带宽**：级联标称带宽 $\omega_{pos}<\omega_{spd}<\omega_{cur}$（速度/位置环基线 §3）。刚性表把单一等级映射为同步升降的 $(K_{pp},K_{pn},1/T_{Nn})$，使三环带宽比近似恒定——即"一个旋钮"沿等带宽比方向移动工作点，保持相位裕度与级联分离。表内 `KPp↑ & TNn↓` 协同即维持速度开环 $K_{pn}(1+1/(sT_{Nn}))/(Js)$ 的穿越频率与积分拐点比例。动态刚性斜坡防增益阶跃激发瞬态。

**两质量谐振**：电机-负载经柔性联轴（刚度 $K_s$）构成两质量系统，传函含谐振极点 $\omega_r=\sqrt{K_s(1/J_m+1/J_l)}$ 与反谐振零点。高频 $\omega_r$ 在速度开环穿越附近引入 +180° 相位跳变 → 失稳/啸叫。

**陷波抑制**：二阶陷波 $N(s)=\dfrac{s^2+\omega_n^2}{s^2+(\omega_n/Q)s+\omega_n^2}$ 在 $\omega_n=\omega_r$ 处深槽陷落谐振增益，代价是穿越频率处附加**相位滞后**（吃裕度）。故须 FFT 精确定位 $\omega_r$（自适应）以最小化陷波带宽/相位代价——检测精度直接决定裕度损失。双趟 notch 处理双模态。

**中频抗谐振（观测器法）**：中频（低于陷波、机械弹性）振动用陷波代价大。改用**降阶速度观测器**估 $\hat\omega$，带通取观测误差中的谐振分量，**反相**注入速度环——等效对谐振频段做主动阻尼（增加等效机械阻尼），而不在标称环路插入陷波相位。观测增益/带通中心随 `m_uiResFreq` 自动缩放，$c_{iq\to\omega}\propto1/J_{final}$ 使补偿随惯量自适应——**依赖惯量辨识质量**（`inertia-identification` §3 下游耦合）。

**噪声-相位-裕度三角**：陷波深/窄 → 抑振强但相位代价集中；观测增益高 → 中频阻尼强但放大编码器噪声。三支均在抑振强度与裕度/噪声间折中，且注入点（Iq 参考陷波 vs 速度环补偿）不同 → 相位需与对应环带宽协调。

---

## 4. Optimization / Innovation（提案，未改码）

| # | 提案 | 理论收益 | 代价 | 风险 |
|---|---|---|---|---|
| O1 | 刚性表随辨识惯量比缩放（inertia-scaled rigidity） | 不同负载下等带宽一致性↑ | 表 → 参数化映射 | 中；须过惯量质量门 |
| O2 | 陷波 Q/深度随 FFT 峰宽自适应（当前定 Q） | 最小化相位代价 | 峰宽估计 | 中 |
| O3 | 多模态陷波（>2）+ 模式跟踪 | 宽频谐振覆盖 | 每拍算力↑ | 中；实时预算 |
| O4 | 陷波相位代价量化进速度开环裕度预算 | 防抑振吃裕度失稳 | 仅分析 | 低 |
| O5 | 抗谐振观测增益随噪声水平自适应 | 中频阻尼-噪声折中优化 | 逻辑 | 中 |

> 刚性等级/陷波中心-深度/增益改动经 `motor-control-parameter`；作为整定输出，须与惯量质量门与级联裕度联合校验。

---

## 5. Verification Plan

- **刚性单调性**：扫 0–31 级，验证各环增益单调 + 级联带宽比近恒 + 全级稳定裕度达标。
- **动态刚性**：运行中切换刚性，测斜坡切换无增益阶跃冲击。
- **陷波**：注入已知谐振，验证 FFT 定位精度、陷波前后开环谐振峰抑制量与穿越相位代价；双模态验双趟。
- **抗谐振**：中频柔性台架，开关补偿对比阻尼比与噪声；扫 `m_uiResFreq` 验带通中心跟踪；惯量误差敏感度。
- **协同**：陷波（Iq 链）+ 抗谐振（速度环）+ 刚性同时开，验证三者相位不相互失稳。
- **SimModel**：两质量模型跑刚性扫描 + 谐振抑制闭环（`drvSimModel.cpp`）。

---

## 6. Evidence Gaps & Handoffs

- **TBC（数值/量纲）**：`m_uiStiffTable*` 各列物理量纲与折算（KPp/TNn/KPn 单位）、`m_fMotKt`、`m_fSpdObsGain`/`m_fSpdObsIq2SpdCoef` 实值、陷波 Q/深度参数、FFT `RFFT_SIZE`/频率分辨率——需 `drvparascal` + FFT 配置核值。
- **整定编排**：刚性索引由 `Rtu.getRTUStiffness()`（RTAtu 态）驱动、陷波/抗谐振的启停时序与 ATG/惯量辨识的协同 → 交 **整定流程基线（第 3 步 / tuning_agent）**（`one-touch-tuning`/`auto-tuning`/`adaptive-tuning`）。
- **参数写回**：`uiStiffnessIndex`/陷波中心/增益写回 5 文件一致性 → 交 **参数一致性闸门（第 4 步）**。
- **惯量耦合**：抗谐振 $c_{iq\to\omega}\propto1/J_{final}$、O1 刚性缩放均依赖惯量辨识输出质量 → 见 `inertia-identification` §3/§6。
- **FFT 内存布局**：`RFFTin1Buff/RFFToutBuff` 大数组的 RAM 段放置（会议纪要提及从 ATCM 移至 system RAM）→ 交 Code Architecture Agent。
- **安全**：谐振/振动检测触发的故障响应与状态机联动 → 交 Function Safety Agent。