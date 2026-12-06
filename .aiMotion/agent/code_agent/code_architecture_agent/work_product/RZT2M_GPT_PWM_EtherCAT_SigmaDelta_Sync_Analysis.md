# RZT2M GPT / PWM / EtherCAT / Sigma-Delta Synchronization Analysis

> 产出角色：Code Architecture Agent + MCU Datasheet Analyzer  
> 目标：把 RZ/T2M datasheet 中 GPT、PWM/MTU、ELC、EtherCAT ESC、ADC12、DSMIF 的配置方式，与 LXM18H 仓库中的实际代码配置对应起来，形成可审阅的架构说明。  
> 日期：2026-07-12  
> 范围：只做结构化证据与原理分析；不生成驱动代码、不宣称安全认证结论。

---

## 1. Scope Statement

本报告扫描了 RZT2M MCU datasheet 相关章节、RZ/T2M FSP 生成配置、LXM18H HWL 硬件抽象层、EtherCAT stack Sync0 入口、同步策略层以及 ADC/DSMIF 采样路径。分析范围覆盖：GPT 的实际用途、MTU3/4 三相 PWM、MTU6/MTU7 调度与采样触发、EtherCAT Sync0 相位同步、Sigma-Delta 电流/母线电压采样，以及 on-chip ADC 慢速母线/电源监测。出范围：硬件原理图级信号连线、FMEDA/认证判断、驱动源码修改。

使用的分析规则：

- Code Architecture Agent：分层结构、任务周期、模块依赖、代码证据锚定。
- MCU Datasheet Analyzer：datasheet 页码/章节证据、寄存器/触发配置解释、置信度与缺口显式列出。

---

## 2. Executive Summary

当前工程的核心同步模型不是“EtherCAT 直接触发三相 PWM 或 ADC”，而是：

1. **EtherCAT Sync0 提供外部时间基准**：RZ/T2M ESC 产生 `ESC_SYNC0` 事件，经 ELC 路由到 GPT8 capture，硬件锁存 Sync0 到达时刻。
2. **同步策略层做软 PLL / 周期微调**：同步策略读取 GPT8 捕获时间戳与 MTU6 当前计数，计算本地调度/PWM 相对 Sync0 的相位误差。
3. **MTU6/MTU7 与 MTU3/4 一起被微调**：`setIrqPeriodForSync()` 调整 62.5 us 调度 tick 与 Sigma-Delta 采样窗口；`setTripPhasePeriodForSync()` 调整三相 PWM 周期。
4. **Sigma-Delta 采样绑定到 MTU7**：MTU7 与 MTU6 同步，`TGIB7` 初始化 DSMIF decimation counter，`TGIC7` 捕获 U/W 相电流和 VBus 数据。
5. **on-chip ADC 是慢速模拟量链路**：ADC0/ADC1 由 MTU6 `TGIA6` 经 ELC 触发，用于 P5M、SMPS_VBUS、IGBT 温度等慢速状态量；高速控制侧主要看 DSMIF 的电流与 VBus。

关键结论：

- **GPT 不负责三相主 PWM**。三相互补 PWM 由 MTU3/MTU4 three-phase 单元生成。
- **GPT 在本工程有三个实际角色**：GPT8 做 EtherCAT Sync0 时间戳；GPT 生成 Sigma-Delta modulator master clock；GPT 生成 DAC 参考滤波 PWM。
- **Sigma-Delta 直接采样通道是 U 相、W 相、VBus**。仓库中未看到第三个独立相电流 DSMIF 结果；若算法需要三相电流，第三相需由 $i_u + i_v + i_w = 0$ 约束重构，或者继续核对物理通道命名。

---

## 3. Architecture Map

```mermaid
flowchart LR
    subgraph ECAT["EtherCAT / ESC 时间基准"]
        Master["EtherCAT Master DC"] --> Sync0["ESC Sync0"]
        Sync0 --> ELC0["ELC_EVENT_ESC_SYNC0"]
        ELC0 --> GPT8["GPT8 Capture A\nSync0 timestamp"]
    end

    subgraph SyncSW["同步策略软件"]
        GPT8 --> Ref["getSync0CapturedCounter()\ngetSync0FreeRunCounter()"]
        MTU6Cnt["MTU6.TCNT\ngetEcatSync0IsrCounter()"] --> Phase["Phase error / sync state"]
        Ref --> Phase
        Phase --> AdjIrq["setIrqPeriodForSync(period)"]
        Phase --> AdjPwm["setTripPhasePeriodForSync(period)"]
    end

    subgraph LocalTime["本地实时执行时间基准"]
        AdjIrq --> MTU6["MTU6 62.5us scheduler\nTGIA6"]
        AdjIrq --> MTU7["MTU7 Sigma-Delta trigger\nTGIB7/TGIC7"]
        AdjPwm --> MTU34["MTU3/MTU4 3-phase PWM"]
    end

    subgraph Sampling["采样链"]
        MTU6 --> ADC["ADC0/ADC1 ELC trigger\nslow analog scan"]
        MTU7 --> DSMIFInit["DSMIF decimation counter init"]
        MTU7 --> DSMIFCap["DSMIF current/VBus capture"]
        DSMIFInit --> DSMIF["DSMIF U/W current + VBus"]
        DSMIFCap --> DSMIF
    end

    MTU34 --> Power["3-phase inverter PWM"]
    DSMIF --> Ctrl["current loop / monitoring"]
    ADC --> Ctrl
```

---

## 4. Datasheet Evidence Map

| Datasheet area | Confirmed source pages / sections | Relevant mechanism | Confidence |
|---|---:|---|---|
| GPT chapter | p706-p851, especially p727-p738 | GPT registers: `GTCR`, `GTUDDTYC`, `GTIOR`, `GTBER`, `GTPR`; PWM-period semantics | datasheet-confirmed |
| GPT period behavior | p738, section 19.2.21 | `GTPR` is 32-bit cycle-setting register; sawtooth period = `GTPR + 1`, triangle-wave period = `GTPR x 2` | datasheet-confirmed |
| GPT/ELC event capability | p706-p709, p827-p828 area via TOC; FSP confirms ELC events | GPT compare/overflow/underflow events can interact with ELC | datasheet-confirmed + code-confirmed |
| EtherCAT ESC | p1287-p1307 | ESC supports distributed clocks; `ESC_SYNC0`, `ESC_SYNC1` appear as MCU events | datasheet-confirmed |
| ELC | p401-p410 TOC, p238/p373/p406 event listings | ELC routes peripheral events, including `ESC_SYNC0`, `TGIA6`, `TGIB7`, `TGIC7` | datasheet-confirmed + code-confirmed |
| DSMIF | p2106-p2136 | DSMIF supports capture trigger, decimation counter initialization trigger, PWM-timer input for current data capture | datasheet-confirmed |
| ADC12 | p2137-p2172, especially p2144 | ADC12 supports A/D conversion start trigger selection and ELC/timer-triggered conversion | datasheet-confirmed |

Datasheet extraction limitations:

- Some PDF table text has encoding artifacts and merged rows; exact packed reset literals should be verified manually if needed for register initialization.
- The current report uses page-level and section-level evidence for architecture, not a full register field audit.

---

## 5. Module Profile Cards

### 5.1 HWL PWM / Timing Module

| Field | Detail |
|---|---|
| Module | RZ/T2M PWM/timing HAL |
| Files | `LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c`, `LXM18H_IAR960/src/hwl_entry/hwl_PWM.h` |
| Baseline | Legacy HWL C HAL, source-level register/FSP wrapper configuration |
| Responsibilities | Three-phase PWM init/update; MTU6 scheduler; MTU7 DSMIF timing; GPT SDFM clock; GPT DAC filter; GPT8 Sync0 capture |
| Key init | `pwm_3phaseOut_init()`, `pwm_sched_init()`, `pwm_sdfm_clk_init()`, `pwm_DAC_filter_init()` |
| Sync hooks | `setTripPhasePeriodForSync()`, `setIrqPeriodForSync()`, `getEcatSync0IsrCounter()`, `captureEcatSync0Callback()` |
| ISR/shared state | `g_u32Sync0CapturedVal`, `g_bSync0EventFlag` are `static volatile` |
| Doxygen | Mostly complete for public APIs and critical hooks |

Evidence:

- Three-phase PWM init opens `R_MTU3_THREE_PHASE_Open()` and preloads U/V/W to 50% in [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L120-L135).
- MTU6/MTU7 scheduler and DSMIF timing are configured in [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L147-L161).
- Sync0 capture state is volatile in [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L102-L104).
- Sync0 capture callback stores `p_args->capture` in [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L674-L681).

### 5.2 Three-Phase PWM Hardware Instance

| Field | Detail |
|---|---|
| Module | MTU3/MTU4 three-phase PWM |
| Files | `LXM18H_IAR960/rzt_gen/hal_data.c`, `LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c` |
| Baseline | FSP-generated hardware config + HWL C wrapper |
| Peripheral | MTU3/MTU4 three-phase complementary PWM, not GPT |
| PWM mode | `MTU3_THREE_PHASE_PWM_MODE_3` |
| Buffering | `THREE_PHASE_BUFFER_MODE_SINGLE` |
| Period constants | 8 kHz: `0x30D4`; 16 kHz: `0x186A` |
| Duty update | U: `R_MTU3->TGRD`; V: `R_MTU4->TGRC`; W: `R_MTU4->TGRD` |

Evidence:

- Three-phase FSP config uses `MTU3_THREE_PHASE_PWM_MODE_3` and single buffer in [hal_data.c](../../../../LXM18H_IAR960/rzt_gen/hal_data.c#L3918-L3956).
- 8 kHz and 16 kHz period constants are defined in [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L53-L57).
- Duty update writes compare registers in [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L249-L258).
- Period sync writes MTU3 `TGRC` and common `TCBRA` in [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L603-L608).

### 5.3 EtherCAT Sync0 Capture Module

| Field | Detail |
|---|---|
| Module | EtherCAT Sync0 timestamp capture |
| Files | `LXM18H_IAR960/rzt_gen/elc_data.c`, `LXM18H_IAR960/rzt_gen/hal_data.c`, `hwl_PWM.c`, `ecatappl.c` |
| Baseline | ESC/FSP-generated event routing + legacy EtherCAT stack |
| Peripheral path | ESC Sync0 -> ELC -> GPT8 capture A -> callback |
| Timestamp source | GPT8 free-running 32-bit counter |
| Consumer | `hwlSyncStrategies.cpp` / `hwlSyncMotion.cpp` |
| Legacy compatibility | `Sync0_Isr()` still calls `captureSync0TimeStamp()`, but RZT2M implementation is no-op because hardware capture does the work |

Evidence:

- ELC links `ELC_PERIPHERAL_NONSAFTYGPT_A` to `ELC_EVENT_ESC_SYNC0` in [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L16).
- GPT8 capture instance is `CaptureEcatSync0`, channel `GPT_CHANNEL_UNIT1_1`, configured near [hal_data.c](../../../../LXM18H_IAR960/rzt_gen/hal_data.c#L1-L180).
- EtherCAT stack dispatches `Sync0_Isr()` on `SYNC0_EVENT` in [ecatappl.c](../../../../src/LXM16D_PLUS/fbus/EtherCAT/EtherCAT_slave_stack/ecatappl.c#L560-L610).
- Strategy layer consumes `getSync0EventFlag()` and `getSync0CapturedCounter()` in [hwlSyncStrategies.cpp](../../../../src/LXM16D_PLUS/core/HWL/FUNC/hwlSyncStrategies.cpp#L603-L607).

### 5.4 Sigma-Delta / DSMIF Module

| Field | Detail |
|---|---|
| Module | DSMIF current/VBus acquisition |
| Files | `LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c`, `LXM18H_IAR960/rzt_gen/hal_data.c`, `LXM18H_IAR960/rzt_gen/elc_data.c` |
| Baseline | FSP-generated DSMIF config + HWL C wrapper |
| Direct read channels | `SDFM_IU`, `SDFM_IW`, `SDFM_VBUS` |
| DSMIF clock | Slave clock, divider setting `4`, negative-edge capture in HWL |
| Capture trigger | `DSMIF_CAPTURE_TRIGGER_0` |
| Decimation init trigger | `DSMIF_COUNTER_INIT_TRIGGER_0` |
| ELC route | `TGIB7` -> DSMIF counter init; `TGIC7` -> DSMIF capture |

Evidence:

- DSMIF reads map U/W/VBus to `sigmaDeltaCurrent` and `sigmaDeltaVBus` registers in [hwl_ADC.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c#L138-L151).
- DSMIF init configures clock divider, clock direction, edge, and shifts in [hwl_ADC.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c#L175-L205).
- DSMIF generated config selects capture trigger 0 and counter init trigger 0 for VBus and current in [hal_data.c](../../../../LXM18H_IAR960/rzt_gen/hal_data.c#L2205-L2207) and [hal_data.c](../../../../LXM18H_IAR960/rzt_gen/hal_data.c#L2564-L2566).
- ELC routes `TGIC7` and `TGIB7` to DSMIF0/DSMIF1 in [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L26-L41).

### 5.5 ADC12 Slow Analog Module

| Field | Detail |
|---|---|
| Module | On-chip ADC0/ADC1 slow analog acquisition |
| Files | `LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c`, `LXM18H_IAR960/rzt_gen/elc_data.c` |
| Baseline | FSP ADC config + HWL C wrapper |
| Trigger | MTU6 `TGIA6` via ELC |
| Reads | P5M, SMPS_VBUS, IGBT temperature, analog inputs, etc. |
| Role | Supply/temperature/slow monitoring, not the main high-speed phase-current path |

Evidence:

- ADC trigger setup calls `R_MTU3_AdcTriggerSet()` and enables `ADCSR_b.TRGE` in [hwl_ADC.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c#L50-L60).
- ELC routes `TGIA6` to ADC0_A and ADC1_A in [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L24-L58).
- `ADC_SMPS_VBUS1` is read from ADC0 register `ADDR[5]` in [hwl_ADC.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c#L74-L92).
- Upper HWL ADC collection writes `uAdcRaw.SMPS_VBUS` and DSMIF `uAdcRaw.uiVDC` separately in [hwladc_C31x.cpp](../../../../src/LXM16D_PLUS/core/HWL/ADC/hwladc_C31x.cpp#L107-L113).

---

## 6. GPT Principles and Repository Configuration

### 6.1 Datasheet GPT model

RZ/T2M GPT is a general PWM timer with 32-bit counters and flexible ELC interaction. From the GPT chapter:

- `GTCR` selects count start, mode, prescaler and switch mode.
- `GTUDDTYC` selects count direction and 0%/100% duty behavior timing.
- `GTIOR` selects GTIOC pin output behavior.
- `GTBER` controls buffer operation.
- `GTPR` sets the maximum count / period.

For period calculation:

- Sawtooth mode: period is `GTPR + 1`.
- Triangle-wave mode: period is `GTPR x 2`.

These facts matter because a GPT-generated waveform is configured by `GTCR` mode/clock, `GTPR` period, compare registers, and `GTIOR` output behavior. In the LXM18H code, however, the **main three-phase inverter PWM is not implemented with GPT**, but with MTU3/MTU4 three-phase hardware.

### 6.2 GPT roles in this firmware

| GPT role | Code object | Purpose | Evidence |
|---|---|---|---|
| Sync0 timestamp | `CaptureEcatSync0` / GPT8 | Free-running counter capture on EtherCAT Sync0 edge | [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L660-L716), [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L16) |
| Sigma-Delta master clock | `sigmaDeltaClock` | Generate modulator clock / SDFM clock output | [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L169-L183), [hal_data.c](../../../../LXM18H_IAR960/rzt_gen/hal_data.c#L3155-L3325) |
| DAC reference filter PWM | `dacTimer` | Generate 100 kHz-ish PWM filter for DAC reference | [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L186-L199), [hal_data.c](../../../../LXM18H_IAR960/rzt_gen/hal_data.c#L2982-L3155) |

Important distinction:

- Datasheet GPT can generate PWM.
- This project uses GPT only for **auxiliary timing/PWM/capture roles**.
- The motor power stage uses **MTU3/MTU4 three-phase PWM**, because MTU has the dedicated complementary three-phase/dead-time features used by this port.

---

## 7. Three-Phase PWM Principles and Configuration

### 7.1 Hardware choice

The motor three-phase output path is:

```text
Control loop duty command
  -> Update_PWM_tripPhase()
  -> MTU3/MTU4 compare registers
  -> MTU3 three-phase complementary mode
  -> POE3 / trip-zone protection
  -> inverter gates
```

Code evidence:

- `pwm_3phaseOut_init()` opens MTU3 three-phase driver and POE3, preloads 50% duty, resets counters, disables outputs.
- `Update_PWM_tripPhase()` maps IQ24 U/V/W duty commands to period-scaled compare values.
- `pwm_enaState_run()` enables dead-band first and then enables all 6 outputs to avoid through-conduction.

### 7.2 Period and carrier frequency

Constants:

```text
TRIPPHASE_MTU34_8K_PERIOD  = 0x30D4  = 12500 ticks
TRIPPHASE_MTU34_16K_PERIOD = 0x186A  = 6250 ticks
MTU clock tick             = 5 ns at 200 MHz
```

Therefore:

- 12500 ticks x 5 ns = 62.5 us -> 16 kHz edge-period equivalent, but in the project naming this is tied to the 8 kHz/16 kHz carrier handling of the MTU three-phase mode and task scheduling.
- The code uses the same base period value for MTU6 scheduler and MTU3/4 trip phase when phase-locking with EtherCAT.

The naming and carrier interpretation should be reviewed together with MTU three-phase mode 3 timing semantics; the code comments state 8 kHz / 16 kHz carrier and use `0x30D4` / `0x186A` period constants.

### 7.3 Sync-period update

When synchronization decides a new period is needed:

```text
hwlSyncMotion.cpp
  setIrqPeriodForSync(uiTemp)
  setTripPhasePeriodForSync(uiTemp)
```

`setTripPhasePeriodForSync()` updates:

```text
R_MTU3->TGRC = periodCount + deadband
TripPhase_ctrl.p_reg_com->TCBRA = periodCount
```

This keeps phase-U period and V/W common period aligned while preserving dead-band compensation.

---

## 8. EtherCAT Sync0 Synchronization Mechanism

### 8.1 Datasheet model

The RZ/T2M ESC supports EtherCAT slave functions and distributed clocks. `ESC_SYNC0` and `ESC_SYNC1` appear as MCU interrupt/event sources. The ELC can route events between peripherals.

### 8.2 Firmware implementation

The firmware maps Sync0 as follows:

```text
ESC distributed clock Sync0
  -> ELC_EVENT_ESC_SYNC0
  -> ELC_PERIPHERAL_NONSAFTYGPT_A
  -> GPT8 capture A
  -> captureEcatSync0Callback()
  -> g_u32Sync0CapturedVal + g_bSync0EventFlag
  -> hwlSyncStrategies.cpp state machine
  -> FillSyncMotionDss(timestamp)
  -> hwlSyncMotion.cpp period adjustment
```

This design avoids using Sync0 as an immediate hard reset of PWM or ISR timers. Instead it timestamps Sync0 and lets the sync strategy adjust the local period gradually.

### 8.3 Why timestamp + period trim is preferable

For a servo drive, directly restarting PWM/ADC timers on every Sync0 edge can introduce:

- PWM period discontinuities.
- ADC/DSMIF sample point jumps.
- Current-loop jitter.
- Potential inverter output distortion.

The existing design has a better separation:

| Layer | Job |
|---|---|
| Sync0 / GPT8 | Measure external time reference accurately |
| Sync strategy | Compute phase/frequency error |
| MTU6/MTU7 | Move ISR and sampling window together |
| MTU3/MTU4 | Move PWM period together with control execution |

This is effectively a local timing PLL around the EtherCAT DC reference.

---

## 9. Sigma-Delta Current and VBus Synchronization

### 9.1 Datasheet DSMIF configuration model

RZ/T2M DSMIF supports:

- Sigma-delta modulator interface channels.
- Decimation filter configuration.
- Current-data capture triggers.
- Decimation counter initialization triggers.
- PWM-timer-originated capture timing for motor-current measurement.

The important configuration pattern is:

```text
PWM/timer event A -> reset/initialize DSMIF decimation counter
PWM/timer event B -> capture filtered current value
```

This allows current/VBus samples to be taken at a deterministic phase relative to PWM and control ISR.

### 9.2 Firmware DSMIF trigger chain

The repository configures:

```text
MTU7.TGRB -> TGIB7 -> ELC -> DSMIF*_CDCNT0 -> decimation counter init
MTU7.TGRC -> TGIC7 -> ELC -> DSMIF*_CAP0   -> current/VBus capture
```

Constants:

```text
HOS_MTU67_PERIOD     = 0x30D4 = 12500 ticks
SDFM_CLK_SAMPLE_TIME = 1920 ticks
SDFM_CLK_TRIG_TIME   = HOS_MTU67_PERIOD - SDFM_CLK_SAMPLE_TIME = 10580 ticks
Tick                 = 5 ns at 200 MHz
Sample delay         = 1920 x 5 ns = 9.6 us
```

Timing inside each 62.5 us period:

```text
TCNT = 0                          period start / MTU6 ISR region
...
TCNT = period - 1920 = 10580      TGIB7: DSMIF decimation counter init
TCNT = 1920 relation / TGIC7      DSMIF capture point configured by MTU7 TGRC
TCNT = 12500                      next period boundary
```

The code comment states: “Counter-init trigger 9.6 us before the 62.5 us ISR; capture 9.6 us after.” The generated ELC confirms `TGIB7` and `TGIC7` routes.

### 9.3 Current and VBus data path

Direct DSMIF reads:

```text
SDFM_IU   -> sigmaDeltaCurrent_ctrl.p_reg->CH[1].DSCDR
SDFM_IW   -> sigmaDeltaCurrent_ctrl.p_reg->CH[2].DSCDR
SDFM_VBUS -> sigmaDeltaVBus_ctrl.p_reg->CH[0].DSCDR
```

Upper HWL mapping:

```text
uAdcRaw.uiVDC   = getSdfmResult(SDFM_VBUS)
uAdcRaw.Mot_iu1 = getSdfmResult(SDFM_IU)
uAdcRaw.Mot_iv1 = getSdfmResult(SDFM_IW)
```

Naming caution:

- The low-level channel says `SDFM_IW`.
- The upper variable name says `Mot_iv1`.
- This is likely a legacy naming adaptation and must be confirmed against board wiring/calibration before treating it as physical V phase.

### 9.4 Three-phase current reconstruction

The direct DSMIF evidence shows two phase-current channels and one VBus channel. For a balanced three-phase motor without neutral wire, firmware can reconstruct the third phase by:

$$
i_u + i_v + i_w = 0
$$

If direct channels are U and W, then:

$$
i_v = -(i_u + i_w)
$$

This reconstruction is valid only if the two measured phase channels are correctly identified and calibrated. The current naming mismatch should be resolved before using this as safety or calibration evidence.

---

## 10. ADC12 Slow Analog Synchronization

ADC12 is used differently from DSMIF.

### 10.1 Trigger path

```text
MTU6.TGIA6
  -> ELC_EVENT_TGIA6
  -> ADC0_A / ADC1_A
  -> ADC group scan
```

Code evidence:

- `adc_init()` calls `R_MTU3_AdcTriggerSet(&hosTimer62us_ctrl, GPT_ADC_COMPARE_MATCH_ADC_A, 6250)`.
- ADC0/ADC1 scan groups are opened and `TRGE` is set.
- ELC links ADC0_A and ADC1_A to `TGIA6`.

Note: `setIrqCompCountForSyncADC()` is intentionally a no-op on RZ/T2M because ADC trigger timing moves with the MTU6 ELC event.

### 10.2 Slow VBus vs fast VBus

| Signal | Source | Trigger | Role |
|---|---|---|---|
| `uAdcRaw.uiVDC` | DSMIF `SDFM_VBUS` | MTU7/DSMIF capture | Fast VBus feedback/protection candidate |
| `uAdcRaw.SMPS_VBUS` | ADC0 `ADDR[5]`, `ADC_SMPS_VBUS1` | MTU6 `TGIA6` via ELC | Slow supply/state monitoring |

This split is architecturally reasonable: DSMIF handles the synchronous fast data path, while ADC12 handles lower-rate analog supervision.

---

## 11. Startup / Initialization Order

The initialization sequence in `basMain.cpp` is important because ELC-triggered ADC/DSMIF depends on timers being opened first.

Observed order:

1. SPI/external ADC support init.
2. PTO init.
3. Brake PWM init.
4. Three-phase PWM init and disabled-safe state.
5. MTU6/MTU7 scheduler init.
6. Brake resistor disconnected.
7. GPT SDFM master clock init.
8. DSMIF Sigma-Delta init.
9. ADC init.
10. DAC reference filter PWM init.
11. PWM protection config.

Evidence: [basMain.cpp](../../../../src/LXM16D_PLUS/core/BAS/basMain.cpp#L112-L150).

This order satisfies the local dependency chain:

```text
MTU6/MTU7 available before ADC/DSMIF trigger use
SDFM clock available before DSMIF data is expected
PWM outputs stay disabled until explicit run state
```

ELC open is handled through `xbar_init()` in [hwl_CPU.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_CPU.c#L145-L162), using generated `g_elc_cfg` from [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L1-L58).

---

## 12. End-to-End Timing Narrative

### 12.1 EtherCAT phase lock

1. EtherCAT master emits distributed-clock Sync0.
2. RZ/T2M ESC produces `ESC_SYNC0` event.
3. ELC routes `ESC_SYNC0` to GPT8 capture.
4. GPT8 hardware captures its free-running counter value.
5. `captureEcatSync0Callback()` stores the timestamp and sets a volatile flag.
6. `hwlSyncStrategies.cpp` sees the flag, reads timestamp, calls `FillSyncMotionDss()`.
7. Sync motion computes phase correction and eventually writes a new period via `setIrqPeriodForSync()` and `setTripPhasePeriodForSync()`.
8. MTU6/7 scheduler/sampling and MTU3/4 PWM move together.

### 12.2 PWM + sampling alignment

1. MTU3/4 generate complementary center-aligned three-phase PWM.
2. MTU6 drives 62.5 us host scheduler and ADC trigger event.
3. MTU7 is synchronized with MTU6 by `TSYRB`.
4. MTU7 `TGIB7` initializes DSMIF decimation counter.
5. MTU7 `TGIC7` captures DSMIF current/VBus values.
6. Control code reads latest DSMIF results in the HWL ADC layer.

### 12.3 Why MTU6/MTU7 are updated together

`setIrqPeriodForSync()` updates:

```text
R_MTU6->TGRC = periodCount         // buffered MTU6 period update
R_MTU7->TGRA = periodCount         // direct MTU7 period update
R_MTU7->TGRB = periodCount - 1920  // keep init event 9.6 us before boundary
R_MTU7->TGRC = 1920                // keep capture window constant
```

This preserves an absolute 9.6 us sampling relationship while allowing the whole scheduler period to stretch/shrink for EtherCAT phase lock.

---

## 13. Dependency / Coupling Matrix

| Producer / owner | Consumer | Coupling type | Evidence |
|---|---|---|---|
| EtherCAT ESC | ELC | Hardware event `ESC_SYNC0` | [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L16) |
| ELC | GPT8 capture | Hardware routed capture event | [hal_data.c](../../../../LXM18H_IAR960/rzt_gen/hal_data.c#L1-L180) |
| GPT8 capture callback | Sync strategy | Volatile timestamp + flag API | [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L674-L731) |
| Sync strategy | Sync motion DSS | Calls `FillSyncMotionDss()` on new Sync0 capture | [hwlSyncStrategies.cpp](../../../../src/LXM16D_PLUS/core/HWL/FUNC/hwlSyncStrategies.cpp#L603-L607) |
| Sync motion | HWL PWM/timing | Calls `setIrqPeriodForSync()` and `setTripPhasePeriodForSync()` | [hwlSyncMotion.cpp](../../../../src/LXM16D_PLUS/core/HWL/FUNC/hwlSyncMotion.cpp#L316-L317) |
| MTU6 | ADC0/ADC1 | ELC `TGIA6` trigger | [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L24-L58) |
| MTU7 | DSMIF0/DSMIF1 | ELC `TGIB7` / `TGIC7` trigger | [elc_data.c](../../../../LXM18H_IAR960/rzt_gen/elc_data.c#L26-L41) |
| DSMIF | HWL ADC raw values | `getSdfmResult()` | [hwl_ADC.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c#L138-L151) |
| HWL ADC raw values | LXM16D ADC abstraction | `uAdcRaw.*` assignment | [hwladc_C31x.cpp](../../../../src/LXM16D_PLUS/core/HWL/ADC/hwladc_C31x.cpp#L107-L113) |
| MTU3/4 PWM | Inverter bridge | Compare-register duty update | [hwl_PWM.c](../../../../LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c#L249-L258) |

---

## 14. Signal Provenance Table

| Signal | Written by | Read by / consumed by | Type / timing | Qualification / note |
|---|---|---|---|---|
| Sync0 timestamp | GPT8 capture hardware -> `captureEcatSync0Callback()` | `hwlSyncStrategies.cpp` | 32-bit GPT counter | `g_u32Sync0CapturedVal` is `static volatile` |
| Sync0 event flag | `captureEcatSync0Callback()` | sync state machine | Boolean cross-ISR flag | `g_bSync0EventFlag` is `static volatile` |
| MTU6 local phase counter | MTU6 hardware | `getEcatSync0IsrCounter()` / sync strategy | 16-bit timer counter | Read inside interrupt-disabled critical section in `getReferences()` |
| Three-phase duty U/V/W | Current/control caller -> `Update_PWM_tripPhase()` | MTU3/MTU4 compare registers | IQ24 -> 16-bit compare | 64-bit intermediate multiplication avoids overflow |
| Fast VBus | DSMIF VBus channel | `uAdcRaw.uiVDC` | signed 16-bit after offset removal | Synchronized by MTU7/ELC DSMIF capture |
| Fast phase currents | DSMIF current channels CH1/CH2 | `uAdcRaw.Mot_iu1`, `uAdcRaw.Mot_iv1` | signed 16-bit after offset removal | Low-level enum says U/W; upper variable naming should be audited |
| Slow SMPS VBus | ADC0 `ADDR[5]` | `uAdcRaw.SMPS_VBUS` | 12-bit ADC raw | Triggered by MTU6 `TGIA6` via ELC |

---

## 15. Configuration Checklist from Datasheet to Code

| Datasheet configuration concept | Code implementation | Status |
|---|---|---|
| Select timer mode / period for PWM | MTU3 three-phase config uses `MTU3_THREE_PHASE_PWM_MODE_3`; period in `TCDRA/TCBRA` | Implemented |
| Use GPT `GTPR` period for GPT-generated PWM | GPT used for SDFM clock and DAC PWM, not motor three-phase PWM | Implemented for auxiliary GPT roles |
| Route peripheral events through ELC | `g_elc_cfg` links `ESC_SYNC0`, `TGIA6`, `TGIB7`, `TGIC7` | Implemented |
| Capture EtherCAT Sync0 with timer hardware | ELC -> GPT8 capture A -> callback timestamp | Implemented |
| Trigger ADC from timer event | `ADC0_A`/`ADC1_A` linked to `TGIA6`; `TRGE=1` | Implemented |
| Initialize DSMIF decimation counter from PWM/timer event | DSMIF CDCNT0 linked to `TGIB7` | Implemented |
| Capture DSMIF current data from PWM/timer event | DSMIF CAP0 linked to `TGIC7` | Implemented |
| Keep PWM period and ISR period aligned during sync | Sync code calls both MTU6/7 and MTU3/4 period update functions | Implemented |

---

## 16. Findings / Risks / Follow-up Checks

| # | Area | Finding | Severity | Recommended follow-up |
|---|---|---|---|---|
| 1 | Timebase documentation | GPT8 comments conflict in wording: one comment path says 200 MHz ticks; earlier architecture note mentioned 100 MHz/PCLKM. The actual `source_div` and GPT clock should be confirmed from clock tree/FSP settings. | SHOULD-fix | Measure or derive GPT8 tick from clock config; update comments if needed. |
| 2 | Current channel naming | Low-level `SDFM_IW` is assigned to upper `Mot_iv1`, which can obscure physical phase mapping. | SHOULD-fix | Trace board pin -> DSMIF channel -> calibration parameter -> motor phase naming. |
| 3 | ADC compare API note | `adc_init()` calls `R_MTU3_AdcTriggerSet(..., 6250)` but ELC config triggers ADC from `TGIA6`; `setIrqCompCountForSyncADC()` is no-op. | Advisory | Confirm whether the compare value affects actual AD trigger path or is redundant under current ELC route. |
| 4 | DSMIF timing observability | The designed 9.6 us DSMIF init/capture relationship is code-confirmed but should be oscilloscope-confirmed for final timing signoff. | SHOULD-fix | Instrument Sync0, MTU6 ISR GPIO, MTU7 event/debug pin if possible, PWM center point. |
| 5 | Datasheet reset literals | GPT register reset rows extracted from PDF were bit-string based, not clean packed hex. | Advisory | If GPT init register audit is needed, manually verify packed reset values from native PDF table. |

---

## 17. Suggested Bench Validation Signals

Recommended oscilloscope/logic analyzer probes:

| Probe | Purpose |
|---|---|
| EtherCAT Sync0 output / ESC Sync0 internal routed debug if available | External reference edge |
| MTU6 ISR GPIO toggle at `hosTimer62usCallback()` entry | Local scheduler phase |
| MTU7 TGIB7/TGIC7 debug output or equivalent GPIO strobes | DSMIF init/capture phase |
| One PWM phase center / compare output | PWM carrier relation to sampling |
| DSMIF capture-ready or sampled-data latch observation | Confirms sampled data is from intended window |

Expected relationship:

```text
Sync0 edge -> captured by GPT8
Sync strategy -> period trims MTU6/7 and MTU3/4
MTU7 TGIB7 -> DSMIF decimation init
MTU7 TGIC7 -> DSMIF capture
MTU3/4 PWM remains phase-related to MTU6/7 after trimming
```

---

## 18. Architecture Map for Downstream Agents

```yaml
TopDomain: RZT2M timing and sampling synchronization
Baseline: legacy HWL C HAL + FSP generated config + LXM16D_PLUS legacy sync strategy

Modules:
  - name: EtherCAT Sync0 capture
    category: fieldbus-time-reference
    source_files:
      - src/LXM16D_PLUS/fbus/EtherCAT/EtherCAT_slave_stack/ecatappl.c
      - LXM18H_IAR960/rzt_gen/elc_data.c
      - LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c
    hardware_path: ESC_SYNC0 -> ELC -> GPT8 Capture A
    consumers:
      - CSyncFBHWsig::doProcessStateMachine
      - FillSyncMotionDss

  - name: Sync motion period adjustment
    category: soft-pll-period-trim
    source_files:
      - src/LXM16D_PLUS/core/HWL/FUNC/hwlSyncStrategies.cpp
      - src/LXM16D_PLUS/core/HWL/FUNC/hwlSyncMotion.cpp
    outputs:
      - setIrqPeriodForSync(period)
      - setTripPhasePeriodForSync(period)

  - name: Three-phase PWM
    category: motor-power-stage-timing
    peripheral: MTU3/MTU4 three-phase PWM
    source_files:
      - LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_PWM.c
      - LXM18H_IAR960/rzt_gen/hal_data.c
    period_sources:
      - TRIPPHASE_MTU34_8K_PERIOD
      - TRIPPHASE_MTU34_16K_PERIOD
    duty_registers:
      U: R_MTU3->TGRD
      V: R_MTU4->TGRC
      W: R_MTU4->TGRD

  - name: Sigma-Delta sampling
    category: fast-feedback-acquisition
    peripheral: DSMIF0/DSMIF1
    source_files:
      - LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c
      - LXM18H_IAR960/rzt_gen/hal_data.c
      - LXM18H_IAR960/rzt_gen/elc_data.c
    trigger_path:
      init: MTU7.TGIB7 -> ELC -> DSMIF*_CDCNT0
      capture: MTU7.TGIC7 -> ELC -> DSMIF*_CAP0
    channels:
      - SDFM_IU
      - SDFM_IW
      - SDFM_VBUS

  - name: ADC12 slow analog sampling
    category: slow-monitoring-acquisition
    peripheral: ADC0/ADC1
    source_files:
      - LXM18H_IAR960/src/hwl_entry/src_rzt2m/hwl_ADC.c
      - LXM18H_IAR960/rzt_gen/elc_data.c
    trigger_path: MTU6.TGIA6 -> ELC -> ADC0_A/ADC1_A
    channels:
      - ADC_SMPS_VBUS1
      - ADC_P5M_DET
      - ADC_IGBT_TEMP_1
```

---

## 19. Final Interpretation

The implementation is architecturally coherent: EtherCAT Sync0 is treated as an external timing reference, not a hard real-time reset source. GPT8 captures Sync0 deterministically; sync software computes the phase relationship; MTU6/MTU7 and MTU3/4 are adjusted together so the scheduler, three-phase PWM, and Sigma-Delta sampling remain phase-related. DSMIF capture is deliberately placed relative to MTU7 timing, while ADC12 is used for slower analog supervision. This separation is appropriate for a servo drive because it protects current-loop determinism from fieldbus edge jitter while still allowing distributed-clock synchronization.