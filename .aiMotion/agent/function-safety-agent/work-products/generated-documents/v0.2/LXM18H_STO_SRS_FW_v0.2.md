# LXM18H STO Firmware Safety Requirements Specification

Version: v0.2 | Date: 2026-10-08 | Status: PROVISIONAL DESIGN DRAFT

Author role: safety-expert. Independent review and human approval: pending. Requirements are proposed; implementation and validation have not been executed.

## 1. Introduction

This new SRS is derived from [the architecture-first Safety Concept](LXM18H_STO_SC_FW_v0.2.md) and current hardware evidence, not historical generated claims. SC means Safety Concept; software systematic capability SC 2 is a different term.

SIL 3 / PL e are system targets. IEC 61508-3 SC 2 is the owner-provided external-assessor-confirmed software allocation; its actual decision record and applicability evidence remain required. No achieved integrity or certification is claimed.

Template conventions retained: seven main sections, stable STO-SRS_FW-S/DIAG/FFI/NS identifiers and Req. No./Name/History requirement records. Sources, concept links, rationale, acceptance, verification and blockers extend each record for reviewability.

## 2. Safety-Related Requirements

### 2.1. Standards

Applicability: IEC 61508-3 software lifecycle/SC 2; IEC 61508-2 hardware integrity/DC/SFF; IEC 61800-5-2 STO; EN ISO 13849-1 PL e software/validation. Guidance is topic-level; applicable normative editions, EN adoption and exact clause mapping remain open.

#### STO-SRS_FW-S-008 - SC 2 allocation and separate integrity claims

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-008 |
| Owner | FSM / System |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-004, FSA-STO-006 |
| Closure Evidence IDs | EVD-ALLOCATION, EVD-STANDARDS, EVD-OWNERS |
| Name | SC 2 allocation and separate integrity claims |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The software lifecycle shall apply the owner-provided external-assessor-confirmed SC 2 allocation and retain its scope/restrictions; the system argument shall separately substantiate SIL 3 and PL e targets without treating SC 2 as a system SIL or asserting achieved certification. |
| Rationale | The allocation is accepted as owner input; its decision record and system-level compatibility argument are not inspected in this run. |
| Source IDs | OWN-03, OWN-04, OWN-05, STD-IEC3, STD-ISO |
| SC Link | STO-SC_FW-002, STO-SC_FW-022 |
| Acceptance Criteria | The referenced external allocation record and scope match the implemented credited software roles; IEC and EN ISO evidence matrices are complete and reviewed. Missing allocation records or unsupported system claims block baseline acceptance. |
| Verification | Allocation and lifecycle-matrix inspection; human safety-owner review. |
| Verification Case | VV-S-008 |
| Acceptance Blockers | HW-G02, HW-G13, FSA-STO-004, EVD-ALLOCATION, EVD-STANDARDS, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### 2.2. Description of Safety Function

Safe state means preventing torque-producing drive actuation. High impedance is not itself proof of gate inhibition or instant zero mechanical torque. STO does not provide isolation, controlled stopping or load holding.

#### STO-SRS_FW-S-001 - Safe state and STO limits

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-001 |
| Owner | System / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-001, FSA-STO-006 |
| Closure Evidence IDs | EVD-INPUT, EVD-OWNERS |
| Name | Safe state and STO limits |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The drive safety design shall define and validate its STO safe state as prevention of torque-producing actuation, without equating buffer high impedance to instant zero motor speed, mechanical holding, controlled stopping or electrical isolation. |
| Rationale | An electrical inhibit intermediate state is not proof of the final safety function or removal of residual mechanical hazards. |
| Source IDs | OWN-03, STD-STO, SCH-STO-A-001, SCH-STO-B-001, SCH-DRV-001 |
| SC Link | STO-SC_FW-001, STO-SC_FW-024 |
| Acceptance Criteria | The approved safe-state specification identifies motor gate endpoints and residual-motion limits; normal and fault demand tests show no torque-producing gate actuation within T_STO_MAX, with documented measurement uncertainty. Documentation contains all stated STO exclusions. |
| Verification | Specification inspection, fitted-driver analysis and drive-level bench fault/demand tests. |
| Verification Case | VV-S-001 |
| Acceptance Blockers | HW-G03, HW-G04, T_STO_MAX, VARIANT, FSA-STO-001, EVD-INPUT, STO_INPUT_CONTRACT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-S-002 - Separate hardware demand paths

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-002 |
| Owner | Hardware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-001, FSA-STO-006 |
| Closure Evidence IDs | EVD-INPUT, EVD-OWNERS |
| Name | Separate hardware demand paths |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Each external STO channel shall retain its separate hardware OE1 inhibition path through IC10 or IC11, without requiring an ordinary SPI message or execution of the main motor-control software to respond to that demand. |
| Rationale | The two observed inhibition opportunities operate on a common cascaded PWM stream and require fault validation, not an assumed independent-output architecture. |
| Source IDs | SCH-STO-A-001, SCH-STO-B-001, SCH-PWM-001, STD-STO |
| SC Link | STO-SC_FW-001, STO-SC_FW-007 |
| Acceptance Criteria | Demand each channel separately with main-MCU reset, halted software and stuck PWM patterns; every six-channel gate path is inhibited within T_STO_MAX for the approved hardware fault assumptions. No credited demand response depends on SPI status. |
| Verification | Schematic/implementation review and drive-level channel-demand/fault injection. |
| Verification Case | VV-S-002 |
| Acceptance Blockers | HW-G01, HW-G03, HW-G04, T_STO_MAX, VARIANT, FSA-STO-001, EVD-INPUT, STO_INPUT_CONTRACT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-S-003 - External demand reaction budget

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-003 |
| Owner | System / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | External demand reaction budget |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The safety owner shall approve T_STO_MAX, demand and safe-state measurement endpoints, environmental envelope and uncertainty before STO reaction-time acceptance or product release. |
| Rationale | No 20 ms or other legacy timing allocation is established by this run. |
| Source IDs | STD-STO, SCH-STO-A-001, SCH-STO-B-001 |
| SC Link | STO-SC_FW-016, STO-SC_FW-023 |
| Acceptance Criteria | A signed timing allocation is present and all prescribed demand/fault measurements plus uncertainty are less than or equal to T_STO_MAX. Missing or unapproved values yield BLOCKED, not PASS. |
| Verification | Allocation inspection, propagation analysis and instrumented worst-case timing tests. |
| Verification Case | VV-S-003 |
| Acceptance Blockers | HW-G03, HW-G04, T_STO_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-S-004 - Fault occurrence to safe reaction

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-004 |
| Owner | FMEDA / Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Fault occurrence to safe reaction |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | For every credited diagnostic fault, the design shall allocate and demonstrate worst-case detection wait plus execution/preemption plus inhibit propagation within T_FAULT_MAX, using the approved fault-specific DTI_i. |
| Rationale | A detection-to-command measurement alone omits latent detection delay and final actuator propagation. |
| Source IDs | STD-IEC2, STD-IEC3, SCH-MCU-001 |
| SC Link | STO-SC_FW-016, STO-SC_FW-017, STO-SC_FW-023 |
| Acceptance Criteria | Every credited FMEDA fault has a complete timing chain and worst-case injection at the least favorable scheduler phase; the total including uncertainty meets T_FAULT_MAX. Unmapped faults or missing bounds are not credited. |
| Verification | Fault/timing matrix review, WCET analysis and instrumented worst-case injection. |
| Verification Case | VV-S-004 |
| Acceptance Blockers | HW-G05, HW-G13, T_FAULT_MAX, DTI_i, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

## 3. Technical Data

### 3.1. Functional Safety / Platform

Device capability verified from local DS13867 Rev 1: Cortex-M0+, up to 48 MHz, K4=16 KB Flash, 12 KB SRAM with parity, MPU and CRC; UFQFPN32/U6 operating-temperature suffix. Fitted BOM and actual firmware configuration remain unverified.

#### STO-SRS_FW-S-009 - Correct Safety-MCU capacity and platform

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-009 |
| Owner | Firmware / Hardware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Correct Safety-MCU capacity and platform |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The safety firmware shall target IC24 STM32C031K4U6 with a Cortex-M0+ implementation, a maximum 48 MHz device clock, 16 KB Flash and 12 KB SRAM; it shall not import Cortex-R52 privilege levels or rely on the x6 32 KB Flash capacity. |
| Rationale | Device capacity is variant-specific and changes image, RAM and scheduler feasibility. |
| Source IDs | OWN-02, DEV-CORE, DEV-MEM, DEV-ORDER |
| SC Link | STO-SC_FW-004, STO-SC_FW-019, STO-SC_FW-020 |
| Acceptance Criteria | Released BOM/target identity matches K4U6; build/map/stack evidence fits 16384 Flash bytes and 12288 SRAM bytes including reserved regions, live data, test scratch and worst-case stack; configured clock and environmental limits meet verified device/board limits. |
| Verification | BOM inspection, target configuration review, linker-map/static analysis and target stack/clock measurements. |
| Verification Case | VV-S-009 |
| Acceptance Blockers | HW-G01, HW-G08, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### 3.2. Inputs / Outputs

Physical pin baseline: IC24.19/21 STO tests, .22/23 feedback, .10/14 buffer tests, .7/12 buffer feedback, .15/16/17 analog supplies (ADC_IN17/18/19), .28/29 digital supply inputs and .30/31 inhibit commands. PA11/PA12 default remap must be controlled.

#### STO-SRS_FW-S-010 - Pin map and assembly variant verification

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-010 |
| Owner | Firmware / Hardware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Pin map and assembly variant verification |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Before release, firmware shall validate the approved VARIANT and read back GPIO, alternate-function, remap, ADC and interrupt-routing configuration against the physical IC24 pin map; default PA11/PA12 feedback mapping and ADC_IN17/18/19 on PB0/PB1/PB2 shall be explicitly accounted for. |
| Rationale | Schematic pin labels do not prove firmware configuration, and unsafe remapping can change feedback/test behavior. |
| Source IDs | DEV-GPIO, DEV-ADC, SCH-MCU-001, SCH-CARD-001, SCH-SUP-A01 |
| SC Link | STO-SC_FW-004, STO-SC_FW-007, STO-SC_FW-021 |
| Acceptance Criteria | Reviewed pin/configuration table agrees with physical pins and device documentation; deliberate wrong remap/channel/variant/configuration faults are detected before release and cause inhibition. PB4/PB5 digital acquisition routing is demonstrated for the selected mode. |
| Verification | Datasheet/reference-manual mapping inspection, register readback tests and pin-level target injection. |
| Verification Case | VV-S-010 |
| Acceptance Blockers | HW-G08, HW-G10, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-S-017 - Controlled external STO input contract

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-017 |
| Owner | System / Hardware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-001, FSA-STO-006 |
| Closure Evidence IDs | EVD-INPUT, EVD-OWNERS |
| Name | Controlled external STO input contract |
| History | 2026-10-08: v0.2 initial addition responding to FSA-STO-001, FSA-STO-006 |
| Requirement | The system safety owner shall approve and version the external STO input contract before interface validation or safety-credit release, defining each channel demand polarity, valid electrical levels and tolerances, invalid-level behavior, allowed controller test pulses, response-time measurement endpoints, wiring fault assumptions and any channel-discrepancy policy; any filtering or pulse policy shall preserve the independent hardware demand-response bound and shall not require IC24 or ordinary communication to execute. |
| Rationale | Physical pin assignments alone do not define what constitutes a valid demand or permitted external-controller stimulus. |
| Source IDs | FSA-STO-001, SCH-STO-A-001, SCH-STO-B-001, STD-STO |
| SC Link | STO-SC_FW-001, STO-SC_FW-024 |
| Acceptance Criteria | A reviewed STO_INPUT_CONTRACT record references every listed field and approved value/policy; unsupported pulses, missing fields, unapproved limits or unsafe hardware filtering block acceptance. Test procedures cover each electrical boundary, de-energized/open/short/cross-channel demand, permitted and forbidden pulses and any approved discrepancy policy, with T_STO_MAX endpoints and uncertainty. Document inspection and actual interface validation are separate results. |
| Verification | System/interface specification and circuit review; calibrated input/pulse and wiring-fault drive tests. |
| Verification Case | VV-S-017 |
| Acceptance Blockers | HW-G03, HW-G04, T_STO_MAX, STO_INPUT_CONTRACT, VARIANT, FSA-STO-001, EVD-INPUT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### 3.3. Power Supply Monitoring

#### STO-SRS_FW-DIAG-006 - P5M_STO digital window monitor

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-006 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | P5M_STO digital window monitor |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Firmware shall acquire IC55's P5M_STO_DET at PB4 using verified GPIO/interrupt routing and fitted-monitor polarity/window, accounting for IC55 being powered by P5M. |
| Rationale | Digital window observation is distinct from ADC range acquisition and depends on another rail. |
| Source IDs | SCH-SUP-D01, DEV-GPIO |
| SC Link | STO-SC_FW-005, STO-SC_FW-023 |
| Acceptance Criteria | Normal, lower/upper threshold, stuck output and P5M-loss injections yield the specified diagnostic/fault response within approved bounds; mode, polarity, pull-ups and threshold tolerances agree with the fitted circuit. |
| Verification | Fitted-datasheet/configuration review and swept-rail/monitor fault tests. |
| Verification Case | VV-DIAG-006 |
| Acceptance Blockers | HW-G08, HW-G09, SUPPLY_LIMITS, T_SAMPLE_MAX, T_FAULT_MAX, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-007 - P5M digital window monitor

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-007 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | P5M digital window monitor |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Firmware shall acquire IC52's P5M_DET at PB5 with verified digital routing and monitor characteristics, accounting for IC52 being powered by P5M_STO. |
| Rationale | Loss of the opposite rail may invalidate the monitor even if its observed supply is healthy. |
| Source IDs | SCH-SUP-D02, DEV-GPIO |
| SC Link | STO-SC_FW-005, STO-SC_FW-023 |
| Acceptance Criteria | Rail/window/stuck-output and P5M_STO-loss tests establish correct digital interpretation and safe reaction within approved bounds; software does not report a monitor-power-loss state as a verified healthy rail without validated justification. |
| Verification | Fitted-circuit/configuration review and opposite-rail/window injection. |
| Verification Case | VV-DIAG-007 |
| Acceptance Blockers | HW-G08, HW-G09, SUPPLY_LIMITS, T_SAMPLE_MAX, T_FAULT_MAX, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-008 - Three-rail analog range acquisition

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-008 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Three-rail analog range acquisition |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Firmware shall acquire P5M_STO_DET2, P3.3M_DET2 and P5M_DET2 through PB0/ADC_IN17, PB1/ADC_IN18 and PB2/ADC_IN19 using validated scaling, reference, filtering, freshness and SUPPLY_LIMITS. |
| Rationale | Measuring VDD-derived signals against a VDD-dependent reference can mask faults unless the reference model is validated. |
| Source IDs | SCH-SUP-A01, DEV-ADC |
| SC Link | STO-SC_FW-005, STO-SC_FW-004, STO-SC_FW-023 |
| Acceptance Criteria | Independent voltage sweeps and divider/reference/ADC/stale-sample injections validate each approved window and reaction, including VDDA/VDD variation, tolerances and reference dependence; any condition that cannot be detected is not credited. |
| Verification | Pin/ADC/reference and tolerance analysis; calibrated rail/reference fault tests. |
| Verification Case | VV-DIAG-008 |
| Acceptance Blockers | HW-G08, HW-G09, SUPPLY_LIMITS, T_SAMPLE_MAX, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### 3.4. Clock and Watchdog Monitoring

#### STO-SRS_FW-DIAG-009 - Clock configuration and failure detection

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-009 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Clock configuration and failure detection |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The clock-monitor design shall verify startup/runtime clock configuration and provide a justified independent detection/reaction path for each credited clock failure; a same-clock timeout shall not be counted as independent clock-failure detection. |
| Rationale | Available clock/CSS/watchdog facilities require actual source/domain/configuration evidence. |
| Source IDs | DEV-CORE, DEV-WDG, STD-IEC3 |
| SC Link | STO-SC_FW-006, STO-SC_FW-013 |
| Acceptance Criteria | The approved clock-domain model and injected stop/slow/fast/source faults show detection and safe inhibition within T_FAULT_MAX for each credited case; uncovered common-clock failures remain explicit blockers or uncredited modes. |
| Verification | Reference-manual/domain analysis, configuration readback and target clock-fault injection. |
| Verification Case | VV-DIAG-009 |
| Acceptance Blockers | HW-G05, HW-G06, T_FAULT_MAX, T_WDG_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-010 - Completion-gated watchdog refresh

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-010 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Completion-gated watchdog refresh |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | IWDG refresh shall occur only after the complete safety cycle passes its completion/freshness/deadline checks; the watchdog's reset/boot hardware behavior shall be validated to preserve inhibition, including debug/option-byte settings. |
| Rationale | An independently clocked watchdog is useful, but reset alone is not a safe-state demonstration. |
| Source IDs | DEV-WDG, SCH-MCU-001 |
| SC Link | STO-SC_FW-008, STO-SC_FW-013, STO-SC_FW-017 |
| Acceptance Criteria | Suppressed/incomplete/late cycles cannot refresh IWDG; CPU hang and refresh-window faults lead to the demonstrated inhibited state within T_WDG_MAX and the applicable T_FAULT_MAX. Status traffic cannot service or bypass the watchdog. |
| Verification | Watchdog configuration/code review and hang/late-cycle/reset injection. |
| Verification Case | VV-DIAG-010 |
| Acceptance Blockers | HW-G02, HW-G04, HW-G10, T_WDG_MAX, T_FAULT_MAX, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

## 4. Operational Readiness

### 4.1. Power-On Self-Test (POST)

#### STO-SRS_FW-S-005 - Inhibited boot and initialization

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-005 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-003, FSA-STO-006 |
| Closure Evidence IDs | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| Name | Inhibited boot and initialization |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The approved hardware/firmware design shall maintain torque inhibition throughout IC24 power-up, reset, boot, invalid configuration and POST until all release guards pass; firmware shall not assume it can command safe outputs while unpowered or held in reset. |
| Rationale | Safe startup requires validated default hardware behavior and cannot rely on a routine that has not executed. |
| Source IDs | SCH-MCU-001, SCH-CARD-001, DEV-GPIO, DEV-WDG |
| SC Link | STO-SC_FW-011, STO-SC_FW-014, STO-SC_FW-017 |
| Acceptance Criteria | Scope captures and gate observations show continuous inhibition for reset, brownout, boot/debug states and each failed POST/configuration check; a missing or failed guard never enables operation. |
| Verification | Default-state/variant analysis, code review and target/drive startup fault tests. |
| Verification Case | VV-S-005 |
| Acceptance Blockers | HW-G02, HW-G04, HW-G10, VARIANT, T_POST_MAX, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-012 - Inhibited POST coverage

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-012 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Inhibited POST coverage |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | POST shall verify reset/configuration/variant identity, image and selected RAM/stack integrity, GPIO/remap/clock setup, supply validity and assigned diagnostic paths while maintaining inhibition; failed or incomplete POST shall not release operation. |
| Rationale | Startup test results must apply to the fitted hardware and current software baseline. |
| Source IDs | DEV-MEM, DEV-GPIO, SCH-MCU-001, STD-IEC3 |
| SC Link | STO-SC_FW-014, STO-SC_FW-018, STO-SC_FW-019, STO-SC_FW-020 |
| Acceptance Criteria | Each POST failure and timeout injection prevents release and identifies the fault; successful POST meets T_POST_MAX only with all required results fresh/valid; diagnostic stimuli do not create unwanted gate actuation. |
| Verification | POST design/code review, unit vectors and target startup/POST injection. |
| Verification Case | VV-DIAG-012 |
| Acceptance Blockers | HW-G04, HW-G05, T_POST_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### 4.2. Faults During RUN Mode

Active diagnostic injection is provisionally restricted to approved inhibited states until TEST_ENVELOPE and credited interval feasibility are validated. This restriction does not by itself establish online diagnostic coverage.

#### STO-SRS_FW-DIAG-001 - Channel A injection and feedback loop

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-001 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-002, FSA-STO-006 |
| Closure Evidence IDs | EVD-DTI, EVD-OWNERS |
| Name | Channel A injection and feedback loop |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The Channel A diagnostic shall exercise IC24.19 through R81/Q1, STO1_TEST and PC2 into the PC1 input node, then evaluate PC1/R64/IC13/R444 feedback at IC24.22 against a defined stimulus-response sequence. |
| Rationale | Test injection and observation must remain one traceable loop, not unrelated successful GPIO checks. |
| Source IDs | SCH-DIAG-A-001, DEV-GPIO |
| SC Link | STO-SC_FW-007, STO-SC_FW-015, STO-SC_FW-023 |
| Acceptance Criteria | Approved positive/negative test vectors and stuck/open/short/feedback fault injections produce the expected observations or latched fault within the approved DTI_i/T_FAULT_MAX. Active injection outside TEST_ENVELOPE is rejected; no successful test is inferred from an unread/stale input. |
| Verification | Circuit/pin-map review, unit vectors and instrumented target loop fault tests. |
| Verification Case | VV-DIAG-001 |
| Acceptance Blockers | HW-G03, HW-G05, HW-G08, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-002 - Channel B injection and feedback loop

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-002 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-002, FSA-STO-006 |
| Closure Evidence IDs | EVD-DTI, EVD-OWNERS |
| Name | Channel B injection and feedback loop |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The Channel B diagnostic shall exercise IC24.21 through R412/Q2, STO2_TEST and PC4 into the PC3 input node, then evaluate PC3/R103/IC13/R445 feedback at IC24.23 against its own defined stimulus-response sequence. |
| Rationale | Channel B has separate injection but shares the feedback package with A. |
| Source IDs | SCH-DIAG-B-001, DEV-GPIO |
| SC Link | STO-SC_FW-007, STO-SC_FW-015, STO-SC_FW-023 |
| Acceptance Criteria | Approved vectors and loop faults are independently detected within DTI_i/T_FAULT_MAX; channel swaps, stuck observation and shared IC13 faults are not reported as two independent passes; TEST_ENVELOPE restrictions are enforced. |
| Verification | Circuit/pin-map review, unit vectors and target Channel B/shared-feedback injection. |
| Verification Case | VV-DIAG-002 |
| Acceptance Blockers | HW-G03, HW-G05, HW-G06, HW-G08, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-003 - First buffer test-bit path

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-003 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-002, FSA-STO-006 |
| Closure Evidence IDs | EVD-DTI, EVD-OWNERS |
| Name | First buffer test-bit path |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The first-stage test diagnostic shall drive PA3/STM_BUF_TEST_1 through R480 and IC10.A7/Y7, acquire PA0/STM_BUF_TEST_FB_1 through R119, and evaluate its documented enable/test conditions. |
| Rationale | This observes a test bit and cannot automatically cover the six PWM bits. |
| Source IDs | SCH-BUF-A-001, DEV-GPIO |
| SC Link | STO-SC_FW-007, STO-SC_FW-015 |
| Acceptance Criteria | Approved test/enable vectors and test-path/OE faults produce expected feedback or fault within DTI_i/T_FAULT_MAX; the coverage record excludes untested A1-A6/Y1-Y6 fault modes. |
| Verification | Pin/code review and target buffer-test/OE injection. |
| Verification Case | VV-DIAG-003 |
| Acceptance Blockers | HW-G04, HW-G05, HW-G11, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-004 - Second buffer test-bit path

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-004 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-002, FSA-STO-006 |
| Closure Evidence IDs | EVD-DTI, EVD-OWNERS |
| Name | Second buffer test-bit path |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The second-stage test diagnostic shall drive PA7/STM_BUF_TEST_2 through IC11.A7/Y7 and acquire PA5/STM_BUF_TEST_FB_2 through R98 under separately defined conditions. |
| Rationale | A second-stage test-bit result does not establish independence or complete functional-channel coverage. |
| Source IDs | SCH-BUF-B-001, DEV-GPIO |
| SC Link | STO-SC_FW-007, STO-SC_FW-015 |
| Acceptance Criteria | Approved vectors and test-path/OE faults produce expected feedback or fault within DTI_i/T_FAULT_MAX; tests resolve relevant ignored no-connect export warnings and retain untested PWM fault modes as uncredited. |
| Verification | Pin/export-warning review and target second-buffer injection. |
| Verification Case | VV-DIAG-004 |
| Acceptance Blockers | HW-G04, HW-G05, HW-G11, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-005 - Fault-specific diagnostic credit

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-005 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-002, FSA-STO-005, FSA-STO-006 |
| Closure Evidence IDs | EVD-DTI, EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| Name | Fault-specific diagnostic credit |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Every credited diagnostic shall map to specific failure modes, detection/reaction bounds, operating restrictions and actual validation results; A7/Y7 test bits shall not be credited as blanket coverage of all six PWM outputs. |
| Rationale | Connectivity and proposed tests are not measured DC/SFF/DCavg evidence. |
| Source IDs | STD-IEC2, STD-ISO, SCH-PWM-001, SCH-DIAG-A-001, SCH-DIAG-B-001 |
| SC Link | STO-SC_FW-007, STO-SC_FW-010, STO-SC_FW-015, STO-SC_FW-023 |
| Acceptance Criteria | Each credited FMEDA row has a reviewed diagnostic/test link and passing fault result under all credited operating states; untested, infeasible or ambiguous cases remain dangerous-undetected/uncredited as appropriate, with justified classification. |
| Verification | FMEDA/test coverage review and fault-injection record inspection. |
| Verification Case | VV-DIAG-005 |
| Acceptance Blockers | HW-G05, HW-G13, DTI_i, TEST_ENVELOPE, FSA-STO-002, EVD-DTI, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-011 - Scheduler completion and worst-case timing

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-011 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-002, FSA-STO-006 |
| Closure Evidence IDs | EVD-DTI, EVD-OWNERS |
| Name | Scheduler completion and worst-case timing |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The STM32 scheduler shall bound safety-cycle work and interference, track diagnostic completion and enforce fault-specific DTI_i and observation ages; it shall not reuse an unverified RZ three-phase ISR or slice WCET claim. |
| Rationale | Cycle-period assertions must be backed by the actual target, code and interference model. |
| Source IDs | DEV-CORE, STD-IEC3, STD-IEC2 |
| SC Link | STO-SC_FW-013, STO-SC_FW-016, STO-SC_FW-021 |
| Acceptance Criteria | Worst-case build/clock/interrupt/status loading measurements plus justified analysis satisfy every approved DTI_i/T_SAMPLE_MAX and total fault budget; intentional overrun or missed completion inhibits operation and suppresses watchdog refresh. |
| Verification | Scheduler/code review, WCET/schedulability analysis and target overload measurements. |
| Verification Case | VV-DIAG-011 |
| Acceptance Blockers | HW-G05, DTI_i, T_SAMPLE_MAX, T_COMM_MAX, T_FAULT_MAX, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-013 - Freshness and plausible feedback

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-013 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Freshness and plausible feedback |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Safety observations shall carry valid acquisition/completion state and age; missing, stale, stuck or implausible feedback shall not be treated as a diagnostic pass or authorization to release inhibition. |
| Rationale | Repeated old samples or stuck feedback can mimic a healthy path. |
| Source IDs | SCH-DIAG-A-001, SCH-DIAG-B-001, SCH-SUP-A01 |
| SC Link | STO-SC_FW-012, STO-SC_FW-015, STO-SC_FW-005 |
| Acceptance Criteria | Stale-buffer, missed-conversion, frozen feedback, channel-swap and invalid acquisition injections are rejected within T_SAMPLE_MAX and trigger the assigned safe reaction within T_FAULT_MAX; positive vectors prove recovery cannot bypass fault-latch guards. |
| Verification | Dataflow/code review, unit/state tests and target stale/implausible-signal injection. |
| Verification Case | VV-DIAG-013 |
| Acceptance Blockers | HW-G05, T_SAMPLE_MAX, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-014 - Shared diagnostic resource limits

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-014 |
| Owner | Hardware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-005, FSA-STO-006 |
| Closure Evidence IDs | EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| Name | Shared diagnostic resource limits |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The fault/coverage model shall account for common IC13, IC24, software, supply and ground failures and shall not count two feedback readings from shared resources as independent diagnostic channels. |
| Rationale | A shared failure can defeat both apparent observations. |
| Source IDs | SCH-CCF-001, SCH-CCF-002, STD-IEC2, STD-ISO |
| SC Link | STO-SC_FW-003, STO-SC_FW-010, STO-SC_FW-015 |
| Acceptance Criteria | DFA/FMEDA and common-resource injection identify all credited/uncredited outcomes; each independence claim has an approved argument and evidence; unresolved shared dangerous modes remain safety-credit blockers. |
| Verification | DFA/FMEDA review and shared-resource fault tests. |
| Verification Case | VV-DIAG-014 |
| Acceptance Blockers | HW-G05, HW-G06, HW-G13, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-015 - Fan and STO-supply coupling validation

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-015 |
| Owner | Hardware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-005, FSA-STO-006 |
| Closure Evidence IDs | EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| Name | Fan and STO-supply coupling validation |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The hardware/validation argument shall account for fan branch disturbances on the shared P24S STO-side supply and establish whether protection/diagnostics preserve STO under the approved fan faults. |
| Rationale | Fan control is not credited as safety, but its supply coupling can affect safety paths. |
| Source IDs | SCH-CCF-003, STD-IEC2, STD-ISO |
| SC Link | STO-SC_FW-003, STO-SC_FW-005, STO-SC_FW-023 |
| Acceptance Criteria | Approved fan short/stall/load/transient cases and protection analyses demonstrate the required STO outcome within the applicable budget; no unverified isolation or automatic firmware protection is credited. |
| Verification | Branch/protection/DFA analysis and instrumented fan/supply fault tests. |
| Verification Case | VV-DIAG-015 |
| Acceptance Blockers | HW-G06, HW-G07, T_STO_MAX, T_FAULT_MAX, VARIANT, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-016 - Final driver inhibition under supply faults

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-016 |
| Owner | Hardware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-003, FSA-STO-006 |
| Closure Evidence IDs | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| Name | Final driver inhibition under supply faults |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Validation shall establish final gate inhibition for fitted driver types under buffer high impedance, stuck outputs, resistor faults and powered/unpowered/partial-supply combinations; firmware GPIO or test-bit success shall not substitute for that evidence. |
| Rationale | Opposite-polarity driver inputs and output bias create a system-level dependency. |
| Source IDs | SCH-DRV-001, SCH-PWM-001, SCH-CCF-002 |
| SC Link | STO-SC_FW-007, STO-SC_FW-017, STO-SC_FW-023 |
| Acceptance Criteria | All approved six-PWM/driver input and supply-fault combinations have measured or justified safe outcomes meeting T_STO_MAX/T_FAULT_MAX; failing or untested dangerous cases block release and are retained in the fault model. |
| Verification | Fitted-driver truth-table/bias analysis and drive-level gate/supply fault injection. |
| Verification Case | VV-DIAG-016 |
| Acceptance Blockers | HW-G04, HW-G06, HW-G10, T_STO_MAX, T_FAULT_MAX, VARIANT, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-DIAG-017 - Diagnostic mode feasibility and pre-expiry inhibition

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-DIAG-017 |
| Owner | Firmware / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-002, FSA-STO-006 |
| Closure Evidence IDs | EVD-DTI, EVD-OWNERS |
| Name | Diagnostic mode feasibility and pre-expiry inhibition |
| History | 2026-10-08: v0.2 initial addition responding to FSA-STO-002, FSA-STO-006 |
| Requirement | For each potentially credited diagnostic, the design shall specify allowed states, stimulus, expected observations, worst-case duration, maximum DTI_i and safe reaction; if a required test cannot execute in READY, firmware shall prevent or terminate operation early enough to establish validated inhibition before the diagnostic freshness limit expires, including execution/preemption and inhibition propagation, and shall latch a fault when the required deadline or result is not met. Active RUN injection shall remain prohibited until its TEST_ENVELOPE and timing safety are approved and validated; diagnostic intervals shall not be extended merely to enable operation. |
| Rationale | Inhibited-only active tests do not by themselves demonstrate coverage during sustained READY. The restriction must not create an unlimited latent-fault interval. |
| Source IDs | FSA-STO-002, STD-IEC2, STD-IEC3, STD-ISO |
| SC Link | STO-SC_FW-011, STO-SC_FW-015, STO-SC_FW-016 |
| Acceptance Criteria | The approved per-fault mode/timing matrix demonstrates each permitted READY duration and pre-expiry margin under worst-case interference. Prolonged READY, unavailable test windows, missed stimuli, stale results and failed inhibit propagation never produce an accepted diagnostic pass or unauthorized release. Missing DTI_i, margin or validated inhibition evidence blocks release and diagnostic credit; coverage remains pending until linked fault results pass. |
| Verification | Mode/fault and schedulability analysis, state/unit tests, worst-case prolonged-READY and deadline fault-injection traces. |
| Verification Case | VV-DIAG-017 |
| Acceptance Blockers | HW-G04, HW-G05, HW-G06, DTI_i, T_FAULT_MAX, T_SAMPLE_MAX, T_COMM_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### 4.3. Faults During FAULT Mode

#### STO-SRS_FW-S-006 - Latched fault and inhibit authority

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-006 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-003, FSA-STO-006 |
| Closure Evidence IDs | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| Name | Latched fault and inhibit authority |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | On a detected safety fault, IC24 firmware shall request both validated OE2 inhibition paths, enter FAULT_LATCHED, retain the cause and prohibit release; GPIO command readback shall not be treated as proof of final gate inhibition. |
| Rationale | PB6/PB7 can actuate inhibit through OR/select logic, whose fitted behavior needs verification. |
| Source IDs | SCH-MCU-001, SCH-CARD-001, STD-IEC3 |
| SC Link | STO-SC_FW-011, STO-SC_FW-017 |
| Acceptance Criteria | Every implemented safety-fault trigger causes both configured inhibit commands and a latched state; release attempts through all interfaces are rejected. Actual gate inhibition meets T_FAULT_MAX; failure to achieve it is recorded as a design/test failure. |
| Verification | State/authority code review, unit tests and target/drive fault-injection tests. |
| Verification Case | VV-S-006 |
| Acceptance Blockers | HW-G02, HW-G04, HW-G10, T_FAULT_MAX, VARIANT, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

#### STO-SRS_FW-S-007 - Controlled reset and no automatic restart

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-007 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Controlled reset and no automatic restart |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | STO demand removal, communication recovery and watchdog reset shall not alone authorize automatic restart; fault reset shall require the approved RESET_AUTHORITY and preserve inhibition through reinitialization and POST. |
| Rationale | Fault recovery and release are separate safety decisions; no safety-certified reset input is established by the schematics. |
| Source IDs | STD-STO, STD-ISO, SCH-CARD-001 |
| SC Link | STO-SC_FW-011, STO-SC_FW-024 |
| Acceptance Criteria | Tests of demand removal, stale/replayed SPI requests, power cycling and watchdog reset show no unauthorized release; reset with any active demand/fault or failed guard is rejected, and authorized recovery follows the reviewed state transitions. |
| Verification | State-machine review, unit/property tests and integration recovery tests. |
| Verification Case | VV-S-007 |
| Acceptance Blockers | HW-G02, HW-G10, RESET_AUTHORITY, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

## 5. Freedom From Interference (FFI) Requirements

### STO-SRS_FW-FFI-001 - Safety state and output write confinement

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-FFI-001 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Safety state and output write confinement |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Safety-state and inhibit-release writes shall be confined to reviewed authority modules; the STM32 MPU/access policy and software/data controls shall be validated for their actual CPU/peripheral/DMA scope without importing EL2/master-MPU claims. |
| Rationale | Physical MCU separation and MPU presence alone do not prove FFI. |
| Source IDs | DEV-MPU, STD-IEC3, STD-ISO, SCH-MCU-001 |
| SC Link | STO-SC_FW-012, STO-SC_FW-021 |
| Acceptance Criteria | The approved access/threat model identifies every output/state writer and unprotected path; unauthorized writes and state corruption cause rejection or validated safe fault reaction, including accesses not covered by the MPU. |
| Verification | Reference-manual/access-policy/code review and target unauthorized-write fault tests. |
| Verification Case | VV-FFI-001 |
| Acceptance Blockers | HW-G02, HW-G08, HW-G10, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-FFI-002 - Non-authoritative status communications

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-FFI-002 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Non-authoritative status communications |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Ordinary SPI/status traffic shall not bypass STO, mask safety faults, change active safety limits, authorize restart or directly refresh the safety watchdog; any configuration/reset service requires a separately approved authority and inhibited-state policy. |
| Rationale | A convenient communication path is not a certified safety protocol or reset authority. |
| Source IDs | SCH-CARD-001, STD-IEC3, STD-ISO |
| SC Link | STO-SC_FW-012, STO-SC_FW-021 |
| Acceptance Criteria | Malformed, replayed, stale and maximum-rate traffic cannot alter restricted safety state/parameters/outputs or watchdog authority; any allowed configuration/reset service is tested against its explicit authorization guards. |
| Verification | Interface/access review, parser/unit tests and integration adversarial-traffic tests. |
| Verification Case | VV-FFI-002 |
| Acceptance Blockers | HW-G02, HW-G10, RESET_AUTHORITY, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-FFI-003 - Bounded communication and interrupt interference

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-FFI-003 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Bounded communication and interrupt interference |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Status handling, interrupts and any DMA activity shall have bounded execution and loading consistent with T_COMM_MAX and all safety deadlines; lower-priority work shall not prevent diagnostic completion or safe reaction. |
| Rationale | An unbounded handler can defeat a correct diagnostic schedule. |
| Source IDs | STD-IEC3, STD-ISO, DEV-CORE |
| SC Link | STO-SC_FW-013, STO-SC_FW-016, STO-SC_FW-021 |
| Acceptance Criteria | Worst-case status/interrupt/DMA loading meets the approved schedulability model and T_COMM_MAX; overload injections are rejected or lead to the required inhibited state without unauthorized watchdog refresh. |
| Verification | Interference/WCET analysis and target maximum-load/overrun tests. |
| Verification Case | VV-FFI-003 |
| Acceptance Blockers | T_COMM_MAX, DTI_i, T_FAULT_MAX, HW-G05, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-FFI-004 - Reset, boot, debug and configuration interference

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-FFI-004 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Reset, boot, debug and configuration interference |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The released design shall control reset/boot/debug and safety peripheral configuration authority and detect unauthorized configuration changes; interference from RZ or optional-card interfaces shall not produce an unvalidated release path. |
| Rationale | Reset/debug and remap controls can affect safety outputs before or outside ordinary task execution. |
| Source IDs | DEV-GPIO, DEV-WDG, SCH-CARD-001 |
| SC Link | STO-SC_FW-004, STO-SC_FW-021, STO-SC_FW-020 |
| Acceptance Criteria | Approved production/debug/boot policies and all reset/configuration authority paths are documented; injected reset/boot/debug/configuration disturbances preserve safe inhibition or trigger the approved reaction and cannot silently alter safety limits. |
| Verification | Authority/option-byte/pin review and target reset/debug/configuration injection. |
| Verification Case | VV-FFI-004 |
| Acceptance Blockers | HW-G08, HW-G10, VARIANT, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-FFI-005 - Optional-card and non-safety coupling boundary

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-FFI-005 |
| Owner | Hardware / Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-003, FSA-STO-006 |
| Closure Evidence IDs | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| Name | Optional-card and non-safety coupling boundary |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Each approved assembly variant shall define CN11/IC17/IC19/Q6/Q7 control priority and all non-safety electrical coupling; optional Safety-PCBA functions shall not receive safety credit or override required inhibition without explicit allocation and validation. |
| Rationale | Optional links, selectors and shared resources can change the apparent disable authority. |
| Source IDs | SCH-CARD-001, SCH-MCU-001, SCH-CCF-002, STD-IEC3 |
| SC Link | STO-SC_FW-009, STO-SC_FW-021, STO-SC_FW-001 |
| Acceptance Criteria | The variant truth table covers every relevant MCU/card/reset/supply combination and agrees with fitted links; tests demonstrate required inhibition priority. Undefined/unapproved variants cannot enable operation. |
| Verification | Variant BOM/truth-table/DFA review and target priority/selector fault tests. |
| Verification Case | VV-FFI-005 |
| Acceptance Blockers | HW-G02, HW-G06, HW-G10, VARIANT, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

## 6. Non-Functional Requirements

### STO-SRS_FW-S-011 - Safety parameter acceptance gate

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-011 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Safety parameter acceptance gate |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Safety timing, supply limits, diagnostic test envelopes, variant and reset/mission assumptions shall be versioned, approved and integrity-checked; no missing, unapproved or out-of-range value shall enable operation or produce an acceptance PASS. |
| Rationale | Explicit open parameters are blockers, not permissive defaults or implicit legacy values. |
| Source IDs | STD-IEC3, STD-ISO, OWN-06 |
| SC Link | STO-SC_FW-012, STO-SC_FW-016, STO-SC_FW-024 |
| Acceptance Criteria | Every required parameter has an approved identifier/value/range/owner; absent, corrupt and boundary-invalid parameter tests preserve inhibition and report BLOCKED or failure. Configuration changes require impact review and revalidation. |
| Verification | Parameter-baseline inspection, static/code review and configuration fault tests. |
| Verification Case | VV-S-011 |
| Acceptance Blockers | T_STO_MAX, T_FAULT_MAX, DTI_i, T_POST_MAX, T_WDG_MAX, T_SAMPLE_MAX, T_COMM_MAX, SUPPLY_LIMITS, TEST_ENVELOPE, VARIANT, RESET_AUTHORITY, MISSION_PTI, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-S-012 - Qualified self-test measures

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-012 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Qualified self-test measures |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | CPU/program-flow/register and other software self-tests shall have an explicit fault model, integration constraints and qualification rationale consistent with the SC 2 allocation; no library shall be described as certified without applicable product/version/device evidence. |
| Rationale | Hardware features or template library wording do not establish software fault coverage. |
| Source IDs | STD-IEC3, DEV-CORE, DEV-MEM |
| SC Link | STO-SC_FW-018, STO-SC_FW-022 |
| Acceptance Criteria | Selected test measures have reviewed fault/coverage limits, source/version/tool evidence and target integration results; every claimed certification is backed by its exact scope, and unsupported certification wording is absent. |
| Verification | Qualification-evidence inspection, design/code review and prescribed target fault tests. |
| Verification Case | VV-S-012 |
| Acceptance Blockers | HW-G02, HW-G05, HW-G13, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-S-013 - Executable and constant integrity

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-013 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Executable and constant integrity |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Firmware shall verify the identified executable image and safety-critical constants/parameters using a reviewed integrity scheme with specified coverage and expected values; a mismatch shall inhibit release and latch a fault when detected during operation. |
| Rationale | CRC availability does not automatically cover all relevant regions or establish authenticity. |
| Source IDs | DEV-MEM, STD-IEC3 |
| SC Link | STO-SC_FW-020, STO-SC_FW-014 |
| Acceptance Criteria | Every included region and exclusion is enumerated and justified; corruption injection in each covered region is detected by the approved schedule and safe reaction; expected values and image identity are reproducible and controlled. |
| Verification | Image/CRC coverage inspection, code/unit tests and target corruption injection. |
| Verification Case | VV-S-013 |
| Acceptance Blockers | HW-G05, DTI_i, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-S-014 - RAM parity, tests and stack bounds

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-014 |
| Owner | Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | RAM parity, tests and stack bounds |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The RAM/stack integrity design shall specify parity-error handling, startup/runtime test regions, live-data preservation, stack bounds and safe reaction without exceeding the K4U6 memory/timing budget. |
| Rationale | SRAM parity and destructive tests can only be credited with verified handling and interference control. |
| Source IDs | DEV-MEM, STD-IEC3 |
| SC Link | STO-SC_FW-019, STO-SC_FW-014 |
| Acceptance Criteria | Fault tests demonstrate the specified parity/test/overflow detection and inhibit reaction; destructive operations never corrupt active stack/live data; measured maximum stack and test overhead fit reviewed capacity and deadlines. |
| Verification | Memory-map/test design inspection, static analysis and target memory/stack fault tests. |
| Verification Case | VV-S-014 |
| Acceptance Blockers | HW-G05, DTI_i, T_FAULT_MAX, T_POST_MAX, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-S-015 - Software lifecycle and reproducible baseline

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-015 |
| Owner | FSM / Firmware |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Software lifecycle and reproducible baseline |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The project shall maintain controlled requirements/design/code/test traceability, coding/static-analysis rules, tool/version suitability, reviews, reproducible build configuration and change-impact evidence for the credited safety software. |
| Rationale | Systematic capability is supported by lifecycle evidence, not document generation alone. |
| Source IDs | OWN-04, STD-IEC3, STD-ISO |
| SC Link | STO-SC_FW-022, STO-SC_FW-002 |
| Acceptance Criteria | Each implemented requirement traces to reviewed design/code and actual verification records; controlled build inputs reproduce the released image or have a reviewed reproducibility rationale; unresolved safety-impacting changes block release. |
| Verification | Lifecycle/configuration audit and build/tool evidence inspection. |
| Verification Case | VV-S-015 |
| Acceptance Blockers | HW-G02, HW-G13, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-S-016 - Hardware integrity and PL validation evidence

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-S-016 |
| Owner | FMEDA / V&V |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-005, FSA-STO-006 |
| Closure Evidence IDs | EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| Name | Hardware integrity and PL validation evidence |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Before safety-credit baseline, the project shall substantiate DC/SFF and related IEC hardware integrity evidence and separately substantiate PL e architecture/software/validation evidence, including shared-resource, single-fault and fault-accumulation behavior. |
| Rationale | Two inputs and document completeness do not establish SIL 3 or PL e. |
| Source IDs | OWN-03, OWN-05, STD-IEC2, STD-ISO, SCH-CCF-001, SCH-CCF-002, SCH-CCF-003 |
| SC Link | STO-SC_FW-003, STO-SC_FW-010, STO-SC_FW-023 |
| Acceptance Criteria | Reviewed calculations identify failure-rate/mission assumptions and validated diagnostic mappings; EN ISO evidence includes PLr, Category rationale, MTTFd/DCavg/CCF and validation; all safety-credit gaps are closed with actual evidence or remain release blockers. |
| Verification | FMEDA/FTA/DFA and quantitative review; independent design review and drive fault/environmental validation. |
| Verification Case | VV-S-016 |
| Acceptance Blockers | HW-G05, HW-G06, HW-G07, HW-G13, MISSION_PTI, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

## 7. Requirements for Installation & Maintenance

### STO-SRS_FW-NS-001 - Draft status and evidence classification

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-NS-001 |
| Owner | FSM |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Draft status and evidence classification |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Generated documents and status reports shall distinguish source-backed facts, owner allocations, proposals, open evidence and actual verification results; v0.1 drafts shall not be presented as implemented, independently assessed or certified. |
| Rationale | An auditable draft must not convert generation or trace checks into safety validation. |
| Source IDs | OWN-01, OWN-03, OWN-04, OWN-06 |
| SC Link | STO-SC_FW-002, STO-SC_FW-022, STO-SC_FW-024 |
| Acceptance Criteria | SC/SRS metadata, evidence registry and handoff retain draft/pending status and all open blockers; no unsupported achievement, executed-test or assessor-approval claim is present. |
| Verification | Document and evidence-status inspection. |
| Verification Case | VV-NS-001 |
| Acceptance Blockers | FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-NS-002 - Integration and maintenance assumptions

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-NS-002 |
| Owner | FSM / Safety Manual |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-001, FSA-STO-006 |
| Closure Evidence IDs | EVD-INPUT, EVD-OWNERS |
| Name | Integration and maintenance assumptions |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The integration/safety documentation shall state external demand/reset, residual-motion/load, wiring/EMC/grounding, mission and proof/maintenance assumptions; it shall not imply STO provides isolation, controlled stopping or holding. |
| Rationale | Machine-level obligations and proof-test assumptions cannot be inherited from the template. |
| Source IDs | STD-STO, STD-ISO, STD-IEC2 |
| SC Link | STO-SC_FW-024, STO-SC_FW-023 |
| Acceptance Criteria | Reviewed information-for-use covers all approved assumptions and MISSION_PTI; prescribed maintenance/proof tests trace to failure modes and validation evidence, with no unsupported 20-year or maintenance-free claim. |
| Verification | Safety/integration manual inspection and procedure validation. |
| Verification Case | VV-NS-002 |
| Acceptance Blockers | HW-G03, HW-G13, MISSION_PTI, RESET_AUTHORITY, FSA-STO-001, EVD-INPUT, STO_INPUT_CONTRACT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-NS-003 - Source provenance and board-pair baseline

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-NS-003 |
| Owner | FSM |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Source provenance and board-pair baseline |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | The project shall approve board-pair revisions, physical CN8/S2 mating, fitted parts/links and source provenance, retaining current source hashes and resolving netlist/PDF date differences and safety-relevant export warnings. |
| Rationale | Matching connector positions and filenames are not a released compatible assembly baseline. |
| Source IDs | OWN-01, SCH-LINK-001, SCH-CARD-001 |
| SC Link | STO-SC_FW-003, STO-SC_FW-024, STO-SC_FW-001 |
| Acceptance Criteria | Signed baseline, orientation/continuity and fitted-BOM records match the approved VARIANT; HW-G11/HW-G12 are resolved or formally remain blockers. Historical generated claims do not replace current evidence. |
| Verification | Source/BOM/revision inspection, log reconciliation and board continuity tests. |
| Verification Case | VV-NS-003 |
| Acceptance Blockers | HW-G01, HW-G10, HW-G11, HW-G12, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-NS-004 - Non-credited functions and controlled changes

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-NS-004 |
| Owner | FSM |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Non-credited functions and controlled changes |
| History | 2026-10-08: v0.1 retained normative text; v0.2 finding links and proposed ownership |
| Requirement | Ordinary reporting, motor control, overcurrent/brake/fan functions and optional extended safety functions shall remain outside credited STO firmware claims unless approved change impact, allocation, requirements and validation bring them into scope; firmware updates shall be controlled and performed under validated inhibited conditions. |
| Rationale | Boundary drift or an uncontrolled update can invalidate the accepted safety argument. |
| Source IDs | OWN-01, STD-IEC3, SCH-CARD-001, SCH-CCF-003 |
| SC Link | STO-SC_FW-001, STO-SC_FW-009, STO-SC_FW-024, STO-SC_FW-022 |
| Acceptance Criteria | Boundary/change records explicitly identify credited and non-credited functions; update/interference tests show no unauthorized release; every scope expansion has approved impact and revalidation evidence before use. |
| Verification | Boundary/change/update procedure review and integration update/interference tests. |
| Verification Case | VV-NS-004 |
| Acceptance Blockers | HW-G02, HW-G10, VARIANT, FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

### STO-SRS_FW-NS-005 - Requirement ownership and approval responsibility

| Field | Value |
|---|---|
| Req. No. | STO-SRS_FW-NS-005 |
| Owner | FSM |
| Approval Owner | FSM / System safety owner |
| Owner Assignment Status | Proposed - human confirmation pending |
| Finding IDs | FSA-STO-006 |
| Closure Evidence IDs | EVD-OWNERS |
| Name | Requirement ownership and approval responsibility |
| History | 2026-10-08: v0.2 initial addition responding to FSA-STO-006 |
| Requirement | Every safety requirement shall identify an accountable owner role, an approval-owner role and assignment status, retained consistently in the registry, SRS and traceability. Proposed AI assignments shall not be treated as human-confirmed ownership, verification independence or release approval. |
| Rationale | Parameter approval owners are not a substitute for requirement responsibility and evidence acceptance authority. |
| Source IDs | FSA-STO-006, STD-IEC3, STD-ISO |
| SC Link | STO-SC_FW-022, STO-SC_FW-023 |
| Acceptance Criteria | All requirement records have nonempty owner and approval-owner roles; an FSM-reviewed register confirms those assignments and records required independent verification responsibility. Unconfirmed assignments remain explicit ownership/release blockers, and changing owners cannot remove a technical safety obligation. |
| Verification | FSM ownership-register review and SRS/registry/trace consistency inspection. |
| Verification Case | VV-NS-005 |
| Acceptance Blockers | FSA-STO-006, EVD-OWNERS |
| Evidence Status | Proposed requirement; implementation and verification pending |

## 8. Traceability and Baseline Gate

See [traceability.md](traceability.md), [traceability.json](traceability.json) and [requirements.json](requirements.json) for both trace directions, sources, acceptance criteria and verification cases. No orphan concept or requirement is permitted.

All thirteen HW-G items remain open. All parameters below are OPEN; an unapproved value cannot produce acceptance PASS. These are draft acceptance blockers, not permission to operate.

| Parameter | Unit / scope | Approval owner |
|---|---|---|
| T_STO_MAX | ms | System safety owner |
| T_FAULT_MAX | ms | System safety owner |
| DTI_i | ms | FMEDA and firmware owners |
| T_POST_MAX | ms | Firmware safety owner |
| T_WDG_MAX | ms | Firmware and hardware owners |
| T_SAMPLE_MAX | ms | Firmware safety owner |
| T_COMM_MAX | ms | Firmware safety owner |
| SUPPLY_LIMITS | V with tolerances | Hardware safety owner |
| TEST_ENVELOPE | approved operating/pulse limits | System and firmware safety owners |
| VARIANT | released configuration identifier | Hardware safety owner |
| RESET_AUTHORITY | approved interface/policy | System safety owner |
| MISSION_PTI | approved mission/proof-test assumptions | System safety owner |
| STO_INPUT_CONTRACT | approved specification identifier | System / Hardware |

Gate: CONDITIONAL for independent review of the draft; BLOCKED for safety-credit baseline, implementation release and certification claims.

## 9. v0.2 Response and Closure Ledger

See [finding_responses.md](finding_responses.md), [change_table.md](change_table.md) and [closure_evidence.json](closure_evidence.json). All six finding statuses are OPEN; no actual evidence or approval has been supplied. Proposed owner assignment is not confirmation. All original 41 requirements are retained without weakening their statements, acceptance or verification; three additional requirements strengthen the contract, diagnostic feasibility and ownership obligations.
