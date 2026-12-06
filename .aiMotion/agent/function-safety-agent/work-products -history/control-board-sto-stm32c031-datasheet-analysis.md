# MCU Datasheet Analysis — STM32C031x4/x6 / STO Diagnostic Suitability

> Produced by the `mcu-datasheet-analyzer` skill for the function-safety-agent.
> Evidence-extraction layer only. No driver code, no circuit conclusions, no
> SIL/PL/DC/PFH compliance verdict. A human safety engineer owns the final decision.

Date: 2026-07-17

## 1. Scope & Sources

- **MCU / manual**: STM32C031x4/x6 **Datasheet — preliminary data**, doc **DS13867 Rev 1**,
  March 2022 (`.aiMotion/reference_base/MCU/STM32C031.pdf`, 107 pages).
- **Topic**: MCU-level resources and functional-safety features relevant to the
  control-board **STO diagnostic / monitoring MCU** role defined in
  [control-board-sto-diagnostic-detail-design-stm32c031.md](control-board-sto-diagnostic-detail-design-stm32c031.md)
  (GPIO/ADC/UART budget, watchdogs, safe-state-on-fault mechanisms, supply supervision).
- **Pages reviewed**: 1, 2–6 (ToC), 9, 11–16, 18–22, 24, 30–38 (pinout/AF), 44, 77, 78.
- **Source limitations**:
  - This is a **datasheet**, not the reference manual. It gives device-level feature
    descriptions, electrical characteristics, pinout and alternate-function maps — but
    **no register maps, bit fields, offsets, or reset values**. Register-level evidence
    is `missing evidence` here and must be taken from the STM32C0 reference manual
    (RM0490) — not in scope of this file.
  - Document is marked **"ST RESTRICTED – SUBJECT TO NON-DISCLOSURE AGREEMENT – DO NOT
    COPY"** and **"preliminary data … subject to change without notice"**. Values may
    change in a later revision; treat as preliminary for a safety case.
  - Power-supply overview (Figure 2, p14) and package drawings are figures; only text/table
    facts were extracted, tagged `figure-read` where a diagram was the source.

## 2. Structured Evidence

### 2.1 Device feature / resource budget (Table 2, p9)

```json
{
  "type": "electrical",
  "parameter": "Device features & peripheral counts (STM32C031x4/x6)",
  "symbol": "Table 2",
  "min": "",
  "typ": "",
  "max": "",
  "unit": "",
  "conditions": "Flash 16/32 KB; SRAM 12 KB with parity; Max CPU 48 MHz; Vdd 2.0-3.6 V; TIM1 advanced-control 1x(16-bit); GP timers 4x(16-bit); watchdogs 2 (IWDG+WWDG); SysTick 1; USART 2; SPI/I2S 1; I2C 1; 12-bit ADC channels (ext+int) 13+2 / 15+2 / 16+2 / 19+2; GPIOs 18 / 26 / 30 / 45; wakeup pins 4/5; pins 20/28/32/48",
  "source_page": 9,
  "source_table": "Table 2",
  "confidence": "table-extracted"
}
```

### 2.2 Functional-safety features

```json
[
  {
    "type": "safety_feature",
    "feature": "SRAM hardware parity",
    "description": "12 Kbytes embedded SRAM with hardware parity check; detects memory data errors, 'contributes to increasing functional safety of applications' (p12). A RAM parity error is a hardware interconnect source that triggers TIM1/16/17 timer break (Table 4, p16).",
    "config_registers": ["missing evidence (see RM0490 SYSCFG/parity)"],
    "diagnostic_action": "detect SRAM data error; route as timer-break source to force PWM outputs to safe state",
    "sil3_relevance": "supports redundancy/error-detection expectation, copilot-instructions §4",
    "source_page": 12,
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "safety_feature",
    "feature": "Fault-to-timer-break interconnect",
    "description": "Table 4 'Interconnect of peripherals': RAM (parity error) -> TIM1,16,17 Timer break (Run/Sleep = Y); CPU (hard fault) -> TIM1,16,17 Timer break (Run = Y); CSS -> Timer break. Hardware path forces the advanced-control PWM into its programmed safe (inactive) state on internal fault without CPU intervention.",
    "config_registers": ["missing evidence (TIMx BDTR/AF, SYSCFG lock) - see RM0490"],
    "diagnostic_action": "on RAM parity / CPU hard fault / clock failure, hardware forces TIM1 outputs to safe level",
    "sil3_relevance": "deterministic hardware safe-state entry, copilot-instructions §4",
    "source_page": 16,
    "source_table": "Table 4",
    "confidence": "table-extracted"
  },
  {
    "type": "safety_feature",
    "feature": "TIM1 advanced-control timer break inputs (BKIN / BKIN2)",
    "description": "TIM1 has complementary PWM with dead-time and break inputs. TIM1_BKIN and TIM1_BKIN2 alternate functions are mapped on several pins (e.g. PC13, PA6, PC14, PB12, PA11); TIM16_BKIN / TIM17_BKIN also present. In debug mode PWM outputs can be disabled to turn off power switches. Break input forces PWM outputs to a safe level in hardware.",
    "config_registers": ["missing evidence (TIM1_BDTR: MOE/BKE/BKP/AOE) - see RM0490"],
    "diagnostic_action": "external or internal break event forces PWM safe state; candidate for hardware-assisted STO/torque-off gating",
    "sil3_relevance": "hardware safe-state actuator, copilot-instructions §4",
    "source_page": 30,
    "source_table": "Table 12 / Table 13-18 (AF maps, p30, p36-38)",
    "confidence": "table-extracted"
  },
  {
    "type": "safety_feature",
    "feature": "Independent watchdog (IWDG)",
    "description": "8-bit prescaler + 12-bit downcounter with user-defined refresh WINDOW. Clocked from independent 32 kHz LSI RC, independent of main clock; runs in Stop and Standby; hardware- or software-enabled via option bytes; IWDG reset event also wakes device from Standby.",
    "config_registers": ["IWDG_KR", "IWDG_PR", "IWDG_RLR", "IWDG_WINR (names per RM0490 - not in datasheet)"],
    "diagnostic_action": "reset device on timeout OR on window violation (refresh too early)",
    "sil3_relevance": "windowed watchdog per copilot-instructions §4 (min/max execution window)",
    "source_page": 22,
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "safety_feature",
    "feature": "System window watchdog (WWDG)",
    "description": "7-bit downcounter window watchdog clocked by system clock, with early-warning interrupt capability; resets device on window violation.",
    "config_registers": ["WWDG_CR", "WWDG_CFR (per RM0490 - not in datasheet)"],
    "diagnostic_action": "reset on early/late refresh; early-warning IRQ before reset",
    "sil3_relevance": "second, system-clock-domain watchdog complementing IWDG (diverse timing base)",
    "source_page": 22,
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "safety_feature",
    "feature": "Clock robustness / safe clock switching / CSS",
    "description": "Clock controller provides 'safe clock switching' on the fly and clock robustness. Clock Security System (CSS) failure is a break source (Table 4). CSS on LSE can wake from Standby on LSE failure (p15).",
    "config_registers": ["RCC_CR (CSSON), RCC_CIFR (per RM0490 - not in datasheet)"],
    "diagnostic_action": "detect main/LSE clock failure; drive NMI / timer break",
    "sil3_relevance": "clock monitor, copilot-instructions §4",
    "source_page": 16,
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "safety_feature",
    "feature": "Power supply supervisor (POR / PDR / BOR)",
    "description": "Integrated POR/PDR active in all modes except Shutdown; keeps device in reset below Vpor/pdr without external reset circuit. Brownout reset (BOR) is option-byte configurable with four rising and four falling Vdd thresholds.",
    "config_registers": ["Option bytes (BOR level) - values not fully tabulated in datasheet"],
    "diagnostic_action": "hold reset / reset on supply undervoltage",
    "sil3_relevance": "supply monitoring supporting safe-state on power fault",
    "source_page": 14,
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "safety_feature",
    "feature": "CRC calculation unit",
    "description": "Configurable polynomial/size CRC unit; used to verify Flash memory integrity at runtime by comparing a computed signature against a link-time reference (cited against EN/IEC 60335-1).",
    "config_registers": ["CRC_DR, CRC_CR, CRC_INIT, CRC_POL (per RM0490 - not in datasheet)"],
    "diagnostic_action": "runtime Flash/data integrity signature check",
    "sil3_relevance": "program-memory integrity self-test evidence",
    "source_page": 13,
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "safety_feature",
    "feature": "Memory protection unit (MPU)",
    "description": "Cortex-M0+ MPU manages CPU memory accesses to prevent one task corrupting another's memory/resources; optional, RTOS-managed.",
    "config_registers": ["ARMv6-M MPU registers (core, not in this datasheet)"],
    "diagnostic_action": "trap illegal memory access (feeds CPU hard fault -> timer break)",
    "sil3_relevance": "freedom-from-interference support for safety partition",
    "source_page": 11,
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "safety_feature",
    "feature": "ADC analog watchdog",
    "description": "12-bit ADC with analog watchdog that monitors converted voltage of one/some/all scanned channels against programmed thresholds and generates an interrupt on out-of-range. Independent ADC clock (up to 2.5 MSps).",
    "config_registers": ["ADC_TR/AWDx (per RM0490 - not in datasheet)"],
    "diagnostic_action": "IRQ when a monitored rail/analog input leaves window",
    "sil3_relevance": "supports supply-rail plausibility monitoring for STO diagnostic",
    "source_page": 20,
    "confidence": "datasheet-confirmed"
  }
]
```

### 2.3 Interrupt controller (p19)

```json
{
  "type": "interrupt",
  "vector_number": -1,
  "name": "NVIC (STM32C0 Cortex-M0+)",
  "source_peripheral": "NVIC",
  "priority": "4 priority levels",
  "trigger": "NMI + 32 maskable interrupt lines + 10 Cortex-M0+ exceptions",
  "group": "EXTI can capture pulses shorter than the internal clock period; every event latched even in Stop mode",
  "source_page": 19,
  "source_table": "Section 3.13.1 / 3.13.2",
  "confidence": "datasheet-confirmed"
}
```

### 2.4 Key electrical limits

```json
[
  {
    "type": "electrical",
    "parameter": "Operating (ambient) temperature",
    "symbol": "TA",
    "min": "-40",
    "typ": "",
    "max": "85 / 105 / 125 (suffix 6 / 7 / 3)",
    "unit": "°C",
    "conditions": "Junction max -40 to 105 / 125 / 130 °C by suffix",
    "source_page": 44,
    "source_table": "Table 24",
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "electrical",
    "parameter": "Standard operating voltage",
    "symbol": "VDD",
    "min": "2.0",
    "typ": "",
    "max": "3.6",
    "unit": "V",
    "conditions": "VDD=VDDA=VDDIO1 (single external supply)",
    "source_page": 44,
    "source_table": "Table 24",
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "electrical",
    "parameter": "Power-on reset threshold",
    "symbol": "VPOR",
    "min": "1.9",
    "typ": "1.94",
    "max": "1.98",
    "unit": "V",
    "conditions": "POR temporization tRSTTEMPO typ 270 / max 500 µs",
    "source_page": 44,
    "source_table": "Table 26",
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "electrical",
    "parameter": "Power-down reset threshold",
    "symbol": "VPDR",
    "min": "1.88",
    "typ": "1.92",
    "max": "1.96",
    "unit": "V",
    "conditions": "",
    "source_page": 44,
    "source_table": "Table 26",
    "confidence": "datasheet-confirmed"
  },
  {
    "type": "electrical",
    "parameter": "IWDG timeout period range at 32 kHz LSI",
    "symbol": "t_IWDG",
    "min": "0.125 (PR=/4, RL=0x000)",
    "typ": "",
    "max": "32768 (PR=/256, RL=0xFFF)",
    "unit": "ms",
    "conditions": "prescaler /4..256, 12-bit reload; LSI nominal 32 kHz (LSI itself ±5%)",
    "source_page": 78,
    "source_table": "Table 58",
    "confidence": "table-extracted"
  },
  {
    "type": "electrical",
    "parameter": "Timer resolution (TIM1/TIMx) at 48 MHz",
    "symbol": "t_res(TIM)",
    "min": "",
    "typ": "20.833",
    "max": "",
    "unit": "ns",
    "conditions": "16-bit counter, max count 65536 t_TIMxCLK",
    "source_page": 77,
    "source_table": "Table 57",
    "confidence": "table-extracted"
  }
]
```

### 2.5 Representative safety-relevant pins (p30, p36–38)

```json
[
  {
    "type": "pin",
    "pin_number": "PC13",
    "name": "PC13",
    "alternate_functions": ["TIM1_ETR", "TIM1_BKIN"],
    "level": "FT (5 V tolerant)",
    "drive": "",
    "notes": "TIM1 break input candidate for hardware torque-off gating",
    "source_page": 30,
    "source_table": "Table 12 / Table 17",
    "confidence": "table-extracted"
  },
  {
    "type": "pin",
    "pin_number": "PA6",
    "name": "PA6",
    "alternate_functions": ["TIM3_CH1", "TIM1_BKIN", "ADC_IN6"],
    "level": "FT (5 V tolerant)",
    "drive": "",
    "notes": "Dual role: TIM1 break input or ADC channel (e.g. rail monitor)",
    "source_page": 32,
    "source_table": "Table 12 / Table 13",
    "confidence": "table-extracted"
  },
  {
    "type": "pin",
    "pin_number": "PA11",
    "name": "PA11",
    "alternate_functions": ["USART1_CTS", "TIM1_CH4", "TIM1_BKIN2"],
    "level": "FT (5 V tolerant)",
    "drive": "",
    "notes": "TIM1_BKIN2 second break input",
    "source_page": 36,
    "source_table": "Table 13",
    "confidence": "table-extracted"
  }
]
```

## 3. Firmware-Facing Interpretation

Mapping datasheet facts to the STO-diagnostic MCU role in
[control-board-sto-diagnostic-detail-design-stm32c031.md](control-board-sto-diagnostic-detail-design-stm32c031.md):

- **I/O budget vs. ~15-pin STO signal set.** The detail design needs ≈8 digital inputs,
  3 digital outputs, 2 ADC inputs, 2 UART pins. GPIO availability by package (Table 2, p9):
  TSSOP20 = 18, UFQFPN28 = 26, LQFP32/UFQFPN32 = 30, LQFP48/UFQFPN48 = 45. **32-pin (30
  GPIO) or 48-pin (45 GPIO) leave comfortable margin**; the 20-pin part is tight once
  SWD/boot/oscillator pins are reserved and should be treated as `needs-page-confirmation`
  against the final pin list.
- **5 V tolerance.** Most functional I/Os are `FT` (5 V tolerant, p30 legend). Useful if
  any STO feedback/monitor net is referenced above VDD; still bounded by the abs-max
  `VIN ≤ Min(VDD+3.6, 5.5) V` (Table 24, p44) — confirm per-net.
- **ADC for supply/plausibility monitoring.** 12-bit ADC (up to 19 ext channels) with an
  **analog watchdog** (p20) directly supports the design's periodic `P5M_STO_DET1` /
  `P3.3M_DET1` rail range checks — thresholds monitored in hardware, IRQ on breach, no
  polling loop needed. ADC clock is independent of CPU clock.
- **Peer-MCU UART.** Two USARTs (up to 6 Mbit/s, RS485 DE, multiprocessor mode, p24) cover
  the heartbeat/CRC/sequence link to the partner MCU. Note: **no hardware message-CRC on
  USART**; the CRC/sequence framing in the design must be software (the on-chip CRC unit
  can compute it).
- **1 ms diagnostic scheduler.** SysTick (24-bit, maskable IRQ, p22) or a general-purpose
  timer serves the 1 ms sampler/debounce/timeout tick. TIM resolution 20.833 ns @48 MHz
  (Table 57, p77) is far finer than diagnostic timing needs.
- **EXTI for edge-critical monitors.** EXTI latches events (even pulses shorter than the
  clock period, p19) — suitable for the design's high-priority `P5M_STO_DET` /
  `P3.3M_DET` falling-edge supply detects.
- **Init ordering / determinism.** ADC has auto-shutdown between conversions; clock can be
  switched safely on the fly. Register-level init sequences (write-once, lock bits) are
  **not in this datasheet** — resolve from RM0490 before coding.

## 4. Functional-Safety Notes

Evidence for the function-safety-agent (NOT a compliance verdict):

- **Hardware safe-state on internal fault is a strong point.** `RAM parity error` and
  `CPU hard fault` are wired as **timer-break sources to TIM1/16/17** (Table 4, p16), and
  TIM1 exposes `BKIN`/`BKIN2` break inputs (p30, 36–38). This gives a deterministic,
  CPU-independent path to force PWM outputs to a safe level — aligned with
  copilot-instructions §4 "deterministic Safe State entry … uninterruptible by normal
  tasks." Whether this MCU drives torque PWM or only monitors must be fixed by the SRS;
  the existing design treats it as monitor/coordinator, so the break path is a **candidate
  local safe-state actuator**, not yet credited.
- **Dual, diverse watchdogs.** IWDG (independent LSI clock, windowed, p22, Table 58 p78)
  + WWDG (system clock, early-warning IRQ, p22) provide diverse timing bases — supports the
  §4 "min/max execution window" requirement. IWDG window mode covers the "refresh too
  early" failure.
- **Memory & program integrity.** SRAM HW parity (p12) + CRC Flash-signature (p13) + MPU
  (p11) cover data-error detection, program-memory integrity, and partition interference —
  useful DC arguments, subject to reference-manual configuration detail.
- **Supply & clock supervision.** POR/PDR always-on except Shutdown, option-byte BOR
  (4+4 thresholds, p14), and CSS clock monitor (p15–16) cover power/clock safe-reset.
- **Caveats for the safety case.**
  1. Document is **preliminary (Rev 1)** and **NDA-restricted** — pin/electrical values may
     change; re-verify against the released revision.
  2. This is a **general-purpose (not a dedicated safety/SIL) MCU line**; no lockstep CPU,
     no ECC (parity only, single-bit **detect**, not correct). Any DC/SFF claim must be
     built from these individual mechanisms plus the reference manual, not assumed.
  3. **No register-level evidence in this datasheet.** All bit-field/config claims defer to
     RM0490. Do not hard-code register values from this analysis.
  4. Break-input **polarity and enable convention** (MOE/BKE/BKP) are undefined here —
     `inferred`/ambiguous; confirm from RM0490 before any safe-state logic.

## 5. Evidence Confidence & Gaps

| Item | Source page/table | Confidence | Note |
|---|---|---|---|
| Device feature/resource counts | p9, Table 2 | `table-extracted` | Flash/SRAM/GPIO/ADC/USART/timers/WDG per part |
| SRAM hardware parity | p12 | `datasheet-confirmed` | Detect-only (parity), not ECC-correct |
| RAM-parity / CPU-fault / CSS → TIM1,16,17 break | p16, Table 4 | `table-extracted` | Verify per-column Run/Sleep/Stop before crediting |
| TIM1_BKIN / BKIN2 pin mapping | p30, p36–38 | `table-extracted` | Polarity/enable bits not in datasheet |
| IWDG (windowed, LSI) | p22 | `datasheet-confirmed` | Register names deferred to RM0490 |
| IWDG timeout range 0.125–32768 ms | p78, Table 58 | `table-extracted` | LSI ±5% affects absolute timing |
| WWDG (window + early-warning IRQ) | p22 | `datasheet-confirmed` | System-clock domain |
| CRC unit | p13 | `datasheet-confirmed` | Runtime Flash signature (IEC 60335-1 ref) |
| MPU | p11 | `datasheet-confirmed` | Optional |
| ADC + analog watchdog | p19–20 | `datasheet-confirmed` | Up to 19 ext ch, 2.5 MSps, indep. clock |
| NVIC: NMI + 32 IRQ, 4 priority | p19 | `datasheet-confirmed` | EXTI latches sub-clock pulses |
| POR/PDR thresholds | p44, Table 26 | `datasheet-confirmed` | POR 1.9/1.94/1.98 V; PDR 1.88/1.92/1.96 V |
| BOR programmable thresholds | p14 | `datasheet-confirmed` | 4 rising + 4 falling; **numeric values `missing evidence`** (option-byte table not located) |
| Temp / voltage ranges | p44, Table 24 | `datasheet-confirmed` | TA up to 125 °C (suffix 3); VDD 2.0–3.6 V |
| USART count/features | p24 | `datasheet-confirmed` | 2 USART; no HW message CRC |
| Timer resolution 20.833 ns @48 MHz | p77, Table 57 | `table-extracted` | 16-bit, max count 65536 |
| Register maps / bit fields / reset values | — | `missing evidence` | Not in datasheet; use STM32C0 RM0490 |
| Break-input polarity / MOE-BKE-BKP convention | — | `needs-page-confirmation` | Deferred to RM0490; do not guess |
| BOR numeric thresholds | — | `missing evidence` | Locate option-byte BOR level table (RM0490 / option-byte section) |

---

### Analyst summary (one line)

The **STM32C031x4/x6** has the resource budget (≥30 GPIO on 32/48-pin parts, 12-bit ADC
with analog watchdog, 2 USART, dual diverse watchdogs, SysTick) and several **MCU-level
safety mechanisms** (SRAM parity → timer break, CPU-fault → timer break, CSS, TIM1
BKIN/BKIN2, CRC, MPU, POR/PDR/BOR) that **fit the STO-diagnostic/monitor role** in the
existing detail design — but it is a **preliminary, NDA, general-purpose (non-lockstep,
parity-not-ECC) datasheet with no register-level data**, so all configuration detail and
any DC/SFF/SIL credit must be closed against RM0490 and the safety lifecycle by a human.