# 功率板（LXM18HP-3KW）网表安全逻辑分析

> 分析师角色：资深原理图 / 功能安全分析（`safety-sch-analyzer` skill）
> 目的：从功率板 OrCAD/PST 网表中提取与功能安全相关的电路逻辑、安全边界、共因/共模关注点，
> 以及 FMEDA / FTA / V&V 种子，为后续 STO / SBC 等安全功能设计奠定证据基础。

## 证据来源

- PST 网表目录：`.aiMotion/reference_base/Power_board/S3/3kw_Netlist`
  （`pstxnet.dat`、`pstxprt.dat`、`pstchip.dat`、`netlist.log`、`pxlBA.txt`）
- 原理图 PDF：`.aiMotion/reference_base/Power_board/S3/LXM18HP-3KW_2026.06.16.pdf`
- 解析生成的 JSON 图：`.aiMotion/agent/function-safety-agent/work-products/power-board-3kw-pst-netlist-graph.json`
- 解析器：`skills/safety-sch-analyzer/scripts/parse_orcad_pst_netlist.py`
- 参考工作产品：`work-products/control-board-netlist-safety-logic.md`（控制板侧 STO 逻辑）

**来源限制**：本分析基于 PST 网表连通性证据。网表只给出电气连通关系，**不表示信号方向**；
方向、使能极性、安全意图均为基于引脚名/器件类型/页面语境的推断。原理图 PDF **尚未逐页视觉确认**
（标记为 `PDF-未复核`）。本文不主张达到 SIL3 / PL e / Category 3、认证就绪或合规批准。

---

## 1. 分析范围

- 目标：识别功率板上从控制板 PWM 输入到 IGBT 栅极的转矩产生链、栅极驱动隔离供电、
  隔离测量与保护、制动/抱闸通道，以及控制板↔功率板安全边界与共因资源。
- 解析统计：**268 个网络、528 个器件、1288 个器件引脚、2576 条图边**；
  种子匹配 **34 个候选安全网络、185 个候选安全器件、2 条日志告警**。
- 主设计页标识：`LXM18HP-3KW_2026.0512.POWER(SCH_1)`（网表实例路径均指向单一 POWER 原理图设计）。
- `netlist.log` 告警：2 条 `ORCAP-36006`，均为连接器 `part name` 过长被重命名（S2/S3 类），
  不改变连通性，但应在 PDF 中确认连接器封装/引脚定义一致。

---

## 2. 安全相关对象清单

| 对象类型 | 名称 / 型号 | 连接证据 | 安全相关性 | 置信度 |
|---|---|---|---|---|
| 控制↔功率接口 | `S2`（44 脚连接器） | 承载全部 `CTL_PWM_*`、`P24S`、`0VS`、`BUF_*` 反馈及测量供电 | **主安全边界**：控制板 STO/使能信号进入功率板的唯一路径 | 源证据支持 |
| 功率模块 | `IGBT1` = FP50R06W2E3 EasyPIM | 栅极 G1–G6 = `GATE_U/V/W_H/L`；GB = `GATE_BRK`；母线 P0/`-IGBT`/N1；相 U/V/W | 转矩执行元件（整流+六管逆变+制动斩波） | 源证据支持 |
| 隔离栅极驱动器 | `PC8/9/10/13/14/15/16` = UCC23513 | 原边 LED 由 `CTL_PWM_*` 驱动；副边 VOUT→栅极；VCC/VEE=隔离栅供电 | 转矩链隔离与栅极驱动 | 源证据支持 |
| 栅驱供电变压器 | `TR1` = ER39 反激变压器 | 次级绕组生成 `P16H/I/J`（高边悬浮）、`P16F`（低边共用）、`P12C`；`P24S-IN` 在 TR1.11 | 全部栅极驱动供电来源（单一磁件） | 源证据支持，**CCF 关注** |
| SMPS 控制器 | `IC2` = UC2844（SAP2844） | `IC2.OUT→Q1` 栅极；主原边 `+UCA_CRL`→`TR1.1`→`Q1`(DRAIN) | 栅驱/辅助电源产生（单一控制器） | 源证据支持，**CCF 关注** |
| SMPS 开关管 | `Q1` = CS3N150A0R（150V N-MOS） | `Q1.DRAIN=N17102263`（TR1.1 主原边） | SMPS 主开关 | 源证据支持 |
| 安全供电 | `P24S`（S2.43）/ `0VS`（S2.44） | `P24S`= S2.43，多路去耦及 `D2/D3` 与 `P24S-IN` 二极管并接 | 来自控制板的安全 24V（控制板侧受 STO 切换） | 源证据支持，**因果关系待确认** |
| 隔离过流比较器 | `IC4` = AMC23C12 | `IC4.OUT→BUF_N_OC`（S2.11）；含 `LATCH`、`REF` | 快速硬件过流保护（隔离），安全相关 | 源证据支持，方向/门限待确认 |
| 隔离测量 ΣΔ | `IC3/PC17/PC18` = AMC0306 / ACPL-C797 | `MDAT/MCLK`→`BUF_CLK/BUF_DAT_*`；GND1=`-IGBT` | 相电流 / 母线电压隔离测量 | 源证据支持，非直接切断转矩 |
| 相失检测 | `PC11/PC12/PC19` = PS2701/EL817 | `PC11.C→BUF_PHASE_LOSS`（S2.7）；`PC19→P5M`… | 相失 / 信号隔离诊断 | 源证据支持，诊断类 |
| 电机抱闸驱动 | `PC6`+`Q7`（NCE603S 双 MOS） | `CTL_MOTOR_BK`(S2.5)→`PC6`→`Q7`→`MOTOR_BK_P/N`；`P24V_BK` | 抱闸/SBC 候选执行链 | 源证据支持，功能待确认 |
| 继电器 | `RY1`（VSB12）、`RY2`（HF140FF） | `RY2` 切换 `IU_2/IW_2/V` 电机相；`RY1` 接 `N0/N1` 母线；线圈供电 `P16F` | 输出/母线切换（可能与动态制动/电机断开相关） | 源证据支持，**功能待 PDF 确认** |
| 保护器件 | `TVS1`、`VAR1–4`、`DZ1/ZD*` | `P24V_BK`、母线、栅极钳位 | 浪涌/过压保护 | 源证据支持 |
| 功率端子 | `TB1/TB2/TB3`、`T1_TOP/BOT` | L1/L2/L3、U/V/W、PE、母线、制动 | 一次能量接口 | 源证据支持 |

---

## 3. 提取的安全逻辑

### 3.1 转矩产生链（PWM → 栅极驱动 → IGBT）

| 桥臂 | PWM 输入（S2 脚） | 隔离栅极驱动器 | 栅驱副边供电 VCC/VEE | 栅极电阻网络 | IGBT 栅极 |
|---|---|---|---|---|---|
| U 上桥 | `CTL_PWM_UH`（15） | `PC9` UCC23513 | `P16H` / `N8H`（独立悬浮） | `R105/R106` | `GATE_UH → IGBT1.12 (G1)` |
| V 上桥 | `CTL_PWM_VH`（17） | `PC8` UCC23513 | `P16I` / `N8I`（独立悬浮） | `R100/R101` | `GATE_VH → IGBT1.13 (G3)` |
| W 上桥 | `CTL_PWM_WH`（19） | `PC10` UCC23513 | `P16J` / `N8J`（独立悬浮） | `R103/R104` | `GATE_WH → IGBT1.14 (G5)` |
| U 下桥 | `CTL_PWM_UL`（16） | `PC15` UCC23513 | `P16F` / `N8F`（**共用**） | `R165/R166` | `GATE_UL → IGBT1.23 (G2)` |
| V 下桥 | `CTL_PWM_VL`（18） | `PC14` UCC23513 | `P16F` / `N8F`（**共用**） | `R167/R168` | `GATE_VL → IGBT1.24 (G4)` |
| W 下桥 | `CTL_PWM_WL`（20） | `PC13` UCC23513 | `P16F` / `N8F`（**共用**） | `R163/R164` | `GATE_WL → IGBT1.25 (G6)` |
| 制动斩波 | `CTL_PWM_BRK`（14） | `PC16` UCC23513 | `P16F` / `N8F`（**共用**） | `R169` | `GATE_BRK → IGBT1.32 (GB)` |

> 观察：**3 个上桥驱动器各自拥有独立悬浮栅极供电**（P16H/I/J），
> 而 **3 个下桥 + 制动斩波驱动器共用单一 P16F/N8F 供电轨** —— 低边为共因关注点。

### 3.2 安全逻辑路径表

| 路径 ID | 源 | 链 | 输出效果 | 安全相关性 | 诊断/信用状态 | 证据 |
|---|---|---|---|---|---|---|
| SCH-PWR-PWM-UH | `CTL_PWM_UH` (S2.15) | `→R190→PC9(UCC23513)→R105/R106→GATE_UH→IGBT1.G1` | 允许/封锁 U 上桥导通 | 转矩产生的候选安全通道 | 由控制板 PWM 与栅驱供电共同门控 | `S2.15,R190,PC9,R105,R106,IGBT1.12` |
| SCH-PWR-PWM-UL | `CTL_PWM_UL` (S2.16) | `→R189→PC15→R165/R166→GATE_UL→IGBT1.G2` | 允许/封锁 U 下桥导通 | 同上 | 下桥共用 P16F 供电 | `S2.16,R189,PC15,R165,R166,IGBT1.23` |
| SCH-PWR-PWM-VH/VL | `CTL_PWM_VH/VL` (17/18) | `→PC8/PC14→GATE_VH/VL→IGBT1.G3/G4` | 允许/封锁 V 桥臂 | 同上 | 上桥 P16I 独立、下桥 P16F 共用 | `S2.17/18,PC8,PC14,IGBT1.13/24` |
| SCH-PWR-PWM-WH/WL | `CTL_PWM_WH/WL` (19/20) | `→PC10/PC13→GATE_WH/WL→IGBT1.G5/G6` | 允许/封锁 W 桥臂 | 同上 | 上桥 P16J 独立、下桥 P16F 共用 | `S2.19/20,PC10,PC13,IGBT1.14/25` |
| SCH-PWR-GDRV-SUP | `TR1`+`IC2`+`Q1` | `+UCA_CRL→TR1→(IC2 UC2844 驱动 Q1)→P16H/I/J/F, P12C` | 提供全部栅极驱动能量 | 栅极驱动供电（单一 SMPS） | 崩溃即无法开通 IGBT | `TR1,IC2,Q1,P16H/I/J/F` |
| SCH-PWR-P24S | `P24S` (S2.43) | `P24S←S2.43`；`P24S-IN`(TR1.11) 经 `D2/D3` 并入 `P24S` | 安全 24V（控制板侧受 STO 切换） | **STO 供电关键节点** | 切断→转矩移除的因果**待确认** | `S2.43,D2,D3,R81,TR1.11` |
| SCH-PWR-OC | `IC4` AMC23C12 | `相电流采样→IC4(隔离窗口比较)→BUF_N_OC→S2.11` | 向控制板报告过流 | 硬件过流保护（隔离） | 快速保护，安全相关性需 FMEDA 确认 | `IC4.6,S2.11` |
| SCH-PWR-MEAS | `IC3/PC17/PC18` | `隔离ΣΔ→BUF_DAT_IU/IW/V_BUS + BUF_CLK` | 电流/母线电压测量 | 监测/诊断 | 非直接切断转矩 | `IC3,PC17,PC18,S2.26-30` |
| SCH-PWR-PHLOSS | `PC11` | `相失检测→PC11→BUF_PHASE_LOSS→S2.7` | 报告相失 | 诊断 | 非安全，除非被信用 | `PC11,S2.7` |
| SCH-PWR-BK | `CTL_MOTOR_BK` (S2.5) | `→PC6→Q7 双 MOS→MOTOR_BK_P/N`（`P24V_BK`） | 驱动电机抱闸 | SBC/抱闸候选执行链 | 功能与安全信用待确认 | `S2.5,PC6,Q7,MOTOR_BK_P/N` |
| SCH-PWR-DYNBK | `CTL_DYNAMIC_BRAKE`/`CTL_PWM_BRK` | `→PC16→GATE_BRK→IGBT1.GB`；`RY1`(N0/N1 母线) | 制动斩波/动态制动 | 制动能量泄放 | 功能待确认 | `S2.14/22,PC16,IGBT1.32,RY1` |
| SCH-PWR-RY2 | `RY2` | 切换 `IU_2/IW_2/V` 电机相；线圈 `P16F` | 电机相/测量切换 | **可能的输出隔离/断开** | 用途待 PDF 确认 | `RY2,IU_2,IW_2,V` |

---

## 4. PDF 视觉确认矩阵

| 待确认项 | PDF 页/区域 | 需核对的视觉证据 | 确认状态 | 建议动作 |
|---|---|---|---|---|
| 转矩链 UH/VH/WH/UL/VL/WL/BRK | 栅驱页 | `CTL_PWM_*`→UCC23513→`GATE_*`→IGBT 栅极的连续性、极性、栅极电阻 | `PDF-未复核` | 逐相核对驱动器输入/输出方向与栅极网络 |
| `P24S` 与栅驱供电因果 | 电源/STO 页 | `P24S`/`P24S-IN`/`TR1`/`IC2`/`+UCA_CRL` 的供电与使能拓扑 | `PDF-未复核` | **最高优先**：确认切断 P24S 是否移除栅极驱动能量 |
| `IC4` 过流保护 | 保护页 | 采样点、比较门限、`BUF_N_OC` 极性与闩锁 | `PDF-未复核` | 确认是否为可信硬件过流保护 |
| `RY1/RY2` 继电器 | 母线/输出页 | 触点切换对象、线圈驱动、失电状态 | `PDF-未复核` | 确认是否承担电机断开/动态制动安全功能 |
| `S2` 引脚定义 | 接口页 | 44 脚定义与 `netlist.log` 重命名一致性 | `PDF-未复核` | 核对连接器封装/引脚编号 |

> 说明：PDF 文件存在但本轮未做逐页图像复核。所有安全原理必须在 PDF（必要时转图像）中
> 逐项确认后方可作为正式安全证据。

---

## 5. 安全边界候选

**纳入的候选安全元素（源证据支持）**
- 控制↔功率接口 `S2`（承载 `CTL_PWM_*`、`P24S`、`0VS`、`BUF_*`）。
- 隔离栅极驱动链：`CTL_PWM_* → UCC23513(PC8/9/10/13/14/15/16) → GATE_* → IGBT1`。
- 栅极驱动隔离供电：`TR1` + `IC2(UC2844)` + `Q1` → `P16H/I/J/F`、`P12C`。
- 安全 24V 节点 `P24S`（S2.43）与安全地 `0VS`（S2.44）。
- 硬件过流保护 `IC4`（AMC23C12）→ `BUF_N_OC`。

**需项目决策的模糊元素**
- **切断 `P24S` 是否等效于转矩移除**：功率板转矩移除可能主要依赖
  (a) 控制板封锁 `CTL_PWM_*`，和/或 (b) 栅极驱动供电崩溃；单凭网表无法判定因果，**必须确认**。
- `RY1/RY2` 是否承担安全相关的电机断开/动态制动功能。
- 电机抱闸链 `CTL_MOTOR_BK→PC6→Q7` 是否被信用为 SBC。
- 隔离测量 / 相失 / 过流路径的诊断信用需 FMEDA/V&V 决定。

**除非生命周期证据明确信用，否则排除**
- 控制板 MCU 固件诊断、`BUF_*` 回读、EtherCAT/HMI 状态报告。

---

## 6. 证据缺口与风险

| 缺口 / 风险 | 为何重要 | 影响的安全论据 | 建议闭环证据 | 优先级 |
|---|---|---|---|---|
| `P24S` 切断与转矩移除的因果未定 | 决定功率板是否构成独立的转矩移除通道 | STO 双通道独立性 | PDF + 控制板 STO 架构交叉确认；断电试验 | **高** |
| 单一 SMPS（`TR1/IC2/Q1`）产生全部栅极供电 | 单点失效可能同时影响多桥臂栅驱 | 通道独立性 / DCavg | FMEDA、供电失效注入、拓扑复核 | **高** |
| 下桥 + 制动共用 `P16F/N8F` | 单一供电轨故障影响 3 个下桥 + 制动 | 共因失效 | DFA/CCF、供电分区评估 | 高 |
| 单一 `S2` 连接器承载全部 PWM 与 `P24S` | 连接器机械/接触失效共因 | 边界完整性 | 连接器可靠性、压接/振动、去针脚分析 | 中 |
| 共用 `0VM` 地与去耦网络 | 地偏移/共模影响多通道 | 通道独立性 | 接地/EMC/布局复核 | 中 |
| `IC4` 过流门限、极性、闩锁未知 | 决定是否可信为硬件保护 | 硬件保护信用 | 门限设计、`BUF_N_OC` 反应时间、V&V | 中 |
| `RY1/RY2` 功能未确认 | 可能为电机断开/动态制动安全元件 | 附加安全功能 | PDF 确认触点对象与失电状态 | 中 |
| PDF 未逐页复核 | 网表仅给连通性，方向/意图为推断 | 全部安全原理 | 逐页视觉确认线路连续性/引脚/符号 | 中 |
| `netlist.log` 连接器重命名告警 | 封装/引脚定义可能被截断 | `S2/S3` 引脚正确性 | 核对连接器封装与引脚映射 | 低 |

---

## 7. FMEDA / FTA / V&V 种子

| 制品 | 种子项 | 源证据 | 建议责任方 | 闭环证据 |
|---|---|---|---|---|
| FMEDA | `UCC23513` 驱动器输出常导通 / 供电丢失 | `PC8/9/10/13/14/15/16` | safety-expert | 危险/安全失效分类与检测论证 |
| FMEDA | `TR1/IC2/Q1` SMPS 失效导致栅驱供电异常 | SCH-PWR-GDRV-SUP | safety-expert | 供电失效模式与安全反应 |
| FMEDA | `IC4` 过流比较失效（拒动/误动） | SCH-PWR-OC | safety-expert | 保护失效分类与诊断覆盖 |
| FMEDA | `P24S` 供电中断 / `D2/D3` 失效 | SCH-PWR-P24S | safety-expert | 供电丢失后 IGBT 状态验证 |
| FTA | 顶事件：STO 有效时 IGBT 仍能导通产生转矩 | 转矩链 + 供电链 | safety-expert | 最小割集（`CTL_PWM_*`、`P16F`、栅驱供电、`P24S`） |
| DFA/CCF | 共用 `P16F/N8F`、单一 `TR1/IC2`、单一 `S2`、共用 `0VM` | 第 6 节 | safety-assessor | 布局/供电/接地/机械共因论证 |
| V&V | 切断 `P24S`，验证 6 桥臂 `GATE_*` 是否失去驱动能力 | SCH-PWR-P24S | safety-expert | 确认功率板是否构成独立转矩移除通道 |
| V&V | 逐相强制 `CTL_PWM_*` 有效 + 切断供电，观察 IGBT 栅极 | 转矩链 | safety-expert | 单故障下无危险导通 |
| V&V | 注入过流，验证 `BUF_N_OC` 反应与极性 | SCH-PWR-OC | safety-expert | 硬件过流保护有效性 |
| V&V | 断电 `P16F`，验证下桥 + 制动同时失效的共因影响 | 3.1 观察 | safety-assessor | 共用供电轨共因确认 |

---

## 8. 交接建议

- **`safety-expert`**：基于本证据起草 / 更新功率板 STO 安全概念与 SRS——重点澄清
  “功率板转矩移除机制（PWM 移除 vs 栅驱供电崩溃 vs P24S 切断）”，并补 FMEDA/FTA。
- **`safety-assessor`**：独立挑战——`P24S` 因果假设、单一 SMPS 与共用 `P16F` 的共因、
  单一 `S2` 边界、`RY1/RY2` 功能是否被过度/不足信用。
- **`safety-standard`**：解读 IEC 61800-5-2 STO 对“功率级转矩移除”的证据期望，
  以及双通道独立性、DCavg、CCF 在“信号通道 + 供电通道”混合架构下的评估方式。

---

## 9. 生成的图

### 9.1 功率板安全边界与转矩链总览

```mermaid
flowchart LR
    ctl["控制板经 S2 接口"] --> pwm["CTL_PWM 六路+制动"]
    ctl --> p24s["P24S 安全24V S2.43"]
    pwm --> gdrv["UCC23513 隔离栅极驱动 x7"]
    smps["TR1 + IC2 UC2844 + Q1 SMPS"] --> gsupHi["高边悬浮供电 P16H P16I P16J"]
    smps --> gsupLo["低边共用供电 P16F N8F"]
    p24s -. "因果待确认" .-> smps
    gsupHi --> gdrv
    gsupLo --> gdrv
    gdrv --> gate["GATE_U V W H L 与 GATE_BRK"]
    gate --> ipm["IGBT1 FP50R06W2E3 功率模块"]
    ipm --> motor["电机 U V W 输出"]
```

### 9.2 单相（U 相）栅极驱动通道

```mermaid
flowchart LR
    uh["CTL_PWM_UH S2.15"] --> r190["R190"]
    r190 --> pc9["PC9 UCC23513 原边"]
    pc9 --> vout9["VOUT"]
    p16h["P16H VCC"] --> pc9
    n8h["N8H VEE"] --> pc9
    vout9 --> rg["R105 R106 栅极电阻"]
    rg --> g1["GATE_UH IGBT1.G1"]
    ul["CTL_PWM_UL S2.16"] --> r189["R189"]
    r189 --> pc15["PC15 UCC23513"]
    p16f["P16F 低边共用"] --> pc15
    pc15 --> rg2["R165 R166"]
    rg2 --> g2["GATE_UL IGBT1.G2"]
```

### 9.3 隔离测量 / 保护 / 制动观测路径

```mermaid
flowchart LR
    oc["相电流采样"] --> ic4["IC4 AMC23C12 隔离过流比较"]
    ic4 --> bufoc["BUF_N_OC S2.11"]
    meas["相电流/母线电压"] --> ic3["IC3 PC17 PC18 隔离ΣΔ"]
    ic3 --> bufdat["BUF_DAT_IU IW V_BUS + BUF_CLK"]
    phl["相失检测"] --> pc11["PC11"]
    pc11 --> bufph["BUF_PHASE_LOSS S2.7"]
    bkc["CTL_MOTOR_BK S2.5"] --> pc6["PC6 光耦"]
    pc6 --> q7["Q7 双 MOS"]
    q7 --> mbk["MOTOR_BK_P N 抱闸输出"]
```

### 9.4 共用资源 / 共因图

```mermaid
flowchart LR
    s2["S2 单一 44 脚连接器"] --> allpwm["全部 PWM 与 P24S"]
    smps["单一 SMPS TR1 IC2 Q1"] --> p16f["P16F 低边共用轨"]
    p16f --> lsu["PC15 U下"]
    p16f --> lsv["PC14 V下"]
    p16f --> lsw["PC13 W下"]
    p16f --> lbrk["PC16 制动"]
    zero["共用 0VM 地"] --> allref["多通道参考"]
```