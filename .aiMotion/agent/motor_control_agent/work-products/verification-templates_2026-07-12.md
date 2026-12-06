# 验证模板（Verification Templates）

> 产出：Motor Control Agent + Tuning Agent 共用
> 目的：把前述 7 份基线各自 §5「验证计划」落成 3 个**可复用模板骨架**（阶跃 / 频率响应 / 收敛），统一录波与判据口径。
> 基础设施依据：`CSimModel`（`drvsimmodel.hpp:536`）、TwinAlyzer 录波（`Tools/TwinAlyzer/`）
> 核对日期：2026-07-12 · 附 `file:line`。**只读分析 + 模板**，不改源。

---

## 0. 验证基础设施（三层，先读）

| 层 | 工具 | 锚点 | 用途 |
|---|---|---|---|
| **对象仿真** | `CSimModel`（on-target 闭环对象） | `drvsimmodel.hpp:536`，`Task62us(fSpeedRef)` `:546`；速度/位置对象 `T_SpdSimModel`/`T_PosSimModel`（`:190/350`）；陷波配置 `NotchFilterParamSet`（`:584`） | 无实电机跑单/两质量闭环，做阶跃/频响/收敛 |
| **实时录波** | TwinAlyzer | `Tools/TwinAlyzer/` 由 `LXM18H.out`(DWARF) 生成 `Pro015_LXM18H.txt` 符号-地址表（7000/7500 段） | 按变量地址实时 scope/trace 任一控制量 |
| **实机台架** | 硬件 + 编码器 | — | 最终确认；SimModel/仿真通过后 |

> 三层递进：SimModel（快、可控、可注入理想扰动）→ 录波（半实物/实机观测）→ 台架（终验）。每个模板给出三层各自的 setup。

---

## 1. 模板 A：阶跃响应（Step Response）

**适用**：电流环、速度环、位置环、观测器收敛、刚性各级、one-touch。

| 项 | 内容 |
|---|---|
| **目标** | 时域动态：上升时间 $t_r$、超调 $M_p$、调节时间 $t_s$、稳态误差 $e_{ss}$ |
| **激励** | 目标环参考阶跃（电流 Iq_ref / 速度 n_ref / 位置 Δpos），幅值取额定 10–50% 避免饱和 |
| **SimModel setup** | `theSimModel->Task62us(fStepRef)` 驱动对象；单质量 `T_SpdSimModel`；关闭前馈/抑振做纯反馈基线，再逐项开 |
| **录波信号** | 参考、反馈、误差、控制输出（如 `m_fIqRefCtrl`、`m_fSpeedActDach`）、饱和标志（如 ARW freeze、`m_bSpdObsSatFlag`） |
| **判据（pass）** | $M_p$≤目标（内环更小）、$t_s$≤带宽倒数量级、$e_{ss}$≈0（含积分环）、无持续振荡、不触发饱和抖动 |
| **变体** | 正/反向阶跃对称性；不同刚性级扫 $M_p$-$t_s$ 权衡；加负载阶跃看抗扰（观测器/DOB/抗谐振） |

```mermaid
flowchart LR
    STEP["参考阶跃"] --> LOOP["被测环"] --> PLANT["CSimModel 对象"]
    PLANT --> FB["反馈"] --> LOOP
    LOOP -.录波.-> TW["TwinAlyzer: ref/fb/err/u/sat"]
    TW --> M["度量 tr/Mp/ts/ess"]
```

---

## 2. 模板 B：频率响应（Frequency Response / Bode & FFT）

**适用**：环路带宽/相位裕度、谐振定位、陷波效果、抗谐振、前馈/滤波器相位代价。

| 项 | 内容 |
|---|---|
| **目标** | 开环穿越频率 $\omega_c$、相位裕度 PM、增益裕度 GM；谐振峰频率/幅值；陷波前后谐振衰减量 |
| **激励** | 正弦扫频（chirp）或多正弦注入参考/扰动；或利用运行数据做 FFT（复用 `fpu_rfft`，见 `resonance-suppression`） |
| **SimModel setup** | 两质量对象（含柔性 $K_s$）暴露谐振；扫频注入 `fSpeedRef`；`NotchFilterParamSet` 配陷波做前后对比 |
| **录波信号** | 注入、响应（速度/电流）、`RFFTmagBuff` 幅值谱（`drvAdaptiveNotchFilt.cpp`）、陷波中心 `m_ulRFFTFreqMax` |
| **判据（pass）** | PM≥目标（典型 ≥45°）、GM≥目标；谐振峰被陷波压至安全裕度内；陷波在 $\omega_c$ 处相位代价 ≤ 预算（见刚性/抑振基线 §3） |
| **变体** | 多模态双陷波；抗谐振观测器法在中频段的阻尼提升（对比开关）；不同惯量下带宽稳定性 |

---

## 3. 模板 C：收敛/辨识（Convergence）

**适用**：惯量辨识 RLS、观测器状态估计、LESO-DOB、auto/adaptive 整定爬升。

| 项 | 内容 |
|---|---|
| **目标** | 估计量收敛时间、稳态误差/偏差、抗噪鲁棒、发散守卫有效性 |
| **激励** | 满足**持续激励(PE)**：加/减速 + 非零转速（惯量辨识门 `|acc|>2000 & |ω|>10`，见惯量基线 §2.3）；ATG 提供平滑轨迹 |
| **SimModel setup** | 已知台架惯量 $J_{true}$ + 可选黏滞/负载注入；跑 `RLS_DataCollect`→`RLS_Cal` 全链 |
| **录波信号** | `m_fCoefJ/m_fCoefBm/m_fCoefTload`、协方差 `m_fCov11..33`（不确定度）、`m_ulInertiaRaw`、观测器 `m_fSpeedActDach/m_fTorqueStoerDach`、整定 `m_uiRTAtuStiff/m_uiRTAtuState` |
| **判据（pass）** | $|J_{est}-J_{true}|/J_{true}$≤目标%、收敛时间达标、匀速/静止不更新（门禁生效）、越界触发守卫复位（`m_uiRlsFailCauseIndicator`）不发散、$B_m/T_{load}$ 正确分离 |
| **变体** | 变负载下 $\lambda$ 跟踪；观测器噪声注入看 $\hat\omega$ 噪声-延迟；auto-tuning 爬升至封顶/振动回退定格（`drvRtu.cpp:357-405`）；adaptive 长时不发散 |

---

## 4. 基线 → 模板 映射（复用矩阵）

| 基线域 | 模板 A 阶跃 | 模板 B 频响 | 模板 C 收敛 |
|---|:--:|:--:|:--:|
| 电流环 | ✅ 主 | ✅ 带宽 | — |
| 速度/位置环 | ✅ 主 | ✅ PM/带宽分离 | — |
| 观测器 | ✅ 抗扰 | — | ✅ 状态估计 |
| 惯量辨识 | — | — | ✅ 主 |
| 刚性/抑振 | ✅ 各级 | ✅ 主（谐振/陷波） | — |
| 整定流程 | ✅ one-touch | ✅ 谐振检测 | ✅ 爬升/adaptive |

---

## 5. 统一录波与报告口径

- **采样率**：与被测环任务槽一致（电流/速度 62.5 µs、位置 250 µs、FFT 125 µs）——避免混叠。
- **信号命名**：用源码真实成员名 + `file:line`（如 `m_fIqRefCtrl@drvspeedctrl.hpp:163`），不臆造。
- **单位标注**：每信号标 SI 或 PU + 缩放（PU↔SI 缩放常数 TBC，见各基线）；混单位是常见误判源。
- **基线-变更对比**：每次改动同时录"改前/改后"，报告给 Δ 指标而非绝对值。
- **通过定义**：模板判据是**必要条件**；安全相关信号（STO/Safe State/看门狗窗口）不在本模板范围 → 交 Function Safety Agent 的安全验证。

---

## 6. Evidence Gaps & Handoffs

- **TBC**：`CSimModel` 两质量参数（$K_s$/$J_l$）配置入口、陷波/扫频注入的确切 API、TwinAlyzer 录波深度/触发能力 —— 需读 `drvsimmodel.hpp` 全量 + TwinAlyzer 运行时确认。
- **PU↔SI 缩放**：所有判据的绝对阈值依赖缩放常数（各基线 TBC）—— 填入实值后阈值才可落地。
- **目标值来源**：PM≥45°/超调阈/收敛%等目标须与产品规格/标定基线对齐 —— 交产品/整定负责人确认，本模板给结构不定死数值。
- **安全验证**：STO 反应时间、Safe State 进入、看门狗窗口、诊断覆盖率(DC)等属安全验证，**不用本模板** → 交 Function Safety Agent（见其 `sto-diagnostic-firmware` 工作产物）。
- **回归**：模板可作 CI 回归骨架（SimModel 无需硬件）—— 自动化脚本化交 Code Architecture / 工具链。