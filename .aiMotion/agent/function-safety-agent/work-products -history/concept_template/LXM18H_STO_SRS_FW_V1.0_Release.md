# Safety Requirement Specification (SRS)

## LXM18H STO SIL3 -- Firmware Safety Requirements

**Document:** LXM18H_STO_SRS_FW_V1.0
**Version:** V1.0 (Initial Release)
**Status:** Released
**Date:** 2026-05-15
**Classification:** Confidential -- Schneider Electric

| Role | Name | Date |
|------|------|------|
| Author | Functional Safety Team -- FW | 2026-05-15 |
| Review | (TBD) | |
| Approval | (TBD) | |

---

## 1. Introduction

This document specifies the firmware safety requirements for the Safe Torque Off (STO) function implemented on the Power PCBA of the LXM18H EtherCAT servo drive. Requirements are derived from the Safety Concept LXM18H_STO_SC_FW_V1.0_Release.

The STO function is classified SIL 3 per IEC 61508 / IEC 61800-5-2. The MCU is RZ/T2M (R9A07G075M28GBG, dual Cortex-R52, ARMv8-R). Safety firmware executes at CPU0 EL2 (Hypervisor privilege). Non-safety motor control executes at CPU0 EL1.

**Requirement ID convention:**
- **STO-SRS_FW-S-xxx**: Safety requirement
- **STO-SRS_FW-NS-xxx**: Non-safety requirement
- **STO-SRS_FW-FFI-xxx**: Freedom From Interference requirement
- **STO-SRS_FW-DIAG-xxx**: Diagnostic requirement

---

## 2. Safety-Related Requirements

### 2.1 Standards

| ID | Reference |
|----|-----------|
| [N1] | IEC 61508:2010 -- Functional safety of E/E/PE systems |
| [N2] | IEC 61800-5-2:2016 -- Safety requirements for power drive systems |
| [N3] | IEC 62061:2021 -- Safety of machinery |
| [SC] | LXM18H_STO_SC_FW_V1.0_Release -- Safety Concept (parent document) |

### 2.2 Description of Safety Function

#### STO-SRS_FW-S-001 -- Safe State Definition

| Req. No. | STO-SRS_FW-S-001 | Name | Safe State Definition |
|----------|---------------|------|----------------------|
| History | 2026-05-15: initial | | |

**Description:** The safe state is defined as: all 6 PWM output lines (UH, VH, WH, UL, VL, WL) at high-impedance (Hi-Z), resulting in no gate drive to the IGBT bridge and zero motor torque. This is achieved by deasserting OE on IC10 and/or IC11 (74HCT541 series-cascade buffers).

**Rationale:** SC Sec.2.2

---

#### STO-SRS_FW-S-002 -- Safety Function -- STO

| Req. No. | STO-SRS_FW-S-002 | Name | Safety Function -- STO |
|----------|---------------|------|-----------------------|
| History | 2026-05-15: initial | | |

**Description:** The STO function shall remove the ability to generate torque by placing all PWM outputs in Hi-Z state upon: (a) external STO request (SF_MCU*_EN = LOW), (b) firmware command (STO*_EN = LOW), or (c) detected internal fault (via SafeShutoff).

The safe state shall be maintained until an explicit reset handshake is received.

**Rationale:** SC Sec.2.1, Sec.4.1

---

#### STO-SRS_FW-S-003 -- Response Time

| Req. No. | STO-SRS_FW-S-003 | Name | Response Time |
|----------|---------------|------|---------------|
| History | 2026-05-15: initial | | |

**Description:** The maximum time from STO request assertion to motor torque = 0 shall be: T_REACT <= 20 ms.

**Rationale:** SC Sec.2.2, IEC 61800-5-2 Table 4

---

#### STO-SRS_FW-S-004 -- Fault Reaction Time

| Req. No. | STO-SRS_FW-S-004 | Name | Fault Reaction Time |
|----------|---------------|------|---------------------|
| History | 2026-05-15: initial | | |

**Description:** The maximum time from internal fault detection to safe state entry shall be: T_DIAG <= 30 ms. For hardware-reaction faults (ADC1/CLMA/OC via ELC->POEG2): <= 1 us.

**Rationale:** SC Sec.2.2, Sec.3.8.4

---

#### STO-SRS_FW-S-005 -- Fault Reaction

| Req. No. | STO-SRS_FW-S-005 | Name | Fault Reaction |
|----------|---------------|------|----------------|
| History | 2026-05-15: initial | | |

**Description:** Any detected internal fault shall lead to safe state via SafeShutoff() procedure. The fault state shall be latched (irreversible without external reset). If the fault is classified catastrophic, an OTP counter shall be incremented.

**Rationale:** SC Sec.4.1, Sec.4.13

---

#### STO-SRS_FW-S-006 -- Operation Mode

| Req. No. | STO-SRS_FW-S-006 | Name | Operation Mode |
|----------|---------------|------|----------------|
| History | 2026-05-15: initial | | |

**Description:** The STO function operates in high-demand / continuous mode per IEC 61508-4.

**Rationale:** IEC 61800-5-2 Sec.4.2

---

#### STO-SRS_FW-S-007 -- Proof Test Interval

| Req. No. | STO-SRS_FW-S-007 | Name | Proof Test Interval |
|----------|---------------|------|---------------------|
| History | 2026-05-15: initial | | |

**Description:** PTI = 20 years. No periodic proof test shall be required during service life.

**Rationale:** SC Sec.2.2

---

#### STO-SRS_FW-S-008 -- Safety Integrity Parameters

| Req. No. | STO-SRS_FW-S-008 | Name | Safety Integrity Parameters |
|----------|---------------|------|-----------------------------|
| History | 2026-05-15: initial | | |

**Description:**
- SIL: 3
- Architecture: 1oo2D (series-cascade IC10->IC11 + CPU0 diagnostic)
- HFT: 1
- SFF: >= 99 %
- SC: 3 (systematic capability)
- DC per channel: >= 90 %

**Rationale:** SC Sec.2.2

---

#### STO-SRS_FW-S-009 -- PFH Allocation

| Req. No. | STO-SRS_FW-S-009 | Name | PFH Allocation |
|----------|---------------|------|----------------|
| History | 2026-05-15: initial | | |

**Description:** PFH <= 5e-8 /h (50 % of total STO safety chain budget). Beta factor <= 5 % (per IEC 61508-6 Annex D).

**Rationale:** SC Sec.2.2

---

#### STO-SRS_FW-S-010 -- DTI -- STO Path Diagnostics

| Req. No. | STO-SRS_FW-S-010 | Name | DTI -- STO Path Diagnostics |
|----------|---------------|------|-----------------------------|
| History | 2026-05-15: initial | | |

**Description:** Diagnostic Test Interval for the STO signal path (buffer, power rail, toggle test): DTI <= 30 ms.

**Rationale:** SC Sec.3.8.4, Sec.4.4

---

#### STO-SRS_FW-S-011 -- DTI -- CPU / RAM / Code Diagnostics

| Req. No. | STO-SRS_FW-S-011 | Name | DTI -- CPU / RAM / Code Diagnostics |
|----------|---------------|------|-------------------------------------|
| History | 2026-05-15: initial | | |

**Description:** Diagnostic Test Interval for CPU STL, RAMC CRC, ECC, FPU, FFI config: DTI <= 100 ms.

**Rationale:** SC Sec.4.4

---

## 3. Technical Data

### 3.1 Functional Safety / Platform

#### STO-SRS_FW-S-012 -- MCU Platform

| Req. No. | STO-SRS_FW-S-012 | Name | MCU Platform |
|----------|---------------|------|--------------|
| History | 2026-05-15: initial | | |

**Description:** The safety firmware shall execute on RZ/T2M (R9A07G075M28GBG), Cortex-R52 r1p2, ARMv8-R architecture. All safety code shall execute at CPU0 EL2 (Hypervisor privilege level). Non-safety code shall execute at CPU0 EL1. CPU1 shall be hardware-subordinated (CPU1_CTRL = 0).

**Rationale:** SC Sec.2.3.1, Sec.2.3.2

---

#### STO-SRS_FW-S-013 -- Toolchain Qualification

| Req. No. | STO-SRS_FW-S-013 | Name | Toolchain Qualification |
|----------|---------------|------|-------------------------|
| History | 2026-05-15: initial | | |

**Description:** The production build shall use IAR EWARMFS 9.20.3 (qualified per IEC 61508-3 Sec.7.4.4). No other toolchain version shall be used for production binaries.

**Rationale:** SC Sec.6

---

#### STO-SRS_FW-S-014 -- Certified Self-Test Library

| Req. No. | STO-SRS_FW-S-014 | Name | Certified Self-Test Library |
|----------|---------------|------|-----------------------------|
| History | 2026-05-15: initial | | |

**Description:** The firmware shall use Renesas SelfTest Free V1.00 (r30uz0158) unmodified for CPU, RAMD, and RAMC diagnostics. This library is TUV SUD certified to IEC 61508 SIL3/SC3.

API: `void R_CPU_Diag(uint32_t index, uint32_t forceFail, int32_t *result)`
forceFail polarity: 0 = inject error; !=0 = normal.

**Rationale:** SC Sec.4.7, HC3

---

### 3.2 Inputs / Outputs

#### STO-SRS_FW-S-015 -- Safety Outputs

| Req. No. | STO-SRS_FW-S-015 | Name | Safety Outputs |
|----------|---------------|------|----------------|
| History | 2026-05-15: initial | | |

**Description:**
- STO1_EN (GPIO output, active HIGH via optocoupler PC3 -> IC23.A -> IC10 OE)
- STO2_EN (GPIO output, active HIGH via optocoupler PC4 -> IC23.B -> IC11 OE)
- MCU_WDI (GPIO output, toggle to IC2 TPS3823 external WDT)
- HEARTBEAT (GPIO output, toggle to Safety PCBA)

Default state on reset: STO*_EN = LOW (pull-down), HEARTBEAT = LOW.

**Rationale:** SC Sec.3.7

---

#### STO-SRS_FW-S-016 -- Safety Inputs (Digital)

| Req. No. | STO-SRS_FW-S-016 | Name | Safety Inputs (Digital) |
|----------|---------------|------|-------------------------|
| History | 2026-05-15: initial | | |

**Description:**
- STO1_RZ_FB (GPIO input) -- Ch1 buffer output state feedback
- STO2_RZ_FB (GPIO input) -- Ch2 buffer output state feedback
- RZ_BUF_TEST_FB_1 (GPIO input) -- Ch1 buffer pulse-test echo
- RZ_BUF_TEST_FB_2 (GPIO input) -- Ch2 buffer pulse-test echo
- POE0# (P01_4, input) -- N-side over-current trip (active LOW)
- POE10# (P04_4, input) -- P-side over-current trip (active LOW)

**Rationale:** SC Sec.3.5, Sec.3.6, Sec.3.2

---

#### STO-SRS_FW-S-017 -- Safety Inputs (Analog)

| Req. No. | STO-SRS_FW-S-017 | Name | Safety Inputs (Analog) |
|----------|---------------|------|------------------------|
| History | 2026-05-15: initial | | |

**Description:**
- AN100 (ADC1) -- P5M_STO_DET: Ch1 supply-rail voltage (5 V nominal)
- AN101 (ADC1) -- P3.3M_DET: Ch2 supply-rail voltage (3.3 V nominal)

Hardware compare thresholds:
- P5M_STO: CMPA lower = 4.5 V, upper = 5.5 V
- P3.3M: CMPB lower = 3.0 V, upper = 3.6 V

Threshold violation -> ELC -> POEG2 SSF -> Hi-Z (<= 1 us, no CPU).

**Rationale:** SC Sec.3.3, Sec.3.8.3

---

#### STO-SRS_FW-S-018 -- Buffer Test Stimulus Output

| Req. No. | STO-SRS_FW-S-018 | Name | Buffer Test Stimulus Output |
|----------|---------------|------|-----------------------------|
| History | 2026-05-15: initial | | |

**Description:** RZ_BUF_TEST (GPIO output) -- drives pulse pattern into spare buffer line of IC10/IC11. This stimulus shall not pass through the 6 in-service PWM lanes.

**Rationale:** SC Sec.3.5

---

### 3.3 Power Supply Monitoring

#### STO-SRS_FW-DIAG-001 -- Power Rail Diagnostic -- Hardware

| Req. No. | STO-SRS_FW-DIAG-001 | Name | Power Rail Diagnostic -- Hardware |
|----------|-------------------|------|----------------------------------|
| History | 2026-05-15: initial | | |

**Description:** ADC1 CMPA (AN100) and CMPB (AN101) hardware comparators shall autonomously trigger ELC -> POEG2 SSF -> GTIOC Hi-Z upon threshold violation. Latency: <= 1 us. No CPU involvement required. Configuration locked at POST via PRCRS.

**Rationale:** SC Sec.3.3, Sec.3.8.3

---

#### STO-SRS_FW-DIAG-002 -- Power Rail Diagnostic -- Software

| Req. No. | STO-SRS_FW-DIAG-002 | Name | Power Rail Diagnostic -- Software |
|----------|-------------------|------|----------------------------------|
| History | 2026-05-15: initial | | |

**Description:** Runtime slice #5 shall read ADC1 AN100/AN101 samples and apply tighter SW thresholds:
- P5M_STO warning band: 4.7-5.3 V
- P3.3M warning band: 3.1-3.5 V

SW cross-check shall also verify plausibility with digital STO*_RZ_FB. DTI <= 10 ms.

**Rationale:** SC Sec.3.8.3

---

### 3.4 Clock Monitoring

#### STO-SRS_FW-DIAG-003 -- CLMA Hardware Monitoring

| Req. No. | STO-SRS_FW-DIAG-003 | Name | CLMA Hardware Monitoring |
|----------|-------------------|------|--------------------------|
| History | 2026-05-15: initial | | |

**Description:** CLMA0-3 shall monitor PLL0, PLL1, LOCO, and MOSC clock frequencies. Out-of-range condition -> ELC -> POEG2 SSF -> Hi-Z (<= 1 us) + NMI -> SafeShutoff. Configuration locked at POST via PRCRS.

**Rationale:** SC Sec.3.3

---

## 4. Operational Readiness

### 4.1 Power-On Self-Test (POST)

#### STO-SRS_FW-S-019 -- POST Completion Requirement

| Req. No. | STO-SRS_FW-S-019 | Name | POST Completion Requirement |
|----------|---------------|------|-----------------------------|
| History | 2026-05-15: initial | | |

**Description:** The firmware shall complete all POST diagnostics within <= 500 ms after power-on. The system shall NOT enter READY state unless ALL POST tests pass. If OTP catastrophic counter >= 16, the system shall halt permanently.

**Rationale:** SC Sec.4.5, Sec.4.6

---

#### STO-SRS_FW-DIAG-004 -- POST -- CPU Self-Test

| Req. No. | STO-SRS_FW-DIAG-004 | Name | POST -- CPU Self-Test |
|----------|-------------------|------|----------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall execute R_CPU_Diag for all 37 indices (0-36) with forceFail validation. For each index: (1) call with forceFail=0 -> expect result=CPU_FAIL; (2) call with forceFail!=0 -> expect result=CPU_PASS. Any mismatch -> refuse READY. Coverage: >= 90 % CPU logic.

**Rationale:** SC Sec.4.6 #2, Sec.4.7

---

#### STO-SRS_FW-DIAG-005 -- POST -- RAM March C-

| Req. No. | STO-SRS_FW-DIAG-005 | Name | POST -- RAM March C- |
|----------|-------------------|------|---------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall execute destructive March C- (6 patterns) on:
- ATCM (512 KB)
- BTCM (64 KB)
- SYSRAM safety region

Coverage: >= 99 % pattern sensitivity.

**Rationale:** SC Sec.4.6 #3, #4

---

#### STO-SRS_FW-DIAG-006 -- POST -- ECC Injection

| Req. No. | STO-SRS_FW-DIAG-006 | Name | POST -- ECC Injection |
|----------|-------------------|------|----------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall inject single-bit errors (verify auto-correction) and double-bit errors (verify SLVERR exception) via ECEDB/ECERDB registers.

**Rationale:** SC Sec.4.6 #5

---

#### STO-SRS_FW-DIAG-007 -- POST -- Code CRC

| Req. No. | STO-SRS_FW-DIAG-007 | Name | POST -- Code CRC |
|----------|-------------------|------|-----------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall compute CRC-16 CCITT over the entire .s_text + .s_rodata sections using hardware CRC1 peripheral and compare against link-time reference. Mismatch -> refuse READY.

**Rationale:** SC Sec.4.6 #7

---

#### STO-SRS_FW-DIAG-008 -- POST -- CLMA Self-Check

| Req. No. | STO-SRS_FW-DIAG-008 | Name | POST -- CLMA Self-Check |
|----------|-------------------|------|------------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall force each CLMA0-3 out-of-range and verify ELC -> POEG2 trip occurs. Failure to trip -> refuse READY.

**Rationale:** SC Sec.4.6 #8

---

#### STO-SRS_FW-DIAG-009 -- POST -- POEG Self-Test

| Req. No. | STO-SRS_FW-DIAG-009 | Name | POST -- POEG Self-Test |
|----------|-------------------|------|-----------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall write SSF to each POEG0/1/2 and verify GTSOS indicates Hi-Z.

**Rationale:** SC Sec.4.6 #9

---

#### STO-SRS_FW-DIAG-010 -- POST -- ELC Chain Readback

| Req. No. | STO-SRS_FW-DIAG-010 | Name | POST -- ELC Chain Readback |
|----------|-------------------|------|---------------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall read all ELC event linkage registers and compare to golden image.

**Rationale:** SC Sec.4.6 #10

---

#### STO-SRS_FW-DIAG-011 -- POST -- STO Channel Toggle Test

| Req. No. | STO-SRS_FW-DIAG-011 | Name | POST -- STO Channel Toggle Test |
|----------|-------------------|------|--------------------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall assert STO1_EN = LOW, verify STO1_RZ_FB and AN100 respond correctly; then repeat for STO2_EN/AN101. Dual-criterion: both digital FB and analog voltage must confirm.

**Rationale:** SC Sec.4.6 #13, #14

---

#### STO-SRS_FW-DIAG-012 -- POST -- Buffer BUF_TEST

| Req. No. | STO-SRS_FW-DIAG-012 | Name | POST -- Buffer BUF_TEST |
|----------|-------------------|------|------------------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall drive RZ_BUF_TEST pulse pattern and verify echo on FB_1 and FB_2.

**Rationale:** SC Sec.4.6 #15

---

#### STO-SRS_FW-DIAG-013 -- POST -- FFI Lock

| Req. No. | STO-SRS_FW-DIAG-013 | Name | POST -- FFI Lock |
|----------|-------------------|------|-----------------|
| History | 2026-05-15: initial | | |

**Description:** POST shall configure and lock: EL2-MPU, EL1-MPU, Master MPU x 6, PRCRS, PFS, CPU1_CTRL = 0. Readback shall confirm all locks are active.

**Rationale:** SC Sec.4.6 #12, Sec.4.11

---

### 4.2 Faults During RUN Mode

#### STO-SRS_FW-DIAG-014 -- Runtime -- CPU STL Slice

| Req. No. | STO-SRS_FW-DIAG-014 | Name | Runtime -- CPU STL Slice |
|----------|-------------------|------|-------------------------|
| History | 2026-05-15: initial | | |

**Description:** Runtime slice #0 shall execute R_CPU_Diag for 1 index per ISR, round-robin through 0-36. WCET budget: <= 5 us. DTI <= 100 ms. Result != CPU_PASS -> SafeShutoff(FAULT_CPU_STL).

**Rationale:** SC Sec.4.4, Sec.4.7

---

#### STO-SRS_FW-DIAG-015 -- Runtime -- Code CRC Slice

| Req. No. | STO-SRS_FW-DIAG-015 | Name | Runtime -- Code CRC Slice |
|----------|-------------------|------|--------------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #1 shall compute incremental CRC-16 over 768 B per ISR using HW CRC1. Full code cycle approx. 2.6 ms. DTI <= 100 ms. Mismatch -> SafeShutoff(FAULT_RAMC).

**Rationale:** SC Sec.4.9

---

#### STO-SRS_FW-DIAG-016 -- Runtime -- ECC Monitoring

| Req. No. | STO-SRS_FW-DIAG-016 | Name | Runtime -- ECC Monitoring |
|----------|-------------------|------|--------------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #2 shall read ECC SEC counter. If threshold exceeded -> SafeShutoff(FAULT_ECC_DEGRADED). Hardware ECC SEC-DED shall be always-on with zero CPU cost.

**Rationale:** SC Sec.4.8

---

#### STO-SRS_FW-DIAG-017 -- Runtime -- STO Toggle Test

| Req. No. | STO-SRS_FW-DIAG-017 | Name | Runtime -- STO Toggle Test |
|----------|-------------------|------|---------------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #3 shall perform STO toggle test (Ch1/Ch2 alternating). Dual-criterion confirmation: digital FB + analog voltage. DTI <= 30 ms. FB not observed within 5 us -> SafeShutoff(FAULT_STO_FB).

**Rationale:** SC Sec.3.8.2

---

#### STO-SRS_FW-DIAG-018 -- Runtime -- Buffer Pulse Test

| Req. No. | STO-SRS_FW-DIAG-018 | Name | Runtime -- Buffer Pulse Test |
|----------|-------------------|------|-----------------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #4 shall drive RZ_BUF_TEST pulse and verify echo on FB_1/FB_2. DTI <= 30 ms. 2 consecutive mismatches -> SafeShutoff(FAULT_BUFFER_PULSE). Test uses spare buffer lines only -- no motor disturbance.

**Rationale:** SC Sec.3.8.1

---

#### STO-SRS_FW-DIAG-019 -- Runtime -- Power SW Cross-Check

| Req. No. | STO-SRS_FW-DIAG-019 | Name | Runtime -- Power SW Cross-Check |
|----------|-------------------|------|--------------------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #5 shall verify ADC1 AN100/AN101 within SW warning band and cross-check with digital FB. DTI <= 10 ms. Out-of-band -> SafeShutoff(FAULT_POWER_DRIFT).

**Rationale:** SC Sec.3.8.3

---

#### STO-SRS_FW-DIAG-020 -- Runtime -- FFI Config CRC

| Req. No. | STO-SRS_FW-DIAG-020 | Name | Runtime -- FFI Config CRC |
|----------|-------------------|------|--------------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #6 shall compute CRC over: EL2-MPU regs, Master MPU regs, PRCRS state, CPU1_CTRL, POEG config, ADC1 compare thresholds, CLMA setup, ELC event matrix, PFS lock. Compare to DRAMB-stored reference. DTI <= 100 ms. Mismatch -> SafeShutoff(FAULT_FFI_DRIFT).

**Rationale:** SC Sec.4.11.2 L8

---

#### STO-SRS_FW-DIAG-021 -- Runtime -- FPU Slice

| Req. No. | STO-SRS_FW-DIAG-021 | Name | Runtime -- FPU Slice |
|----------|-------------------|------|---------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #7 shall execute R_CPU_Diag for 1 FPU index per ISR (idx 14-36 round-robin). WCET <= 3 us. DTI <= 100 ms.

**Rationale:** SC Sec.4.4

---

#### STO-SRS_FW-DIAG-022 -- Runtime -- Stack Canary

| Req. No. | STO-SRS_FW-DIAG-022 | Name | Runtime -- Stack Canary |
|----------|-------------------|------|------------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #8 shall verify stack canary markers on EL2, EL1, and IRQ stacks. Corruption -> SafeShutoff(FAULT_STACK_OVERFLOW).

**Rationale:** SC Sec.4.11.2 L9

---

#### STO-SRS_FW-S-020 -- Runtime -- Watchdog Feed

| Req. No. | STO-SRS_FW-S-020 | Name | Runtime -- Watchdog Feed |
|----------|---------------|------|-------------------------|
| History | 2026-05-15: initial | | |

**Description:** EL2 shall feed WDT0 (windowed) in ISR Phase C and toggle MCU_WDI (IC2) in Phase A. WDT0 must be fed within the valid window; early or late feed -> NMI -> SafeShutoff. IC2 timeout = 1.6 s (fixed). Stop of MCU_WDI -> FUSA_RST -> MCU reset. EL1 shall have NO access to WDT0 or MCU_WDI registers (EL2-MPU enforced).

**Rationale:** SC Sec.4.12

---

#### STO-SRS_FW-S-021 -- Runtime -- Heartbeat

| Req. No. | STO-SRS_FW-S-021 | Name | Runtime -- Heartbeat |
|----------|---------------|------|---------------------|
| History | 2026-05-15: initial | | |

**Description:** Slice #10 shall toggle HEARTBEAT GPIO to Safety PCBA. DTI <= 5 ms.

**Rationale:** SC Sec.4.4

---

### 4.3 Faults During FAULT Mode

#### STO-SRS_FW-S-022 -- SafeShutoff Procedure

| Req. No. | STO-SRS_FW-S-022 | Name | SafeShutoff Procedure |
|----------|---------------|------|-----------------------|
| History | 2026-05-15: initial | | |

**Description:** SafeShutoff() shall:
1. Assert POEG0/1/2 SSF (< 100 ns)
2. Set STO1_EN = LOW, STO2_EN = LOW
3. Stop WDT0 feed (bites <= 10 ms)
4. Log fault code to DRAMB
5. Verify dual feedback (digital + analog)
6. If catastrophic: burn OTP counter
7. Bounded hold <= 200 ms (logging window)
8. Enter infinite WFE loop -- IC2 bites within 1.6 s

No infinite wdt_feed loop. MCU reset -> GPIOs default -> safe state.

**Rationale:** SC Sec.4.13

---

#### STO-SRS_FW-S-023 -- Fault State Latching

| Req. No. | STO-SRS_FW-S-023 | Name | Fault State Latching |
|----------|---------------|------|----------------------|
| History | 2026-05-15: initial | | |

**Description:** Once in FAULT state, the system shall NOT autonomously recover. Return to READY requires external reset handshake from Safety PCBA. POST must re-pass upon every recovery attempt.

**Rationale:** SC Sec.4.1

---

## 5. Freedom From Interference (FFI) Requirements

#### STO-SRS_FW-FFI-001 -- EL2-MPU Spatial Isolation

| Req. No. | STO-SRS_FW-FFI-001 | Name | EL2-MPU Spatial Isolation |
|----------|-----------------|------|---------------------------|
| History | 2026-05-15: initial | | |

**Description:** EL2-MPU shall be configured with 6 regions + 1 background (default deny). EL1 code shall have NO read/write access to:
- EL2 safety code (.s_text)
- EL2 safety constants (.s_rodata)
- EL2 safety RAM (.s_data, .s_bss, DRAMB)
- Safety peripheral aperture (POEG2, ADC1, CRC1, WDT0, CLMA, PFS)

Violation -> synchronous abort -> EL2 NMI -> SafeShutoff(FAULT_MPU_VIOLATION).

**Rationale:** SC Sec.2.3.3, Sec.4.11

---

#### STO-SRS_FW-FFI-002 -- Master MPU Bus Isolation

| Req. No. | STO-SRS_FW-FFI-002 | Name | Master MPU Bus Isolation |
|----------|-----------------|------|--------------------------|
| History | 2026-05-15: initial | | |

**Description:** Master MPU shall be configured in whitelist mode:
- CPU0 (EL2): full access
- CPU0 (EL1): non-safety only
- CPU1: non-safety EtherCAT only
- GMAC/USB/GDMA: respective DMA buffers only

Unauthorized write -> bus-fault exception -> SafeShutoff.

**Rationale:** SC Sec.4.11.3

---

#### STO-SRS_FW-FFI-003 -- CPU1 Subordination

| Req. No. | STO-SRS_FW-FFI-003 | Name | CPU1 Subordination |
|----------|-----------------|------|---------------------|
| History | 2026-05-15: initial | | |

**Description:** CPU1_CTRL shall be set to 0 at POST and never modified. This hardware-subordinates CPU1, preventing it from accessing safety-domain registers.

**Rationale:** SC Sec.4.11.2 L4

---

#### STO-SRS_FW-FFI-004 -- PRCRS Register Protection

| Req. No. | STO-SRS_FW-FFI-004 | Name | PRCRS Register Protection |
|----------|-----------------|------|---------------------------|
| History | 2026-05-15: initial | | |

**Description:** Safety configuration registers shall be protected by PRCRS key (0xA5). Locked at POST. EL1 has no access to the key.

**Rationale:** SC Sec.4.11.2 L5

---

#### STO-SRS_FW-FFI-005 -- PFS Pin Protection

| Req. No. | STO-SRS_FW-FFI-005 | Name | PFS Pin Protection |
|----------|-----------------|------|--------------------|
| History | 2026-05-15: initial | | |

**Description:** Pin Function Select for safety pins (STO1_EN, STO2_EN, MCU_WDI, POE0#, POE10#, HEARTBEAT) shall be locked at POST. EL1 cannot reconfigure these pins.

**Rationale:** SC Sec.4.11.2 L6

---

#### STO-SRS_FW-FFI-006 -- DRAMB Dual-Storage

| Req. No. | STO-SRS_FW-FFI-006 | Name | DRAMB Dual-Storage |
|----------|-----------------|------|--------------------|
| History | 2026-05-15: initial | | |

**Description:** All safety-critical variables shall be stored in dual format: value + 1's complement at memory addresses separated >= 64 KB. Every read shall validate value == ~complement. Mismatch -> SafeShutoff(FAULT_DRAMB).

**Rationale:** SC Sec.4.10

---

#### STO-SRS_FW-FFI-007 -- Timing FFI (3-Phase Scheduler)

| Req. No. | STO-SRS_FW-FFI-007 | Name | Timing FFI (3-Phase Scheduler) |
|----------|-----------------|------|--------------------------------|
| History | 2026-05-15: initial | | |

**Description:** The ISR scheduler shall enforce 3-phase execution order: Phase A (EL2) -> Phase B (EL1) -> Phase C (EL2). EL1 cannot preempt EL2. Slice budget hard-capped at 5 us by PMU cycle counter. Overrun -> SafeShutoff(FAULT_SLICE_OVERRUN).

**Rationale:** SC Sec.4.3

---

## 6. Non-Functional Requirements

#### STO-SRS_FW-NS-001 -- Code Size

| Req. No. | STO-SRS_FW-NS-001 | Name | Code Size |
|----------|----------------|------|-----------|
| History | 2026-05-15: initial | | |

**Description:** Total new SIL3-grade safety code (EL2 kernel) shall be <= 3000 LOC (excluding certified STL library).

**Rationale:** SC Sec.4.2

---

#### STO-SRS_FW-NS-002 -- POST Duration

| Req. No. | STO-SRS_FW-NS-002 | Name | POST Duration |
|----------|----------------|------|---------------|
| History | 2026-05-15: initial | | |

**Description:** Total POST duration shall be <= 500 ms from power-on to READY.

**Rationale:** SC Sec.4.6

---

#### STO-SRS_FW-NS-003 -- EL2 Real-Time Impact

| Req. No. | STO-SRS_FW-NS-003 | Name | EL2 Real-Time Impact |
|----------|----------------|------|----------------------|
| History | 2026-05-15: initial | | |

**Description:** Total EL2 execution time per ISR shall be <= 8 us (Phase A + Phase C). Remaining time available for EL1 motor control >= 40 us per 62.5 us ISR.

**Rationale:** SC Sec.4.3

---

#### STO-SRS_FW-NS-004 -- MISRA C Compliance

| Req. No. | STO-SRS_FW-NS-004 | Name | MISRA C Compliance |
|----------|----------------|------|--------------------|
| History | 2026-05-15: initial | | |

**Description:** All EL2 safety code shall comply with MISRA C:2023 with zero deviations.

**Rationale:** SC Sec.6

---

#### STO-SRS_FW-NS-005 -- Test Coverage

| Req. No. | STO-SRS_FW-NS-005 | Name | Test Coverage |
|----------|----------------|------|---------------|
| History | 2026-05-15: initial | | |

**Description:** MC/DC unit test coverage for all safety modules shall be >= 80 %.

**Rationale:** SC Sec.6

---

#### STO-SRS_FW-NS-006 -- IPC Security

| Req. No. | STO-SRS_FW-NS-006 | Name | IPC Security |
|----------|----------------|------|--------------|
| History | 2026-05-15: initial | | |

**Description:** CPU0<->CPU1 IPC shall use zero-trust model: CRC-32, monotonic sequence number, freshness timestamp, service whitelist. CPU1 data shall never enter a safety decision.

**Rationale:** SC Sec.5.1

---

## 7. Requirements for Installation & Maintenance

#### STO-SRS_FW-S-024 -- Firmware Update Protection

| Req. No. | STO-SRS_FW-S-024 | Name | Firmware Update Protection |
|----------|---------------|------|-----------------------------|
| History | 2026-05-15: initial | | |

**Description:** Safety firmware binary shall be CRC-protected and signed. Any integrity failure during update shall abort and retain the previous valid image.

**Rationale:** IEC 61508-3 Sec.7.8

---

#### STO-SRS_FW-S-025 -- Configuration Management

| Req. No. | STO-SRS_FW-S-025 | Name | Configuration Management |
|----------|---------------|------|--------------------------|
| History | 2026-05-15: initial | | |

**Description:** Safety firmware shall be version-controlled (Git) with branching, tagging, and bi-directional requirements traceability (SRS <-> SC <-> code <-> test).

**Rationale:** SC Sec.6

---

## 8. Traceability Matrix (Summary)

| SRS Requirement | SC Reference | Verification Method |
|----------------|--------------|---------------------|
| STO-SRS_FW-S-001 | SC Sec.2.2 | Inspection |
| STO-SRS_FW-S-002 | SC Sec.2.1, Sec.4.1 | Functional test |
| STO-SRS_FW-S-003 | SC Sec.2.2 | Timing measurement |
| STO-SRS_FW-S-004 | SC Sec.2.2, Sec.3.8.4 | Timing measurement |
| STO-SRS_FW-S-008 | SC Sec.2.2 | FMEDA |
| STO-SRS_FW-S-010 | SC Sec.3.8.4, Sec.4.4 | Timing measurement |
| STO-SRS_FW-DIAG-004 | SC Sec.4.6 #2 | Unit test + fault injection |
| STO-SRS_FW-DIAG-011 | SC Sec.4.6 #13,14 | Integration test |
| STO-SRS_FW-DIAG-017 | SC Sec.3.8.2 | Integration test |
| STO-SRS_FW-DIAG-018 | SC Sec.3.8.1 | Integration test |
| STO-SRS_FW-FFI-001 | SC Sec.2.3.3 | MPU violation test (negative) |
| STO-SRS_FW-FFI-002 | SC Sec.4.11.3 | Bus-fault injection |
| STO-SRS_FW-FFI-006 | SC Sec.4.10 | Fault injection |
| STO-SRS_FW-FFI-007 | SC Sec.4.3 | WCET analysis + test |
| STO-SRS_FW-S-022 | SC Sec.4.13 | Fault injection + timing |

---

*-- End of Document --*