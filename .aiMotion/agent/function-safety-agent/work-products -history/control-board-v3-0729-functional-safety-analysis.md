# 控制板 v3.0_0729 原理图/网表 功能安全分析报告
# Control Board v3.0_0729 Schematic & Netlist — Functional Safety Analysis

| 项目 | 内容 |
| --- | --- |
| 产品 | LXM18H (AQUILA / Next Gen EtherCAT), 控制板 TME85332_A60_01 |
| 输入基线 | `.aiMotion/reference_base/Control_board/v3.0_0729/` (OrCAD PST netlist + `TME85332_A60_01_2026.0729.pdf`, 22 页) |
| 对比基线 | v2.0_0707 (`work-products/old _backup/pst_netlist_graph_v2_0707.json`) |
| 分析方法 | `safety-sch-analyzer` skill — 先确定性解析网表，再 PDF 目视确认 |
| 确定性证据 | `work-products/control-board-v3-0729-pst-netlist-graph.json` (717 nets / 1143 components / 3342 pins / 6684 edges) |
| 轮次 | Round 2 输入 #1（硬件基线更新）|
| 状态 | 供 Round 2 评审讨论，非最终结论 |
| 修订 | **r2** — 依据第三方同伴评审 H11 复核，更正 §3 SCH-ARB-001 / §6.4：**R334/R335 标注 NC 未贴，RZ/T2M 并未连到 `GPI01_FS`/`GPI02_FS`**；补充全页 NC 系统扫描（§6.8）|

> ⚠ **声明**：本报告只陈述原理图与网表可证据化的连接关系与由此产生的一阶推论。
> **不构成** SIL 3 / PL e / Cat. 3 的达成判定；任何完整性等级的声称必须由 FMEDA、
> 器件失效率数据、诊断覆盖率论证与独立评估共同支撑。

---

## 1. Analysis Scope 分析范围

### 1.1 已解析的对象
- OrCAD `pstxnet.dat` / `pstxprt.dat` / `pstchip.dat` 全量解析，无解析失败记录。
- `netlist.log` 全部 59 条 warning 已逐条审阅（见 §6.4）。
- PDF 目视确认页：**page 3（RZT2M IO）、page 5（Safety_MCU）、page 9（SAFETY / STO1,2 + 使能仲裁）、page 10（Gate Drive + 电源监测）**。
- 部分引用页（未逐图确认）：page 2（RZ 复位）、page 8（电源）、page 22（CN11 到 Safety PCBA）。

### 1.2 覆盖的安全功能
| 功能 | 覆盖 |
| --- | --- |
| STO（外部安全输入 → PWM 封锁） | 完整 |
| 封波使能仲裁（Safety MCU / 外部 Safety PCBA） | 完整 |
| 缓冲器诊断（buffer test 回路） | 完整 |
| 电源监测诊断 | 完整 |
| Safety MCU 复位与主机通信链路 | 完整 |
| SBC/SS1/SS2/抱闸安全功能 | 仅识别接口，未展开 |

### 1.3 页号映射变更（重要）
v3 相对 v2 发生了**图纸重排**，此前所有工作产物中的页码引用必须重新指向：

| 内容 | v2.0_0707 | v3.0_0729 |
| --- | --- | --- |
| STO 光耦链、使能仲裁、抱闸 OR（IC13/IC17/IC19/IC26/IC27/PC1–PC4/Q1/Q2/CN5） | page 6 | **page 9** |
| 门极驱动缓冲器与电源监测（IC10/IC11/IC52/IC55） | page 9 | **page 10** |
| Safety MCU (IC24) | page 5 | page 5（不变） |

---

## 2. Safety-Relevant Object Inventory 安全相关对象清单

### 2.1 核心器件（PART_NAME 取自 `pstchip.dat`，PDF 已确认位号与位置）

| 位号 | 器件 | 供电 | 页 | 安全角色 |
| --- | --- | --- | --- | --- |
| IC24 | **STM32C031K4U6**（备选 K4U3 125 °C，TME13548） | P3.3M | 9 | 板载 Safety MCU（诊断 + 第二路封波） |
| IC1 | REN_RZT2M_320BGA | — | 2/3 | 非安全主控（PWM 源、SPI 主机） |
| IC10 | **74HCT541** (TSSOP20) | **P5M_STO** | 10 | 第 1 级 PWM 封锁缓冲器 |
| IC11 | **74HCT541** (TSSOP20) | **P5M** | 10 | 第 2 级 PWM 封锁缓冲器（**串联**） |
| IC13 | **74LVC2G17**（双施密特缓冲，单封装） | **P5M_STO** | 9 | STO A/B 两路快速反馈整形（**共因点**） |
| IC17 / IC19 | 74LVC1G32（OR 门） | P3.3M | 9 | 使能路 OR：Safety MCU ∥ 外部 Safety PCBA |
| IC26 / IC27 | 74LVC1G32（OR 门） | P3.3M | 9 | 抱闸 UP/DN 同构 OR |
| IC52 | TPS3700DDCR（替代 **SGM882BAXN6G/TR**） | **P5M_STO** | 10 | 窗口比较器，监测 **P5M** |
| IC55 | TPS3700DDCR（同上） | **P5M** | 10 | 窗口比较器，监测 **P5M_STO** |
| IC2 | **SGM809B**（3 脚复位监控器） | P3.3M | 2 | P3.3M 欠压复位，**同时复位 RZ 与 Safety MCU** |
| IC64 / IC65 | 74LVC2G17 | P3.3M | 22 | SPI 到外部 Safety PCBA 的扇出缓冲 |
| PC1 / PC3 | **TLP293** 光耦 | 跨 0VS/0VM | 9 | 外部 STO 输入通道 A / B 隔离 |
| PC2 / PC4 | **TLP293** 光耦 | 跨 0VM/0VS | 9 | STO 测试脉冲注入通道 A / B |
| Q1 / Q2 | BC817-40W (NPN) | — | 9 | 测试脉冲驱动（默认关断）|
| Q6 / Q7 | **DDTC143ZCA**（含偏置电阻 NPN） | — | 9 | **仲裁开关：钳位 STM_EN_x** |
| D15 | BAS70-06（共阳双肖特基） | — | 5 | NRST 或逻辑（FUSA_RST ∨ SWD_RST） |
| D23 / D24 | BAW56 | — | 9 | STO 输入反接保护（`增加D23，D24防止客户反接<V02>`） |
| FU3 | KMC3S005RY30（50 mA/30 V，trip 150 mA） | — | 9 | P24S 自恢复保险丝 |
| CN5 | 4 脚 | — | 9 | 外部 STO 输入接口 |
| CN8 | 44 脚 | — | 10 | 控制板 ↔ 功率板边界 |
| CN11 | 40 脚 | — | 22 | 控制板 ↔ 外部 Safety PCBA |

### 2.2 IC24 引脚—安全功能映射（PDF page 5 已确认，含图纸中文分组标注）

| 分组（图纸原文） | 引脚 | 网络 |
| --- | --- | --- |
| **BUFF 诊断** | PA3 / PA0 | STM_BUF_TEST_1 / STM_BUF_TEST_FB_1 |
| | PA7 / PA5 | STM_BUF_TEST_2 / STM_BUF_TEST_FB_2 |
| **STO 诊断** | PA9 / PA11 | **STM_STO1_TEST** / **STO1_TEST_FB** |
| | PA10 / PA12 | **STM_STO2_TEST** / **STO2_TEST_FB** |
| **电源诊断_模拟量** | PB0 / PB1 / PB2 | P5M_STO_DET2 / P3.3M_DET2 / **P5M_DET2** |
| **电源诊断_数字量** | PB4 / PB5 | P5M_STO_DET / **P5M_DET** |
| **封波** | PB6 / PB7 | STM_EN_1 / STM_EN_2 |
| **封波**（同组） | PB8 / PB9 | **GPI01_FS / GPI02_FS**（与外部 Safety PCBA 的仲裁握手，见 SCH-ARB-001）|
| 主机通信 | PA1/PA2/PA4/PA6 | SPI_RSPCK0_FS / SPI_MOSI0_FS / SPI_SSL01_STM / SPI_MISO0_FS |
| 调试 | PA13 / PA14 | STM_SWDIO / STM_SWCLK（PA14 亦为 BOOT0） |
| 复位 | PF2-NRST | ← D15 ← {FUSA_RST, STM_SWD_RST} |
| 时钟 | PC14 / PC15 | 20 MHz HSE 晶振（C351/C352 22 pF，R411 0 Ω） |
| 未使用 | PA8, PA15, PB3, PC6 | NC |

---

## 3. Extracted Safety Logic 提取的安全逻辑

### SCH-STO-A-001 —— 外部 STO 输入 A → IC10.OE1（执行路径）
```
CN5.3 → R67(3K) → R66(3K) → 节点[C110 1nF, R65 1K, D24] → PC1.1 (LED+)
PC1.2 → 0VS                          [隔离边界]
PC1.4 (集电极) → N21362879 ←[R59 4.7K ∥ R443 4.7K → P5M_STO][C111 100pF]
   → R904(33K) ∥ R486(33K) = 16.5K → STO1_EN ←[C763 10µF + C761 10µF = 20µF → 0VM]
   → IC10.1 (OE1#)
```
- 逻辑：外部 STO 输入**有电** → 光耦导通 → 节点拉低 → **OE1 = L = 缓冲器使能**（允许 PWM）。
  外部 STO **断电/断线** → 光耦截止 → 上拉至 5 V → **OE1 = H = 缓冲器 Hi-Z = 封波**。
  → **失电即安全（de-energize-to-trip），断线安全**。
- ⚠ **一阶时间常数（本轮新发现，见 §6.1）**：源阻抗 ≈ (4.7K∥4.7K) + (33K∥33K) = 2.35K + 16.5K ≈ **18.85 kΩ**，
  负载 **20 µF** → **τ ≈ 377 ms**；到 74HCT VIH(min)=2.0 V 需 **≈ 193 ms**，到典型阈值 1.4 V 需 **≈ 135 ms**。

### SCH-STO-A-002 —— 外部 STO 输入 A → IC24.PA11（快速反馈路径）
```
N21362879 → R64(1K) →[C109 470pF]→ IC13-1.1 (IN) → IC13-1.6 (OUT)
   → R444(15K) → STO1_TEST_FB → R454(30K) → 0VM      [15K/30K 分压 5V→3.3V]
   → IC24.PA11
```
- 反馈路径**无大容值滤波**，与执行路径的 377 ms 时间常数**严重不对称**（见 §6.1）。

### SCH-STO-B-001 / SCH-STO-B-002 —— 通道 B（镜像）
`CN5.4 → R101(3K) → R96(3K) → [D23, R104 1K] → PC3` → `N…` ←[R102 ∥ R485 4.7K → **P5M**]
→ `R907 ∥ R487 (33K) → STO2_EN ←[C764+C776 = 20µF] → IC11.1 (OE1#)`；
反馈 `R103(1K) → IC13-2.3 → IC13-2.4 → R445(15K)/R459(30K) → STO2_TEST_FB → IC24.PA12`。
- ✅ **供电分集已实现**：通道 A 上拉/限流在 **P5M_STO**（R59/R443/R72），通道 B 在 **P5M**（R102/R485/R105）。
- ❌ **但 IC13 是单封装双通道，VCC 仅接 P5M_STO** → 见 SCH-CCF-001。

### SCH-TEST-A-001 / SCH-TEST-B-001 —— STO 测试脉冲注入
```
IC24.PA9 (STM_STO1_TEST) → R81(4.7K) → Q1.B ←[R95 10K → 0VM][C119 10nF]
Q1(BC817-40W).C = STO1_TEST → PC2.2 (LED−)
PC2.1 (LED+) ← R72(270Ω) ← P5M_STO, C118 330pF
PC2.3 → 0VS ; PC2.4 → PC1 的 LED 阳极节点
```
- 机理：Q1 导通 → PC2 的 LED 点亮 → PC2 光敏管**旁路 PC1 的 LED** → PC1 熄灭 → **等效于一次真实 STO 需求**。
- 安全默认：R95 10K 下拉 → MCU 引脚 Hi-Z/复位时 Q1 关断 → **不会误触发**。
- 通道 B：`PA10 → R412(4.7K) → Q2.B [R413 10K 下拉] → STO2_TEST → PC4`，`R105(270Ω) ← P5M`。

### SCH-EN-A-001 / SCH-EN-B-001 —— 使能路 OR（叠加式封波）
```
STM_EN_1 (IC24.PB6) → R453(270Ω) → 节点A ←[R68 10K ∥ R431 10K → P3.3M][C777/C359 10nF][Q6.C]
SF_MCU1_1 (CN11.5)  → R69(33Ω) ∥ R565(33Ω) → 节点B ←[R457 4.7K ∥ R526 4.7K → 0VM][C778/C358 10nF]
IC17A (74LVC1G32, VCC=P3.3M): Y = A OR B → SF_MCU1_EN ←[R529 10K ∥ R460 10K → P3.3M]
   → IC10.19 (OE2#)
```
- **上电/缺省即安全**：节点 A 上拉 → H；OR 输出上拉 → H → **OE2 = H = 封波**。
- **外部 Safety PCBA 不在位时**，节点 B 下拉 → L → 不干扰。
- **OR = 任一方要求封波即封波**（叠加式，符合 §5 安全边界）。
- ⚠ **R455 / R456（0 Ω，PDF 标注 "NC" 未贴）跨接 IC17/IC19 的 A↔Y**。网表把 A、Y 显示为同一节点，
  **仅凭网表会得出错误结论**；PDF 确认未装配。若误装 → OR 输入输出短接 → **形成置位主导闭锁 / 旁路**。
- 通道 B 完全同构：`STM_EN_2(PB7)/R541`、`SF_MCU2_1(CN11.3)/R71∥R566`、`IC19A → SF_MCU2_EN → IC11.19`。
- 抱闸沿用同一模式：`IC26A(RZ_BK_UP ∥ SF_MCU1_BK_UP → BK_UP, R507 "NC")`、`IC27A(RZ_BK_DN ∥ SF_MCU2_BK_DN → BK_DN, R508 "NC")`。

### SCH-ARB-001 —— 仲裁开关 Q6 / Q7
```
GPI01_FS → { CN11.38 (外部 Safety PCBA) , IC24.PB8 , Q6.B }   ← R334(10K,1%) 标注 NC，未贴
GPI02_FS → { CN11.40 (外部 Safety PCBA) , IC24.PB9 , Q7.B }   ← R335(10K,1%) 标注 NC，未贴
（R334/R335 的另一端为 IC1(RZ/T2M).T12 / .T14 —— 因未贴而实际断开）
Q6.C → 节点A（IC17.A，即 STM_EN_1 侧）;  Q7.C → 节点A'（IC19.A，STM_EN_2 侧）
```
> ⚠ **更正说明（r2）**：初版报告依据网表判定 RZ/T2M 驱动 `GPI0x_FS`。经 PDF 400 dpi 复核，
> **R334/R335 标注 "NC" 未贴装**（同页 R336/R337 无 NC 标注、正常贴装）。
> 网表把未贴元件视为通路 —— 正是 §6.8 所述陷阱。现按 PDF 更正：
> **仲裁发生在板载 Safety MCU（IC24）与外部 Safety PCBA（CN11）之间，RZ/T2M 不参与。**
图纸中文注释（page 9，逐字）：
> `SF PCBA接上，H--三极管ON---STM_EN拉低--STM不工作`
> `SF PCBA不接，L--三极管OFF--STM_EN释放--STM工作`

- 设计意图：板载 Safety MCU 与外部 Safety PCBA **二选一**，由 GPI0x_FS 仲裁。
- ⚠ **该仲裁信号由非安全的 RZ/T2M 引脚驱动**（已 PDF + 网表双确认）。
  RZ 置高 → Q6/Q7 导通 → **STM_EN_x 被硬件钳位到 L → 板载 Safety MCU 的 OE2 封波权限被剥夺**。
- ⚠ 同一网络上存在**三个潜在驱动源**（RZ 经 10 kΩ 串阻、IC24.PB8/PB9、外部 Safety PCBA 经 CN11），
  仲裁规则未在图纸上定义。
- `GPI03_FS / GPI04_FS`（IC1.Y18/V16 → **R336/R337，已贴装** → CN11.37/39）**不接 IC24、不接 Q6/Q7**，
  是 RZ/T2M 与外部 Safety PCBA 之间的通道，不进入本板任何 OE 路径。

### SCH-PWM-001 —— PWM 主通路（串联双缓冲）
```
IC1 → GPIO_PWM_UH/VH/WH/UL/VL/WL → R474..R479(33Ω) → IC10.A1..A6   [各带 10K 下拉]
IC10.Y1..Y6 → IC11.A1..A6                                           [各带 10K 下拉]
IC11.Y1..Y6 → R462..R467(0Ω) → PWM_UH..PWM_WL → CN8.15..20          [各带 10K 下拉]
```
- **IC10 与 IC11 串联（非并联）** → 4 个独立封波源，**任一生效即切断 PWM**：
  ① IC10.OE1 ← STO1_EN（硬件通道 A）
  ② IC10.OE2 ← SF_MCU1_EN（固件/外部通道 A）
  ③ IC11.OE1 ← STO2_EN（硬件通道 B）
  ④ IC11.OE2 ← SF_MCU2_EN（固件/外部通道 B）
- 图纸中文注释：`增加下拉电阻，确保buffer关闭时电平L <V02>` → **Hi-Z 即 L**，与功率板 UCC23513 的
  "LED 灭 = IGBT 关断" 逻辑一致 → **失效安全方向正确**。
- ⚠ page 10 存在 **R57/R58/R60/R61/R62/R63（0 Ω，全部标注 "NC"）会旁路 IC11** —— 未装配，但属装配变体风险。

### SCH-BUF-A-001 / SCH-BUF-B-001 —— 缓冲器诊断回路（专用通道）
```
IC24.PA3 → STM_BUF_TEST_1 → R480 → IC10.A7 ;  IC10.Y7 → R119(1K)/R120(2K) → PA0
IC24.PA7 → STM_BUF_TEST_2 →      → IC11.A7 ;  IC11.Y7 → R98(1K)/R100(2K)  → PA5   [R567 10K 下拉]
```
- ✅ **诊断通道与 6 路 PWM 完全独立**（A7/Y7 专用），不干扰运行中的 PWM 数据。
- 诊断能力（推论，见 §6.2）：
  - 缓冲器**使能**态：A7=1→Y7=1、A7=0→Y7=0，验证数据通路完好。
  - 缓冲器**禁止**态：Y7 应被 R92/R89 等 10K 下拉钳到 L → **可检出 "OE 卡在使能"**。
  - ⚠ 因此 **"OE 卡死使能" 只能在真实 STO 需求期间或计划性证明测试期间检出**；
    运行中若要自测 OE2 必须真正封波（会中断转矩）。

### SCH-BUF-X-001 / 002 —— 外部 Safety PCBA 缓冲器诊断
`CN11.9 → SF_MCU1_BUF_TEST → IC10.A8` ；`IC10.Y8 → R470(1K)/R471(2K) → SF_MCU1_BUF_TEST_FB → CN11.11`
`CN11.15 → SF_MCU2_BUF_TEST → IC11.A8` ；`IC11.Y8 → R472(1K)/R473(2K) → SF_MCU2_BUF_TEST_FB → CN11.21`
- ⚠ 这 4 个引脚在 `netlist.log` 中带 **No_connect 属性却被连线**（见 §6.4）。

### SCH-SUP-001 / 002 —— 电源窗口监测（**v3 的主要功能变更**）
| 监测对象 | 比较器 | 比较器 VDD | 分压 | 输出 | 到 MCU |
| --- | --- | --- | --- | --- | --- |
| **P5M_STO** | IC55 | **P5M** | R532 10K / R533 3.6K → INA+；R534 150 / R535 150 → INB−；R536 1K | OUTA+OUTB 线或 → P5M_STO_DET（R537 10K 上拉至 P5M） | R568 20K → **PB4** |
| **P5M** | IC52 | **P5M_STO** | R516 10K / R517 3.6K / R518 150 / R519 150 / R520 1K | OUTA+OUTB 线或 → **P5M_DET**（R521 10K 上拉至 P5M_STO） | R107 20K → **PB5** |

- ✅ **刻意交叉供电**：每条 5 V 轨由**另一条** 5 V 轨供电的比较器监测 → 避免 "自己监测自己" 的共因盲区。
- ✅ 双输出线或 → 上/下窗口任一越界均报警。

### SCH-SUP-003 —— 模拟量电源采样
`P5M_STO → R70 → P5M_STO_DET2 → PB0`（D29 BAS70-04 钳位到 P3.3M/0VM）
`P5M     → R441 → P5M_DET2     → PB2`（D30 钳位）
`P3.3M   → R414/R415 → R442(390Ω) → P3.3M_DET2 → PB1`（**无钳位二极管**，C356 滤波）
- ⚠ **PB1 的比例盲区**：ADC 参考 = VDDA = **P3.3M 本身** → 3.3 V 轨整体漂移时读数不变（见 §6.3）。

### SCH-RST-001 —— Safety MCU 复位域
```
IC2 (SGM809B, VCC=P3.3M).RESET# → N20550936 → { RZ 复位链 R210/R421/R16/D6/C156 , R994(33Ω) }
R994 → FUSA_RST → { CN11.6 , D15.2 }
STM_SWD_RST → D15.1
D15.3 (共阳) → N21355071 ←[R488 4.7K → P3.3M] → R489(100Ω) → IC24.PF2-NRST, C357 10nF
```
- ✅ D15 为共阳肖特基 → **单向**：外部可复位 IC24，IC24 不能反向复位 RZ。
- ⚠ **P3.3M 欠压复位监控器 IC2 被 RZ 与 Safety MCU 共用** → 单点共因（§6.5）。
- ⚠ **CN11.6 使外部 Safety PCBA 也具备复位板载 Safety MCU 的权限**。
- 注：复位本身导向安全态（PB6/PB7 Hi-Z → IC17.A 上拉 → OE2=H → 封波），除非 Q6 导通。

### SCH-COM-001 —— 主机链路 = **SPI，不是 UART**
```
IC1.M3 → R514(33Ω) → SPI_RSPCK0_FS → { IC24.PA1 , IC65.3 , R331 10K↓ }
IC1.?  → R515(33Ω) → SPI_MOSI0_FS  → { IC24.PA2 , IC64.1 , R330 10K↓ }
IC1.A7 ↔ SPI_MISO0_FS ↔ { IC24.PA6 , IC64.4 (OUT) }
IC1.P15 ↔ SPI_SSL01_STM ↔ IC24.PA4
IC64/IC65 (74LVC2G17, P3.3M) 扇出到 CN11.31/32/33/34
```
- **RZ/T2M 为 SPI 主机，IC24 为从机**。
- 另有 `FUSA UART (SCI2)`：`RZ_RXD2 / RZ_TXD2 → R97(33Ω) → CN11.10` —— **通往外部 Safety PCBA，不接 IC24**。
- ⚠ **MISO 冲突**：74LVC2G17 是**非三态**施密特缓冲器，IC64.4 会持续驱动 SPI_MISO0_FS，
  与 IC24.PA6 直接争用 → 进一步证明 **IC24 与外部 Safety PCBA 是互斥装配变体**。

### SCH-CCF-001 —— 已识别的共因点
| ID | 共享资源 | 影响范围 | 是否已缓解 |
| --- | --- | --- | --- |
| CCF-1 | **IC13 单封装** 承载 A/B 两路反馈，VCC 仅 P5M_STO | P5M_STO 丢失 → **A、B 两路反馈同时失效**，而通道 B 执行路径（IC11 @P5M）仍活着 | ❌ 未缓解 |
| CCF-2 | IC17/IC19/IC26/IC27 全部 VCC = P3.3M | P3.3M 丢失 → 所有 OR 门失效（但输出上拉至 P3.3M 也随之消失 → 需确认失效方向） | ⚠ 待确认 |
| CCF-3 | IC2 (SGM809B) 单一 3.3 V 复位监控器 | 同时复位 RZ 与 Safety MCU | ❌ 未缓解 |
| CCF-4 | CN5 单连接器承载 A/B 两路 STO 输入 | 连接器整体失效 → 双通道同时丢失（导向安全侧） | ✅ 失电安全方向 |
| CCF-5 | CN8 单连接器承载 6 路 PWM | 断开 → PWM 丢失（安全侧） | ✅ |

---

## 4. PDF Visual Confirmation Matrix 目视确认矩阵

| 论断 | 页 | 状态 | 备注 |
| --- | --- | --- | --- |
| IC10/IC11 串联、OE1/OE2 分配 | 10 | **PDF-confirmed** | 图名 "GATE DRIVE"，sheet 10/22 |
| 所有 A/Y 引脚 10K 下拉，Hi-Z→L | 10 | **PDF-confirmed** | 中文注释 `增加下拉电阻…<V02>` |
| IC10 VCC=P5M_STO / IC11 VCC=P5M | 10 | **PDF-confirmed** | 供电分集 |
| IC55 VDD=P5M 监测 P5M_STO | 10 | **PDF-confirmed** | 交叉供电 |
| IC52 VDD=P5M_STO 监测 P5M | 10 | **PDF-confirmed** | v2 中监测 P3.3M |
| R57/58/60/61/62/63 = 0 Ω 且 **NC** | 10 | **PDF-confirmed** | 网表显示为通路，实际未贴 |
| STO 光耦链 A/B、Q1/Q2 测试注入 | 9 | **PDF-confirmed** | 图名 "SAFETY / STO1,2"，sheet 9/22 |
| R904∥R486=16.5K + C763/C761=20µF | 9 | **PDF-confirmed** | τ 计算依据 |
| IC17/IC19 OR + 上拉/下拉缺省 | 9 | **PDF-confirmed** | |
| R455/R456 = 0 Ω 且 **NC** | 9 | **PDF-confirmed** | 关键：网表会误导 |
| Q6/Q7 由 GPI01_FS/GPI02_FS 驱动 | 9 | **PDF-confirmed** | 含中文仲裁注释 |
| **R334/R335 标注 NC（RZ 到 GPI0x_FS 未连接）** | 3 | **PDF-confirmed** | 400 dpi 复核；R336/R337 无 NC、已贴装 |
| IC24 引脚分配与中文功能分组 | 5 | **PDF-confirmed** | 见 §2.2 |
| NRST ← D15 ← {FUSA_RST, STM_SWD_RST} | 5 | **PDF-confirmed** | |
| 20 MHz HSE 晶振存在 | 5 | **PDF-confirmed** | 可用于 CSS 论证 |
| FUSA_RST 源 = IC2 (SGM809B) RESET# | — | **PDF-not-reviewed** | 网表确认；page 2 未目视 |
| CN11 全部引脚定义 | 22 | **PDF-not-reviewed** | 网表确认 |
| P5M_STO = 5.20 V、P12C→P5M_STO | 8 | **PDF-partial** | 仅页索引文本 |
| **page 9 / page 10 标题栏 REV/DATE/MODIFICATION 行为空** | 9,10 | **PDF-confirmed** | 变更控制证据缺失 |

---

## 5. Safety Boundary Candidate 安全边界候选

**建议的硬件安全功能边界（STO）**：

- **输入边界**：`CN5.3 / CN5.4`（外部双通道 STO 请求，0VS 隔离域）。
- **输出边界**：`CN8.15..20`（PWM_UH..WL 到功率板），失效安全方向 = 低电平。
- **边界内的安全相关元件**：PC1–PC4、R59/R443/R102/R485、R904/R486/R907/R487、C761/C763/C764/C776、
  IC10、IC11、及其全部下拉电阻、R462..R467。
- **诊断域（不在转矩移除路径上，但影响 DC）**：IC13、IC24、IC52、IC55、Q1、Q2、分压网络。
- **仲裁域（影响可用性与 OE2 权限，非 OE1 路径）**：Q6、Q7、IC17、IC19、GPI01_FS、GPI02_FS。

**关键结构性结论**：
> **硬件 STO 执行路径（CN5 → 光耦 → OE1 → 双串联缓冲器 → CN8）不依赖任何 MCU，
> 也不受 Q6/Q7 仲裁影响。** 板载 Safety MCU 与 RZ 影响的是 **OE2 路径与诊断**，
> 不能阻止真实外部 STO 需求生效。这一点应在安全概念中显式声明。

---

## 6. Evidence Gap and Risk Notes 证据缺口与风险

### 6.1 【V3-F-01｜高】STO 执行路径存在 ~135–195 ms 一阶延时，且与反馈路径严重不对称
- 依据：R904∥R486 = 16.5 kΩ、C763+C761 = 20 µF、上游 2.35 kΩ → τ ≈ 377 ms（PDF + 网表确认）。
- 影响 A（**闭合 Round-1 Release Blocker #3 定量时序**）：该 RC 是 STO 反应时间中此前**完全未被记入**的一阶项。
  必须纳入 `T_STO_total` 预算并实测确认。
- 影响 B（**闭合 Round-1 Release Blocker #5 测试脉冲安全性**）：
  ΔV ≈ 5 V·(1 − e^(−T_p/τ))。T_p = 1 ms → 13 mV；10 ms → 132 mV；50 ms → 0.62 V，
  均低于 74HCT VIL(max) = 0.8 V → **≤10 ms 的测试脉冲不会扰动 OE1，裕量充分**。
  ⇒ 应据此制定固件需求：**最大测试脉冲宽度 ≤ 10 ms（建议 ≤ 5 ms）**，并给出实测验证项。
- 影响 C（**新风险**）：反馈路径（IC13，无大容值）能看到脉冲，执行路径看不到 →
  **诊断只验证了光耦与反馈链，未验证 OE1 到缓冲器的实际封锁能力**。
- 状态：计算为**推论**，需设计负责人确认阈值与实测波形。

### 6.2 【V3-F-02｜中】"OE 卡死在使能" 只能在 STO 需求期间检出
- buffer test 在缓冲器使能态只能验证数据通路；要检出 OE 卡死必须处于封波态。
- ⇒ 该失效模式的诊断只能计入 **需求时诊断 / 证明测试（PTI）**，不能计入连续在线诊断。
- ⇒ 直接影响 FMEDA 的 DC 分配与 PTI 周期论证（对应备忘录 Gate1）。
- 缓解事实：IC10/IC11 串联 → 单个 OE 卡死不导致 STO 丧失，HFT=1 结构保持。

### 6.3 【V3-F-03｜中】P3.3M 失去硬件窗口比较器（v2→v3 回退）
- v2：IC52 监测 P3.3M（分压 R517 6.49K/R518 1.3K/R519 1.5K/R520 10K，输出 `P3.3M_DET`）。
- v3：IC52 改为监测 P5M（分压改为 10K/3.6K/150/150/1K，输出 `P5M_DET`）。
- 结果：**P3.3M 仅剩 IC2(SGM809B) 的欠压复位**，无过压检测、无独立可读标志。
- 且 `P3.3M_DET2 → PB1` 的 ADC 参考就是 VDDA = P3.3M → **比例盲区**，
  除非固件使用 **VREFINT** 或内部 **PVD/BOR** 才具备检测能力。
- ⇒ 必须（a）确认 STM32C031 的 PVD/BOR 可用性与阈值（查 RM0490），
  （b）确认 VREFINT 校准值可用，（c）否则提出硬件回改请求。
- 对应备忘录 **Gate2 / OQ-F5**。

### 6.4 【V3-F-04（r2 已更正）｜中】外部 Safety PCBA 可剥夺板载 Safety MCU 的 OE2 封波权限
- PDF 400 dpi 确认：**R334/R335 标注 NC 未贴** → **RZ/T2M 未连接** `GPI01_FS`/`GPI02_FS`。
  初版报告基于网表得出的 "RZ 可剥夺封波权限" 结论**予以撤回**（第三方同伴评审 H11 指出，成立）。
- 更正后的实际情况：`GPI0x_FS` = { IC24.PB8/PB9 , CN11.38/40 , Q6/Q7 基极 } 三点网络。
  **外部 Safety PCBA 置高 → Q6/Q7 导通 → STM_EN_x 被钳位 L → 板载 Safety MCU 的 OE2 封波权限失效。**
- 仍需在 Round 2 澄清：
  1. 目标产品配置是 "板载 IC24" 还是 "外部 Safety PCBA"？（SPI_MISO0_FS 争用与 Q6/Q7 均指向二者互斥装配）
  2. **IC24.PB8/PB9 必须配置为纯输入**（禁止输出）：该网同时接 Q6/Q7 基极，若固件驱动为高，
     Safety MCU 将**自行关闭自己的封波通路** → 必须写入固件需求并纳入输出故障注入范围。
  3. **R334/R335 必须在 BOM 中固化为"安全禁贴"**：一旦误贴，非安全 RZ 立即获得上述权限（见 §6.8）。
- 缓解事实：**不影响 OE1 硬件路径**，真实 STO 需求仍然生效（见 §5）。

### 6.5 【V3-F-05｜中】共因：IC13 单封装 + 单一 P5M_STO 供电承载两路反馈
- P5M_STO 丢失 → STO1_TEST_FB 与 STO2_TEST_FB **同时**失效；
  而此时 IC11（P5M 供电）仍在工作 → 出现 "执行仍部分可用但双路诊断全瞎" 的组合。
- 建议：DFA 中显式登记；考虑将通道 B 反馈改用 P5M 供电的独立封装。

### 6.6 【V3-F-06｜中】复位域共享
- IC2 单一 SGM809B 同时复位 RZ 与 Safety MCU；CN11.6 使外部 PCBA 也能复位 IC24。
- 风险：持续复位 → 诊断长期停摆（危险失效可累积），但封波仍安全（OE2 上拉）。
- 需要：**Safety MCU 需具备复位原因识别与复位次数上限**（写入固件需求）。

### 6.7 【V3-F-07｜低-中】netlist.log 中 4 条安全相关 No_connect 冲突
| # | 引脚 | 网络 | 说明 |
| --- | --- | --- | --- |
| 1 | **IC10.9 (A8)** | N21715682 | `"No_connect" property … ignored … Connecting pin to net` |
| 4 | **IC10.11 (Y8)** | N20767905 | 同上 |
| 9 | **IC11.9 (A8)** | SF_MCU2_BUF_TEST | 同上 |
| 10 | **IC11.11 (Y8)** | N21709751 | 同上 |
- 这些正是**外部 Safety PCBA 的缓冲器诊断引脚**：既标了不连接又实际连线 → 设计意图不明确 + DRC 卫生问题。
- 其余 55 条为 RZ VSS 网络改名，无安全影响。
- 源路径：`D:\01_WORK\02_380V_LXM18HX\02_HW\01_CONTROL\02_ECAT_TYPE\2026.0729\allegro\`。

### 6.8 【V3-F-08｜中】"NC" 未贴元件构成装配变体风险（r2：已做全页系统扫描）
对 page 2/3/5/9/10/22 做了 "NC" 标注与最近位号的自动匹配扫描，结果如下：

| 页 | 标注 NC 的位号 | 若误贴的后果 | 安全等级 |
| --- | --- | --- | --- |
| 9 | `R455` `R456`（0 Ω） | 短接 IC17/IC19 的 A↔Y → OR 门被旁路，可能形成置位主导 | **安全禁贴** |
| 9 | `R507` `R508`（0 Ω） | 短接抱闸 OR 门 A↔Y | **安全禁贴** |
| 10 | `R57` `R58` `R60` `R61` `R62` `R63`（0 Ω） | 旁路 IC11 第二级缓冲器 → HFT 由 1 降为 0 | **安全禁贴（最严重）** |
| 3 | `R334` `R335`（10 K） | 把非安全 RZ/T2M 接入 `GPI0x_FS` → RZ 获得 Q6/Q7 仲裁权 | **安全禁贴** |
| 5 | `R490` `R494`（→P3.3M） | SWDIO/SWCLK 外部上拉未贴（依赖 MCU 内部上下拉）→ 稳健性/EMC 项 | 低 |
| 2 | `R421` | 复位节点上拉未贴（依赖 IC2 输出级）→ 需确认 SGM809B 输出为推挽而非开漏 | 低-中 |

- **page 9 与 page 10 未发现其他 NC 元件** → §3 的 STO 链与门驱链结论不受影响。
- 核心教训：**网表把未贴的 0 Ω/10 K 元件显示为通路**。任何仅基于网表的自动分析都会在这些点上得出错误结论
  （本报告 r1 版即在 R334/R335 上犯过此错，见 §6.4）。
- 建议：将上表"安全禁贴"位号写入 BOM 的 DNP 强制清单 + AOI 检查项 + 首件/EOL 测试项。

### 6.9 【V3-F-09｜低】安全图纸无版本记录
- page 9 与 page 10 的标题栏 REV / DATE / MODIFICATION 行**全空**。
- 与 IEC 61508-1 §6 配置管理要求冲突 → 需要补充变更记录（本报告 §7 的 v2→v3 差异表可作为输入）。

### 6.10 待补证据
| 缺口 | 需要 |
| --- | --- |
| TLP293 的 CTR 与温漂 | 器件手册；影响 §6.1 时序与阈值裕量 |
| SGM882B/TPS3700 窗口阈值与容差 | 器件手册；影响电源诊断有效性 |
| SGM809B 复位阈值（B 档）| 器件手册 |
| page 2（RZ 复位链）、page 22（CN11）目视确认 | 渲染确认 |
| PCB 布局 / 爬电距离 / 隔离间距 | Layout 文件；0VS↔0VM 隔离评估 |
| P24S / P5M_STO 电源树与容差 | page 8 详图 |

---

## 7. v2.0_0707 → v3.0_0729 变更表

### 7.1 命名网络增删（12 增 / 13 删）
| 变更 | 网络 | 性质 |
| --- | --- | --- |
| 改名 | `GPIO_STO_TEST_1/2` → **`STM_STO1_TEST` / `STM_STO2_TEST`** | 语义澄清（明确源自 STM） |
| 改名 | `STO_TEST_1/2` → **`STO1_TEST` / `STO2_TEST`** | 语义澄清 |
| **改名（重要）** | `STO1_RZ_FB` / `STO2_RZ_FB` → **`STO1_TEST_FB` / `STO2_TEST_FB`** | 纠正误导性命名：该反馈**从来不接 RZ**，始终接 IC24。**固件概念文档沿用旧名，必须更新** |
| 新增 | **`P5M_DET`** | IC52 新的监测输出 |
| 删除 | **`P3.3M_DET`** | IC52 不再监测 3.3 V → §6.3 |
| 删除 | `P10.5M` | 非安全 |
| 改名 | `ENC_x_FILTER` → `ENC_x_FILTERED`、`GPIO_DIx_FILTER` → `..._FILTERED` | 非安全 |

### 7.2 电路变更
| 项 | v2.0_0707 | v3.0_0729 | 安全影响 |
| --- | --- | --- | --- |
| IC52 监测对象 | P3.3M | **P5M** | ⚠ 3.3 V 失去窗口比较器（§6.3） |
| IC52 分压 | 6.49K/1.3K/1.5K/10K | **10K/3.6K/150/150/1K** | 随监测对象改变 |
| IC55 VDD | P3.3M | **P5M** | ✅ 改为交叉供电，减少共因 |
| IC24 PB5 | P3.3M_DET | **P5M_DET** | 固件 ADC/GPIO 映射需同步更新 |
| IC24 PA9/PA10/PA11/PA12 | 同一物理连接 | 仅网络改名 | 无电气变化 |
| 图纸页码 | STO=6, 门驱=9 | **STO=9, 门驱=10** | 所有交叉引用需重指 |

### 7.3 未变更（重要的"无变化"结论）
- STO 光耦链拓扑、Q1/Q2 测试注入、IC13 反馈整形 —— **完全一致**。
- IC10/IC11 串联结构、4 路封波源、下拉网络 —— **完全一致**。
- IC17/IC19 OR 仲裁、Q6/Q7、GPI0x_FS —— **完全一致**（即 §6.4 的问题在 v2 就已存在，本轮才被证据化）。
- IC24 引脚分配 —— 除 PB5 语义外**完全一致**。

> **结论：v3 不是架构变更，而是"电源监测重新分配 + 命名清理 + 图纸重排"。
> 唯一的安全相关回退是 3.3 V 轨失去硬件窗口比较器。**

---

## 8. FMEDA / FTA / DFA / V&V 种子

### 8.1 FMEDA 种子（失效模式候选）
| ID | 元件 | 失效模式 | 一阶效应 | 检测手段 | 备注 |
| --- | --- | --- | --- | --- | --- |
| FM-01 | PC1/PC3 | 光耦持续导通（CTR 漂移/短路） | OE1 卡在 L → 该通道封波失效 | STO 测试脉冲（PA9/PA10 → PA11/PA12） | 需求时诊断 |
| FM-02 | PC1/PC3 | 光耦开路 | OE1 → H → 误封波 | 可用性问题，安全侧 | |
| FM-03 | C761/C763 | 短路 | STO1_EN 钳位 L → 通道 A 封波失效 | **当前无诊断** | ⚠ 新增关注 |
| FM-04 | R904/R486 | 双双开路 | STO1_EN 悬空 | 10K 下拉？需确认 | ⚠ 需确认 |
| FM-05 | IC10 | OE 内部卡死使能 | 单级封波失效 | buffer test（仅封波态） | §6.2；IC11 仍封锁 |
| FM-06 | IC10/IC11 | A7↔A1..A6 内部短路 | 测试信号串入 PWM | 需在 FMEDA 中显式论证 | |
| FM-07 | IC13 | 供电丢失 / 器件失效 | **A、B 双路反馈同时丢失** | 电源诊断 IC55 | CCF-1 |
| FM-08 | Q1/Q2 | 集电极-发射极短路 | 持续模拟 STO → 误封波 | 安全侧，可用性问题 | |
| FM-09 | Q6/Q7 | 集电极-发射极短路 | STM_EN 永久钳位 L → OE2 失效 | **当前无诊断** | ⚠ §6.4 |
| FM-10 | IC17/IC19 | 输出卡在 L | OE2 失效 | buffer test（封波态） | |
| FM-11 | IC52/IC55 | 输出卡在 H（无故障） | 电源诊断失效 | 需在线自检或 PTI | |
| FM-12 | IC2 | RESET# 卡在 L | Safety MCU 长期复位 | 主机 SPI 心跳超时 | §6.6 |
| FM-13 | R462..R467 (0Ω) | 开路 | 对应相 PWM 丢失 | 功率板侧检测 | |

### 8.2 FTA 种子（顶事件：STO 需求时未移除转矩）
```
TOP = (IC10 未封锁) AND (IC11 未封锁)
  IC10 未封锁 = (OE1 路径失效 OR IC10 内部失效)
    OE1 路径失效 = PC1 常通 OR C761/C763 短路 OR IC10.OE1 卡死
  IC11 未封锁 = (OE2' 路径失效 OR IC11 内部失效)  ... 同构
共因输入：P5M 与 P5M_STO 同时异常；CN5 双通道同时短接至有效电平；PCB 布线共模损伤
```

### 8.3 DFA / 独立性种子
| ID | 需论证的独立性 | 现状 |
| --- | --- | --- |
| DFA-01 | 通道 A / B 供电分集 | ✅ P5M_STO vs P5M（执行路径） |
| DFA-02 | 通道 A / B 反馈分集 | ❌ IC13 单封装单供电（CCF-1） |
| DFA-03 | 非安全 RZ 对安全路径的干扰 | ⚠ 经 GPI0x_FS/Q6/Q7 影响 OE2（§6.4） |
| DFA-04 | 非安全 RZ 对 Safety MCU 复位的影响 | ⚠ 共享 IC2 复位域（§6.6） |
| DFA-05 | 诊断通道与功能通道的分离 | ✅ A7/Y7、A8/Y8 独立于 6 路 PWM |

### 8.4 V&V 种子（硬件验证项，建议纳入 Round 2 测试计划）
| ID | 验证项 | 方法 | 判据 |
| --- | --- | --- | --- |
| VV-01 | STO1_EN / STO2_EN 上升沿实测时间 | 示波器，CN5 断电 → OE1 到 VIH | 与 §6.1 计算一致；纳入 T_STO 预算 |
| VV-02 | 测试脉冲对 OE1 的扰动 | 注入 1/5/10/50 ms 脉冲，测 STO1_EN 纹波 | ΔV < 0.8 V（VIL max），且 PWM 不中断 |
| VV-03 | 单个 OE 强制使能时 STO 仍有效 | 故障注入 | CN8 上 PWM 仍被封锁 |
| VV-04 | buffer test 在封波态可检出 OE 卡死 | 故障注入 | Y7 保持 L |
| VV-05 | P3.3M 过压时的可检测性 | 电源拉偏 | 确认 PVD/VREFINT 能否检出（§6.3） |
| VV-06 | Q6/Q7 导通时 OE1 路径不受影响 | 强制 GPI0x_FS = H 并触发 STO | PWM 仍被封锁 |
| VV-07 | 上电/复位瞬态封波完整性 | 上电波形 | CN8 PWM 全程为 L |
| VV-08 | 0 Ω "NC" 位号未贴确认 | AOI / 首件检查 | R455/456/507/508/57/58/60~63 全部空焊盘 |
| VV-09 | SPI MISO 无争用 | 装配变体检查 | IC24 与外部 PCBA 不同时装配 |

---

## 9. Handoff Recommendation 交接建议

### 9.1 给 safety-expert（固件安全概念负责人）—— 必须更新的条目
| 文档位置 | 更新内容 |
| --- | --- |
| §5 硬件接口 | 页码 6→9、9→10；`STO1_RZ_FB/STO2_RZ_FB` → `STO1_TEST_FB/STO2_TEST_FB`；`GPIO_STO_TEST_x` → `STM_STOx_TEST`；PB5 由 `P3.3M_DET` 改为 `P5M_DET` |
| §7 诊断 | 加入 §6.2 结论：OE 卡死使能属**需求时/PTI 诊断**，不计入连续在线 DC |
| §11 / §14 通信 | **将 "USART/UART" 改为 "SPI（RZ 为主机）"**；UART(SCI2) 通往外部 Safety PCBA，不接 IC24 |
| 新增 FW-SR | **最大 STO 测试脉冲宽度 ≤ 10 ms（建议 5 ms）**，附 §6.1 依据 |
| 新增 FW-SR | **PB8/PB9 必须配置为纯输入**，禁止输出；启动时读取仲裁状态并据此决定是否声称封波权限 |
| 新增 FW-SR | **3.3 V 监测须使用 VREFINT 或 PVD/BOR**，不得依赖比例 ADC（PB1） |
| 新增 FW-SR | **复位原因识别 + 复位次数上限**，防止无声复位循环掩盖诊断失效 |
| §时序预算 | 加入 135–195 ms 的 OE1 RC 项，重算 `T_STO_total` |

### 9.2 给 safety-assessor（独立评估）
- Round-1 **Release Blocker #3（定量时序）**：本报告提供了首个硬件一阶时间常数依据 → 可推进但需实测（VV-01）。
- Round-1 **Release Blocker #5（DRIVE_RUNNING 测试脉冲安全性）**：本报告给出了 RC 免疫机理与量化裕量 → 可在补充 FW-SR + VV-02 后关闭。
- Round-1 **Release Blocker #2（OR/OE 真值表，OQ-F2/OQ-F6）**：§3 SCH-EN-A/B-001 已给出完整逻辑与缺省态 → 可编写真值表。
- Round-1 **Release Blocker #6（极性与上电缺省）**：§3、§5 已确认全部为失效安全方向 → 可关闭（附 VV-07）。
- **新增待评估问题**：V3-F-03（3.3 V 监测回退）、V3-F-04（RZ 仲裁权限 / FFI）、V3-F-05（IC13 共因）、V3-F-06（复位域共享）。

### 9.3 给 safety-standard / 系统安全
- 需澄清目标产品配置：**板载 IC24** vs **外部 Safety PCBA**（二者证据上互斥）。这直接决定 SA-01 完整性分配（备忘录 Gate1）。
- 需就 §6.4 出具 **FFI（Freedom From Interference）** 论证：非安全 RZ 对安全通道的可达性与限制措施。

### 9.4 给硬件设计负责人（HW owner）—— 待确认/待回复
1. IC52 改为监测 P5M 后，**P3.3M 的过压保护由谁承担？** 是否接受仅 SGM809B 欠压复位？
2. IC13 是否可拆为两个封装、分别由 P5M_STO / P5M 供电？
3. `GPI01_FS`/`GPI02_FS` 的仲裁语义（谁驱动、缺省电平、是否记功）请书面确认；`R334`/`R335` 是否永久禁贴？
4. IC10/IC11 的 A8/Y8 为何带 No_connect 属性（§6.7）？
5. page 9/10 标题栏版本行补齐（§6.9）。
6. 请确认 R455/R456/R507/R508/R57~R63 在生产 BOM 中的 DNP 状态。

---

## 10. Generated Diagrams 生成的图

### 图 1 — STO 总体路径（四路独立封波源）

```mermaid
flowchart LR
    CN5["External STO input CN5"] --> PC1["Opto PC1 channel A"]
    CN5 --> PC3["Opto PC3 channel B"]
    PC1 --> OE1A["IC10 OE1 via RC 135 to 195 ms"]
    PC3 --> OE1B["IC11 OE1 via RC 135 to 195 ms"]
    MCU["Safety MCU IC24"] --> OR1["OR gate IC17"]
    EXT["Safety PCBA via CN11"] --> OR1
    MCU --> OR2["OR gate IC19"]
    EXT --> OR2
    OR1 --> OE2A["IC10 OE2"]
    OR2 --> OE2B["IC11 OE2"]
    RZ["RZ T2M PWM source"] --> B1["Buffer IC10 on P5M_STO"]
    OE1A --> B1
    OE2A --> B1
    B1 --> B2["Buffer IC11 on P5M"]
    OE1B --> B2
    OE2B --> B2
    B2 --> CN8["PWM to power board CN8"]
```

### 图 2 — 通道 A 详细路径与测试注入

```mermaid
flowchart LR
    IN["CN5 pin3 STO input A"] --> R67["R67 and R66 3k"]
    R67 --> LED["PC1 LED anode node"]
    LED --> PC1["PC1 phototransistor"]
    PC1 --> NODE["Pullup node R59 and R443 to P5M_STO"]
    NODE --> FBR["R64 1k"]
    FBR --> IC13["IC13-1 Schmitt buffer"]
    IC13 --> DIV["R444 15k and R454 30k divider"]
    DIV --> PA11["IC24 PA11 STO1_TEST_FB"]
    NODE --> RSER["R904 and R486 parallel 16.5k"]
    RSER --> CAP["C763 and C761 total 20uF"]
    CAP --> OE1["IC10 OE1 delay 135 to 195 ms"]
    PA9["IC24 PA9 STM_STO1_TEST"] --> Q1["Q1 BC817-40W"]
    Q1 --> PC2["PC2 opto shunts PC1 LED"]
    PC2 --> LED
```

### 图 3 — 诊断架构（缓冲器测试与电源监测）

```mermaid
flowchart LR
    PA3["IC24 PA3 BUF_TEST_1"] --> L1["IC10 A7 to Y7 dedicated loop"]
    L1 --> PA0["IC24 PA0 feedback 1"]
    PA7["IC24 PA7 BUF_TEST_2"] --> L2["IC11 A7 to Y7 dedicated loop"]
    L2 --> PA5["IC24 PA5 feedback 2"]
    P5MSTO["Rail P5M_STO"] --> IC55["IC55 window comparator powered from P5M"]
    IC55 --> PB4["IC24 PB4 P5M_STO_DET"]
    P5M["Rail P5M"] --> IC52["IC52 window comparator powered from P5M_STO"]
    IC52 --> PB5["IC24 PB5 P5M_DET"]
    P33M["Rail P3.3M"] --> PB1["IC24 PB1 ratiometric blind spot"]
    P33M --> IC2["IC2 SGM809B undervoltage reset only"]
```

### 图 4 — 共因与干扰路径地图

```mermaid
flowchart LR
    P5MSTO["Rail P5M_STO"] --> IC13["IC13 both feedback channels"]
    P5MSTO --> IC10["IC10 buffer stage 1"]
    IC13 --> FBA["Feedback A to PA11"]
    IC13 --> FBB["Feedback B to PA12"]
    P33M["Rail P3.3M"] --> ORS["OR gates IC17 IC19 IC26 IC27"]
    P33M --> IC2["IC2 reset supervisor"]
    IC2 --> RSTRZ["Reset of RZ T2M"]
    IC2 --> RSTMCU["Reset of Safety MCU"]
    EXT["External Safety PCBA via CN11"] --> GPIO["GPI01_FS and GPI02_FS"]
    GPIO --> Q6["Q6 and Q7 clamp"]
    Q6 --> STMEN["STM_EN_1 and STM_EN_2 disabled"]
    STMEN --> ORS
    RZ["Non safety RZ T2M"] -.->|"R334 R335 not fitted"| GPIO
    RZ --> FUSA["FUSA_RST path"]
    FUSA --> RSTMCU
```

---

*本报告由 function-safety-agent 使用 safety-sch-analyzer skill 生成，基于确定性网表解析 + PDF 目视确认。
所有标注为"推论"的内容需设计负责人确认；所有标注为"待补证据"的内容不得用于完整性等级论证。*