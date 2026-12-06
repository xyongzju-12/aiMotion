# LXM18H STO Firmware Safety Concept

Version: v0.2 | Date: 2026-10-08 | Status: PROVISIONAL DESIGN DRAFT

Author role: safety-expert, AI-assisted design-side drafting. Review: revised after the 06 assessor-role findings; independent human and v0.2 review pending. Approval: pending human design owner. This document is not a certification decision or implementation release.

## 1. Introduction

This fresh Safety Concept defines the proposed STM32 Safety-MCU firmware architecture for the supplied control board v3.0_0729 and power board S3. It is established before deriving the companion SRS. SIL 3 and PL e remain system targets, not achieved results. Software systematic capability SC 2 is the owner-provided, external-assessor-confirmed allocation; the underlying decision record, scope and assumptions must be referenced before baseline acceptance. SC in this document title means Safety Concept.

The hardware baseline is [this run's hardware analysis](../../hardware-analysis/hardware-safety-analysis.md), with its source manifest and SCH path IDs. The board-level evidence identifies IC24 as STM32C031K4U6. The source Word template is used for document structure, identifiers and record fields only; its RZ/T2M privilege levels, fixed timing, quantitative integrity values and self-test certification claims are not imported.

Owner input IDs: OWN-01 fresh SC/SRS and template structure; OWN-02 IC24 STM32C031K4U6; OWN-03 SIL 3 / PL e targets; OWN-04 software systematic capability SC 2 allocation; OWN-05 requested IEC/EN ISO standards; OWN-06 architecture-first generation and bidirectional traceability. These are owner statements, not independent verification records.

### 1.1 Source and claim discipline

HW = current hardware report and its SCH path IDs. DEV = local STM32C031 datasheet, DS13867 Rev 1, page references stated below; it is restricted and is not copied into these deliverables. STD = safety-standard topic interpretation, not an exact-clause compliance finding. PROP = a proposed design decision requiring review. GAP = unresolved evidence or implementation/validation need. Templates are immutable inputs.

### 1.2 Standards applicability

| Standard | Application in this draft | Evidence still required |
|---|---|---|
| IEC 61508-3 | Safety-related STM32 software lifecycle and owner SC 2 allocation | Allocation decision record, techniques/measures rationale, verification, tools, configuration and validation |
| IEC 61508-2 | Hardware integrity; credited diagnostic mapping to DC/SFF and dangerous failure analysis | FMEDA, failure sources, fault coverage, intervals, independent safe reaction and quantitative results |
| IEC 61800-5-2 | STO definition, demand, safe state, integration and validation | Applicable edition/source, accepted response-time definition, demand and fault tests |
| EN ISO 13849-1 | PL e target, safety-related software and validation evidence | Applicable EN edition, PLr allocation, software classification, Category rationale, MTTFd/DCavg/CCF and validation |

Local IEC 61508-1/-2/-3 2010 sources and an ISO 13849-1 PDF exist. Topic guidance was used; normative editions and exact clause mappings are not asserted as verified. The local ISO filename uses 2025, while the Skill source index identifies ISO 13849-1:2023. An IEC 61800-5-2 source and the EN adoption record have not been verified in this run.

## 2. Safety Structure

### 2.1 Module Diagram

Req. No.: STO-SC_FW-001 | Name: Boundary and module architecture | History: v0.1 initial, 2026-10-08

**Verified architecture:** external inputs CN5.3/CN5.4 feed PC1/PC3 and separately control OE1 of IC10/IC11. Both buffers act on the same six PWM signals in cascade. The candidate downstream path is CN8/S2, gate drivers and IGBT motor gates. Physical mating remains unverified. IC24 observes/tests those paths and can drive OE2 inhibition through IC17/IC19. Both STO feedback channels share IC13.

**Proposed firmware boundary:** dedicate IC24 to safety supervision, including initialization, test scheduling, feedback/supply acquisition, fault management, inhibit commands and restart interlock. Any diagnostic or fault reaction credited in hardware integrity is inside the software lifecycle boundary. RZ/T2M motor-control execution, ordinary SPI reporting, optional Safety-PCBA firmware, brake and fan control are not credited by this draft. Their interference and fault coupling must still be evaluated.

The intended safe state is prevention of torque-producing actuation by the drive, not an assertion of instant zero mechanical torque or speed. Buffer high impedance is an intermediate electrical state, not sufficient proof of the safe state. STO does not provide isolation, controlled stopping or mechanical holding.

Sources: OWN-02/03, SCH-STO-A-001, SCH-STO-B-001, SCH-PWM-001, SCH-LINK-001, SCH-DRV-001, SCH-MCU-001. Verification: boundary review, connector continuity, fitted-part logic analysis and hardware fault injection. Open: HW-G01/02/03/04/10.

```mermaid
flowchart LR
    A["CN5 Channel A"] --> OA["PC1 / STO1_EN"] --> BA["IC10 PWM stage"]
    B["CN5 Channel B"] --> OB["PC3 / STO2_EN"] --> BB["IC11 PWM stage"]
    PWM["RZ PWM x6 - no software credit here"] --> BA --> BB
    BB --> H["CN8/S2 - mating to verify"] --> D["Power gate drivers"] --> I["IGBT motor gates"]
    FB["IC13 shared feedback"] -.-> M["IC24 safety supervision"]
    OA -.-> FB
    OB -.-> FB
    M -.-> OR["IC17/IC19 -> OE2 inhibition"]
    OR -.-> BA
    OR -.-> BB
```

FSA-STO-001 / CHG-001: S-017 adds the controlled external STO input contract. Demand polarity, electrical limits/tolerances, invalid-input behavior, external test pulses, endpoints, wiring faults and discrepancy policy remain unapproved. STO_INPUT_CONTRACT and EVD-INPUT are OPEN. Hardware demand response must not depend on firmware filtering or status traffic; validate any proposed pulse policy against T_STO_MAX.

### 2.2 Description for Function Block

#### 2.2.1 STO Safety Function

Hardware demand paths shall not depend on an SPI message or execution of the main motor-control software. This is a design objective to be verified under main-MCU reset, crash, stuck PWM and power-loss combinations. Firmware supervision complements the observed hardware topology but does not establish its fault tolerance.

#### 2.2.2 Safety Integrity Allocation

Req. No.: STO-SC_FW-002 | Name: Integrity allocation and evidence | History: v0.1 initial, 2026-10-08

Use the owner allocation SC 2 for IEC 61508-3 software systematic capability. Do not silently change it to SC 3, treat SC 2 as a SIL rating, or infer that it alone establishes a SIL 3 system. Record the externally confirmed allocation's scope, architectural rationale, restrictions and accepted techniques once supplied. PL e requires a separate software/architecture/validation argument; SIL and PL evidence can align but are not interchangeable. No numeric DC, SFF, PFH, DCavg, mission time or proof-test interval is established here.

Sources: OWN-03/04/05, HW-G02/13, STD. Verification: allocation-record review and separate IEC/EN ISO evidence matrices.

FSA-STO-004 / CHG-004: EVD-ALLOCATION and EVD-STANDARDS separately require the supplied SC 2 allocation decision scope/restrictions and controlled normative editions/EN adoption/software-validation tailoring. Owner-confirmed SC 2 is retained without silently substituting SC 3. No actual record or exact-clause compliance is invented.

### 2.3 Module Reliability Block Diagram

Req. No.: STO-SC_FW-003 | Name: Reliability-model inputs | History: v0.1 initial, 2026-10-08

Treat the two OE1 inhibition opportunities as candidate redundant prevention paths acting on a shared PWM chain. This is not an accepted 1oo2/HFT/Category model. Include common final drivers/IGBTs, IC13, IC24, connector, grounds, supplies, diagnostics and optional-card coupling in FMEDA/FTA/DFA. Shared IC24/IC13 cannot be counted as independent diagnostic channels. Model latent faults, demand timing and fault accumulation before claiming hardware integrity.

Sources: SCH-CCF-001/002/003, SCH-CARD-001, HW-G05/06/07/13. Verification: FMEDA/FTA/DFA, layout/supply analysis and common-resource injections.

### 2.4 STM32C031 Hardware Safety Foundation

Req. No.: STO-SC_FW-004 | Name: Safety-MCU platform | History: v0.1 initial, 2026-10-08

| Device fact | Verified source | Design implication / limit |
|---|---|---|
| IC24 library/schematic identity STM32C031K4U6 | HW C5 and graph | Fitted BOM and silicon revision remain open |
| Cortex-M0+ core, maximum 48 MHz | DEV p1/p9/p11 | No Cortex-R52, EL2/EL1 or RZ interrupt/peripheral assumptions |
| K4 order code selects 16 KB Flash; SRAM is 12 KB with parity | DEV p1/p104 | Linker/map and stack evidence must fit this variant, not the 32 KB x6 option |
| MPU present in the supplied revision | DEV p11 | Region configuration and fault handling need reference-manual and implementation verification |
| CRC unit, ADC, IWDG and WWDG | DEV p1/p19/p22 | Availability does not establish diagnostic coverage or safety certification |
| U denotes UFQFPN; package is 32 pins | DEV p104 and HW | Confirm temperature suffix and actual part/board operating limits before release |
| PB0/PB1/PB2 support ADC_IN17/18/19 | DEV p32 | Validate actual ADC channels, mode and reference/scaling configuration |
| PA11/PA12 are default feedback pins; remap to PA9/PA10 is supported | DEV p28/p33/p35 | Control SYSCFG_CFGR1 and verify no unintended remap |
| U6 temperature code: -40 to +85 C ambient, 105 C junction | DEV p104 | Component capability, not approval of the drive's environmental range |

The pin assignment baseline is physical IC24 pins: 19/21 STO test outputs; 22/23 STO feedback; 10/14 buffer tests; 7/12 buffer feedback; 15/16/17 analog supply inputs; 28/29 digital supply inputs; 30/31 inhibit commands. Pin roles and analog channel availability are datasheet-supported; actual register settings, interrupt routing and target behavior remain unverified. The SRS requires a controlled reference-manual pin map, remap controls and configuration readback before enabling operation. No CPU fault coverage or certified library is assumed.

## 3. Hardware Design

### 3.1 Hardware Functional Block Diagram

Use section 2.1 and the hardware report's six diagrams as circuit evidence. Firmware must respect independent STO demand inputs, both OE1 controls, OE2 inhibition and the actual fitted bias/driver behavior. Optional NC links and Safety-PCBA paths must be resolved by assembly variant; they are not assumed absent.

### 3.2 Sub-block: Power Supply Monitoring

Req. No.: STO-SC_FW-005 | Name: Supply acquisition and reaction | History: v0.1 initial, 2026-10-08

#### 3.2.1 Function and Design

Digital: IC55 observes P5M_STO with VDD=P5M and signals PB4; IC52 observes P5M with VDD=P5M_STO and signals PB5. Analog: P5M_STO_DET2/P3.3M_DET2/P5M_DET2 terminate at PB0/PB1/PB2 through divider/filter/clamp circuits. A distinct P3.3M digital monitor is not established. P5M_STO derives from P12C; P3.3M derives from P5M. P24S is coupled to the fan branch.

#### 3.2.2 Diagnostic Measure

Propose validated digital acquisition plus periodic ADC range checking, freshness supervision and plausibility checks. Set limits from fitted components, tolerances, reference/supply dependence and environmental limits. Cross-powered monitors and VDD/VDDA loss can invalidate observations; prove independent safe inhibition rather than assuming software can act with lost power. Source: SCH-SUP-D01/D02/A01 and SCH-CCF-002/003. Open: HW-G06/07/08/09.

### 3.3 Sub-block: Clock Monitoring

Req. No.: STO-SC_FW-006 | Name: Clock and time-base assurance | History: v0.1 initial, 2026-10-08

Propose startup clock-source validation, configuration readback and runtime timing plausibility against an appropriately independent reference. Verify available CSS/watchdog sources and clock domains for the fitted STM32. Clock-stop and common-clock failures must not be hidden by a supervisor using the same failed time base. No external clock monitor or proven independent timing mechanism is credited by this draft. DEV p17/p22; implementation and fault evidence open.

### 3.4 Sub-block: STO Buffer Chain

Req. No.: STO-SC_FW-007 | Name: Buffer gating and diagnostics | History: v0.1 initial, 2026-10-08

#### 3.4.1 Function and Design

IC10 OE1=STO1_EN, OE2=SF_MCU1_EN, VCC=P5M_STO. IC11 OE1=STO2_EN, OE2=SF_MCU2_EN, VCC=P5M. The symbols show active-low output enables. With valid operating conditions, a high OE is expected to inhibit that buffer. Any safety claim requires fitted-device verification, downstream bias analysis and validation of all six paths, including unpowered/partial-supply states.

#### 3.4.2 Diagnostic Measure

Propose separate STO injection/observation through Q1/PC2 and Q2/PC4 and separate A7/Y7 buffer test bits. Test-bit success alone does not prove the six functional PWM bits or every OE fault. Maintain a fault-to-test mapping and distinguish dangerous detected, dangerous undetected and uncredited cases. Sources: SCH-DIAG-A-001/B-001, SCH-BUF-A-001/B-001, SCH-PWM-001. Open: HW-G03/04/05/11.

### 3.5 Sub-block: Watchdog Supervision

Req. No.: STO-SC_FW-008 | Name: Watchdog and failed-execution reaction | History: v0.1 initial, 2026-10-08

Adapt the template's external-watchdog section: an external watchdog is not established for IC24 in this evidence. Propose validated IWDG supervision, serviced only after the complete safety cycle meets its checks/deadlines; assess WWDG separately. A watchdog reset is not itself proof of torque inhibition. Validate reset/boot GPIO defaults, OR/select paths and hardware inhibition when firmware cannot execute. DEV p22; actual configuration, timeout budget and reset-to-safe evidence open.

### 3.6 Sub-block: Over-Current Protection

Req. No.: STO-SC_FW-009 | Name: Non-credited protection boundary | History: v0.1 initial, 2026-10-08

Do not import RZ ADC/ELC/POEG or microsecond overcurrent claims. Existing overcurrent/brake/fan interfaces are outside credited STO firmware functions in this draft. Evaluate electrical coupling; any later safety credit requires explicit allocation, architecture impact, requirements and validation.

### 3.7 Consolidated HW Diagnostic Coverage

Req. No.: STO-SC_FW-010 | Name: Diagnostic-credit evidence model | History: v0.1 initial, 2026-10-08

All proposed diagnostics have **credit pending**. Link each credited FMEDA failure mode to a concrete diagnostic, assumptions, detection interval, fault reaction and test result. DC/SFF evidence is handled under IEC 61508-2; ISO DCavg/CCF/PL evidence is separately reconciled. No numerical target is invented from the template. Sources: HW-G05/06/13, OWN-05, STD.

FSA-STO-005 / CHG-005: EVD-INTEGRITY and EVD-VALIDATION are separate missing-evidence gates for IEC DC/SFF/PFH and PL e calculations, mission assumptions, shared-resource/fan DFA and executed validation. VV identifiers remain planned cases, not passing results. The fault/coverage matrix is required work, not a completed FMEDA.

## 4. Software Design

### 4.1 Module State Transition Diagram

Req. No.: STO-SC_FW-011 | Name: State authority and restart | History: v0.1 initial, 2026-10-08

Proposed states: INIT_INHIBIT, POST_INHIBIT, READY, STO_ACTIVE and FAULT_LATCHED. READY permits release only after valid POST, fresh diagnostics, valid variant/parameters, absent STO demand and a separately authorized start/reset decision. Any invalid diagnostic, execution deadline or safety configuration enters FAULT_LATCHED. STO demand enters STO_ACTIVE without relying on SPI. Demand removal alone does not authorize automatic restart. A fault reset must preserve inhibition and rerun initialization/POST; unsafe conditions reject reset. Reset source/authority must be approved before implementation baseline.

```mermaid
stateDiagram-v2
    [*] --> INIT_INHIBIT
    INIT_INHIBIT --> POST_INHIBIT: configuration valid
    POST_INHIBIT --> READY: POST passed and release guards satisfied
    READY --> STO_ACTIVE: STO demand
    STO_ACTIVE --> READY: demand removed and explicit release authorization
    INIT_INHIBIT --> FAULT_LATCHED: invalid configuration
    POST_INHIBIT --> FAULT_LATCHED: POST failure
    READY --> FAULT_LATCHED: diagnostic or deadline failure
    STO_ACTIVE --> FAULT_LATCHED: internal safety fault
    FAULT_LATCHED --> INIT_INHIBIT: authorized reset while inhibited
```

### 4.2 Software Architecture

Req. No.: STO-SC_FW-012 | Name: Bounded safety software modules | History: v0.1 initial, 2026-10-08

Propose seven modules: PlatformInit; SafetyStateManager; DiagnosticScheduler; STO/BufferDiagnostics; SupplyClockMonitor; InhibitDriver; and BoundedStatusInterface. Only SafetyStateManager/InhibitDriver may authorize release. Diagnostics request faults, not release. SPI reporting is lower priority, bounded and non-authoritative. Safety parameters/variant configuration are versioned and validated before use. No motor-control or general-purpose non-safety application is hosted on IC24 in this proposed boundary.

### 4.3 Sub-Module: Safety Diagnostic Scheduler

Req. No.: STO-SC_FW-013 | Name: Scheduler adaptation | History: v0.1 initial, 2026-10-08

Replace the template's RZ three-phase ISR mechanism with a bounded STM32 safety-cycle scheduler. Select timer/interrupt resources only after verified pin/peripheral/configuration analysis. Fixed-priority diagnostic work, acquisition freshness and completion bookkeeping precede watchdog service. Interrupts must not create an unbounded interference path. There is no proved period or WCET yet.

### 4.4 Sub-Module: POST Sequence

Req. No.: STO-SC_FW-014 | Name: Inhibited initialization and POST | History: v0.1 initial, 2026-10-08

While inhibited, check reset cause, variant/parameter integrity, GPIO/remap and clock configuration, RAM/stack, executable image integrity, supplies and selected diagnostic paths. Detect missing/stale feedback and prohibit release on any failure. POST test sequencing must not cause unwanted gate actuation. Silicon parity/CRC capabilities support possible measures but do not replace software/test validation.

### 4.5 Sub-Module: Runtime Diagnostic Slices

Req. No.: STO-SC_FW-015 | Name: Fault-mapped runtime diagnostics | History: v0.1 initial, 2026-10-08

Assign each diagnostic a fault model, allowed operating states, stimulus, expected observation, deadline and reaction. Until pulse safety/operating limits are approved, permit active injection only while hardware inhibition is maintained. Resolve the resulting online diagnostic-interval feasibility before claiming coverage. Do not infer proof of all six PWM channels from A7/Y7 test bits. Track stale, stuck and implausible signals independently of successful test counts.

FSA-STO-002 / CHG-002: DIAG-017 requires a fault-specific state/stimulus/observation/DTI/WCET/reaction matrix. For tests unavailable in READY, approved operation must be prevented or terminated with enough margin to achieve validated inhibition before freshness expires, accounting for worst-case preemption and propagation. Missed completion or a failed result enters FAULT_LATCHED. This proposed strategy is not demonstrated feasibility; EVD-DTI remains OPEN and all credit stays pending. Do not authorize active RUN injection or extend DTI to avoid a blocker.

### 4.6 Timing Analysis: WCET and Diagnostic Interval

Req. No.: STO-SC_FW-016 | Name: Approved timing budget | History: v0.1 initial, 2026-10-08

Proposed budget identifiers: T_STO_MAX (external demand to validated torque inhibition), T_FAULT_MAX (credited internal failure occurrence to safe inhibition), DTI_i (maximum fault-specific diagnostic interval), T_POST_MAX, T_WDG_MAX, T_SAMPLE_MAX and T_COMM_MAX. Every value is OPEN, not a permissive default. For each credited fault, worst-case detection wait + execution/preemption + inhibit propagation must meet the approved total bound. Define measurement endpoints, environmental envelope and uncertainty. A missing budget blocks acceptance/release rather than silently passing a parameterized test.

### 4.7 Sub-Module: SafeShutoff Procedure

Req. No.: STO-SC_FW-017 | Name: Inhibition and fault latching | History: v0.1 initial, 2026-10-08

On a detected safety fault, request both OE2 inhibition paths through PB6/PB7, record the cause, latch the fault, suppress release and service only validated recovery behavior. Expected high-active disable must be checked through fitted IC17/IC19 and selector paths; readback of the commanded GPIO is not proof of final gate inhibition. Failure of CPU/clock/power requires a separately validated hardware safe outcome. Sources: SCH-MCU-001/CARD-001, HW-G02/04/10.

FSA-STO-003 / CHG-003: EVD-VARIANT and EVD-FINAL are separately required for assembled BOM/connector continuity and actual final-gate outcomes under OE/bias/card-authority/reset/partial-supply faults. Unknown variants remain inhibited by the proposed release policy. A commanded OE2 or a test-bit pass does not establish an accepted safety function.

### 4.8 Sub-Module: Self-Test Measures

Req. No.: STO-SC_FW-018 | Name: Qualified self-test approach | History: v0.1 initial, 2026-10-08

No certified self-test library is selected or claimed. Select and justify CPU/register/program-flow/clock/memory measures against the fault model and SC 2 lifecycle allocation. If a vendor library is adopted, verify exact device/version/configuration, qualification evidence, restrictions and integration tests. Otherwise qualify the project measures without calling them certified.

### 4.9 Sub-Module: RAM Integrity

Req. No.: STO-SC_FW-019 | Name: RAM and stack protection | History: v0.1 initial, 2026-10-08

Use the verified 12 KB SRAM/parity capability with defined error handling. Plan destructive startup tests only over safely excluded/managed regions; runtime tests must preserve live data and scheduling. Establish stack bounds, high-water evidence, overflow detection and parameter/data integrity. Parity detection is not automatic proof of coverage or safe recovery. Capacity and execution overhead must be measured.

### 4.10 Sub-Module: Code Integrity

Req. No.: STO-SC_FW-020 | Name: Executable image integrity | History: v0.1 initial, 2026-10-08

Use a reproducible, identified 16 KB-variant image with defined CRC coverage, expected values, boot checks and fault reaction. Include executable code and safety-critical constants/parameters; explicitly justify any excluded boot or metadata region. Prevent uncontrolled programming/update/debug changes in operation. CRC is not an authenticity or comprehensive systematic-fault claim.

## 5. Freedom From Interference (FFI) Design

Req. No.: STO-SC_FW-021 | Name: STM32 and cross-MCU interference controls | History: v0.1 initial, 2026-10-08

### 5.1 FFI Threat Model and Architecture

Physical separation of IC24 from RZ motor control replaces the template's shared Cortex-R52 CPU0 EL2/EL1 partition. Evaluate SPI flooding/malformed data, reset/boot/debug authority, shared power/ground, optional-card outputs and watchdog/interrupt coupling. Physical separation alone does not establish FFI.

### 5.2 STM32 MPU and Access Configuration

Adapt the EL2-MPU section to STM32 MPU capability described in DEV p11. Define approved regions, privilege/access policy and fault reaction after reference-manual review. No EL2, hypervisor or RZ master-MPU configuration is applicable. Keep safety output/state writes confined to reviewed modules; verify behavior rather than assuming an MPU blocks every peripheral/DMA access.

### 5.3 Cross-MCU and Peripheral Authority

The status interface cannot bypass STO, overwrite safety thresholds, authorize automatic restart or mask a latched fault. Any configuration service is distinct, access-controlled and unavailable during unrestricted operation. Validate all reset and output authority paths for the fitted optional-card variant.

### 5.4 Timing FFI Design

Bound SPI/interrupt/ADC and any DMA activity, reject oversized or malformed traffic, and test maximum-rate interference against the safety deadlines. Watchdog refresh is not delegated to the status handler.

### 5.5 Runtime FFI Verification

Supervise safety configuration integrity, forbidden state/output writes, overruns and stale data. Fault tests must show inhibited behavior under communication flooding, reset/debug interference and state corruption. No legacy Slice #6 timing claim is reused.

## 6. Applied Measures to Control Systematic Faults

Req. No.: STO-SC_FW-022 | Name: Software lifecycle and configuration | History: v0.1 initial, 2026-10-08

### 6.1 Operational Failure Measures

Use the fault model, state guards, inhibition, deadline supervision, integrity checks and controlled recovery described above. These are proposed measures requiring implementation evidence, not proof that a normative techniques table is satisfied.

### 6.2 Software Development Process

Plan requirements/design/code/test traceability; coding rules and static analysis; tool/version control and suitability rationale; peer reviews; compiler/linker configuration; configuration management; reproducible builds; change impact analysis; and verification independence proportionate to the owner SC 2 allocation. Maintain IEC and EN ISO software evidence matrices with actual review/test records.

FSA-STO-006 / CHG-006: Every SRS requirement now has a proposed owner, approval owner and assignment status. NS-005 requires FSM confirmation and consistency across the SRS/registry/trace. EVD-OWNERS remains OPEN; no human assignment, review independence or release approval is inferred from generated fields.

Req. No.: STO-SC_FW-023 | Name: Verification and validation | History: v0.1 initial, 2026-10-08

### 6.3 Verification and Validation

Validate each SRS acceptance criterion using analysis, inspection, software tests and target/drive fault injection as applicable. Include both STO channels, stuck PWM, OE/pull-down/driver faults, shared IC13/IC24/supplies/grounds, fan disturbances, MCU reset/power/clock loss, watchdog failure, stale feedback, pin configuration, memory integrity, SPI overload and fault accumulation. Link credited fault coverage and timing to FMEDA/DFA evidence. Validation has not been executed in this document-generation step.

Req. No.: STO-SC_FW-024 | Name: Integration and maintenance constraints | History: v0.1 initial, 2026-10-08

### 6.4 Integration, Installation and Maintenance

Document external demand/reset requirements, residual motion/load risks, cabling/EMC/grounding assumptions, approved variants/parameters, controlled firmware update and prescribed proof/maintenance tests. Mission time and proof-test intervals require owner analysis; no 20-year or maintenance-free claim is copied. Machine-level braking/holding/isolation obligations remain outside this STO firmware concept.

## 7. SC-to-SRS Traceability and Open Decisions

The companion SRS shall derive stable STO-SRS_FW-S/DIAG/FFI/NS identifiers from STO-SC_FW-001 through -024. A shared machine-readable registry will provide both SC -> SRS and SRS -> SC mappings, source IDs, acceptance criteria and verification methods. Every concept element must have a requirement or an explicit rationale for exclusion. No generated trace link is proof that its test was executed.

The authoritative derived mapping is provided in [traceability.md](traceability.md) and [traceability.json](traceability.json), generated from [requirements.json](requirements.json). Every SRS record names its parent concept elements; the traceability document lists all 24 concept elements back to their requirements and sources.

All HW-G01 through HW-G13 remain open, including partly verified HW-G08: datasheet capabilities can be checked, but actual configuration and target behavior remain unverified. Additional draft gates: allocation record; normative edition/source mapping; approved timing/threshold/variant/mission parameters; qualified self-test/watchdog/FFI design; signed review and target validation.

This revised architecture and companion SRS are ready for further challenge as **provisional v0.2 drafts**; all six finding closures remain pending. It is not ready for safety-credit baseline, implementation release or certification approval.
## 8. v0.2 Finding Responses and Release Gate

See [finding_responses.md](finding_responses.md), [change_table.md](change_table.md) and [closure_evidence.json](closure_evidence.json). All six findings remain OPEN pending required closure evidence and reviewer acceptance. Proposed owner fields and added requirements are document corrections, not evidence closure. All original HW-G01 through HW-G13 and all twelve original parameter groups remain open, plus STO_INPUT_CONTRACT. Frozen v0.1 is preserved. SIL 3 / PL e remain targets and the owner-confirmed SC 2 allocation is unchanged. No implementation, test execution or certification is claimed.
