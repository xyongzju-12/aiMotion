# NextGen Servo Platform Architecture v4.1 — 提取内容

> 源文件: `reference/NextGen_Servo_Platform_Architecture_v4.1_20260428.pptx`
> 提取日期: 2026-09-20
> 总页数: 9
> 版本: v4.1, April 2026
> 密级: CONFIDENTIAL

---

## Slide 1: 封面

- **标题**: Next-Gen Universal Servo Platform — 下一代通用伺服统一平台架构设计
- **副标题**: FPGA-Centric Scalable Architecture for Standalone · Multi-Axis · Modular Drive
- **部门**: S4C Motion Drive Division
- **日期**: April 2026

---

## Slide 2: 架构决策 — Renesas RZ/T2M vs ARM+FPGA

### 关键伺服控制维度对比

| 对比维度 | Renesas RZ/T2M (双核ARM) | ARM + FPGA | 评估 |
|---|---|---|---|
| 电流环计算速度 | CPU软件: ~0.8µs/次 (TFU加速) | FPGA硬件: <0.1µs/次 (并行流水线) | FPGA ✓✓ |
| 电流环最小周期 | 31.25µs (理论极限, 裕量小) | 31.25µs (裕量大, 可进一步压缩) | FPGA ✓ |
| 电流环带宽 | ~5kHz (理论天花板) | >5kHz (可突破, 路径明确) | FPGA 扩展性好 ✓ |
| 多轴 FOC 并行 | 2轴 (极限, CPU资源瓶颈) | N轴: IP核并行复制, 无上限 | FPGA 扩展性 ✓✓ |
| 编码器协议 | Tamagawa/EnDat/BiSS/Hiperface DSL (固定外设) | 可扩展: FPGA内核可自定义任意协议 | ARM简单; FPGA扩展性好 |
| 安全隔离 (STO/SIL3) | 软件域隔离 (MPU) | FPGA硬逻辑与ARM物理隔离 | FPGA ✓ |
| EtherCAT ESC | 内置 Beckhoff ESC (3-port) | FPGA ESC IP (2~3-port, 可定制) | RZ/T2M ✓ |
| Profinet IRT | ETHSW硬件支持 RT/IRT | ARM软件栈 + FPGA辅助 | RZ/T2M ✓ |
| OPC UA/FX/TSN | 千兆以太 + TSN (原生支持) | FPGA MAC + ARM栈 (需开发) | RZ/T2M ✓✓ |
| 高级软件可扩展性 (AI/可编程/数字孪生) | 双核800MHz, 软件负载裕量极大 | ARM算力依赖外部ARM选型; FPGA不擅长软件扩展 | RZ/T2M ✓✓ |
| 开发效率/工具链 | 单芯片, 统一 IDE (IAR/e2studio), 开发门槛低 | ARM+FPGA 双 IDE, 开发分离, FPGA 开发门槛较高 | RZ/T2M ✓ |
| BOM/PCB面积 | 1颗芯片, 外围精简, 面积小 | 2颗+Config Flash, 面积较大 | RZ/T2M ✓ |

### ◎ 架构决策: 选择 ARM + FPGA 作为下一代统一伺服平台

**决策理由**:
- RZ/T2M 在通信集成度、高级软件功能可扩展性、开发效率上具备优势
- 但电流环性能天花板（31.25µs极限）、多轴扩展瓶颈（最多2轴）及编码器协议可扩展性受限
- ARM+FPGA 方案在核心伺服控制维度（电流环/多轴/编码器/安全）全面领先
- 通过参数化 IP 核实现 FPGA 全产品线复用

**备注**: GD 为代表的国产芯片，多核/双核 + 多协议与 EtherCAT

> 决策: FPGA 电流环速度和可扩展性具有相对优势，以 ARM+FPGA 为基础建立未来统一平台

---

## Slide 3: 统一平台架构总览 — 四大产品形态

### 核心理念
**One FPGA IP Core Library · One Software Framework · Four Product Configurations**

### Standalone Standard（单轴标准款）

| 属性 | 规格 |
|---|---|
| 架构 | 单核ARM + FPGA |
| EtherCAT | FPGA ESC / ARM ESC |
| 编码器 | 多协议 (FPGA): Tamagawa/BiSS-C/Endat/ABI 等 |
| 电机 | 直线电机/DD马达 |
| 安全 | STO SIL3 基本安全 + 全功能安全卡 (FSoE SIL3) |
| 开关频率 | 16kHz |
| 电流环 | 31.25µs (FPGA) |
| 带宽 | ≥ 3.2 kHz |
| 通信周期 | 125µs |
| 目标市场 | TBD |

### Standalone Performance（单轴性能款）

| 属性 | 规格 |
|---|---|
| 架构 | 双核ARM + FPGA |
| 通信 | 多总线协议: EtherCAT/Profinet IRT/OPC UA-TSN |
| 编码器 | 多协议 (FPGA), 26 bit |
| 安全 | STO SIL3 基本安全 + 全功能安全卡 (FSoE SIL3) |
| 开关频率 | 16kHz |
| 电流环 | 31.25µs (FPGA) |
| 带宽 | > 5 kHz |
| 通信周期 | 62.5µs |
| 智能 | AI 智能调试/预测维护, 可编程功能扩展 |
| 目标市场 | TBD |

### Multi-Axis Integrated（多轴集成，2/4轴）

| 属性 | 规格 |
|---|---|
| 架构 | 双核ARM + 大规模FPGA |
| 通信 | 多总线协议: EtherCAT/Profinet IRT/OPC UA-TSN |
| 轴数 | 1块控制板驱动 2~4 轴 |
| 同步 | 轴间同步 < 10ns |
| 供电 | 共直流母线 |
| 特色 | FPGA 并行多路 FOC, 板内龙门/电子凸轮 |
| 安全 | 全安全功能 (per axis) |
| 电流环 | 31.25µs × N轴, 带宽 > 5 kHz |
| 目标市场 | 紧凑多轴 (SCARA/Delta 机器人/多轴联动设备等) |

### Modular Drive（多传模块化）

| 属性 | 规格 |
|---|---|
| 架构 | 电源模块 + N个轴模块 (单轴/双轴模块为基本扩展单元) |
| 级联 | 实时通讯菊花链级联 |
| 供电 | 共直流母线 DC Bus 250~800V |
| 功率 | 功率混搭 0.5~24kW |
| 扩展 | 可扩展至 16+ 轴 (TBD) |
| 特色 | 轴模块独立故障隔离, 能量回馈/制动管理 |
| 目标市场 | 包装/印刷/大型机床/光伏切片/多轴产线 |

**产品谱系**: ◄── Cost Optimized (Standard) ──→ Performance Optimized (Modular) ──►

---

## Slide 4: 统一 FPGA 平台设计

### 全系共用功能块（Common FPGA Logic）

| IP 核 | 名称 | 功能 |
|---|---|---|
| FOC_CORE | 电流环 IP 核 | 31.25µs float32, Park/Clarke/PI/SVPWM, MTPA/弱磁/预测PI, 直线电机力波纹补偿 |
| ENC_IF | 编码器 IP 核 | 多协议: Tamagawa/BiSS-C/Endat 2.2/ABI/SSI, Hyperface/Resolver |
| PWM_ΔΣADC | PWM+ΔΣADC IP 核 | 16kHz, 6×N路PWM+死区, ΔΣ/SAR ADC同步, 载波同步采样 |
| STO_MON | STO 安全 IP 核 | 基板安全 STO SIL3 逻辑, Watchdog/CRC |
| AXI_BRG | ARM 桥接 | SPI/AXI 指令/反馈通道, DPRAM 共享区, 中断管理 |
| FAST_IO | 高速 I/O | PTI/PTO 脉冲输入/输出, 位置比较/飞拍, 龙门触发 |

### 可选/可伸缩功能块（产品级配置裁剪）

| IP 核 | 说明 |
|---|---|
| ECAT_ESC | EtherCAT ESC (可选: 或 ARM SSC), Standard: FPGA ESC 或 ARM SSC, Perf/Multi/Mod: FPGA ESC, ET1100 兼容, DC 同步 < 100ns |
| FOC_#2~#4 | FOC IP 核 ×2~4 (多轴扩展), Multi-Axis: FOC×2~4 并行, Modular 双轴: FOC×2, 轴间同步 < 10ns |
| ENC_#2~#4 | 编码器 IP 核 ×2~4 (多协议多轴扩展) |
| PWM_ΔΣADC_#2~#4 | PWM+ΔΣADC IP 核 ×2~4, 16kHz |

**核心理念**: 以 FPGA 为核心的平台化策略 — 参数化 IP 核 + 可伸缩架构

---

## Slide 5: Standalone Standard — 单核四层架构

### 系统架构: 单核 ARM 四层软件架构 + FPGA 硬件加速 + 外部安全卡 (Black Channel)

#### ARM Core (单核 Cortex-R52/M85 @800MHz)

| 层级 | 名称 | 功能 |
|---|---|---|
| L1 | 通讯应用层 | EtherCAT 应用层, PDO/SDO/CoE/FoE/EoE, DC同步, FSoE 安全协议包转发 |
| L2 | 参数诊断层 | 对象字典 OD (CiA402), EEPROM, 示波器/黑匣子/电机电子铭牌, 故障诊断/告警/日志 |
| L3 | 运动应用层 | CiA402 状态机, CSP/CSV/CST/PP/PV/PT, Homing/Jog/插补, S曲线/梯形轨迹规划, 位置环 PI + 速度环 PI (250µs) |
| L4 | 核心控制层 | 位置环+速度环 PI+DT1+FF前馈, 观测与补偿 (扰动观测器/摩擦补偿/弱磁补偿), 自适应整定 (惯量辨识+刚性自适应+共振抑制), One Touch Tuning, FOC电流环指令生成 → FPGA |

#### FPGA 模块

| 模块 | 功能 |
|---|---|
| FOC 电流环 (31.25µs) | Park/Clarke(float32), dq轴 PI, SVPWM, MTPA/弱磁, ADC采样同步与校正 |
| 编码器接口 | 多协议切换: Tamagawa/BiSS-C/Endat 2.2, ABZ/SSI/Resolver, 协议自动识别 |
| EtherCAT ESC IP 核 (可选) | ET1100 兼容, 2-port hub, DC同步硬件, PDO DMA |
| 其他 IP 核 | PWM(6路+死区), ΔΣ ADC, STO 安全监控, PTI/PTO脉冲, SPI/AXI桥接 |

#### 安全卡 (外部选配)

- 全安全功能 / FSoE 安全协议栈 / Safe I/O
- SS1/SS2/SOS/SLS/SSM/SDI/SBC/SLA
- 主安全芯片 + 辅助芯片
- UART, Black Channel, SPI/并口桥接

### 关键指标

| 指标 | 值 |
|---|---|
| 电流环 | 31.25 µs (FPGA) |
| 控制带宽 | ≥ 3.2 kHz |
| 通信周期 | 125 µs |
| 编码器 | 多协议, 23~26 位 |
| 安全 | STO SIL3 (基板); FSoE SIL3 (安全卡) |
| PWM 频率 | 8/16 kHz |

---

## Slide 6: Standalone Performance — 双核四层架构

### 架构: ARM I 控制核 + ARM II 通信/AI核 + 外部安全卡

#### ARM I · 控制核 (Cortex-R52/M85 @800MHz)

| 层级 | 功能 |
|---|---|
| 参数诊断层 | OD (CiA402), EEPROM, 示波器/黑匣子/电机名牌, 故障诊断/告警/日志 |
| 运动应用层 | CiA402 状态机, CSP/CSV/CST/PP/PV/PT, Homing/Jog/插补, S曲线/梯形轨迹, 位置环+速度环 PI (250µs), 龙门同步/电子凸轮/齿轮 |
| 核心控制层 | 位置环+速度环 PI+DT1+FF前馈, 观测与补偿, 自适应整定+共振抑制, One Touch Tuning, FOC指令生成 |

#### ARM II · 通信与应用核

| 模块 | 功能 |
|---|---|
| 多协议总线栈 | EtherCAT SSC + CoE/FoE/EoE, Profinet RT/IRT, OPC UA/FX/TSN, Ethernet/IP (可选), PDO映射/DC同步, Cybersecurity |
| AI 推理引擎 | AI整定 (惯量/共振/刚性寻优), 预测性维护, 异常检测/FFT分析, 数字孪生 (未来扩展) |
| 可编程功能扩展 | 用户脚本/PLC逻辑, 自定义功能块, 边缘计算接口 |

### 性能指标

| 指标 | 值 |
|---|---|
| 电流环 | 31.25 µs |
| 带宽 | > 5 kHz |
| 通信 | 62.5 µs (DC < 100ns) |
| 编码器 | 26 位 |
| 安全 | STO + FSoE (安全卡) |
| 多总线 | EtherCAT/Profinet/TSN |
| AI | 整定 + 维护 + 检测 |
| 可编程 | 用户脚本/PLC逻辑 |

---

## Slide 7: Multi-Axis Integrated — 多轴集成方案

### 架构核心: 双核 ARM + 大规模 FPGA, FPGA 内 N 套 FOC IP 核并行执行, 轴间硬同步

#### 双核 ARM (2× Cortex R52/M85 800MHz+)

| 核 | 功能 |
|---|---|
| Core I · N 轴运动控制 | 位置/速度环 ×N, 龙门同步 (板内零延迟), 电子凸轮/齿轮 |
| Core II · 通信+安全+AI | EtherCAT (N轴PDO), FSoE (per-axis安全) |

#### 大规模 FPGA — N 轴并行硬件引擎

- FOC #1~#4 × 31.25µs (并行)
- ENC #1~#4
- 一体化控制板 → 功率级 #1~#4 (SiC/IGBT 混搭) → Motor M1~M4
- 共直流母线 DC Bus 250~800V

### 多轴方案优势

| 优势 | 说明 |
|---|---|
| ✓ 轴间同步 < 10ns | FPGA 硬连线 |
| ✓ 板内龙门/电子凸轮零延迟 | — |
| ✓ N轴 FOC 完全并行 | 无算力瓶颈 |
| ✓ 1套 ARM+FPGA 驱多轴 | 成本最优 |
| ✓ 共直流母线 | 能量自平衡 |
| ✓ 紧凑设计 | 体积最小 |

### 风险

- ⚠ 轴数固定 (2轴/4轴 SKU)
- ⚠ 控制板故障影响全轴
- ⚠ FPGA 规模较大 (85K+ LUT)

### 目标应用

- SCARA/Delta 机器人
- 多轴联动加工中心
- 紧凑型包装机械
- 多工位贴片/检测设备

---

## Slide 8: Modular Drive — 模块化驱动方案

### 系统拓扑

```
电源模块 (AC 3φ 380V → DC, DC Bus: 250~800V)
  ├─ 主整流 + PFC
  ├─ 能量回馈/制动
  ├─ DC 缓冲/UPS
  ├─ 24V 控制电源
  ├─ DC Bus 监测
  └─ 预充电管理

DC Bus 250~800V ──────── 共直流母线

EtherCAT 菊花链 (100Mbps, DC Sync)
  ├─ 单轴高性能模块 A (双核ARM + FPGA)
  ├─ 双轴高性能模块 B (双核ARM + FPGA)
  ├─ ...
  └─ 单轴/双轴模块 N (双核ARM + FPGA)

上位控制器 (PLC / Motion Controller)
```

---

## Slide 9: 统一混合架构总结

### 核心理念
**双轴控制板为通用"原子单元"**，通过功率级配置和级联方式衍生全系产品

### 通用双轴控制板 (Common Control Board)

```
双核 ARM + FPGA | FOC×2 + ENC×4 + ESC + Safety×2
```

### 四产品衍生

| 产品 | 配置方式 |
|---|---|
| **Standalone Basic** | 仅启用 1 路 FOC, 双编码器全闭环, 降规格 FPGA 可选, 降规格单核 ARM |
| **Standalone Performance** | 启用 1 路 FOC, 双编码器全闭环, 全功能 FSoE, AI + 多总线 |
| **Multi-Axis Integrated** | 启用 2 路 FOC + 外扩 2 路功率级, FPGA 升级 85K LUT, 板内 4 轴同步 |
| **Modular Drive** | 启用 2 路 FOC, 背板 DC Bus 级联, EtherCAT 菊花链, ×N 模块扩展 |

### 三大统一

| 统一项 | 内容 |
|---|---|
| **One Platform** | 以 FPGA 为核心的可伸缩硬件架构, 双核 ARM + 参数化 FPGA IP 核, 覆盖从基本款到多传全产品线 |
| **One Framework** | MSD 软件架构 (模块化·精简·解耦), 6 层分层设计, 软件复用率 >70%, IP 核复用率 >80% |
| **Four Products** | Standalone Basic / Performance / Multi-Axis Integrated / Modular Drive, 共用控制板衍生 |

### 其他方向

- 低压直流: 宽电压输入 48V (12–100V)
- 驱动+电机一体化等