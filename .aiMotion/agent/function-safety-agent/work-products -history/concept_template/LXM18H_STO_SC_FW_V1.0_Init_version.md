# Safety Concept (SC) -- LXM18H STO SIL3 Firmware

**Document:** LXM18H_STO_SC_FW_V1.0
**Version:** V1.0 (Initial Release)
**Date:** 2026-05-14
**Classification:** Confidential -- Schneider Electric

| Role | Name | Date |
|------|------|------|
| Author | Functional Safety Team -- FW | 2026-05-14 |
| Review | (TBD) | |
| Approval | (TBD) | |

| Version | Date | Changes |
|---------|------|---------|
| V1.0 | 2026-05-14 | Initial release, derived from LXM18H_STO_SC_V1.0_Release |

---

## 1. Introduction

This document defines the Safety Concept Design for the firmware of the Safe Torque Off (STO) function on the LXM18H Power PCBA. It is the design realization of the SRS document LXM18H_STO_SRS_FW_V1.0_Release and follows the template format of Template_SC_20200212.

The STO function is a safety function per IEC 61800-5-2, designed to prevent the generation of torque in the motor by removing power-stage drive signals. The implementation targets SIL 3 per IEC 61508, achieved through a hardware 1oo2D architecture (series-cascade buffer pair) combined with comprehensive firmware-driven online diagnostics running on the RZ/T2M MCU.

The core design philosophy is **defense-in-depth**: hardware mechanisms provide sub-microsecond reaction to critical faults (voltage, clock, over-current), while software diagnostics detect latent degradation and ensure DC >= 90% across all safety-related sub-functions. Every single point of failure in the STO signal path is detected by at least one independent diagnostic within its specified DTI.

- STO function: SIL 3 per IEC 61508 / IEC 61800-5-2
- MCU: RZ/T2M (R9A07G075M28GBG) -- dual Cortex-R52 r1p2, ARMv8-R
- Safety firmware: CPU0 EL2 (Hypervisor privilege)
- Non-safety motor control: CPU0 EL1

**Design element ID convention:** `STO-SC_FW-xxx`

**Parent documents:**
- SRS: LXM18H_STO_SRS_FW_V1.0_Release
- SC (full): LXM18H_STO_SC_V1.0_Release

---

## 2. Safety Structure

This chapter describes the overall safety architecture of the STO function, including system topology, integrity allocation, and the reliability model. The architecture exploits a series-cascade buffer topology where either channel independently achieves the safe state, providing Hardware Fault Tolerance = 1.

### 2.1 Module Diagram

#### STO-SC_FW-001 -- System Block Diagram

| Req. No. | STO-SC_FW-001 | Name | System Block Diagram |
|----------|---------------|------|----------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-001, S-002, S-008 |

**Description:**

The following block diagram shows the safety-relevant hardware components on the Power PCBA and their interconnections for the STO function:

```
  +=====================================================================+
  |                      Power PCBA  (LXM18H)                           |
  |                                                                     |
  |   +---------------------+                                           |
  |   |    RZ/T2M  (IC1)    |                                           |
  |   |  +------+ +------+  |  STO1_EN   +------+                      |
  |   |  | CPU0 | | CPU1 |  |----+------->| IC23 |--OE1-->+------+      |
  |   |  | EL2  | | Eth  |  |    |        | AND  |        | IC10 |      |
  |   |  | EL1  | |      |  |    |  +---->|      |        |74HCT |      |
  |   |  +------+ +------+  |    |  |     +------+        | 541  |      |
  |   |                      |    |  |SF_MCU1_EN           |Ch1   |      |
  |   |  GPT3 (6ch PWM)--------+--|-|--PWM[6]------------>|IN    |      |
  |   |  RZ_BUF_TEST-----------|-|-|-|--+                 | VCC= |      |
  |   |                      |  | | | |  |                |P5M_  |      |
  |   |  STO2_EN   +------+ |  | | | |  |    +------+    |STO   |      |
  |   |  ----+----->| IC23 |-|--OE2--|-|--+-->| IC11 |    +--+---+      |
  |   |      |     | AND  | |  | |   |  |    |74HCT |       |          |
  |   |      | +-->|      | |  | |   |  |    | 541  |       |          |
  |   |      | |   +------+ |  | |   |  |    |Ch2   |<------+          |
  |   |      | |SF_MCU2_EN   |  | |   |  |    | VCC= |  (series)       |
  |   |      | |             |  | |   |  |    |P3.3M |                  |
  |   |  ADC1 AN100/AN101 <-----|-----|--|----| OUT  |----> SGM882B x6  |
  |   |  STO1_RZ_FB <----------|-----|--+|    +------+      (gate drv)  |
  |   |  STO2_RZ_FB <----------|---------+                     |        |
  |   |  FB_1,FB_2  <----------|----------(BUF_TEST echo)      v        |
  |   |                      |  |                          IGBT bridge  |
  |   |  MCU_WDI  -------> IC2 (TPS3823-25)                            |
  |   |  FUSA_RST <------- IC2  (1.6s timeout)                         |
  |   |                      |                                          |
  |   |  POEG0/1/2 --SSF--> GTIOC override Hi-Z                        |
  |   |  CLMA0-3   --ELC--> POEG2 SSF                                  |
  |   |  ADC1 CMP  --ELC--> POEG2 SSF                                  |
  |   +---------------------+                                           |
  |                                                                     |
  |   <-- Safety PCBA interface -->                                     |
  |   SF_MCU1_EN (via TLP293 optocoupler)                               |
  |   SF_MCU2_EN (via TLP293 optocoupler)                               |
  |   HEARTBEAT (GPIO -> Safety PCBA)                                   |
  |   POE0# / POE10# (over-current HW input)                           |
  +=====================================================================+
```

**Topology: Series-Cascade (IC10 -> IC11)**

```
                     STO1_EN                          STO2_EN
                        |                               |
                        v                               v
  SF_MCU1_EN ---> [IC23 AND] --OE1    SF_MCU2_EN ---> [IC23 AND] --OE2
                              |                                   |
                              v                                   v
  GPT3 PWM ---> [ IC10 (VCC=5V) ] ---> [ IC11 (VCC=3.3V) ] ---> SGM882B
                  Ch1, 74HCT541           Ch2, 74HCT541         gate drv
                       |                       |
                  STO1_RZ_FB              STO2_RZ_FB
                  AN100 (5V rail)         AN101 (3.3V rail)
```

Either IC10 **or** IC11 alone can disable all 6 gate driver outputs (Hi-Z), achieving the safe state independently. This forms the basis of the 1oo2D architecture with HFT=1.

---

### 2.2 Description for Function Block

#### 2.2.1 STO Safety Function

The STO function prevents unintended torque generation by electrically isolating the gate driver inputs from the PWM source. Three independent trigger paths ensure that at least one achieves the safe state under any single fault:

##### STO-SC_FW-002 -- STO Function Design

| Req. No. | STO-SC_FW-002 | Name | STO Function Design |
|----------|---------------|------|---------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-001, S-002, S-005 |

**Description:** The STO function removes torque-generating capability by:
1. Deasserting STO1_EN and/or STO2_EN (GPIO LOW)
2. This propagates through IC23 AND gate to IC10/IC11 OE pins
3. Buffer output goes Hi-Z, isolating GPT3 PWM from gate drivers

Trigger sources and their reaction latency:

| # | Trigger | Path | Latency |
|---|---------|------|---------|
| (a) | External: Safety PCBA pulls SF_MCU*_EN LOW | Optocoupler -> IC23 AND -> OE | < 1 us (HW) |
| (b) | Firmware: SafeShutoff() sets STO*_EN = LOW | GPIO -> IC23 AND -> OE | < 1 us (SW + HW) |
| (c) | POEG2 SSF: ELC event forces GTIOC Hi-Z | ADC CMP/CLMA -> ELC -> POEG -> GTIOC | < 1 us (HW only) |
| (d) | IC2 WDT timeout: FUSA_RST -> MCU reset | MCU GPIO defaults -> all LOW | <= 1.6 s (backup) |

Safe state latched until explicit reset from Safety PCBA.
Default on power-up: STO*_EN = LOW (pull-down resistors) -- safe by default.

---

#### 2.2.2 Safety Integrity Allocation

The SIL 3 target is achieved through the combination of HFT=1 (two independent shutdown channels) and high diagnostic coverage (>= 90%) from the firmware diagnostic slices. The following table summarizes the quantitative safety targets:

##### STO-SC_FW-003 -- SIL3 Parameter Allocation

| Req. No. | STO-SC_FW-003 | Name | SIL3 Parameter Allocation |
|----------|---------------|------|---------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-003, S-004, S-006, S-007, S-008, S-009 |

**Description:**

| Parameter | Symbol | Target Value | Justification |
|-----------|--------|--------------|---------------|
| Safety Integrity Level | SIL | 3 (high-demand/continuous) | IEC 61800-5-2 requirement |
| Architecture | -- | 1oo2D (series-cascade + diagnostic) | IC10 + IC11 + CPU0 EL2 |
| Hardware Fault Tolerance | HFT | 1 | Either channel achieves safe state |
| Safe Failure Fraction | SFF | >= 99% | Nearly all failures -> safe direction |
| Diagnostic Coverage (per ch) | DC | >= 90% | Toggle test + pulse test + analog FB |
| Systematic Capability | SC | 3 | IEC 61508-3 measures applied |
| PFH (dangerous) | PFH_D | <= 5e-8 /h | Target for FMEDA |
| Common-cause factor | beta | <= 5% | Diverse VCC, diverse stimulus |
| Proof Test Interval | PTI | 20 years | Product lifetime |
| Fault Reaction Time | T_REACT | <= 20 ms | Worst-case to safe state |
| Diagnostic Test Interval | T_DIAG | <= 30 ms | Worst-case detection latency |

---

### 2.3 Module Reliability Block Diagram

The reliability model shows the 1oo2D architecture: two shutdown channels (IC10 and IC11) in a redundant topology, each independently capable of achieving the safe state. A diagnostic channel (CPU0 EL2 firmware) monitors both channels and triggers shutdown on latent fault detection.

##### STO-SC_FW-004 -- Reliability Block Diagram

| Req. No. | STO-SC_FW-004 | Name | Reliability Block Diagram |
|----------|---------------|------|---------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-008, S-009 |

**Description:**

```
                        +---[ IC10 Ch1 (5V) ]---+
                        |                       |
  [CPU0 EL2 Diag] -----+                       +------> [Gate Drivers]
                        |                       |         (safe if ANY
                        +---[ IC11 Ch2 (3.3V) ]-+          path opens)
                        
  +---[ POEG2 SSF (HW bypass) ]----> [GTIOC Hi-Z override]
```

**Shutdown path independence:**

| Path | Actuator | Trigger | CPU needed? |
|------|----------|---------|-------------|
| 1 | IC10 OE LOW | STO1_EN = LOW (GPIO) or SF_MCU1_EN LOW | Yes (GPIO write) or No (Safety PCBA) |
| 2 | IC11 OE LOW | STO2_EN = LOW (GPIO) or SF_MCU2_EN LOW | Yes (GPIO write) or No (Safety PCBA) |
| 3 | GTIOC Hi-Z | POEG2 SSF (ELC from ADC1/CLMA) | **No** (pure HW) |
| 4 | MCU reset | IC2 WDT timeout -> FUSA_RST | **No** (watchdog HW) |

CCF mitigation:
- Diverse power supply: IC10 on P5M_STO (5V), IC11 on P3.3M (3.3V)
- Diverse stimulus: GPIO (Paths 1-2), ELC (Path 3), WDT (Path 4)
- Diverse feedback: digital (STO*_RZ_FB) + analog (AN100/AN101)
- Diverse bus masters: CPU0 GPIO vs. dedicated POEG SSF register

---

### 2.4 RZ/T2M Hardware Safety Foundation

The RZ/T2M MCU provides several hardware features that form the safety foundation for the STO firmware. These features are exploited in a layered manner. This section documents the hardware constraints (HC) that must be satisfied for SIL3 claims.

##### STO-SC_FW-004A -- MCU Safety Hardware Constraints

| Req. No. | STO-SC_FW-004A | Name | MCU Safety Hardware Constraints |
|----------|----------------|------|---------------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-012, FFI-001~007 |

**Description:**

| ID | Hardware Constraint | Implementation |
|----|---------------------|----------------|
| HC1 | EL2-MPU must isolate safety memory from EL1 | 7 regions configured, locked at POST |
| HC2 | Master MPU must block CPU1/DMA writes to safety SRAM | 6 bus-master whitelist entries |
| HC3 | PRCRS must lock safety peripheral config registers | Key sequence 0xA5 applied at POST |
| HC4 | PFS must lock safety pin functions (STO*_EN, MCU_WDI) | PFS write-protect at POST |
| HC5 | CPU1_CTRL = 0 to subordinate CPU1 | Written once at POST, irreversible |
| HC6 | CLMA must detect clock drift -> ELC -> POEG | 4 CLMAs configured, locked |
| HC7 | ADC1 HW compare must detect rail fault -> ELC -> POEG | CMPA/CMPB thresholds programmed |
| HC8 | ECC SEC-DED on all TCM/SYSRAM accesses | Hardware always-on (zero SW cost) |

**RZ/T2M 6-Layer Hardware Safety Feature Map:**

```
  Layer 6:  [Clock monitors CLMA0-3] --> ELC --> POEG2 SSF --> GTIOC Hi-Z
  Layer 5:  [Power monitors ADC1 CMP] --> ELC --> POEG2 SSF --> GTIOC Hi-Z
  Layer 4:  [Over-current POE0#/POE10#] --> POEG0/1 --> GTIOC Hi-Z
  Layer 3:  [ECC SEC-DED] -- always-on memory protection
  Layer 2:  [Master MPU x6] -- bus-level access control
  Layer 1:  [EL2-MPU + PRCRS + PFS] -- CPU-level privilege separation
  -------------------------------------------------------------------------
  CPU-independent paths (Layers 4-6): react in < 1 us without any firmware
```

These hardware layers ensure that even a total CPU failure (stuck, runaway) cannot prevent the system from reaching the safe state -- the ELC/POEG/WDT hardware paths operate independently.

---

## 3. Hardware Design

This chapter describes the hardware sub-blocks on the Power PCBA that are relevant to the STO safety function, including their configuration by firmware, failure modes, and diagnostic measures.

### 3.1 Hardware Functional Block Diagram

##### STO-SC_FW-005 -- HW Functional Block Diagram

| Req. No. | STO-SC_FW-005 | Name | HW Functional Block Diagram |
|----------|---------------|------|-----------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-015~S-018, DIAG-001~003 |

**Description:**

The hardware reaction chain provides autonomous (CPU-independent) fault response. The Event Link Controller (ELC) connects detection elements to the output-disable actuator:

```
  Detection                     ELC Event Matrix              Actuator
  +==========+                  +===============+            +========+
  | ADC1     |---CMPA event---->|               |            |        |
  | AN100    |---CMPB event---->|    ELC        |---event--->| POEG2  |
  | AN101    |                  |  (ECMRx)      |            | SSF    |---> GTIOC
  +==========+                  |               |            | Hi-Z   |
  | CLMA0    |---OOR event----->|               |            |        |
  | CLMA1    |---OOR event----->|               |            +========+
  | CLMA2    |---OOR event----->|               |
  | CLMA3    |---OOR event----->+===============+
  +==========+
  | POE0#    |---direct-------->| POEG0 |-----> GTIOC group 0 Hi-Z
  | POE10#   |---direct-------->| POEG1 |-----> GTIOC group 1 Hi-Z
  +==========+

  Total HW reaction latency: < 1 us (no CPU involvement)
```

Power PCBA hardware blocks relevant to firmware safety:
1. Power Monitoring: ADC1 (AN100=P5M_STO, AN101=P3.3M) with HW compare + ELC
2. Clock Monitoring: CLMA0 (PLL0), CLMA1 (PLL1), CLMA2 (LOCO), CLMA3 (MOSC)
3. STO Buffer Chain: IC10 -> IC11, series-cascade, OE via AND gate IC23
4. Feedback: STO1_RZ_FB, STO2_RZ_FB (digital), AN100/AN101 (analog)
5. Buffer Test: RZ_BUF_TEST -> spare line -> FB_1/FB_2
6. Over-current: POE0# (N-side), POE10# (P-side) -> POEG0/1
7. External WDT: IC2 TPS3823-25, MCU_WDI toggle, 1.6s timeout
8. ELC chain: ADC1 CMP / CLMA / POE -> POEG2 SSF -> GTIOC Hi-Z

---

### 3.2 Sub-block: Power Supply Monitoring

#### 3.2.1 Function and Design

The STO buffer chain operates from two independent power domains. Each is monitored by a dedicated ADC1 hardware compare channel that triggers an immediate hardware shutdown if the rail drifts outside its window. This ensures that buffer malfunction due to power anomaly is detected in < 1 us.

##### STO-SC_FW-006 -- Power Rail Monitoring Design

| Req. No. | STO-SC_FW-006 | Name | Power Rail Monitoring Design |
|----------|---------------|------|-----------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-017, DIAG-001 |

**Description:**

**Power Domain Isolation Table:**

| Domain | Nominal | Feeds | Monitor | HW Threshold |
|--------|---------|-------|---------|--------------|
| P5M_STO | 5.0 V | IC10 VCC (Ch1 buffer) | AN100 (ADC1 Ch0) | CMPA: [4.5V, 5.5V] |
| P3.3M | 3.3 V | IC11 VCC (Ch2 buffer) | AN101 (ADC1 Ch1) | CMPB: [3.0V, 3.6V] |
| 3.3V_DIG | 3.3 V | MCU I/O bank, IC23, IC2 | -- (shared supply) | -- |
| 1.1V_CORE | 1.1 V | MCU core (DVFS disabled) | -- (internal LDO) | -- |

Hardware monitoring (autonomous, no CPU):
- ADC1 CMPA: AN100 window [4.5V, 5.5V]
- ADC1 CMPB: AN101 window [3.0V, 3.6V]
- Violation -> ELC event -> POEG2 SSF -> GTIOC Hi-Z
- Latency: < 1 us (hardware path only)

The two STO power domains (P5M_STO and P3.3M) are intentionally diverse: a single regulator failure or short cannot simultaneously disable both channels, supporting beta-factor mitigation.

Configuration: ADC1 compare registers, ELC linkage, POEG2 SSF enable. Locked at POST via PRCRS.

---

#### 3.2.2 Diagnostic Measure

##### STO-SC_FW-007 -- Power Rail Diagnostic Design

| Req. No. | STO-SC_FW-007 | Name | Power Rail Diagnostic Design |
|----------|---------------|------|-----------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-DIAG-001, DIAG-002, DIAG-011 |

**Description:**

Three-layer monitoring ensures no single failure mode in the power monitoring path goes undetected:

| Layer | Mechanism | Type | Reaction | Latency |
|-------|-----------|------|----------|---------|
| L1 (HW) | ADC1 CMPA/CMPB window compare | Autonomous | ELC -> POEG2 SSF -> Hi-Z | < 1 us |
| L2 (SW) | Runtime slice #5: SW threshold cross-check | Periodic | SafeShutoff(FAULT_POWER_DRIFT) | DTI <= 10 ms |
| L3 (POST) | STO toggle test: verify analog responds to OE change | One-shot | Refuse READY | -- |

Layer 2 -- Software (DIAG-002): Runtime slice #5
- Read ADC1 AN100/AN101 conversion results
- Apply tighter SW warning band: P5M [4.7V, 5.3V], P3.3M [3.1V, 3.5V]
- Cross-check: analog voltage vs digital STO*_RZ_FB plausibility
- DTI <= 10 ms
- Failure -> SafeShutoff(FAULT_POWER_DRIFT)

**SW threshold tightening rationale:** The SW band is narrower than HW to provide early warning of drift before the HW compare trips. This gives the firmware advance notice for graceful degradation logging.

---

### 3.3 Sub-block: Clock Monitoring

The RZ/T2M provides 4 independent Clock Monitor Accuracy (CLMA) units. Any clock drift outside the configured window autonomously triggers a POEG shutdown. This protects against oscillator aging, crystal failure, or PLL unlock.

##### STO-SC_FW-008 -- CLMA Design

| Req. No. | STO-SC_FW-008 | Name | CLMA Design |
|----------|---------------|------|-------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-DIAG-003, DIAG-008 |

**Description:**

| Unit | Reference | Monitored | Freq | Effect of failure |
|------|-----------|-----------|------|-------------------|
| CLMA0 | MOSC (24 MHz) | PLL0 (CPU 400 MHz) | CPU timing | All timing invalid |
| CLMA1 | MOSC (24 MHz) | PLL1 (peripheral) | ADC/GPT timing | Diagnostic timing invalid |
| CLMA2 | MOSC (24 MHz) | LOCO (32 kHz) | WDT0 timing | WDT may not bite |
| CLMA3 | LOCO (32 kHz) | MOSC (24 MHz) | Reference itself | Cross-check MOSC vs LOCO |

Out-of-range -> ELC event -> POEG2 SSF (< 1 us) + NMI -> SafeShutoff(FAULT_CLMA).

POST self-check (DIAG-008): Force each CLMA out-of-range, verify ELC trip actually occurs.
Runtime: hardware-autonomous (zero CPU cost).
Configuration locked via PRCRS at POST.

---

### 3.4 Sub-block: STO Buffer Chain

#### 3.4.1 Function and Design

The series-cascade buffer architecture is the core of the STO hardware safety function. Two physically separate ICs (IC10 and IC11) with different power supplies form a redundant pair where either one alone can disable all motor drive signals. The AND gate (IC23) ensures that both the MCU and the Safety PCBA must agree for the buffers to be enabled.

##### STO-SC_FW-009 -- Buffer Chain Design

| Req. No. | STO-SC_FW-009 | Name | Buffer Chain Design |
|----------|---------------|------|---------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-015, S-016, S-018 |

**Description:**

**IC10 / IC11 Parameter Comparison:**

| Parameter | IC10 (Ch1) | IC11 (Ch2) |
|-----------|-----------|-----------|
| Part number | 74HCT541 | 74HCT541 |
| Function | 8-bit non-inverting buffer | 8-bit non-inverting buffer |
| VCC supply | P5M_STO (5.0 V) | P3.3M (3.3 V) |
| Input source | GPT3 PWM (6ch) + RZ_BUF_TEST + spare | IC10 outputs (series) |
| OE control | IC23 output A (STO1_EN AND SF_MCU1_EN) | IC23 output B (STO2_EN AND SF_MCU2_EN) |
| OE polarity | Active LOW (directly connected = inverted by AND) | Active LOW |
| Propagation delay | typ 12 ns | typ 12 ns |
| Output disable time | typ 15 ns (OE HIGH -> Hi-Z) | typ 15 ns |
| Digital feedback | STO1_RZ_FB (one output line) | STO2_RZ_FB (one output line) |
| Analog feedback | AN100 (VCC rail via divider) | AN101 (VCC rail via divider) |
| Test line | RZ_BUF_TEST -> FB_1 | (from IC10) -> FB_2 |

**AND Gate IC23 (74LVC1G08):**

| Parameter | Value |
|-----------|-------|
| Part number | 74LVC1G08 (single 2-input AND) |
| Function | OE = MCU_STO*_EN AND SF_MCU*_EN |
| Failure mode (output stuck HIGH) | OE stuck active -> buffers always pass -> detected by toggle test |
| Failure mode (output stuck LOW) | OE stuck inactive -> permanent safe state (spurious trip) |
| Failure mode (input stuck) | One input stuck HIGH -> other input still controls -> detected by toggle test |

Signal path: GPT3 -> IC10 -> IC11 -> SGM882B gate drivers -> IGBT bridge

Feedback:
- STO1_RZ_FB: IC10 output line loopback (digital)
- STO2_RZ_FB: IC11 output line loopback (digital)
- RZ_BUF_TEST_FB_1: Ch1 spare-line echo
- RZ_BUF_TEST_FB_2: Ch2 spare-line echo

---

#### 3.4.2 Diagnostic Measure

The buffer chain has multiple potential failure modes (OE stuck, output stuck, VCC loss, propagation failure). Two complementary diagnostic strategies cover them:

##### STO-SC_FW-010 -- Buffer Diagnostic Design

| Req. No. | STO-SC_FW-010 | Name | Buffer Diagnostic Design |
|----------|---------------|------|--------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-DIAG-017, DIAG-018, DIAG-011, DIAG-012 |

**Description:**

**Diagnostic 1 -- STO Toggle Test (slice #3, DIAG-017):**

```
  Normal state: STO*_EN = HIGH, OE = active, PWM passes through
  
  Test sequence (per ISR, alternating Ch1/Ch2):
  +---------+     +----------+     +-----------+     +--------+
  | Assert  |---->| Wait     |---->| Read FB   |---->| Verify |
  | STOx_EN |     | 5 us     |     | (digital  |     | dual   |
  | = LOW   |     | (propag) |     |  + analog)|     | criter |
  +---------+     +----------+     +-----------+     +--------+
                                                         |
                                         OK: restore STOx_EN HIGH
                                        FAIL: 2nd try or SafeShutoff
```

- Per ISR: assert STO1_EN LOW (or STO2_EN, alternating)
- Wait 5 us, read STO*_RZ_FB (expect HIGH -> LOW transition)
- Also read AN100/AN101 (expect voltage drop if OE actually inactive)
- Dual-criterion: both digital FB AND analog must confirm
- Restore STO*_EN HIGH, verify FB recovery
- DTI <= 30 ms. 2 consecutive failures -> SafeShutoff(FAULT_STO_FB)

**Diagnostic 2 -- Buffer Pulse Test (slice #4, DIAG-018):**
- Drive RZ_BUF_TEST GPIO with known pattern (e.g., 1010)
- Read FB_1 and FB_2 (expect same pattern after propagation)
- Tests buffer propagation path without disturbing 6 PWM lanes
- DTI <= 30 ms. 2 consecutive mismatches -> SafeShutoff(FAULT_BUFFER_PULSE)

**Failure mode coverage:**

| Failure mode | Toggle test detects? | Pulse test detects? |
|--------------|---------------------|---------------------|
| OE stuck active (IC10) | Yes -- FB won't go LOW | No |
| OE stuck active (IC11) | Yes -- FB won't go LOW | No |
| OE stuck inactive (IC10) | N/A (safe direction) | Yes -- no propagation |
| OE stuck inactive (IC11) | N/A (safe direction) | Yes -- no propagation |
| Output line stuck-at-0 | Yes (partial) | Yes |
| Output line stuck-at-1 | Yes (partial) | Yes |
| VCC collapse (IC10 only) | Yes (AN100 drop) | Yes (no propagation) |
| VCC collapse (IC11 only) | Yes (AN101 drop) | Yes (no propagation) |
| IC23 AND stuck HIGH | Yes -- OE uncontrollable | No |

---

### 3.5 Sub-block: External Watchdog

The external watchdog IC2 is the ultimate safety net: it operates on a completely independent clock, cannot be disabled by firmware, and forces a full MCU reset if the EL2 safety kernel fails to toggle its WDI pin. After reset, all GPIOs default to safe state.

##### STO-SC_FW-011 -- External WDT (IC2) Design

| Req. No. | STO-SC_FW-011 | Name | External WDT (IC2) Design |
|----------|---------------|------|---------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-020 |

**Description:**

**IC2 Parameter Table:**

| Parameter | Value |
|-----------|-------|
| Part number | TPS3823-25DBVR |
| Type | External voltage supervisor + watchdog |
| Input | MCU_WDI (GPIO toggle from EL2 Phase A) |
| Output | FUSA_RST (active LOW -> MCU /RESET) |
| Timeout | 1.6 s (fixed by internal RC) |
| Reset pulse | >= 200 ms (ensures MCU full reset) |
| Supply | 3.3V_DIG (independent from STO power domains) |
| Clock | Internal RC (independent from MCU clocks) |

Design rules:
- EL2 toggles MCU_WDI once per ISR (Phase A, 62.5 us period)
- EL1 has NO access to MCU_WDI pin (EL2-MPU protected)
- In SafeShutoff(): stop toggling -> IC2 bites within 1.6 s
- Provides ultimate backup even if CPU hangs completely
- MCU reset -> all GPIOs to default (HIGH-Z / LOW via pulldown) -> safe state

---

### 3.6 Sub-block: Over-Current Protection

##### STO-SC_FW-012 -- Over-Current Path Design

| Req. No. | STO-SC_FW-012 | Name | Over-Current Path Design |
|----------|---------------|------|--------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-016 |

**Description:**
- POE0# (P01_4): N-side over-current trip from shunt comparator
- POE10# (P04_4): P-side over-current trip from bus comparator

Hardware path:
- POE0# LOW -> POEG0 -> GTIOC group 0 Hi-Z
- POE10# LOW -> POEG1 -> GTIOC group 1 Hi-Z
- Also: ELC links POE events to POEG2 SSF for full shutdown

Latency: < 1 us (all hardware, no CPU).
Configuration locked at POST via PRCRS + PFS lock.

---

### 3.7 Consolidated Hardware Diagnostic Coverage

This section summarizes across all hardware sub-blocks how diagnostic coverage is achieved. Every safety-relevant failure mode has at least one detection mechanism with a bounded DTI.

##### STO-SC_FW-012A -- HW Diagnostic Coverage Summary

| Req. No. | STO-SC_FW-012A | Name | HW Diagnostic Coverage Summary |
|----------|----------------|------|--------------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-DIAG-001~003, S-015~018 |

**Description:**

| Sub-function | Failure mode | Detection mechanism | DTI | DC |
|--------------|--------------|---------------------|-----|-----|
| IC10 buffer (Ch1) | OE stuck active | STO toggle test (slice #3) | 30 ms | 90% |
| IC10 buffer (Ch1) | Output stuck | Pulse test (slice #4) + analog | 30 ms | 90% |
| IC10 buffer (Ch1) | VCC (P5M) loss | ADC1 CMPA (HW) + slice #5 | < 1 us | 99% |
| IC11 buffer (Ch2) | OE stuck active | STO toggle test (slice #3) | 30 ms | 90% |
| IC11 buffer (Ch2) | Output stuck | Pulse test (slice #4) + analog | 30 ms | 90% |
| IC11 buffer (Ch2) | VCC (P3.3M) loss | ADC1 CMPB (HW) + slice #5 | < 1 us | 99% |
| IC23 AND gate | Output stuck HIGH | STO toggle test (slice #3) | 30 ms | 90% |
| IC23 AND gate | Output stuck LOW | Spurious trip (safe) | -- | N/A |
| Clock (PLL0/1/MOSC/LOCO) | Drift/fail | CLMA0-3 (HW) + ELC | < 1 us | 99% |
| Power rail (P5M/P3.3M) | Over/under voltage | ADC1 HW compare + ELC | < 1 us | 99% |
| Gate driver SGM882B | Short through | POE0#/POE10# (HW) | < 1 us | 99% |
| External WDT (IC2) | CPU hang | Internal timeout -> FUSA_RST | 1.6 s | 90% |
| CPU logic | Permanent fault | STL slice #0 (37 indices) | 100 ms | 90% |
| Code memory | Bit flip | CRC slice #1 (HW CRC1) | 100 ms | 99% |
| RAM | Bit flip | ECC SEC-DED (HW, always-on) | 0 (cont.) | 99% |

**Overall SFF argument:** Nearly all IC10/IC11 failure modes either (a) produce safe-direction output (OE inactive -> Hi-Z) or (b) are detected within DTI. Undetected dangerous failures are limited to beta-dependent CCF scenarios (both channels failing simultaneously in the same dangerous mode), constrained by diverse VCC and diverse test stimuli.

---

## 4. Software Design

This chapter describes the firmware safety mechanisms running on CPU0 EL2. The software implements a deterministic 3-phase ISR architecture that interleaves motor control with safety diagnostics. The key innovation is the **sliced diagnostic approach**: one short (< 5 us) diagnostic test per each 62.5 us ISR, achieving full coverage within the required DTI while maintaining hard real-time motor control.

### 4.1 Module State Transition Diagram

The safety state machine governs all operating modes. The FAULT state is latched and requires external intervention to recover, ensuring that no software defect can autonomously clear a safety fault.

##### STO-SC_FW-013 -- State Machine Design

| Req. No. | STO-SC_FW-013 | Name | State Machine Design |
|----------|---------------|------|----------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-005, S-019, S-022, S-023 |

**Description:**

```
                      +==============+
          Power-on    |   POWER_ON   |   POST self-tests (<= 500 ms)
          ----------->|              |
                      +------+-------+
                             | All POST PASS
                             v
                      +==============+
                      |    READY     |   PWM disabled, awaiting enable
                      +------+-------+
                             | Enable + STO inactive
                             v
                      +==============+
                      |     RUN      |   PWM active, motor torque
                      +------+-------+
                             |
            +----------------+----------------+
            | STO request    |                | Fault detected
            v                |                v
     +==============+        |         +==============+
     |  STO_ACTIVE  |        |         |    FAULT     |  Latched, OTP burn
     |  (safe state)|        |         |              |  if catastrophic
     +==============+        |         +==============+
                             |                |
                             |   Reset handshake (from Safety PCBA)
                             |<---------------+
```

States and Transitions:
- INIT -> POST: power-on reset complete
- POST -> READY: all 15 POST tests pass AND OTP counter < 16
- POST -> FAULT: any POST test fails OR OTP >= 16
- READY -> RUN: Safety PCBA asserts SF_MCU*_EN HIGH + EL1 requests motor start
- RUN -> FAULT: any runtime diagnostic failure -> SafeShutoff()
- RUN -> STO_ACTIVE: normal STO request (not fault)
- FAULT -> INIT: external reset (Safety PCBA de-assert + re-assert)

FAULT is latched: no autonomous recovery possible.
State variable stored in DRAMB (dual-redundant: value + complement at diverse addresses).

---

### 4.2 Software Architecture

The firmware exploits ARMv8-R EL2 (Hypervisor) privilege to create a hardware-enforced boundary between safety and non-safety code, running on the same physical CPU without requiring a second core or DCLS.

##### STO-SC_FW-014 -- EL2/EL1 Architecture Design

| Req. No. | STO-SC_FW-014 | Name | EL2/EL1 Architecture Design |
|----------|---------------|------|-----------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-012, FFI-001, FFI-003, NS-001 |

**Description:**

```
  CPU0                                       CPU1
  +====================================+    +====================+
  | EL2 (Safety Kernel, ~2400 LOC)      |    | EtherCAT slave     |
  | +--------------------------------+  |    | (non-safety)       |
  | | - POST & runtime diagnostics   |  |    | CPU1_CTRL = 0      |
  | | - STL slice dispatcher          |  |    | (HW subordinated)  |
  | | - SafeShutoff()                 |  |    +====================+
  | | - FFI management (MPU/PRCRS)   |  |
  | | - WDT feed (WDT0 + IC2)        |  |
  | | - Heartbeat generation          |  |
  | | - State machine (DRAMB)         |  |
  | +--------------------------------+  |
  |                                      |
  | EL1 (Non-Safety)                     |
  | +--------------------------------+  |
  | | Motor control (FOC, 16 kHz)    |  |
  | | Parameter management           |  |
  | | IPC (CPU1 data sink)           |  |
  | +--------------------------------+  |
  +====================================+
  
  Privilege boundary: EL2 code runs in Hypervisor mode.
  EL1 CANNOT access EL2 memory (EL2-MPU enforced).
  Domain transition: EL1 -> EL2 only via HVC trap or interrupt.
  EL2 -> EL1 via controlled ERET.
```

**EL2 (Hypervisor -- Safety Kernel ~2400 LOC):**
- Owns all safety peripherals (POEG, ADC1, CRC1, WDT0, CLMA, PFS)
- Executes diagnostic slices in 3-phase ISR scheduler
- Controls STO*_EN, MCU_WDI, HEARTBEAT GPIOs
- Cannot be preempted by EL1; highest privilege on CPU0

**EL1 (OS -- Non-Safety Motor Control):**
- FOC algorithm at 16 kHz (62.5 us ISR)
- No access to safety peripherals (EL2-MPU enforced)
- Can be preempted by EL2 at any time; budget-capped

**CPU1 (Subordinated):**
- EtherCAT protocol stack only
- CPU1_CTRL = 0 (hardware-subordinated at POST)
- No safety role; cannot influence safety decisions
- Communicates via IPC ring buffer (zero-trust)

---

### 4.3 Sub-Module: 3-Phase ISR Scheduler

The 3-phase architecture ensures deterministic execution: safety code always runs first (Phase A) and last (Phase C) around the non-safety motor control (Phase B). This makes timing FFI architectural rather than relying solely on runtime checks.

##### STO-SC_FW-015 -- 3-Phase Scheduler Design

| Req. No. | STO-SC_FW-015 | Name | 3-Phase Scheduler Design |
|----------|---------------|------|--------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-FFI-007, S-020, S-021, NS-003 |

**Description:**

ISR period: 62.5 us (16 kHz, triggered by GPT3 overflow)

```
  +------ Motion ISR (62.5 us = 16 kHz) -----------------------------------+
  |  Phase A (EL2, <= 3 us)  Phase B (EL1, <= 40 us)  Phase C (EL2, <= 12 us)|
  |  +------------------+   +---------------------+   +--------------------+ |
  |  | PRCRS read-back  |   | ADC -> Clarke->Park |   | IPC plausibility   | |
  |  | Stack canary     |   | PI controllers x3   |   | WDT0 feed          | |
  |  | ADC valid check  |   | SVPWM -> GPT compare|   | IC2 WDI toggle     | |
  |  | MCU_WDI toggle   |   |                     |   | slice_dispatch()   | |
  |  +------------------+   +---------------------+   | WCET monitor       | |
  |                                                    +--------------------+ |
  |                   Total WCET <= 55 us (headroom >= 7.5 us)                |
  +--------------------------------------------------------------------------+
```

**Per-Phase Budget Table:**

| Phase | Owner | WCET budget | Cycles @400 MHz | Content |
|-------|-------|-------------|-----------------|---------|
| A | EL2 | <= 3 us | 1,200 | PRCRS verify, stack canary, ADC valid, MCU_WDI toggle |
| B | EL1 | <= 40 us | 16,000 | FOC: ADC -> Clarke -> Park -> PI x3 -> SVPWM -> GPT |
| C | EL2 | <= 12 us | 4,800 | IPC check, WDT0 feed, IC2 toggle, slice_dispatch (<= 5 us), WCET check |
| Margin | -- | ~7.5 us | 3,000 | 12% headroom |
| **Total** | -- | **62.5 us** | **25,000** | -- |

`slice_dispatch()` executes one diagnostic slice per ISR, hard-capped at 5 us by PMU cycle counter. Overrun (>= 5.5 us) -> SafeShutoff(FAULT_SLICE_OVERRUN).

---

### 4.4 Sub-Module: POST Sequence

Power-On Self-Test establishes confidence that the hardware and firmware are functional before allowing motor operation. POST tests are deep and destructive (e.g., March C- overwrites RAM) -- they can only run at startup.

##### STO-SC_FW-016 -- POST Design

| Req. No. | STO-SC_FW-016 | Name | POST Design |
|----------|---------------|------|-------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-019, DIAG-004~013 |

**Description:** 15 sequential tests, total budget <= 500 ms:

| # | Test | Coverage | Time |
|---|------|----------|------|
| 1 | OTP counter check (>= 16 -> halt) | Catastrophic fault history | 5 ms |
| 2 | CPU STL full (37 idx x forceFail) | >= 90% CPU logic | 10-15 ms |
| 3 | ATCM March C- (512 KB, destructive) | >= 99% pattern sensitivity | 30 ms |
| 4 | BTCM March C- (64 KB, destructive) | >= 99% pattern sensitivity | 10 ms |
| 5 | ECC injection (SEC 1-bit + DED 2-bit) | ECC hardware logic | 10 ms |
| 6 | SYSRAM March C- (safety region) | >= 99% pattern sensitivity | 80 ms |
| 7 | Code CRC full (HW CRC1 over .s_text + .s_rodata) | 100% code integrity | 20 ms |
| 8 | CLMA self-check (force OOR, verify ELC trip) | Clock monitor path | 10 ms |
| 9 | POEG self-test (SSF write, verify GTSOS Hi-Z) | Shutdown actuator | 5 ms |
| 10 | ELC chain readback (verify all connections) | Event linkage | 5 ms |
| 11 | ADC1 threshold readback | Analog config | 5 ms |
| 12 | FFI lock (MPU + PRCRS + PFS + CPU1_CTRL) | Isolation baseline | 5 ms |
| 13 | STO Ch1 toggle (STO1_EN -> verify FB + analog) | Buffer Ch1 path | 80 ms |
| 14 | STO Ch2 toggle (STO2_EN -> verify FB + analog) | Buffer Ch2 path | 80 ms |
| 15 | BUF_TEST pulse (RZ_BUF_TEST -> FB_1 + FB_2) | Spare-line chain | 5 ms |
| | **Total** | | **<= 500 ms** |

Any single failure -> refuse READY, enter FAULT.

---

### 4.5 Sub-Module: Runtime Diagnostic Slices

Runtime diagnostics use a round-robin sliced approach: one short test per ISR, cycling through 11 diagnostic functions. This amortizes diagnostic CPU cost while ensuring each test fires within its required DTI.

##### STO-SC_FW-017 -- Runtime Slice Schedule Design

| Req. No. | STO-SC_FW-017 | Name | Runtime Slice Schedule Design |
|----------|---------------|------|-------------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-DIAG-014~022, S-020, S-021 |

**Description:** 11 diagnostic slices, round-robin, 1 per ISR in Phase C:

| ID | Slice | WCET | DTI | Description |
|----|-------|------|-----|-------------|
| 0 | CPU STL (1 idx/ISR) | <= 5 us | <= 100 ms | Cycles through R_CPU_Diag idx 0-36 |
| 1 | Code CRC (768 B/ISR) | <= 2 us | <= 100 ms | Incremental HW CRC1, full cycle ~2.6 ms |
| 2 | ECC SEC counter | <= 1 us | <= 100 ms | Degradation trending (threshold -> warning) |
| 3 | STO toggle test (Ch1/Ch2 alt.) | <= 5 us | <= 30 ms | Dual-criterion: digital FB + analog |
| 4 | BUF_TEST pulse | <= 3 us | <= 30 ms | RZ_BUF_TEST -> FB_1/FB_2 pattern verify |
| 5 | Power SW cross-check | <= 2 us | <= 10 ms | ADC1 AN100/AN101 vs tighter band |
| 6 | FFI config CRC | <= 4 us | <= 100 ms | MPU + PRCRS + PFS + POEG + CLMA + ELC registers |
| 7 | FPU STL (1 idx/ISR) | <= 3 us | <= 100 ms | Cycles through R_CPU_Diag idx 14-36 |
| 8 | Stack canary | <= 1 us | <= 100 ms | EL2 + EL1 + IRQ stack sentinels |
| 9 | Temperature (TSU) | <= 2 us | <= 100 ms | Junction-temp derating/fault |
| 10 | HEARTBEAT toggle | <= 1 us | <= 5 ms | GPIO flip to Safety PCBA |

Any slice failure -> SafeShutoff(fault_code).

---

### 4.6 Timing Analysis: Slice WCET vs DTI Proof

This section quantitatively demonstrates that the sliced diagnostic approach satisfies both the per-ISR WCET budget and the per-fault DTI requirement for SIL3.

##### STO-SC_FW-017A -- Timing Analysis and DTI Proof

| Req. No. | STO-SC_FW-017A | Name | Timing Analysis and DTI Proof |
|----------|----------------|------|-------------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-020, S-021, DIAG-014~022 |

**Description:**

**Dispatch Cycle:**

```
  ISR #N    ISR #N+1   ISR #N+2   ISR #N+3   ...   ISR #N+10   ISR #N+11
   |          |          |          |                  |            |
   v          v          v          v                  v            v
 slice_0   slice_1   slice_2   slice_3  ...        slice_10     slice_0
                                                                 (repeat)
```

- ISR period: T_ISR = 62.5 us (16 kHz)
- Slices in round-robin: N = 11 (IDs 0-10)
- Full cycle period: T_cyc = N x T_ISR = 11 x 62.5 us = 687.5 us

**Per-Slice DTI Verification:**

| ID | Slice | WCET (target) | Effective DTI | DTI req. | Margin |
|----|-------|---------------|---------------|----------|--------|
| 0 | CPU STL (37 idx) | <= 5 us | 37 x T_cyc = 25.4 ms | 100 ms | 3.9x |
| 1 | Code CRC (42 sub-slices) | <= 2 us | 42 x T_cyc = 28.9 ms | 100 ms | 3.5x |
| 2 | ECC SEC counter | <= 1 us | T_cyc = 0.69 ms | 100 ms | 145x |
| 3 | STO toggle (Ch1+Ch2) | <= 5 us | 2 x T_cyc = 1.4 ms | 30 ms | 21x |
| 4 | BUF_TEST | <= 3 us | T_cyc = 0.69 ms | 30 ms | 43x |
| 5 | Power cross-check | <= 2 us | T_cyc = 0.69 ms | 10 ms | 14x |
| 6 | FFI CRC (4 sub-slices) | <= 4 us | 4 x T_cyc = 2.75 ms | 100 ms | 36x |
| 7 | FPU STL (23 idx) | <= 3 us | 23 x T_cyc = 15.8 ms | 100 ms | 6.3x |
| 8 | Stack canary | <= 1 us | T_cyc = 0.69 ms | 100 ms | 145x |
| 9 | Temperature | <= 2 us | T_cyc = 0.69 ms | 100 ms | 145x |
| 10 | Heartbeat | <= 1 us | T_cyc = 0.69 ms | 5 ms | 7.2x |

All effective DTIs are well within their requirements. Closest margin: slice #0 (CPU STL) at 3.9x.

**Worst-Case Fault Reaction Time (for STO chain):**

```
  T_DIAG_max = T_DTI(slice #3) + T_decide + T_reaction(SafeShutoff)
             = 1.4 ms + <= 100 us + <= 100 ns (POEG SSF)
             = ~1.5 ms  << 30 ms requirement
```

Hardware-reaction faults (ADC1 CMPA/CMPB, CLMA, POE0#/POE10#) bypass the slice path entirely and reach Hi-Z in < 1 us.

**Jitter Bounds:**

| Source | Bound | Mitigation |
|--------|-------|------------|
| Cache miss on EL2 | <= 0.5 us | .s_text pinned in ATCM (zero-wait) |
| Interrupt nesting | None | EL2 ISR = highest priority, non-reentrant |
| EL1 preemption of EL2 | None | EL1 cannot preempt EL2 |
| CPU0 vs CPU1 bus contention | <= 0.2 us | Master MPU + bus arbitration |
| ECC scrub | <= 0.1 us | Hardware-only, non-blocking |

---

### 4.7 Sub-Module: SafeShutoff Procedure

SafeShutoff is the single entry point for all firmware-detected faults. It is designed to be bounded (no infinite watchdog-feed loop) and to achieve immediate hardware cutoff via POEG before performing any logging.

##### STO-SC_FW-018 -- SafeShutoff Design

| Req. No. | STO-SC_FW-018 | Name | SafeShutoff Design |
|----------|---------------|------|--------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-022, S-023, S-005 |

**Description:**

```c
void SafeShutoff(uint32_t fault_code) {
    /* Step 1: hardware cutoff (< 100 ns) */
    POEG0_SSF = 1; POEG1_SSF = 1; POEG2_SSF = 1;
    GPIO_STO1_EN = LOW;
    GPIO_STO2_EN = LOW;

    /* Step 2: stop feeding WDT0 (will bite <= 10 ms) */
    /* MCU_WDI continues briefly for logging window */

    /* Step 3: confirm cutoff via dual feedback */
    DRAMB_Write(&fault_log, fault_code);
    verify_sto1_rz_fb_low();
    verify_adc1_an100_below_threshold();

    /* Step 4: OTP catastrophic counter (if applicable) */
    if (is_catastrophic(fault_code)) otp_burn_catcount();

    /* Step 5: bounded fault-hold (<= 200 ms), then release IC2 */
    bounded_hold_with_wdi_toggle(200 /*ms*/);

    /* Step 6: stop all watchdog feeds -> IC2 bites within 1.6 s */
    for (;;) { __asm volatile("wfe"); }
}
```

Execution sequence (formal):
1. **POEG_SSF_ASSERT()**: Write SSF to POEG0/POEG1/POEG2 (< 100 ns, hardware)
2. **GPIO_STO_DISABLE()**: Set STO1_EN=0, STO2_EN=0
3. **WDT0_STOP_FEED()**: Skip window feed -> NMI in <= 10 ms
4. **DRAMB_LOG(code)**: Write fault code + timestamp to DRAMB
5. **VERIFY_SAFE_STATE()**: Read STO*_RZ_FB + AN100/AN101 -> confirm Hi-Z
6. **OTP_CHECK()**: If catastrophic category -> burn OTP fuse counter
7. **BOUNDED_HOLD(200 ms)**: Allow fault logging window for EtherCAT
8. **WFE_LOOP()**: Enter infinite low-power loop
   - IC2 WDT bites within 1.6 s -> FUSA_RST -> full MCU reset
   - MCU reset -> GPIOs default -> safe state maintained

**Key safety properties:**
- No infinite wdt_feed() loop -- IC2 always terminates the state
- WDT0 bites at <= 10 ms as first reset attempt
- IC2 is last-resort at 1.6 s if WDT0 mechanism itself has failed
- MCU reset -> GPIOs default -> STO active by hardware
- POST refuses READY if OTP counter >= 16 (15 catastrophic faults allowed lifetime)

---

### 4.8 Sub-Module: Certified Self-Test Library

##### STO-SC_FW-019 -- CPU STL Integration Design

| Req. No. | STO-SC_FW-019 | Name | CPU STL Integration Design |
|----------|---------------|------|-----------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-014, DIAG-004, DIAG-014, DIAG-021 |

**Description:**

Library: Renesas SelfTest Free V1.00 (r30uz0158)
Certificate: TUV SUD IEC 61508 SIL3/SC3
Usage model: UNMODIFIED (binary library linked as-is)

API: `void R_CPU_Diag(uint32_t index, uint32_t forceFail, int32_t *result)`
- index: 0-36 (37 test patterns)
- forceFail: 0 = inject error (expect CPU_FAIL=0); !=0 = normal (expect CPU_PASS=1)
- result: CPU_PASS or CPU_FAIL

| Phase | Mode | Indices | forceFail | Coverage |
|-------|------|---------|-----------|----------|
| POST | Full sweep | 0-36 | Both 0 and !=0 (bilateral) | >= 90% |
| Runtime (slice #0) | 1 idx/ISR | 0-36 (round-robin) | Normal only (!=0) | >= 90% |
| Runtime (slice #7) | 1 idx/ISR | 14-36 (FPU only) | Normal only (!=0) | >= 90% FPU |

Constraints: interrupts disabled during R_CPU_Diag call; banked registers (idx 6/7) require processor mode switch.

---

### 4.9 Sub-Module: RAM Integrity

##### STO-SC_FW-020 -- RAM Integrity Design

| Req. No. | STO-SC_FW-020 | Name | RAM Integrity Design |
|----------|---------------|------|----------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-DIAG-005, DIAG-006, DIAG-016, FFI-006 |

**Description:** Three complementary mechanisms (ECC-first strategy):

| Phase | Method | Coverage | CPU cost |
|-------|--------|----------|----------|
| POST | March C- (destructive, 6 patterns) on ATCM/BTCM/SYSRAM | >= 99% pattern sensitivity | ~120 ms |
| POST | ECC injection test (1-bit SEC + 2-bit DED) | Validates ECC hardware | ~10 ms |
| Runtime | Hardware ECC SEC-DED always-on | >= 99% per IEC 61508-7 A.5.4 | **Zero** (hardware inline) |
| Runtime | ECC SEC counter monitor (slice #2) | Degradation trending | < 1 us/ISR |
| Runtime | DRAMB dual-storage validation | Single-bit + stuck-at + coupling | Per access |

**DRAMB layout:**

| Region | Address range | Content |
|--------|---------------|---------|
| A (primary) | 0x10000000 - 0x1000FFFF | Safety variables (value) |
| B (complement) | 0x10010000 - 0x1001FFFF | Bitwise-inverted copies (~value) |

Read operation: validate `value == ~complement`; mismatch -> SafeShutoff(FAULT_DRAMB).
Separation >= 64 KB ensures diverse physical bit-cell locations.

**Why no runtime March test?** March C- requires disabling ECC + cache + interrupts -- unacceptable for 16 kHz motor control (would miss 19+ ISR deadlines during a 120 ms march). The ECC-first strategy leverages hardware ECC as continuous coverage equivalent.

---

### 4.10 Sub-Module: Code Integrity

##### STO-SC_FW-021 -- Code CRC Design

| Req. No. | STO-SC_FW-021 | Name | Code CRC Design |
|----------|---------------|------|-----------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-DIAG-007, DIAG-015 |

**Description:**

Hardware: CRC1 peripheral (CRC-16 CCITT polynomial, safety domain)

| Phase | Method | Scope | Time |
|-------|--------|-------|------|
| POST | Full CRC in one pass | Entire .s_text + .s_rodata | ~20 ms |
| Runtime (slice #1) | Incremental 768 B/ISR via HW CRC1 | Same scope, rotating window | Full cycle ~2.6 ms |

Reference CRC: generated at link time by IAR, stored as `__checksum_s` in Flash.
Mismatch -> SafeShutoff(FAULT_RAMC).
CRC1 peripheral owned exclusively by EL2 (MPU protected, EL1 cannot access).

---

## 5. Freedom From Interference (FFI) Design

Freedom From Interference is a fundamental IEC 61508 requirement: it must be demonstrated that non-safety functions (EL1 motor control, CPU1 EtherCAT, DMA peripherals) cannot, in any failure mode, compromise safety function integrity. The FFI design uses 11 defense layers so that any single barrier failure leaves at least one other active.

### 5.1 FFI Threat Model

##### STO-SC_FW-022 -- 11-Layer FFI Architecture

| Req. No. | STO-SC_FW-022 | Name | 11-Layer FFI Architecture |
|----------|---------------|------|---------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-FFI-001~007 |

**Description:**

**Threat Model (what FFI must prevent):**

| # | Threat | Source | Worst-case (without FFI) |
|---|--------|--------|--------------------------|
| T1 | Wild pointer writes EL2 RAM | EL1 bug | DRAMB corruption, flag overwrite |
| T2 | EL1 executes safety routine | Stack overflow / ROP | Bypass EL2 checks |
| T3 | EL1 writes POEG/ADC/CLMA regs | EL1 driver bug | Disable HW reaction |
| T4 | CPU1 writes safety SRAM | CPU1 firmware bug | Same as T1 |
| T5 | DMA/GMAC/USB writes safety SRAM | Peripheral DMA bug | Same as T1 |
| T6 | EL1 reconfigures safety GPIO | PFS write | Disable STO output |
| T7 | EL1 disables WDT0 or IC2 WDI | GPIO/WDT writes | Defeat watchdog |
| T8 | Stack overflow EL1 -> overrun | Recursion / size | Corrupt IPC boundary |
| T9 | Latent drift of MPU/PRCRS config | SEU / write glitch | Silent loss of protection |
| T10 | EL1 starves EL2 (timing) | Long EL1 ISR | Missed WDT feed, slice overrun |

**Defense-in-Depth Layers:**

| L | Mechanism | Threats addressed | Type |
|---|-----------|-------------------|------|
| L1 | EL2 privilege (ARMv8-R hardware) | T1, T2 | HW spatial |
| L2 | EL2-MPU (7 regions, safety memory/code/periph) | T1, T2, T3, T6, T7 | HW spatial |
| L3 | EL1-MPU (sub-isolates EL1 modules) | T8 | HW spatial |
| L4 | CPU1_CTRL = 0 (hardware subordination) | T4 | HW spatial |
| L5 | PRCRS write-protection (key 0xA5) | T3, T6, T7, T9 | HW config |
| L6 | PFS pin lock (safety GPIOs) | T6 | HW config |
| L7 | Master MPU x6 (bus-level whitelist) | T4, T5 | HW spatial |
| L8 | FFI config CRC (slice #6) | T9 latent drift | SW runtime |
| L9 | Stack canaries (slice #8) | T8 spatial backstop | SW runtime |
| L10 | WCET monitor + slice hard cap (5 us) | T10 timing | HW PMU + SW |
| L11 | WDT0 (windowed) + IC2 external WDT | T10 ultimate fallback | HW + HW |

All layers configured at POST, locked, and verified at runtime.

---

### 5.2 EL2-MPU Configuration

##### STO-SC_FW-023 -- EL2-MPU Region Design

| Req. No. | STO-SC_FW-023 | Name | EL2-MPU Region Design |
|----------|---------------|------|-----------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-FFI-001, DIAG-013, DIAG-020 |

**Description:**

| Region | Base | Size | Contents | EL2 access | EL1 access |
|--------|------|------|----------|------------|------------|
| 0 (BG) | 0x00000000 | 4 GB | Background (default deny) | DENY | DENY |
| 1 | ATCM .s_text | ~4 KB | Safety executable code | RX | No access |
| 2 | ATCM .s_rodata | ~2 KB | Safety constants + CRC ref | RO | No access |
| 3 | SYSRAM 0x10000000 | 64 KB | .s_data/.s_bss (safety RAM) | RW | No access |
| 4 | SYSRAM 0x10010000 | 64 KB | DRAMB complement mirror | RW | No access |
| 5 | 0x80000000 | 256 KB | Safety peripheral aperture | RW (device) | No access |
| 6 | SYSRAM 0x10100000 | 4 KB | IPC shared ring buffer | RW | RW (validated) |

EL1 access to denied region -> synchronous abort -> EL2 -> SafeShutoff(FAULT_MPU_VIOLATION).
Locked at POST by HPRLAR.EN bit. Readback verified in FFI CRC slice #6.

---

### 5.3 Master MPU Configuration

##### STO-SC_FW-024 -- Master MPU Design

| Req. No. | STO-SC_FW-024 | Name | Master MPU Design |
|----------|---------------|------|-------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-FFI-002 |

**Description:** Bus-level firewall based on AXI master ID.

| Master | Allowed Write Region | Safety memory? | Violation action |
|--------|---------------------|----------------|------------------|
| CPU0 (EL2) | Full access | Yes | -- |
| CPU0 (EL1) | Non-safety SYSRAM + peripheral | **No** | Bus-fault -> SafeShutoff |
| CPU1 | EtherCAT RAM + peripheral | **No** | Bus-fault -> SafeShutoff |
| GMAC-0 DMA | Network DMA descriptors + buffers | **No** | Bus-fault |
| GMAC-1 DMA | Network DMA buffers | **No** | Bus-fault |
| USB DMA | USB ring buffers | **No** | Bus-fault |
| GDMA | Non-safety regions only | **No** | Bus-fault |

6 programmable regions, configured at POST, locked via MMPUCR.
Unauthorized access -> bus error exception -> SafeShutoff(FAULT_MMPU_VIOLATION).

---

### 5.4 Timing FFI Design

##### STO-SC_FW-025 -- Timing Budget Enforcement

| Req. No. | STO-SC_FW-025 | Name | Timing Budget Enforcement |
|----------|---------------|------|---------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-FFI-007, NS-003 |

**Description:**

The PMU (Performance Monitoring Unit) cycle counter enforces hard timing budgets. EL1 cannot disable or reset the PMU (EL2-owned).

| Phase | Budget | Cycles @400 MHz | Enforcement |
|-------|--------|-----------------|-------------|
| A (EL2) | 3 us | 1,200 | Self-measured (sanity only) |
| B (EL1) | 40 us | 16,000 | PMU check in Phase C: exceeded -> SafeShutoff |
| C (EL2) | 12 us | 4,800 | Includes slice_dispatch (hard-capped 5 us) |
| Margin | ~7.5 us | 3,000 | 12% headroom below T_ISR |
| **Total ISR** | **62.5 us** | **25,000** | GPT3 overflow period |

Enforcement in Phase C:
- Read PMU at EL1 -> EL2 transition
- If elapsed > 16,000 (Phase B budget) -> SafeShutoff(FAULT_SLICE_OVERRUN)
- EL1 CANNOT disable PMU (EL2 owns PMU config registers)
- Verified by static WCET analysis + runtime measurement (PMU logging in debug builds)

---

### 5.5 Runtime FFI Verification (Slice #6)

Every 100 ms, slice #6 computes a CRC-16 over the following configuration register snapshot and compares it against the DRAMB-stored reference:

- All 7 EL2-MPU region descriptors (base, size, attribute)
- All 6 Master MPU configuration blocks
- PRCRS lock state
- CPU1_CTRL
- POEG0/1/2 config registers
- ADC1 CMPA/CMPB threshold registers
- CLMA0-3 setup
- ELC ECMRx (event matrix)
- PFS lock register

Mismatch -> SafeShutoff(FAULT_FFI_DRIFT). This catches T9 (latent drift from SEU or unauthorized writes that slipped past L1-L6).

---

## 6. Communication Protocol (IPC)

### 6.1 Communication Architecture

##### STO-SC_FW-026 -- CPU0-CPU1 IPC Design

| Req. No. | STO-SC_FW-026 | Name | CPU0-CPU1 IPC Design |
|----------|---------------|------|----------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-NS-006 |

**Description:**

CPU0 (EL2) <-> CPU1 communication via shared SYSRAM mailbox (4 KB at 0x10100000).

Architecture: Zero-trust model (CPU1 is untrusted).
CPU1 provides: EtherCAT state, torque command, STO request relay.
CPU0 provides: fault status, diagnostic results, heartbeat echo.

**CRITICAL: CPU1 data NEVER enters a safety decision directly.** CPU1 is a data sink/source only; all safety decisions are made exclusively from hardware inputs (GPIO, ADC, POEG) and EL2 internal state.

---

### 6.2 Data Format and Safety Measures

##### STO-SC_FW-027 -- IPC Packet Format

| Req. No. | STO-SC_FW-027 | Name | IPC Packet Format |
|----------|---------------|------|-------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-NS-006 |

**Description:**

Frame format: `[Header: 4B] [Payload: var] [CRC-32: 4B] [SeqNo: 4B] [Timestamp: 4B]`

Safety measures:
1. CRC-32 (0x04C11DB7) over header+payload
2. Monotonic sequence number (detect lost/duplicate/reordered)
3. Freshness timestamp (timeout = 10 ms)
4. Service whitelist (only permitted commands)

Validation in EL2:
- CRC mismatch -> discard + error counter
- SeqNo gap > 3 -> discard + warning
- Stale > 10 ms -> discard
- Unknown service -> discard
- N=10 consecutive failures -> degrade (stop CPU1 commands)

---

### 6.3 Safety PCBA Discrete Signals

Communication between Power PCBA and Safety PCBA uses discrete hardware signals (no serial protocol). All signals have fail-safe pull-down/pull-up ensuring that connector disconnect -> safe state.

| Signal | Direction | Purpose | Fail-safe state |
|--------|-----------|---------|-----------------|
| SF_MCU1_EN | Safety PCBA -> IC23.A | Ch1 STO permission | LOW (pull-down) = safe |
| SF_MCU2_EN | Safety PCBA -> IC23.B | Ch2 STO permission | LOW (pull-down) = safe |
| HEARTBEAT | Power PCBA -> Safety PCBA | CPU0 liveness | No toggle = fault |
| SF_MCU1_BUF_TEST | Safety PCBA -> Power PCBA | Ch1 buffer diagnostic stimulus | -- |
| SF_MCU1_BUF_FB | Power PCBA -> Safety PCBA | Ch1 buffer diagnostic echo | -- |
| SF_MCU2_BUF_TEST | Safety PCBA -> Power PCBA | Ch2 buffer diagnostic stimulus | -- |
| SF_MCU2_BUF_FB | Power PCBA -> Safety PCBA | Ch2 buffer diagnostic echo | -- |

---

## 7. Applied Measures to Control Systematic Faults

### 7.1 Measures for Hardware Design (IEC 61508-2, Table A.15)

| # | Technique/Measure | IEC 61508-7 | SIL3 | Used | Summary |
|---|-------------------|-------------|------|------|---------|
| 1 | Program sequence monitoring | A.9 | HR | Yes | WDT0 windowed + IC2 external WDT |
| 2 | Failure detection by online monitoring | A.1.1 | R | Yes | 11 runtime diagnostic slices |
| 3 | Tests by redundant hardware | A.2.1 | R | Yes | Dual buffer IC10/IC11 + dual FB |
| 4 | Code protection | A.6.2 | R | Yes | CRC-16 POST + runtime |
| 5 | Diverse hardware | B.1.4 | -- | Yes | Different VCC (5V/3.3V) for IC10/IC11 |
| 6 | Failure assertion programming | C.3.3 | HR | Yes | POST forceFail for all STL |
| 7 | Modular approach | C.2.1 | HR | Yes | EL2/EL1 separation, slice architecture |

### 7.2 Measures for Environmental Stress (IEC 61508-2, Table A.16)

| # | Technique/Measure | IEC 61508-7 | SIL3 | Used | Summary |
|---|-------------------|-------------|------|------|---------|
| 1 | Voltage protection | A.8 | M | Yes | ADC1 HW compare + SW monitoring |
| 2 | Energy/information separation | A.11.1 | M | Yes | PCB layout per schematic rules |
| 3 | Interference immunity | A.11.3 | M | Yes | ESD/EMC design per CE |
| 4 | Physical environment | A.14 | M | Yes | Operating temp -10..+70 C |
| 5 | Temperature measures | A.10 | HR | Yes | TSU + thermal shutdown in IGBT driver |
| 6 | Idle current principle | A.1.5 | R | Yes | STO*_EN default LOW (safe) |

### 7.3 Measures for Operational Failures (IEC 61508-2, Table A.17)

| # | Technique/Measure | IEC 61508-7 | SIL3 | Used | Summary |
|---|-------------------|-------------|------|------|---------|
| 1 | Modification protection | B.4.8 | M | Yes | PRCRS + PFS + CRC verification |
| 2 | Online monitoring | A.1.1 | R | Yes | FFI CRC runtime slice |
| 3 | Input acknowledgement | B.4.9 | R | Yes | POST readback all config |
| 4 | MISRA C:2023 | C.2.6 | HR | Yes | Zero deviations, Coverity |
| 5 | MC/DC coverage >= 80% | C.5.1 | HR | Yes | Unit test for all EL2 code |

### 7.4 Software Development Process

##### STO-SC_FW-028 -- SW Development Process

| Req. No. | STO-SC_FW-028 | Name | SW Development Process |
|----------|---------------|------|------------------------|
| History | 2026-05-14: initial | SRS Link | STO-SRS_FW-S-013, NS-004, NS-005, S-024, S-025 |

**Description:**
- Toolchain: IAR EWARMFS 9.20.3 (IEC 61508-3 qualified)
- Language: C99 subset per MISRA C:2023 (zero deviations)
- Static analysis: Coverity (run on every commit, zero new defects policy)
- Unit test: MC/DC coverage >= 80% for all EL2 modules
- Integration test: HIL with fault injection (POEG/ADC/GPIO/ELC)
- Version control: Git with branching and tagging
- Traceability: SRS -> SC -> Code -> Test (bi-directional)
- Review: Peer code review mandatory for all safety code changes
- Configuration management: Release artifacts signed + CRC-protected
- Qualification evidence: Tool qualification per IEC 61508-3 Sec. 7.4.4

---

## 8. Traceability Matrix (SC -> SRS)

| SC Design Element | SRS Requirement(s) | Verification |
|-------------------|---------------------|--------------|
| STO-SC_FW-001 | STO-SRS_FW-S-001, S-002, S-008 | Design review |
| STO-SC_FW-002 | STO-SRS_FW-S-001, S-002, S-005 | Functional test |
| STO-SC_FW-003 | STO-SRS_FW-S-003~S-009 | FMEDA + timing |
| STO-SC_FW-004 | STO-SRS_FW-S-008, S-009 | FMEDA |
| STO-SC_FW-004A | STO-SRS_FW-S-012, FFI-001~007 | Review + POST test |
| STO-SC_FW-005 | STO-SRS_FW-S-015~S-018, DIAG-001~003 | Review |
| STO-SC_FW-006 | STO-SRS_FW-S-017, DIAG-001 | Integration test |
| STO-SC_FW-007 | STO-SRS_FW-DIAG-001, 002, 011 | Fault injection |
| STO-SC_FW-008 | STO-SRS_FW-DIAG-003, DIAG-008 | Fault injection |
| STO-SC_FW-009 | STO-SRS_FW-S-015, S-016, S-018 | Review + HW test |
| STO-SC_FW-010 | STO-SRS_FW-DIAG-017, 018, 011, 012 | Integration test |
| STO-SC_FW-011 | STO-SRS_FW-S-020 | Timing test |
| STO-SC_FW-012 | STO-SRS_FW-S-016 | Integration test |
| STO-SC_FW-012A | STO-SRS_FW-DIAG-001~003, S-015~018 | FMEDA + review |
| STO-SC_FW-013 | STO-SRS_FW-S-005, S-019, S-022, S-023 | Functional test |
| STO-SC_FW-014 | STO-SRS_FW-S-012, FFI-001, FFI-003, NS-001 | Review + test |
| STO-SC_FW-015 | STO-SRS_FW-FFI-007, S-020, S-021, NS-003 | WCET analysis |
| STO-SC_FW-016 | STO-SRS_FW-S-019, DIAG-004~013 | Unit test |
| STO-SC_FW-017 | STO-SRS_FW-DIAG-014~022, S-020, S-021 | Integration test |
| STO-SC_FW-017A | STO-SRS_FW-S-020, S-021, DIAG-014~022 | WCET measurement |
| STO-SC_FW-018 | STO-SRS_FW-S-022, S-023, S-005 | Fault injection + timing |
| STO-SC_FW-019 | STO-SRS_FW-S-014, DIAG-004, 014, 021 | Unit test |
| STO-SC_FW-020 | STO-SRS_FW-DIAG-005, 006, 016, FFI-006 | Fault injection |
| STO-SC_FW-021 | STO-SRS_FW-DIAG-007, DIAG-015 | Unit test |
| STO-SC_FW-022 | STO-SRS_FW-FFI-001~007 | Negative test |
| STO-SC_FW-023 | STO-SRS_FW-FFI-001, DIAG-013, 020 | MPU violation test |
| STO-SC_FW-024 | STO-SRS_FW-FFI-002 | Bus-fault injection |
| STO-SC_FW-025 | STO-SRS_FW-FFI-007, NS-003 | WCET + measurement |
| STO-SC_FW-026 | STO-SRS_FW-NS-006 | Integration test |
| STO-SC_FW-027 | STO-SRS_FW-NS-006 | Unit test |
| STO-SC_FW-028 | STO-SRS_FW-S-013, NS-004, 005, S-024, 025 | Audit |

---

*-- End of Document --*