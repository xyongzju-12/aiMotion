# Safety Concept (SC) — Concept Design Submission

## LXM18H STO SIL 3 / PL e — Firmware Safety Concept (Safety-MCU)

**Document:** LXM18H_STO_SC_FW — firmware safety concept
**Version:** **V2.1** (concept design submission issue)
**Status:** Concept design — **not frozen**. Open items and closure gates are consolidated in §11.
**Date:** 2026-08-06
**Classification:** Confidential — Schneider Electric

| Role | Name | Date |
|------|------|------|
| Author | Functional Safety Team — FW | 2026-08-06 |
| Internal review | (to be recorded before issue) | |
| Approval for concept submission | (to be recorded before issue) | |

| Version | Date | Reason / Changes |
|---------|------|------------------|
| V1.0 | 2026-05-15 | Initial concept based on the former shared application-processor architecture. Retained as historical input only. |
| **V2.1** | **2026-08-06** | **Concept design submission issue** for the changed safety architecture: an independent Safety-MCU hosts the diagnostic layer and the RZ/T2M is outside the safety boundary and carries no credit. Content is architecture, boundary, diagnostic concept, timing diagrams, operating scenarios, reliability and common-cause structure, evidence plan, open items and gates; register-level and pin-level realisation is delegated to the detailed design and to the controlled configuration dataset. **Design-side response to the independent assessment of 2026-08-06** introduced: `STO-SC_FW-013` restored as §3.7 (credited signal allocation, functional only); new `STO-SC_FW-045` (proof-test support) as §5.8; the demand-present detection branch in §5.6; the full seven-field parameter block under each of the three diagnostic timing diagrams; the EN 61800-5-2 product-standard allocation of §9.3; open item **S-10**; and the struck-through record of the merged identifiers `STO-SC_FW-001` and `STO-SC_FW-008`. **Three simplification decisions taken by the project on the same date, each deleting a mechanism together with its failure modes:** (a) the Context 2 non-confirmation becomes an **independent SIL-relevant fault class** with authorized-reset-only handling; (b) the **`Treact,cfg` configuration item is deleted**, fixing the reaction bound at `Treact,fw ≤ 10 ms` and reducing the architecture from four inter-layer flows to **three**; (c) **no dedicated proof-test or maintenance mode exists**. **A fourth decision of the same date tightens rather than relaxes:** the dark-pulse hard limit is reduced from `≤ 10 ms` to **`≤ 1 ms`**, because the former limit was numerically **equal** to the `≥ 10 ms` real-demand qualification filter and was therefore self-contradictory at its own limit; ≈ 200 µs is retained explicitly as the **design candidate**, and the dark-pulse observation windows become configuration-dataset entries carried as new open item **S-10e**. **No design constraint was weakened to produce this issue, and no assessment finding is declared closed by the author.** |

> **No achieved safety value is asserted anywhere in this document — binding.** This document asserts no
> achieved **DC, SFF, PFH, PTC, SIL, PL or β** value. Every such value is an output of [D1] and [D2] and
> is gated by §11. Figures that appear here are **targets**, **assumptions**, **declared values with a
> stated verification obligation**, or **design values subject to confirmation**, and are labelled as
> such.

---

## 1. Introduction

### 1.1 Purpose

This document explains **how** the firmware safety requirements of **[SRS]** are realised on the
dedicated Safety-MCU of control board `TME85332_A60_01`. It is the input to the detailed design, to the
V&V plan [D2], to the software safety manual [D3], and to the diagnostic-coverage section of the
FMEDA [D1].

Where the SRS says *what shall be achieved*, this document says *by which structure, with which
observability limits, and with which evidence still to be produced*.

### 1.2 Design element ID convention

Design elements are identified `STO-SC_FW-nnn`. Each element carries an **SRS link** to the requirement
it realises. IDs are stable across issues; an ID is never reused.

**Retired and merged identifiers are retained, not deleted.** Where the content of an element has been
absorbed into another element, the original ID stays in the §12 trace table **struck through**, with the
absorbing element named. Two identifiers are in that state in this issue: `STO-SC_FW-001` (merged into
`STO-SC_FW-002`) and `STO-SC_FW-008` (merged into `STO-SC_FW-007`). Neither identifier will be reissued.

### 1.3 Reading convention for the diagrams

| Colour | Meaning |
|--------|---------|
| Red / warm | Hardware in the credited STO actuation path |
| Blue | Safety-MCU firmware — credited for diagnostic coverage only |
| Grey | Outside the safety boundary — not credited |

### 1.4 Referenced standards — controlled table

The EC-Type Examination route uses EN standards. **The edition, amendment and harmonised status of each
entry is confirmed against the official EN / OJEU or CEN / CENELEC source as a release action and is
carried as open item S-9.**

| Ref | Standard | Role in the safety argument | Edition / harmonised status |
|-----|----------|------------------------------|------------------------------|
| [N1] | EN IEC 61508 parts 1–4, 6, 7 | SIL and systematic-capability framework | To be confirmed (S-9) |
| [N2] | EN IEC 61508-3 | Software lifecycle and systematic capability of the diagnostic firmware | To be confirmed (S-9) |
| [N3] | EN 61800-5-2 | Product standard — definition and requirements of the STO function | To be confirmed (S-9) |
| [N4] | EN ISO 13849-1 / EN ISO 13849-2 | PL e / Category 3 route, SRESW measures, CCF checklist, validation | To be confirmed (S-9) |
| [N6] | EN ISO 13855 | Machine stopping performance — consumer of the declared response time (§5.4.1) | To be confirmed (S-9) |

> **Retired reference identifier.** **[N5]** is retired and shall not be reissued. It previously listed
> EN IEC 62061 as a standard **not exercised** by this document; the entry has been removed because no
> design element here was derived from it. Reference identifiers are **not renumbered and not reused**,
> so the gap between [N4] and [N6] is intentional. The drive-level route remains **[N3] with [N4]**;
> whether the machine-level integrator additionally invokes EN IEC 62061 is outside this boundary.

### 1.5 Referenced project documents and their control status

| Ref | Document | Control status |
|-----|----------|----------------|
| **[SRS]** | **`LXM18H_STO_SRS_FW` V2.1 — Firmware Safety Requirement Specification, concept design submission issue** (file stem `LXM18H_STO_SRS_FW_V2.0_submission.md`) | **Companion submission item; concept design — not frozen.** The requirement-side counterpart of this document; every `STO-SRS_FW-…` reference resolves there. Its V2.0 working draft is superseded and is not a submission item |
| [H1] | Hardware SRS `SMG-IACH-F-085_LXM18H_SRS_HW_V1.2` (2026-07-31) | Controlled |
| [H2] | Hardware Safety Concept `SMG-IACH-F-084_LXM18H_SC_HW_V1.2` (2026-08-02) | Controlled |
| [S1] | Control-board schematic / netlist `TME85332_A60_01` Rev A60 | Controlled — authority for pin, net and polarity semantics |
| [S2] | Safety-MCU device documentation | Controlled |
| [A1] | External safety-assessment file recording acceptance of the SC 2 allocation | **Not identified** — no ID, issue or date (§11 S-8) |
| [D1] | FMEDA — **to be produced** | Owner of every DC, SFF, PFH, PTC, β and architecture-metric value |
| [D2] | Firmware V&V plan and reports — **to be produced** | Owner of all fault-injection, timing and coverage evidence |
| [D3] | Software safety manual — **to be produced** | Owner of every condition of use |

---

## 2. Safety Structure

### 2.1 Boundary and module overview

| Req. No. | STO-SC_FW-002 | Name | Safety Boundary and Module Structure |
|----------|---------------|------|---------------------------------------|
| SRS link | STO-SRS_FW-S-001, S-003, S-004 | | |

**Description:** The design has three clearly separated domains. The boundary between them is the single
most important statement in this concept.

```mermaid
flowchart TB
    subgraph HW["Credited STO hardware — torque removal happens here"]
        direction LR
        DMD["STO demand<br/>CN5 · 24 V PELV<br/>two channels"] --> OPT["Opto input stages<br/>channel A / channel B"]
        OPT --> ENA["Channel enable networks"]
        ENA --> BUF["Output buffers<br/>primary output-enable"]
        BUF --> GD["Gate drive removed<br/>CN8 — no torque"]
    end
    subgraph MCU["Safety-MCU — diagnostic layer (this document) · SC 2"]
        direction LR
        OBS["Observation<br/>channel feedback · buffer return · supply monitors"]
        DIAG["Diagnostic engines<br/>consistency · supply · buffer · liveness"]
        REACT["Latch · additive inhibit<br/>block re-enable"]
        OBS --> DIAG --> REACT
    end
    subgraph QM["RZ/T2M main controller — outside the safety boundary · QM"]
        RPT["Status display · fault history<br/>commissioning configuration"]
    end
    HW == "sense — credited DC input" ==> MCU
    MCU -. "additive inhibit only — NOT the credited actuation" .-> BUF
    MCU -- "status report — no credit" --> QM
    classDef s fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef d fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    classDef n fill:#f4f6f8,stroke:#8a97a5,color:#333;
    class DMD,OPT,ENA,BUF,GD s;
    class OBS,DIAG,REACT d;
    class RPT n;
```

**Positive architecture statement.** The STO function is implemented as a **dual-channel, hard-wired
hardware path** with **HFT = 1**, monitored by an **independent Safety-MCU** that is separate in silicon,
supply rail and clock from the motion-control processor and that runs **no other application**. The
Safety-MCU adds diagnostic coverage and blocks unsafe re-enable; it is not required for, and cannot
prevent, torque removal.

---

### 2.2 The STO safety function and the three invariants

| Req. No. | STO-SC_FW-003 | Name | STO Safety Function and Firmware Credit |
|----------|---------------|------|------------------------------------------|
| SRS link | STO-SRS_FW-S-001, S-005, S-006, S-029 | | |

**Safety function (per [N3]):** on an STO demand, torque-producing energy to the motor is removed and
prevented from being re-established, without the need to interrupt the supply to the drive.

Three invariants govern everything in this document:

| # | Invariant | Consequence |
|---|-----------|-------------|
| **I-1** | **Torque removal is hardware-borne.** An unpowered, halted, reset or misbehaving Safety-MCU cannot prevent torque removal on a valid demand | The firmware is not an actuation channel and is excluded from the STO response time |
| **I-2** | **The firmware is credited for exactly two things** — (a) diagnostic coverage, turning undetected dangerous failures into detected ones, and (b) blocking unsafe re-enable | Nothing else may be claimed, in this document or downstream |
| **I-3** | **A firmware failure is a loss of diagnostic capability, not a dangerous failure of the actuation path** | In [D1] a firmware failure increases the DU fraction and degrades PFH and SFF; it does not create a demand-mode dangerous failure |

```mermaid
flowchart LR
    IN["STO demand<br/>CN5"] --> A["Channel A<br/>opto → enable → buffer primary OE"]
    IN --> B["Channel B<br/>opto → enable → buffer primary OE"]
    A --> OUT["Torque removed<br/>gate drive blocked at CN8"]
    B --> OUT
    D["Safety-MCU diagnostics<br/>reveals DU faults · does not actuate"]
    D -. "observes A" .-> A
    D -. "observes B" .-> B
    D -. "additive inhibit only<br/>via secondary OE" .-> OUT
    classDef s fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef d fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    class IN,A,B,OUT s;
    class D d;
```

---

### 2.3 Integrity allocation

| Req. No. | STO-SC_FW-004 | Name | Integrity Allocation and Operation Mode |
|----------|---------------|------|------------------------------------------|
| SRS link | STO-SRS_FW-S-008, S-009, S-010 | | |

| Item | Value | Status | Evidence owner |
|------|-------|--------|----------------|
| Safety function | STO per [N3] | — | — |
| Operation mode | **High demand** (> 1 demand/year); **PFH** is the metric. **Continuous mode is not claimed** | Fixed | SRS-HW-S-006 |
| Architecture | **1oo2, HFT = 1, Type B.** A diagnostic suffix is **not** used unless [D1] / [H2] establishes that the diagnostic path independently achieves the claimed safe effect | Fixed notation rule | [H2], [D1] |
| SIL target | SIL 3 | **Target** | [D1] |
| PL / Category target | PL e / Cat 3 | **Target** | [D1] + CCF scoring (§11 S-7) |
| SFF / DC / PFH / MTTFD | ≥ 90 % / ≥ 90 % / < 1 × 10⁻⁷ /h / ≥ 30 a per channel | **Targets** | [D1] |
| PTI / PTC | 5 years / **PTC target ≥ 99 %** — inherited from `SRS-HW-S-007`, **not** an achieved proof-test-coverage claim | **Target** | [D1], [D3] |
| Mission time / ambient | 20 years, 8760 h/a / 0…+55 °C | Fixed | SRS-HW-S-001 |
| Firmware systematic capability | **SC 2** per [N2] | **Asserted, pending [A1]** | [A1] (§11 S-8) |
| RZ/T2M application | **QM** — credited with nothing | Fixed | SYS-SC-015 |

**This concept asserts no achieved DC, SFF, PFH, PTC, β, SIL or PL value.**

---

### 2.4 Reliability block diagram

| Req. No. | STO-SC_FW-006 | Name | Reliability Block Diagram |
|----------|---------------|------|---------------------------|
| SRS link | STO-SRS_FW-S-009 | | |

**Description:** The credited safe-state path is a **parallel (1oo2)** structure of two independent
channels. The diagnostic layer sits **outside** the success path: it does not appear in series with
either channel, because its failure cannot prevent torque removal (invariant I-1). It enters the model
only through the DU → DD transition of the two channels.

```mermaid
flowchart LR
    START(( )) --> CA["Channel A<br/>opto A · enable A · buffer A"]
    START --> CB["Channel B<br/>opto B · enable B · buffer B"]
    CA --> END(( ))
    CB --> END
    DIAGN["Safety-MCU diagnostic layer<br/>NOT in the success path —<br/>acts only on the DU → DD split of A and B"]
    DIAGN -. "diagnoses" .-> CA
    DIAGN -. "diagnoses" .-> CB
    classDef s fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef d fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    class CA,CB s;
    class DIAGN d;
```

**How to read this in [D1]:** a firmware failure does **not** remove a block from the parallel structure.
It moves failure rate from λ<sub>DD</sub> back to λ<sub>DU</sub> in the blocks it was diagnosing. The
diagnostic layer therefore affects PFH and SFF, not the 1oo2 topology.

---

### 2.5 Common-cause failure structure

| Req. No. | STO-SC_FW-043 | Name | Common-Cause Failure Structure — Firmware-Visible Contributors |
|----------|---------------|------|-----------------------------------------------------------------|
| SRS link | STO-SRS_FW-S-009, DIAG-008, FFI-006 | | |

**Description:** A 1oo2 claim is only as good as its common-cause argument. **β and the EN ISO 13849-1
Annex F checklist score are hardware-side obligations carried as open item S-7 and are not asserted
here.** What this concept contributes is the **identification** of the cut-sets that the firmware can
see, cannot see, or is itself part of, so that [D1] can score them rather than discover them.

| # | Common-cause contributor | Effect on the two channels | Firmware position | Treatment |
|---|--------------------------|-----------------------------|-------------------|-----------|
| **CC1** | **Shared feedback buffer and its supply rail** — both channel observations return through one buffer supplied from **channel A's** 5 V rail | Loss of that element removes the **observation** of both channels; the actuation paths are unaffected | Detects it only **indirectly** — both feedback legs implausible, or the rail out of range | The DC of channel B is **conditional on channel A's supply**. [D1] shall book this failure rate against **both** channels' diagnostics and shall **not** average two nominally independent DC figures |
| **CC2** | **Single diagnostic MCU for two channels** | Loss of the MCU removes **all** diagnostic coverage of both channels; actuation unaffected | Cannot detect its own absence | The Category 3 single-fault detection is met by the **hardware** 1oo2 structure. Firmware diversity is not claimed (§9.2) |
| **CC3** | **Shared reset domain** — the Safety-MCU reset net is shared with the QM domain and reachable externally | Silently removes the entire diagnostic layer | **Not detectable inside the boundary** | `STO-SC_FW-041`; open item **H-10**; a stated precondition of the DC in [D1] |
| **CC4** | **Safety-MCU supply rail** — the same rail feeds the MCU, the additive-inhibit pull-ups and the OR gates | Removes the diagnostic layer **and** the additive-inhibit path together | Detected only on recovery | Covered **solely** by the hardware demand path; **no** part of this case may be credited to the pull-up or the additive inhibit (§2.6 HC5) |
| **CC5** | **Environmental / EMC and temperature** acting on both channels | Classic CCF contributor | Firmware contributes confirmation filtering, not immunity | Scored in the Annex F checklist (S-7); validated by the environmental and EMC tests of §9.1 |
| **CC6** | **Systematic specification or design fault** common to both channels | Not covered by any hardware redundancy | Firmware side answered by the SC 2 lifecycle and the SRESW measures of §9.2 | [A1] (S-8) |

**Diversity actually present, stated without overclaiming:** the two 5 V rails have **diverse
observation** (fast digital detector plus an independent analog range monitor — two different detection
principles); the two opto test loops are independent in stimulus and in optical path and are scheduled
with **diverse phase**; the timebase is cross-measured against a diverse oscillator. **None of this is a
β claim.** It is the input to the checklist scoring of S-7.

---

### 2.6 Safety-MCU hardware safety foundation

| Req. No. | STO-SC_FW-005 | Name | Safety-MCU Hardware Safety Foundation |
|----------|---------------|------|----------------------------------------|
| SRS link | STO-SRS_FW-S-013, S-014, S-023, DIAG-012, DIAG-013 | | |

**Description:** The Safety-MCU is a **general-purpose microcontroller**. The vendor publishes **no
safety manual, no FMEDA and no safety-analysis report** for the device family. **No MCU-internal
hardware mechanism is therefore credited as a safe-state actuator in this concept.** A device feature
may be **configured** but not **credited**. The integrity of the credited firmware is built from the
constraints below, each of which is a binding design constraint.

| # | Constraint | Realisation | Credit position |
|---|-----------|-------------|-----------------|
| **HC1** | RAM integrity | **Parity enabled** by device configuration; a parity error raises the device exception handled by the fault reaction of `STO-SC_FW-019`; if the CPU can no longer execute, HC3/HC5 apply | **No credit** for automatic routing of the exception to the output pins |
| **HC2** | Program-memory integrity | CRC over the credited image, verified at startup and periodically in the background. The device has **no ECC**, so the CRC is the only code-integrity measure | **Limitation stated, not claimed away:** the CRC is computed by the same CPU over the same bus that it protects, so a faulty address path or CRC unit can produce a **false PASS**. The startup self-diagnostic verifies the CRC unit against a known-answer vector; the residual uncovered fraction is carried explicitly in [D1] |
| **HC3** | Independent liveness | **Windowed watchdog** on an independent low-speed oscillator, **hardware-started by device configuration** so software cannot stop it | Credited, bounded by the **stated maximum detection time** |
| **HC4** | Clock integrity | 48 MHz crystal with **clock security enabled**; internal oscillator as fallback and as the diverse reference for timebase cross-measurement | Credited as a diagnostic, not as an actuator |
| **HC5** | Output state on loss of CPU control | **External** pull-ups hold the additive-inhibit outputs at the inhibit level whenever the MCU is not driving **and its supply rail is present**; loss of CPU control is detected by HC3, whose reset returns the credited pins to inputs. A timer idle-state configuration is applied **in addition** | Pull-up credited **only within the supply-present domain**. **Two binding limits:** (1) a runaway CPU that **actively drives** a credited pin is not covered by the pull-up — only by the watchdog reset path, within its stated detection time; (2) on **loss of the rail** the pull-up reference collapses with the MCU and the OR gates lose their defined output — that case is covered **solely** by the hardware demand path (CC4, §11 H-10). The timer path is **uncredited** |
| **HC6** | Supply integrity | Internal brown-out reset at the configured level; external supervisor as the hardware undervoltage backstop; firmware-side rail monitoring per `STO-SC_FW-016` | Supervisor is **hardware**, not a firmware diagnostic |
| **HC7** | Configuration integrity — device options | Readout protection, fixed main-memory boot, locked debug, alternate-pin-mapping disabled — all read back at startup (`STO-SC_FW-029`) | Credited via readback |
| **HC8** | Configuration integrity — pin configuration | **Software readback only.** The configuration registers of every credited pin are re-read on the diagnostic schedule and compared against the CRC-protected golden image; a mismatch is a **confirmed fault** → latch → safe state. **No hardware configuration-lock register is used and no hardware-lock credit is taken** | Coverage derived from the software readback alone; the check **counts towards the diagnostic interval** |
| **HC9** | Analog integrity | Internal absolute voltage reference + analog watchdog + signal-path plausibility on the ratiometric rail input | Credited as a diagnostic |
| **HC10** | Determinism | Single application, static allocation, no dynamic memory, no recursion, bounded worst-case execution time at 48 MHz | Design constraint |

---

## 3. Diagnosed Hardware as Seen by the Firmware

> This chapter describes the **diagnosed objects** and, equally important, **what the firmware cannot
> observe**. The authoritative hardware design is [H2] / [S1].

### 3.1 Functional block diagram of the diagnosed hardware

| Req. No. | STO-SC_FW-007 | Name | Diagnosed-Hardware Functional Block Diagram |
|----------|---------------|------|----------------------------------------------|
| SRS link | STO-SRS_FW-S-016, S-017, S-018, S-019 | | |

```mermaid
flowchart TB
    subgraph CHA["Channel A"]
        direction LR
        A1["Opto input stage A"] --> A2["Enable network A<br/>RC low-pass"] --> A3["Output buffer A<br/>primary OE · secondary OE"]
    end
    subgraph CHB["Channel B"]
        direction LR
        B1["Opto input stage B"] --> B2["Enable network B<br/>RC low-pass"] --> B3["Output buffer B<br/>primary OE · secondary OE"]
    end
    subgraph OBS["What the Safety-MCU can observe"]
        direction LR
        O1["Channel observations A / B<br/>via a SHARED feedback buffer,<br/>tapped UPSTREAM of the RC"]
        O2["Buffer-test returns A / B<br/>package high-impedance evidence"]
        O3["Supply monitors<br/>digital detectors + analog range"]
    end
    BLIND["NOT observable:<br/>channel enable levels<br/>secondary-OE drive levels<br/>buffer output nets"]
    A1 -. tap .-> O1
    B1 -. tap .-> O1
    A3 -. test return .-> O2
    B3 -. test return .-> O2
    A2 -.-> BLIND
    B2 -.-> BLIND
    classDef s fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef d fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    classDef x fill:#f4f6f8,stroke:#8a97a5,color:#333,stroke-dasharray: 4 3;
    class A1,A2,A3,B1,B2,B3 s;
    class O1,O2,O3 d;
    class BLIND x;
```

**Input-stage behaviour (from [H1]):** the demand input is opto-isolated per channel, with defined
guaranteed-on / guaranteed-off thresholds, reverse-polarity protection and a hardware debounce of
nominally 1 ms. **Open circuit, broken wire or loss of the external 24 V supply is an active STO demand
by construction.** Each channel is powered from a **dedicated rail**.

---

### 3.2 Observability constraint — the boundary of every claim

| Req. No. | STO-SC_FW-012 | Name | Observability Constraint |
|----------|---------------|------|---------------------------|
| SRS link | STO-SRS_FW-S-019 | | |

Two facts bound everything this concept may claim:

**(a) There is no enable readback.** The Safety-MCU has **no input** on the channel enables or on the
buffer output-enable nets, and the channel observations are tapped **upstream** of the enable filter
network. **No diagnostic may be written or credited as if the buffer output-enable were read back**, and
no external device monitoring (EDM) function exists.

**(b) The secondary output-enable is not owned by the firmware alone.** The OR gate's second input comes
from the external Safety-PCBA connector, and that card can additionally clamp the firmware outputs. This
does not affect the hardware demand path, but it means the additive inhibit is **not a
guaranteed-available mechanism**.

---

### 3.3 Opto input-path diagnostic — dual independent test loops

| Req. No. | STO-SC_FW-009 / STO-SC_FW-010 | Name | Dual Independent Test Loops and Test/Demand Discrimination |
|----------|-------------------------------|------|-------------------------------------------------------------|
| SRS link | STO-SRS_FW-DIAG-005, DIAG-008, DIAG-009 | | |

**Description:** Two structurally independent dark-pulse test loops, one per channel, independent in
stimulus device and in optical path, with **separate engines, separate counters and separate result
storage** — per-channel results are stored **before any combined decision**, so a common decision path
cannot mask a single-channel fault.

**Timing diagram — optocoupler / STO input-path dark-pulse diagnostic:**

```mermaid
sequenceDiagram
    autonumber
    participant SM as Diagnostic engine
    participant HW as Opto input path
    participant FB as Channel observation
    SM->>HW: assert dark pulse (approx. 200 us)
    Note over SM,FB: settling time — no sampling
    SM->>FB: sample inside the validity window
    FB-->>SM: expected response level
    SM->>HW: release pulse
    Note over SM,FB: return time — observation must return to baseline
    SM->>SM: PASS only if response AND return-to-baseline are both valid
    Note over SM: a qualified demand arriving here aborts the test<br/>result is INVALID, never FAIL — and the abort is counted
```

| Rule | Value / requirement |
|------|---------------------|
| Time correlation | A response is valid **only** inside the settling + sampling window; the observation must **return to baseline** |
| Test pulse width | **Design candidate ≈ 200 µs.** Hard limit **≤ 1 ms**, set by **two constraints that apply simultaneously — the stricter governs**: (a) ≤ **one tenth** of the `≥ 10 ms` real-demand qualification filter, so the pulse can never be qualified as a demand **at the limit**, not merely at the candidate; (b) ≤ **10 %** of the enable-filter time constant (hardware analysis). **The limit shall not be raised toward the qualification filter**: a pulse of 10 ms would be qualified as a real STO demand unconditionally and would void non-interference argument 1 below |
| Real-demand filter | **≥ 10 ms** demand-direction level = real STO demand, unconditionally |
| Path independence | The real-demand path is **independent of the test-window logic** |
| Collision rule | A qualified demand inside a test window is processed as a demand; the running test is **aborted and marked invalid — not FAIL** (bounded by `STO-SC_FW-042`) |
| Scheduling | The two loops run at **diverse phase** inside the diagnostic interval |

**Declared diagnostic parameter set — opto input-path dark-pulse test.** The seven fields below are
declared for every diagnostic timing diagram in this document, in the same order, so that they can be
read across the three diagnostics without re-deriving them.

| # | Field | Declared value / rule |
|---|-------|------------------------|
| 1 | **Diagnostic period** | **DTI**, configurable **2…100 ms**, held in the CRC-protected configuration dataset. Worst case is the 100 ms setting; the resulting group bound is **G2 ≤ 110 ms** (§5.4) |
| 2 | **High and low pulse width** | **Dark-pulse (test-active) width — design candidate ≈ 200 µs**, hard limit **≤ 1 ms** per the two-constraint rule above. **Low (test-inactive) width = DTI − pulse width**, i.e. ≥ 1.8 ms at the candidate width and ≥ 1 ms at the hard limit, both at the fastest DTI setting — long enough for the observation to return to baseline before the next pulse |
| 3 | **Feedback observation window** | Sampling is enabled only **after the settling time** and only **inside the validity window** of the same pulse. Samples outside the window are discarded, never counted as PASS or FAIL. **Return to baseline after release is a second, mandatory observation** |
| 4 | **Input filtering / qualification time** | **Real-demand qualification ≥ 10 ms** of demand-direction level, on a path **independent of the test-window logic**. The pulse is bounded at **≤ 1 ms**, so **at least one order of magnitude** separates them at the hard limit and two orders at the 200 µs candidate |
| 5 | **Expected response per operating scenario** | Scenario table §4 (`STO-SC_FW-044`): **S-A / S-B** test runs and PASS is expected; **S-C** demand qualifies, test aborts → **INVALID**; **S-D / S-E** deferred, counted, bounded by `Tdefer,max`; **S-F** FAIL → latch; **S-G** no response or no return-to-baseline → FAIL; **S-H** repeated INVALID → execution-assurance fault (`STO-SC_FW-042`) |
| 6 | **Timeout / mismatch criterion** | **FAIL** if the expected response is absent inside the window **or** the observation does not return to baseline. **INVALID, never FAIL**, if a qualified demand arrives inside the window — and the abort is counted |
| 7 | **Confirmed fault reaction and reaction latency** | Latch an opto-path fault (per channel), assert the additive inhibit within **`Treact,fw` ≤ 10 ms** — a fixed, non-configurable bound (§5.5) — persist, publish, **block re-enable**. Detection + reaction is the **G2** bound of §5.4 |

**Two independent non-interference arguments, both recorded:**

1. **Firmware:** the pulse is bounded at **≤ 1 ms** against a `≥ 10 ms` qualification filter, so **at
   least one order of magnitude** separates them **at the hard limit** — and two orders at the 200 µs
   design candidate — so a test pulse can never be qualified as a demand. **The argument is made
   against the limit, not against the candidate**, so a later change of the candidate value cannot
   invalidate it.
2. **Hardware (structural):** the enable network is a low-pass whose time constant is orders of magnitude
   longer than the pulse, so the excursion a 200 µs pulse produces at the buffer output-enable stays far
   below its effective threshold. The pulse width stays below 10 % of the enable filter time constant.
   The numeric attenuation lives in the hardware analysis evidence.

**The firmware limit shall not be relaxed on the strength of the hardware argument.**

> **Independence has a hardware limit — stated, not hidden.** Both feedback legs return through a
> **single** buffer supplied from **channel A's** rail. This is common-cause contributor **CC1** of §2.5
> and belongs to the hardware FMEDA and the DFA, not to the firmware DC claim. **No per-channel
> independent-fault DC may be credited to the shared leg.**

**Observation dual-role.** The channel observations carry **both** the test response **and** the real
demand state. The test/demand separation above is therefore **load-bearing**, not a convenience.

---

### 3.4 Enable-chain diagnostic — dual-channel consistency

| Req. No. | STO-SC_FW-011 | Name | Channel Consistency Diagnosis |
|----------|---------------|------|--------------------------------|
| SRS link | STO-SRS_FW-DIAG-002 | | |

**Description:** The channel enable levels are **not directly observable** (§3.2). Their `stuck-allow`
failure mode is covered **indirectly** by comparing the two channel observations.

**Definition of the two terms — binding for every document in this set.** The observation is evaluated
in the **demand direction**, never in electrical levels:

| Term | Meaning | Never write instead |
|------|---------|---------------------|
| **active** | The channel observation is in the **STO-demanded** direction | «high», «low», «1», «0» |
| **inactive** | The channel observation is in the **permit** direction | «high», «low», «1», «0» |

| Channel A | Channel B | Interpretation |
|---|---|---|
| inactive | inactive | Normal operation, **no demand** |
| active | active | **Valid STO demand** — both channels agree |
| active | inactive | **Discrepancy** — start the mismatch timer |
| inactive | active | **Discrepancy** — start the mismatch timer |

**Timing diagram — dual-channel consistency diagnostic:**

```mermaid
sequenceDiagram
    autonumber
    participant A as Channel A observation
    participant B as Channel B observation
    participant SM as Consistency monitor
    A-->>SM: sample active / inactive every tick
    B-->>SM: sample active / inactive every tick
    alt observations agree
        SM->>SM: reset mismatch timer
    else one channel active, the other inactive
        SM->>SM: start or continue the mismatch timer
        SM->>SM: apply per-input filtering and the skew allowance
        SM->>SM: latch discrepancy fault when timer > Tmismatch_max (1 s)
        SM->>SM: assert additive inhibit within Treact,fw (10 ms)
    end
    Note over SM: total detection + reaction approx. 1.01 s — the LONGEST online group
```

| Parameter | Value / status |
|-----------|----------------|
| `Tmismatch_max` | **1 s** — the fixed window of `SRS-HW-DIAG-002` |
| `Tskew,hw,max` | **Not established** (§11 S-5). The inequality `Tskew,hw,max < Tmismatch_max` is therefore a **V&V acceptance criterion**, not a design input. **No analysis may reduce `Tmismatch_max` below 1 s** unless the skew is first established |
| Reaction | Latch the discrepancy fault; additive inhibit within `Treact,fw ≤ 10 ms`; block re-enable; report for display |
| Value used in [D1] | The **total** `Tmismatch_max + Treact,fw` ≈ **1.01 s** |

**Declared diagnostic parameter set — dual-channel consistency.** Same seven fields, same order.

| # | Field | Declared value / rule |
|---|-------|------------------------|
| 1 | **Diagnostic period** | **Continuous.** Both observations are sampled every credited task tick (base period **62.5 µs**), and the consistency decision is taken at the confirmation cadence of `STO-SC_FW-023`. There is no scheduled test interval |
| 2 | **High and low pulse width** | **Not applicable — and deliberately so.** This is a **passive comparison** with no stimulus. Introducing one would make the diagnostic capable of driving a channel and would break the observability constraint of §3.2 |
| 3 | **Feedback observation window** | The whole of operation. The **mismatch timer** runs continuously while the two observations disagree and is reset the moment they agree — it is a running window, not a sampled one |
| 4 | **Input filtering / qualification time** | **Each observation carries its own filter rule** — window, minimum pulse, edge versus level; a single uniform debounce is prohibited (`STO-SRS_FW-S-016/017/018`). Two quantities enter the decision and are **not yet valued**: the sampling granularity **`T_sample`** (§11 **S-10b**) and the hardware channel skew allowance **`Tskew,hw,max`** (§11 **S-5**) |
| 5 | **Expected response per operating scenario** | Scenario table §4: **S-A** both inactive, timer idle; **S-B/S-C** both active within skew → valid demand, timer reset; transient single-channel change within the skew allowance → **no fault**; sustained disagreement → timer runs; **S-F/S-G** timer exceeds `Tmismatch_max` → latch |
| 6 | **Timeout / mismatch criterion** | **`Tmismatch_max` = 1 s, fixed** by `SRS-HW-DIAG-002`. Additionally, toggling of an observation beyond its **bounded event rate** is itself a confirmed fault |
| 7 | **Confirmed fault reaction and reaction latency** | Latch the discrepancy fault, assert the additive inhibit within **`Treact,fw` ≤ 10 ms**, block re-enable, report for display. **Total detection + reaction ≈ 1.01 s — group G4, the longest online group**, and therefore the value that §11 **S-4** carries to the machine integrator |

> **Polarity basis.** `SYS-SC-006` is authoritative: the buffers forward PWM **only while both channel
> enables are in the permit state**; the output-enables are active-low. The table above is written in
> **demand direction** because the observations reach the MCU through the opto and level-shift stages.
> The **electrical level corresponding to «active»** is a distinct fact, set by the feedback buffer and
> the tap point; it is a **configuration-dataset item** read back at startup and carried as open item
> **H-12** until confirmed against [S1].
>
> **No document in this set shall paraphrase this table in electrical terms.**

**Additional detection:** abnormally frequent toggling of an observation beyond its bounded event rate
is itself a confirmed fault.

**Constraint:** there is **no enable readback** and **no EDM**. The check is
**channel-A-against-channel-B**, never enable-against-feedback.

---

### 3.5 Output-buffer diagnostic

| Req. No. | STO-SC_FW-014 | Name | Output Buffer Stage and Buffer Diagnosis |
|----------|---------------|------|-------------------------------------------|
| SRS link | STO-SRS_FW-DIAG-007, DIAG-011, S-002 | | |

**Description:** The final shutoff element is a pair of independent buffers, one per channel, each with
two **active-low** output-enables:

| Input | Driven by | Credit |
|-------|-----------|--------|
| Primary output-enable | The hardware STO demand path | **Credited actuation** |
| Secondary output-enable | OR of the firmware additive inhibit and the external Safety-PCBA signal | **Additive inhibit only** |

Buffer outputs carry pull-downs so that a defined level exists while the package is in high impedance,
and on supply loss the outputs go to a defined state.

**Firmware diagnosis has two parts, both required:**

**Timing diagram — buffer diagnostic and the unavailable-window case:**

```mermaid
sequenceDiagram
    autonumber
    participant SM as Buffer test engine
    participant WIN as Non-interrupting window
    participant BUF as Output-buffer package
    participant FB as Buffer-test return
    SM->>WIN: request a validated window
    alt window available
        SM->>BUF: apply test pulse (narrower than the bridge minimum dead time)
        SM->>FB: sample the expected echo after settling
        FB-->>SM: echo present / absent
        SM->>BUF: release pulse
        SM->>SM: PASS only if echo and return-to-baseline are valid
    else window unavailable
        SM->>SM: defer and count a skipped execution
        SM->>SM: continue to compare t_since_last_success against its bound
    end
    SM->>SM: latch buffer fault on mismatch OR when the stale-execution bound is exceeded
```

**Demand-time verification — the one place where Class A legitimately constrains Class B.** Whenever STO
is active the firmware verifies the **absence of PWM activity at the buffer output side**, so a
stuck-enabled output-enable is detected **at every demand**. The verification is started by the
**qualified demand**, but the hardware it observes may take up to `T_STO_resp,max` to reach the observed
state, so the window is bounded from **below**:

`T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`

with `T_STO_resp,max` = the declared **100 ms**. **Design value 150 ms**, subject to confirmation of
`T_skew,obs`. If it were set shorter than `T_STO_resp,max`, every legitimate demand on a perfectly
healthy drive would be reported as a buffer fault. This is an **explicit, single, documented exception**
to the class-separation rule of §5.4 and transfers **no credit** in either direction.

**What the window does not do:** exceeding it does **not** mean torque is still present — it means the
observation did not confirm removal. The reaction is the normal diagnostic reaction, subject to
`STO-SC_FW-040`.

> **Substitution argument — how "no PWM at the buffer output" is actually observed.** No Safety-MCU input
> reads the output-enable level or the buffer output nets. The observation is made through the
> buffer-test return: the test bit shares the **same output-enable** as the PWM bits of the same package,
> so driving the test input active while reading the return **inactive** proves the package is in high
> impedance, and the pull-downs guarantee a defined level while it is.
> **Per-bit stuck-active failures are not covered by this observation** — they are covered by the second
> series buffer in the hardware architecture. This argument shall be demonstrated by fault injection and
> shall **never** be paraphrased as "the firmware reads the buffer output".

**Declared diagnostic parameter set — output-buffer diagnostic.** Same seven fields, same order. This
diagnostic has **two mechanisms with different periods**, so each field distinguishes them.

| # | Field | Mechanism 1 — online buffer test | Mechanism 2 — demand-time no-PWM verification |
|---|-------|-----------------------------------|-----------------------------------------------|
| 1 | **Diagnostic period** | **≥ 1 execution per 24 h**, executed only inside a validated non-interrupting window; plus once per startup as part of POST. Group **G6 = 24 h + 10 ms** | **Every qualified STO demand** — the demand *is* the trigger. Group **G5 ≤ 160 ms**. The margin rule of `DIAG-001` is inapplicable to both (§5.4) |
| 2 | **High and low pulse width** | Test pulse **narrower than the bridge minimum dead time**, applied **only to unused buffer channels**; the low period is the whole interval between executions | **Not applicable** — no stimulus is injected. The observation is of the **absence** of PWM activity while the demand persists |
| 3 | **Feedback observation window** | Echo sampled **after settling**, inside the validated window; **return to baseline after release is mandatory** | **`T_verify,demand`, design value 150 ms**, opened by the qualified demand. It is bounded from **below** by `T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample` |
| 4 | **Input filtering / qualification time** | Window validity is confirmed before the pulse is applied; an unavailable window causes a **deferral**, not a FAIL | **Demand qualification ≥ 10 ms** before the window opens; sampling granularity **`T_sample`** and observation skew **`T_skew,obs`** are **not yet valued** (§11 **S-10a**, **S-10b**), so the 150 ms is **provisional and shall be re-derived** |
| 5 | **Expected response per operating scenario** | Scenario table §4: **S-A** window available → PASS; **S-D / S-E** window unavailable → defer, count, bounded by `Tdefer,max` in accumulated permit time; **S-H** repeated deferral → stale-diagnostic fault | **S-B / S-C** demand present, high impedance evidenced inside the window → PASS; **S-F / S-G** evidence absent at expiry → the **Context 2** case of `STO-SC_FW-040` §5.6 |
| 6 | **Timeout / mismatch criterion** | Echo mismatch, or failure to return to baseline, or **`t_since_last_success`** exceeding its per-diagnostic bound | Expiry of `T_verify,demand` without the high-impedance evidence. **This means «removal not confirmed» — never «torque still present», and never an identification of which channel failed** |
| 7 | **Confirmed fault reaction and reaction latency** | Latch a buffer fault, additive inhibit within **`Treact,fw` ≤ 10 ms**, block re-enable. Total = **G6** | Latch an **independent SIL-relevant fault class** meaning «STO demanded, torque removal not confirmed» — separate code range, separate record, **authorized reset only** (§5.6) — additive inhibit within **`Treact,fw` ≤ 10 ms**, block re-enable. Total = **G5**. **No additional torque-off credit is claimed** — see §5.6 |

---

### 3.6 Supply monitoring

| Req. No. | STO-SC_FW-015 / STO-SC_FW-016 | Name | Rail Monitoring — Diverse and Two-Part |
|----------|-------------------------------|------|-----------------------------------------|
| SRS link | STO-SRS_FW-DIAG-006, DIAG-010, S-018 | | |

All rail-monitoring signals connect **exclusively to the Safety-MCU** — the RZ/T2M has no rail input and
therefore contributes no coverage.

| Rail | Observation | Diversity |
|------|-------------|-----------|
| Channel A 5 V (also feeds the shared feedback buffer) | Digital detector (interrupt, high priority) **+** independent analog range monitor | Fast edge **+** independent range — two different detection principles |
| Channel B 5 V | Digital detector **+** independent analog range monitor | Same |
| Safety-MCU 3.3 V | **Two-part check, both parts must pass** — see below | The only rail without a digital detector |

**The MCU rail and its ratiometric blind spot.** The MCU's analog reference **is** the monitored rail, so
a divided input of that rail reads a constant value regardless of the rail voltage and **on its own can
never reveal a rail deviation**. The monitor is therefore:

| Part | Mechanism | What it detects |
|------|-----------|-----------------|
| **(a) Absolute** | Measure the internal voltage reference and compute the rail voltage from it; window-check with n-out-of-m confirmation | Actual rail deviation |
| **(b) Path plausibility** | The divided rail input must read mid-scale within tolerance | Divider, track and analog-input faults that would otherwise leave (a) unverifiable |

A confirmed failure of **either** part latches a supply fault. Sampling cycle `T_mon ≤ 20 ms`, plus a full
self-test check. The digital and analog observations of the same rail are **cross-checked for
plausibility**; an implausible combination is itself a confirmed fault.

**Reaction:** latch a supply fault, assert the additive inhibit within `Treact,fw`, report for display
only.

**Fail-safe behaviour the firmware does NOT have to produce:** loss of a channel rail tristates that
channel's buffer while the other channel holds (HFT = 1). The firmware's role on a rail fault is
**detection and annunciation**, not actuation. The external supervisor remains the **hardware**
undervoltage backstop and is **not** claimed as a firmware diagnostic.

---

### 3.7 Credited signal allocation — functional definition

| Req. No. | STO-SC_FW-013 | Name | Credited Signal Allocation of the Safety-MCU |
|----------|---------------|------|-----------------------------------------------|
| SRS link | STO-SRS_FW-S-015, S-016, S-017, S-018, S-020, DIAG-005, DIAG-006, DIAG-007, DIAG-011 | | |

**Purpose of this element.** Several requirements in [SRS] and several diagnostics above depend on a
signal being **credited**, having a **defined direction**, and having a **defined state when the firmware
is not driving it**. This element is the single place where those three properties are fixed, so that no
other section has to restate them and no two sections can disagree.

> **Scope of this element in the concept issue — functional only.** Pin numbers, port and peripheral
> assignments, net names and electrical thresholds are **configuration items** held in the detailed
> design and in the CRC-protected configuration dataset (`STO-SC_FW-029`), and are governed by the
> netlist [S1]. Earlier issues of this document carried the physical allocation table here; it has been
> **moved, not deleted**, and the identifier is retained for the functional allocation below.

| Signal group | Function | Direction | State when the firmware is not driving | Credited for | Governing element |
|--------------|----------|-----------|-----------------------------------------|--------------|-------------------|
| **Additive inhibit A / B** | Command **only toward** the no-torque state, into the secondary output-enable through an OR gate | Output, inhibit-asserting only | **Inhibit level, held by external pull-ups** whenever the MCU is not driving and its rail is present | **Nothing** — explicitly uncredited as an actuator (§3.2, §5.6) | `STO-SC_FW-014`, `STO-SC_FW-040` |
| **Channel test stimulus A / B** | Dark-pulse stimulus into the opto path of its own channel | Output | Inactive (no stimulus) | Diagnostic coverage of the opto input path | `STO-SC_FW-009` |
| **Channel observation A / B** | Carries **both** the test response **and** the real demand state of its channel | Input | — (input) | Coverage of the opto path **and** of the enable chain, indirectly | `STO-SC_FW-010`, `STO-SC_FW-011`, `STO-SC_FW-012` |
| **Buffer test stimulus / return A / B** | Evidence that the output-buffer package is in high impedance | Output / input | Inactive | Coverage of the output-buffer stage, through the substitution argument of §3.5 | `STO-SC_FW-014` |
| **Supply digital detectors** | Fast out-of-range flag per 5 V rail | Input, interrupt-capable | — (input) | Rail coverage — fast-edge principle | `STO-SC_FW-015` |
| **Supply analog range monitors** | Independent range measurement of the two 5 V rails and the MCU rail | Input, analog | — (input) | Rail coverage — independent-range principle; the MCU-rail input is **ratiometric** and valid only with the internal reference | `STO-SC_FW-015`, `STO-SC_FW-016` |
| **Arbitration inputs** | Observability of the external Safety-PCBA arbitration state | **Input only** | — (input) | **Nothing** — observability only; the firmware shall never drive this group | `STO-SC_FW-039` |
| **Status link to the RZ/T2M** | Non-safety reporting and display | Slave interface | — | **Nothing** — outside the safety boundary | `STO-SC_FW-032`, `STO-SC_FW-033` |

**Three rules that follow from this allocation and are binding elsewhere:**

| # | Rule | Consequence |
|---|------|-------------|
| 1 | **Every credited pin reverts to an input on reset**, and the **external** pull-ups — not any MCU-internal feature — hold the inhibit level | This is the credited chain of `STO-SC_FW-028` after a watchdog reset. It is valid only while the MCU rail is present, which is why §3.6 monitors that rail |
| 2 | **The observation groups are inputs and shall never be driven** | Any design that drives an observation would defeat the test/demand discrimination of §3.3 and the independence of §3.4 |
| 3 | **The configuration of every signal in this table is read back** against the CRC-protected golden image at startup and periodically (**HC8**) | A corrupted pin configuration is a fault, not a silent loss of coverage |

**Verification:** startup and periodic pin-configuration readback ([D2]); netlist review against [S1];
negative test proving the arbitration group cannot be driven.

---

### 3.8 Consolidated DU → DD mapping — concept-level input to the FMEDA

| Req. No. | STO-SC_FW-035 | Name | Consolidated DU → DD Mapping |
|----------|---------------|------|-------------------------------|
| SRS link | STO-SRS_FW-S-009, DIAG-001…DIAG-014 | | |

**This table is the concept-level input to [D1]. It is not a diagnostic-coverage claim: no DC value is
asserted here, and none may be asserted before Gate 2 (§11).**

| Target block | DU failure mode | Firmware diagnostic | Active in | Interval class | Reaction |
|---|---|---|---|---|---|
| Opto input stage A | Stuck output / CTR loss | Test loop A (§3.3) | Self-test + online | Class B, DTI | Latch opto-A fault |
| Opto input stage B | Stuck output / CTR loss | Test loop B, independent | Self-test + online | Class B, DTI | Latch opto-B fault |
| STO input wiring | Open circuit / broken wire / loss of 24 V | Inherent (fail-safe input) **+** consistency for single-channel loss | Continuous | Class B, mismatch window | Demand (both) or latch discrepancy (one) |
| Channel enable | Stuck-allow | Channel consistency (§3.4) — **indirect**, the enable is not readable | Continuous | Class B, ≤ 1 s | Latch discrepancy fault |
| Output buffer | Output-enable stuck-enabled / package stuck-active | Online buffer test **+** demand-time no-PWM verification (§3.5) | Self-test + online + **every demand** | Class B, DTI + demand | Latch buffer fault |
| Output buffer | **Per-bit** output stuck-active | **Not firmware-covered** — covered by the second series buffer in hardware | — | — | Hardware architecture |
| Channel 5 V rails | Rail out of range | Digital detector **+** independent analog range, cross-checked | Continuous, `T_mon ≤ 20 ms` | Class B | Latch supply fault |
| MCU 3.3 V rail | Rail out of range | Absolute reference **+** path plausibility (§3.6) | Continuous | Class B | Latch supply fault |
| Shared feedback buffer + its rail (**CC1**) | Shared-element failure | **Indirect only** — both legs implausible, or the rail out of range. **HW-FMEDA / DFA cut-set** | Continuous | Class B (indirect) | Latch supply / discrepancy fault |
| Safety-MCU | Halt / stuck-pass / timebase drift | Windowed watchdog + token-conditional refresh + timebase cross-measurement | Continuous | Stated watchdog max detection time | Reset via safe defaults |
| Safety-MCU | RAM parity error / CPU lockup / clock-security trip | **No MCU-internal hardware credit.** Handled as loss of liveness → watchdog reset → credited pins revert to inputs → **external** pull-ups hold the inhibit level | Continuous | Stated watchdog max detection time | Safe defaults on restart; fault latched |
| Safety-MCU | Corrupted pin configuration of a credited signal | **Software readback** against the CRC-protected golden image (HC8) | Self-test + periodic | Class B, DTI | Latch configuration fault |
| Safety-MCU | Corrupted configuration / device options | Configuration CRC + option readback + pin readback | Self-test + periodic | Self-test | Refuse readiness |
| Safety-MCU | **Held in reset, unpowered or absent** (**CC3**, **CC4**) | **Not firmware-detectable — no credit.** A diagnostic layer cannot diagnose its own absence. Covered only by an out-of-boundary presence check, which does not yet exist | — | — | **None.** All firmware DC is silently lost while the condition persists |
| Safety-MCU | Diagnostic repeatedly **aborted, deferred or skipped** | Execution-assurance counters and time since last successful execution (`STO-SC_FW-042`) | Continuous | Class B, per-diagnostic bound | Latch stale-diagnostic fault |

> **Two conditions attach to every detected-fault row above.** [D1] cannot book a DU → DD transition
> without them:
>
> 1. **A detected fault must lead somewhere.** Classifying a fault as detected presumes that detection
>    produces either entry to the safe state or a bounded repair. At present the torque-off that follows a
>    firmware detection has **no credited carrier** (`STO-SC_FW-040`, §11 **H-9**). Until a carrier is
>    nominated, [D1] shall either (a) retain a fault-accumulation term for these rows, or (b) credit them
>    only for **annunciation and blocked re-enable**.
> 2. **A diagnostic must actually run.** A detected-fault claim presumes execution within the stated
>    interval; `STO-SC_FW-042` is what makes that presumption checkable.

**Overall coverage argument — structure only, no value.** The claimed DC is the weighted combination of
the rows above, evaluated in [D1]. Three rows deliberately carry **no** firmware credit: per-bit buffer
stuck-active, the shared-feedback cut-set CC1, and the supplementary timer path of HC5. Removing those
from the claim is what makes the remaining claim defensible.

---

## 4. Operating Scenarios

| Req. No. | STO-SC_FW-044 | Name | Operating Scenarios and Diagnostic Availability |
|----------|---------------|------|---------------------------------------------------|
| SRS link | STO-SRS_FW-DIAG-003, DIAG-008, DIAG-011, DIAG-014 | | |

**Description:** The diagnostic concept behaves differently in each operating scenario. This table states
the behaviour explicitly, including the scenarios in which diagnostics are **unavailable**.

| Scenario | Torque state | Diagnostics that run | Diagnostics unavailable or deferred | Behaviour on the deferral |
|----------|--------------|----------------------|--------------------------------------|---------------------------|
| **S-A — STO not demanded, drive ready or running** | Permitted by the hardware path | All: both test loops at diverse phase, channel consistency, supply monitors, buffer test in a validated window, configuration readback, liveness, execution assurance | Buffer test whenever no non-interrupting window exists | Skipped executions are **counted**; `t_since_last_success` is compared against the per-diagnostic bound; exceeding it latches a stale-diagnostic fault |
| **S-B — STO demanded, transition into the demand** | Removed by hardware within `T_STO_resp` | Demand qualification (≥ 10 ms filter); a test in progress is **aborted and marked invalid, never FAIL**; demand-time no-PWM verification starts | The aborted test execution | Aborts are counted; an abort/skip ratio above threshold is a confirmed fault |
| **S-C — STO demanded and held, short duration** | Removed | Demand-time no-PWM verification within `T_verify,demand` (design 150 ms); supply monitors; consistency; liveness; configuration readback | Both dark-pulse test loops — they need a **permit baseline** to depart from | Deferred, **not failed**; readiness is refused while any is outstanding |
| **S-D — STO demanded and held for a long time** (e.g. guard left open, drive parked in the demand state) | Removed | As S-C, continuously | Both test loops and the buffer test remain unavailable | `Tdefer,max` is measured in **accumulated permit time**, so a continuous demand does **not** consume the allowance and does **not** create a spurious fault. The deferred condition is **published** so it is never silent. The drive **refuses readiness rather than run untested** |
| **S-E — Power-up with a demand already present** | Removed | All demand-independent self-test steps execute and must pass | The permit-baseline-dependent self-test steps | Marked **DEFERRED — not executed and not failed**; readiness refused; the machine enters the STO-active state; the deferred steps run when the demand is released, bounded by `Tdefer,max` |
| **S-F — Demand released, returning to permit** | Permitted again after the controlled sequence | Deferred steps execute **before** readiness is granted; normal online schedule resumes | — | Readiness requires: no latched fault, all steps executed and passed, no deferral outstanding, a fresh authorization **edge** |
| **S-G — Confirmed diagnostic fault, no demand present** | **Not removed by the firmware** — see `STO-SC_FW-040` | Fault latched within `Treact,fw`; additive inhibit asserted; fault persisted; event published; re-enable blocked | — | The credited outcome is **fault revelation and blocked re-enable**, not torque-off (§11 **H-9**) |
| **S-H — Safety-MCU held in reset, unpowered or absent** | Unaffected — the hardware path is fully operative | **None** | **All** | **Not detectable inside the boundary.** Outputs stay safe; the entire diagnostic layer is silently absent (**CC3**, **CC4**, §11 **H-10**). A stated precondition of the DC in [D1] |

> **Why this table exists.** «Not executed» is not «failed». Every scenario in which a credited diagnostic
> cannot run is enumerated here and is bounded by `STO-SC_FW-042`; the only scenario that cannot be bounded
> from inside the boundary is S-H, and it is carried as an open item rather than presented as covered.

---

## 5. Software Design

### 5.1 Diagnostic state machine

| Req. No. | STO-SC_FW-037 | Name | Diagnostic State Machine |
|----------|---------------|------|---------------------------|
| SRS link | STO-SRS_FW-S-002, S-007, S-026, DIAG-003 | | |

```mermaid
stateDiagram-v2
    [*] --> POWER_ON_INIT
    POWER_ON_INIT --> STARTUP_SELF_TEST : controlled reset cause · outputs safe · MCU self-diag pass
    POWER_ON_INIT --> DIAGNOSTIC_FAULT : uncontrolled reset · restored latched fault · restart limit
    STARTUP_SELF_TEST --> READY : all self-test steps pass (500 ms budget)
    STARTUP_SELF_TEST --> STO_ACTIVE : demand present at power-up · permit-baseline steps deferred
    STARTUP_SELF_TEST --> DIAGNOSTIC_FAULT : executed step fails · or Tdefer_max expires
    READY --> DRIVE_RUNNING : external authorization edge + no fault + no deferral
    READY --> STO_ACTIVE : STO demand (10 ms qualified)
    READY --> DIAGNOSTIC_FAULT : online diagnostic fault
    DRIVE_RUNNING --> STO_ACTIVE : STO demand (10 ms qualified)
    DRIVE_RUNNING --> DIAGNOSTIC_FAULT : consistency · supply · watchdog · stale diagnostic
    STO_ACTIVE --> STARTUP_SELF_TEST : demand released while deferred steps are outstanding
    STO_ACTIVE --> READY : controlled re-enable + diagnostics pass
    STO_ACTIVE --> DIAGNOSTIC_FAULT : PWM still observed at the buffer within T_verify_demand
    DIAGNOSTIC_FAULT --> POWER_ON_INIT : controlled reset + authorization + safe preconditions
```

| State | PWM permission | Cyclic action |
|-------|----------------|---------------|
| `POWER_ON_INIT` | Disabled | Safe defaults **first**; reset-cause read and clear; peripheral init; option and pin readback; MCU self-diagnostics |
| `STARTUP_SELF_TEST` | Disabled | Both test loops; supply check; buffer test — within the **500 ms** budget. Permit-baseline steps **deferred** if a demand is present (scenario S-E) |
| `READY` | Drive-state gated | Full online schedule |
| `DRIVE_RUNNING` | Enabled if all enables permit | Full online schedule |
| `STO_ACTIVE` | Disabled | Demand-time no-PWM verification; demand-compatible diagnostics; deferred steps held pending |
| `DIAGNOSTIC_FAULT` | Disabled (latched) | Hold safe; persist the minimal fault record; publish the event; block re-enable |

> **Output semantics.** The credited output default is **inhibit asserted** (fail-to-inhibit). Any
> diagnostic-OK indication means **diagnostic status only — it is not a drive enable**. **Clearing the
> diagnostic latch shall not by itself produce an operation permission.** Re-enable requires a fresh
> authorization **edge** (a held level is invalid), and *fault reset* is separate from *STO restart*.

> **The authorization arrives on a non-safety channel — what that is allowed to mean.** The external
> authorization for re-enable and for fault reset arrives over a channel with **no safety credit**, which
> is acceptable **only** because of five structural properties, which are design constraints:
> (1) an authorization can only ever **release** an interlock, never assert one; (2) it is **necessary but
> not sufficient** — readiness also requires no latched fault, all steps executed and passed, no deferral,
> and the demand released; (3) only a fresh **edge** is accepted; (4) key, safe preconditions and
> sequence/CRC checking, with rejected requests counted; (5) torque still requires the **hardware** permit.
>
> **What is deliberately not claimed:** no residual-error-rate budget, no black/white-channel argument and
> no safety-communication credit. The argument is **consequence-bounding**, not integrity-bounding, and it
> is verified by the negative tests of [D2].

---

### 5.2 Software architecture — three layers, three flows

| Req. No. | STO-SC_FW-036 | Name | Software Architecture |
|----------|---------------|------|------------------------|
| SRS link | STO-SRS_FW-S-001, FFI-001, FFI-002 | | |

**The layering mirrors the safety credit.**

| Layer | Role | Safety position |
|-------|------|-----------------|
| **Layer 1** — STO hardware | The **diagnosed object** | The credited actuation is here; firmware only observes and additively inhibits |
| **Layer 2** — Safety-MCU | The **diagnoser** | Credited for **diagnostic coverage only**, SC 2; never in the torque-removal path |
| **Layer 3** — RZ/T2M | The **observer** | **Outside the STO boundary**; non-safety, not credited |

```mermaid
flowchart TB
    subgraph L1["Layer 1 — STO hardware · diagnosed objects · credited actuation"]
        direction LR
        SUP["Supply monitors"]
        OPTO["Opto input stages<br/>test loops A / B"]
        ENA["Channel enable networks"]
        BUF["Output buffers<br/>primary OE · secondary OE"]
        BUFT["Buffer-test path"]
        SUP -. powers .-> OPTO
        OPTO --> ENA --> BUF
        BUFT -. diagnoses .-> BUF
    end
    subgraph L2["Layer 2 — Safety-MCU · credited diagnostic firmware · SC 2"]
        direction LR
        GATE["Admission gate<br/>config CRC · options · reset cause"]
        ACQ["Acquisition<br/>per-input filtering"]
        ENG["Diagnostic engines A/B<br/>consistency · supply · buffer"]
        TOK["Completion token set<br/>sole evidence path"]
        SM["Diagnostic state machine"]
        LATCH["Fault latch<br/>not self-clearing"]
        OUT["Output driver<br/>safe defaults first"]
        WDG["Windowed watchdog<br/>token-fed refresh"]
        GATE --> SM
        ACQ --> ENG --> TOK --> SM --> LATCH --> OUT
        TOK --> WDG
        WDG -. "reset re-enters via safe defaults" .-> OUT
    end
    subgraph L3["Layer 3 — RZ/T2M · outside the boundary · non-safety"]
        direction LR
        DISP["Status display · fault history"]
        CMD["Re-enable and fault-reset requests<br/>permissive only · never a credited value"]
    end
    L1 == "F1 · sense and feedback — credited DC input" ==> L2
    L2 -- "F2 · additive inhibit only — NOT the credited actuation" --> L1
    L2 -- "F3 · status report — not credited" --> L3
    L1 ~~~ L2
    L2 ~~~ L3
    classDef hw fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    classDef ns fill:#f4f6f8,stroke:#8a97a5,color:#333;
    class SUP,OPTO,ENA,BUF,BUFT hw;
    class GATE,ACQ,ENG,TOK,SM,LATCH,OUT,WDG sw;
    class DISP,CMD ns;
```

**The three flows — the complete inter-layer interface:**

| Flow | Direction | Content | Credit |
|------|-----------|---------|--------|
| **F1** | L1 → L2 | Channel observations (carrying **both** test response and real demand), buffer-test returns, supply monitors, arbitration state (read-only) | **Credited DC input** |
| **F2** | L2 → L1 | Additive inhibit to the secondary output-enable — the **only** physical credited outputs | **Additive inhibit only**; not required and not credited for reaching the safe state |
| **F3** | L2 → L3 | Diagnostic status, fault events, history, maintenance counters — **master-polled** | **Non-safety**; no liveness or DC credit |

> **There is no fourth flow, and that is a decision — not an omission.** An earlier issue carried a
> flow **F4** (L3 → L2) delivering the commissioning-time configuration item `Treact,cfg`. **That item
> and that flow are deleted** (§5.5, `STO-SRS_FW-FFI-003`). The consequence is architecturally
> significant and is stated as a design property: **no data originating outside the safety boundary is
> an input to any credited decision.** The re-enable and fault-reset requests that still arrive from
> Layer 3 are **not** a flow of this kind — they are **permissive-only events** that can release an
> interlock but never assert one, never carry a value, and are necessary but never sufficient (§5.1).

**Two structural rules constitute the stuck-pass defence:** (1) nothing reaches the state machine or the
watchdog except through the **completion-token set** — a plain boolean "PASS" is not an accepted
interface; (2) the watchdog is fed by **tokens**, not by the state machine, so a state machine stuck in a
"healthy" loop cannot keep the watchdog alive.

| Block | Responsibility |
|-------|----------------|
| Admission gate | Startup integrity before readiness: configuration CRC, option readback, MCU self-diagnostics, reset-cause qualification |
| Acquisition | Sample all F1 inputs at the base period; apply **per-input** filtering — never a single uniform debounce |
| Diagnostic engines A/B | Two independent engines with diverse timing and fully separate state, counters and results; consistency; supply cross-plausibility |
| Completion token set | Per-module, time-bounded evidence; the **sole** path to state machine and watchdog |
| Diagnostic state machine | §5.1 states and transitions; holds decisions, never raw evidence |
| Fault latch | Latches confirmed faults; not clearable by software alone; **direct edge to the output driver**, so the safe state does not depend on the state machine continuing to run |
| Output driver | The **only** block driving credited outputs; applies safe defaults before communication, stimulus or state-machine execution |
| Windowed watchdog | Refresh only on a fresh, complete token set |
| Status reporting | Register image — **non-safety, not credited** |

**Software classification:**

| Content | Classification |
|---------|----------------|
| Platform / low-level drivers | Supporting; tool and library evidence per SC 2 (§10) |
| Admission gate, acquisition, engines, token set, state machine, latch, output driver, watchdog strategy | **Credited (SC 2)** |
| Status reporting layer | **Non-safety** |
| Re-enable authorization policy, drive-state gating | Supporting; must not weaken safe defaults |

---

### 5.3 Scheduler, self-test and runtime schedule

| Req. No. | STO-SC_FW-017 / STO-SC_FW-022 / STO-SC_FW-023 | Name | Clock, Self-Test Sequence and Runtime Schedule |
|----------|-----------------------------------------------|------|-------------------------------------------------|
| SRS link | STO-SRS_FW-S-014, NS-005, DIAG-001…DIAG-007 | | |

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| System clock | **48 MHz** crystal, clock security enabled | All worst-case execution results are established at this frequency |
| Base period | **62.5 µs** (16 kHz) | Gives ≥ 16 samples per 1 ms — enough for n-out-of-m confirmation even at the tightest interval |
| Per-tick budget | **3000 CPU cycles**; credited cyclic task including interrupt preemption **≤ 60 %** | Headroom for jitter and worst-case interrupt nesting. **Verified by measurement on target, never by estimate** |
| Fault confirmation | **n-out-of-m** over consecutive samples; candidate 12-of-16 within a **1 ms** window | A disturbance shorter than the window cannot latch a false fault; a real fault confirms within ≤ 1 ms — needed in the servo EMC environment |
| Watchdog clock | Independent low-speed oscillator | Keeps counting if the system clock stops |
| Diverse reference | Internal high-speed oscillator | Clock-security fallback and reference for the timebase cross-measurement |

> **The budget is an allocation, not a demonstration.** The per-tick cycle budget and the total memory
> footprint of the credited core are **asserted here and not yet demonstrated**. Resource feasibility is
> carried as open item **S-6** and is an entry condition of Gate 3. If the budget cannot be met the
> response is **not** to reduce the diagnostic set silently: it is to reduce the claimed DC in [D1], to
> raise the base period with a corresponding interval change, or to raise a hardware change request — in
> that order, each with an impact analysis.

**Self-test sequence — total budget ≤ 500 ms, outputs safe for the whole window:**

```mermaid
flowchart LR
    P0["0 · Safe defaults"] --> P1["1 · Reset cause<br/>read · clear · qualify"]
    P1 --> P2["2 · MCU self-diagnostics<br/>CPU · RAM · CRC unit"]
    P2 --> P3["3 · Configuration CRC"]
    P3 --> P4["4 · Device option readback"]
    P4 --> P5["5 · Pin-configuration readback<br/>remap · arbitration input-only"]
    P5 --> P6["6 · Supply check<br/>digital + analog + reference"]
    P6 --> P7["7 · Test loop A"]
    P7 --> P8["8 · Test loop B"]
    P8 --> P9["9 · Buffer test A / B"]
    P9 --> P10{"all executed steps pass?"}
    P10 -- yes --> RDY["READY"]
    P10 -- no --> FLT["DIAGNOSTIC_FAULT<br/>latched"]
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    classDef ok fill:#e7f4ea,stroke:#2e7d46,color:#12351f;
    classDef bad fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    class P0,P1,P2,P3,P4,P5,P6,P7,P8,P9 sw;
    class RDY ok;
    class FLT bad;
```

Steps 0–5 are the **admission gate**: they establish that the firmware is running the intended
configuration on the intended device before any stimulus is applied. **Steps 7 and 8 are
permit-baseline-dependent** — if a qualified demand is present they are **DEFERRED, not failed**
(scenario S-E). The 500 ms budget applies to the steps actually executed.

**Runtime schedule (online in the ready and running states):**

| Slice | Period | Constraint |
|-------|--------|------------|
| Input acquisition + per-input filtering | every **62.5 µs** tick | All F1 inputs |
| Channel consistency evaluation | every tick, with the mismatch timer | `Tmismatch_max` ≤ 1 s |
| Supply monitors (digital events + analog) | `T_mon ≤ 20 ms` | Both parts of the MCU-rail check |
| Opto test loops A and B | inside the DTI, **diverse phase** | pulse ≈ 200 µs candidate, **≤ 1 ms** |
| Buffer test A / B | validated non-interrupting window; every enable/disable cycle; ≥ 1×/day; plus online periodic | pulse < bridge minimum dead time |
| Demand-time no-PWM verification | on **every** STO demand | within `T_verify,demand` |
| Timebase cross-measurement | every cycle | token withheld on implausibility |
| Configuration and pin readback | background, periodic | mismatch = confirmed fault |
| **Execution assurance** counters and bounds | counters every tick; bounds every cycle | a bound exceeded is a confirmed fault |
| Watchdog refresh | inside the watchdog window | **only** on a fresh complete token set |

---

### 5.4 Timing classes and the declared timing policy

| Req. No. | STO-SC_FW-024 / 025 / 026 / 038 | Name | Timing Classes A, B, C and the Separation Rules |
|----------|----------------------------------|------|--------------------------------------------------|
| SRS link | STO-SRS_FW-S-005, S-006, S-011, DIAG-001 | | |

#### 5.4.1 Class A — safety-function timing (hardware only)

| Quantity | Value | Status |
|----------|-------|--------|
| `T_STO_resp,max` — system requirement | **≤ 100 ms** over full tolerance, supply and temperature range | Requirement (`SRS-HW-S-003`) |
| **Declared** `T_STO_resp` | **100 ms** | **Declared to the machine integrator** — the value against which stopping performance and safety distances are sized under **[N6]** |
| `T_STO_resp,typ` | **30 ms** | Reference only — **never** the declared figure and **never** margin |
| Worst-case measured maximum | Not yet measured | **Verification obligation** (§11 **S-2**) |

**The firmware contributes zero to this budget.** Declaring at the requirement limit leaves **zero
declared margin**; the worst-case measurement must demonstrate ≤ 100 ms across the full tolerance corner.

#### 5.4.2 Class B — diagnostic timing (firmware, DC credit only)

**The total detection-and-reaction time is declared per diagnostic group, never as one figure.**

| # | Diagnostic group | Detection interval | **Detection + reaction** |
|---|------------------|--------------------|--------------------------|
| G1 | Input acquisition, filtering, channel sampling | 1 tick … `T_mon` ≤ 20 ms | **≤ 30 ms** |
| G2 | Dark-pulse test loops A and B | `DTI` 2…100 ms | **≤ 110 ms** at DTI = 100 ms |
| G3 | Supply monitors | `T_mon` ≤ 20 ms | **≤ 30 ms** |
| G4 | **Channel consistency** | `Tmismatch_max` = **1 s** | **≈ 1.01 s — longest online group** |
| G5 | Demand-time no-PWM verification | per demand, window ≈ 150 ms | **≤ 160 ms after each demand** |
| G6 | Online buffer test | ≥ once per 24 h | **≤ 24 h + 10 ms** |
| G7 | Image CRC, configuration readback | background sweep, stated in [D2] | **sweep + 10 ms** |
| G8 | Windowed watchdog | stated maximum detection time | **stated max detection time** |
| G9 | Execution assurance | per-diagnostic bound | **bound + 10 ms** |
| G10 | **Not covered online — DU residue** | **PTI = 5 years** | **PTI**; **PTC target ≥ 99 %, coverage evidence in [D1] / [D3]**; firmware support of the test is `STO-SC_FW-045`, §5.8 |

Common reaction component: `Treact,fw ≤ 10 ms`, ending at the assertion of the additive inhibit and the
setting of the fault latch — **internal** to the Safety-MCU boundary, **not** a torque-off time.

Each group carries **its own** interval into [D1]. Averaging groups, or applying one group's interval to
another group's failure population, is **prohibited**. **G10 is not a detection time** — it is the
admission that this population is not diagnosed online.

**Process safety time.** This concept does **not** fix PST. The drive **declares** the **longest online
group** — currently G4 at ≈ **1.01 s**. Confirming **longest online group ≤ PST** is a **condition of
use** in [D3], owned by the machine integrator. PST shall never be derived from this diagnostic budget
(§11 **S-4**). A shorter declared figure requires `Tmismatch_max` to be reduced, which requires
`Tskew,hw,max` first (§11 **S-5**), and shall never be obtained by re-labelling.

#### 5.4.3 Class C — non-interference constraints (no credit)

| Constraint | Rule |
|-----------|------|
| Test pulse vs demand filter | Bounded at **≤ 1 ms** against the `≥ 10 ms` qualification filter (candidate ≈ 200 µs), **plus** the independent structural low-pass argument |
| Buffer-test pulse vs torque | Narrower than the bridge minimum dead time; applied only to unused buffer channels |
| Test validity | Response accepted only inside the settling + sampling window; observation must return to baseline |
| Channel skew | `Tskew,hw,max` not established (S-5). Acceptance by test: **no spurious discrepancy latch** across the tolerance corner |
| Interrupt event rate | Bounded per source; exceeding it is itself a confirmed fault |
| Cyclic-task headroom | Credited task ≤ 60 % of the tick, so diagnostics cannot starve each other |
| Demand-time verification window | `T_verify,demand` ≥ `T_STO_resp,max` + skew + sampling |
| Deferred and aborted executions | Deferral is permitted, **counted and bounded**. **Non-interference may postpone a diagnostic; it may never delete it** |

#### 5.4.4 Rules governing all three classes

> **No-credit-transfer rule.** No analysis, tuning, optimisation or measurement result may transfer timing
> credit from Class A to Class B. Any such transfer re-opens the integrity allocation of
> `STO-SC_FW-004`, re-classifies the firmware as an **actuation channel**, and makes the full
> EN IEC 61508-2 processing-element self-test set mandatory.

> **Budget-shortfall rule.** If the **Class B** budget cannot be met, the **DC credit is reduced in
> [D1]** — the safety requirement is not relaxed. If the **Class A** budget cannot be met, a **hardware
> change request** is raised. Neither class may be closed by borrowing margin from the other.

> **The single permitted Class-A → Class-B dependency — enumerated so that it stays single.**
> `T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`. It runs in the direction that makes Class B
> **more permissive**, never Class A faster, and therefore transfers **no credit**. **Any further
> dependency is a defect** and shall be raised as a change to this concept, not absorbed into the code.

> **Benchmarking is not compliance evidence.** Published response figures for comparable drive products
> depend strongly on where each vendor places the measurement boundary. They may be used as
> **non-normative design reference only**.

---

### 5.5 Fault reaction, safe defaults, restart and configuration integrity

| Req. No. | STO-SC_FW-019 / 020 / 021 / 029 / 018 | Name | Fault Reaction, Safe Defaults, Restart Limitation, Configuration Integrity |
|----------|----------------------------------------|------|-----------------------------------------------------------------------------|
| SRS link | STO-SRS_FW-S-002, S-007, S-021…S-026, FFI-003 | | |

**Fixed fault-reaction order:**

```mermaid
flowchart LR
    F["Confirmed fault"] --> S1["1 · Safe state<br/>assert additive inhibit<br/>+ set fault latch<br/>(Treact,fw ≤ 10 ms)"]
    S1 --> S2["2 · Persist<br/>minimal record:<br/>code · reset cause · counter · CRC"]
    S2 --> S3["3 · Publish<br/>register image for master polling"]
    S3 --> S4["4 · Block re-enable<br/>until authorized reset"]
    classDef bad fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    class F bad;
    class S1,S2,S3,S4 sw;
```

| Rule | Requirement |
|------|-------------|
| Latch | Not self-clearing; **not clearable by software alone**; **direct edge to the output driver**, so the safe state does not depend on the state machine continuing to run |
| Order | **Safe state first, persistence second** — always |
| Interrupt rule | **No non-volatile-memory operation in a fault interrupt handler.** The handler is minimal and non-blocking: latch and force outputs safe only |
| Persistence failure | Shall not weaken the fault latch or the safe output state |
| Detail | Log structure, wear budget and write-sequence evidence live in the detailed design and V&V artifacts, summarised in [D3] |

**Two fault classes — same reaction, different classification and different reset path.** The four-step
sequence above is identical for both; nothing else about them is:

| Class | Meaning | Code range and record | Reset path |
|-------|---------|-----------------------|------------|
| **Ordinary diagnostic fault** | A credited diagnostic of §3 detected a failure; the credited hardware path is **not** itself the suspect element | Ordinary range | Authorized reset (`STO-SC_FW-021`) |
| **SIL-relevant fault** — «STO demanded, torque removal not confirmed» | **Context 2** of §5.6, group **G5**: a demand was present and the high-impedance evidence was **not** observed within `T_verify,demand` | **Separate, reserved code range and a separate record entry**, so that the two can never be merged in maintenance data or in the [D1] booking | **Authorized reset only** — **not** clearable by a power cycle, by an ordinary fault reset or by any non-safety command; only by the authorized procedure of [D3], after the cause has been investigated |

**Safe defaults.** The output driver is the **only** block that drives credited outputs. On every
power-up, reset and watchdog restart it applies safe defaults **before** communication, stimulus or
state-machine execution. Three mechanisms hold the same direction, credited-first:

| # | Mechanism | Active when | Credit |
|---|-----------|-------------|--------|
| 1 | **External** pull-ups on the additive-inhibit outputs | Whenever the MCU is not driving **and its supply rail is present** | **Credited within that domain only** — see HC5 / CC4 |
| 2 | Firmware safe-default write | First instruction block after reset | **Credited** |
| 3 | Timer idle-state configuration | As soon as the timer is configured | **Uncredited supplementary** — no coverage figure, no reaction time |

**Restart limitation.**

```mermaid
flowchart TB
    R["Reset"] --> RD["Read + clear reset-cause information"]
    RD --> Q{"Cause?"}
    Q -- "power-on / brown-out<br/>external reset pin<br/>authorized command" --> N["Normal startup path"]
    Q -- "watchdog<br/>hard-fault escalation<br/>unexpected software reset" --> U["Uncontrolled reset"]
    N --> L{"Latched fault restored<br/>from persistent store?"}
    L -- no --> ST["STARTUP_SELF_TEST"]
    L -- yes --> DF["DIAGNOSTIC_FAULT"]
    U --> C["Increment consecutive<br/>uncontrolled-reset counter"]
    C --> T{"counter > threshold?"}
    T -- no --> DF
    T -- yes --> PF["PERMANENT fault<br/>clearable only by the authorized<br/>procedure in the safety manual"]
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    classDef bad fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    class R,RD,N,C,ST sw;
    class U,DF,PF bad;
```

A previously latched fault is **restored, not cleared**, by any reset. This closes the last credible
"reset your way out of a fault" path.

**Configuration integrity — one dataset, one authority, one CRC.** The dataset holds: the signal map,
polarities and output-enable active levels; the **observation polarity** (open item **H-12**); analog
thresholds; timing parameters including DTI, `Tmismatch_max`, pulse width, the **dark-pulse settling
time, sampling validity window, return-to-baseline window and the diverse-phase offset of the two test
loops** (values open — §11 **S-10e**), confirmation counts, `T_verify,demand`, `Tdefer,max` and the
per-diagnostic execution bounds; the self-test step classification; the expected device-option image;
and the expected **pin-configuration image** of every credited pin.

Properties: **single, centrally managed, compile-time generated, read-only, versioned, CRC-protected** —
never runtime-changeable, never scattered constants. Verified at startup and re-verified periodically. On
CRC failure or any readback mismatch: **safe state and refuse readiness**.

> **Single authority.** The **numeric values** of the device options, including the brown-out level, are
> defined in **exactly one place**: this dataset. [D3] states them **by reference** only; a divergent
> restated number is a **document defect** and the dataset governs.

**The firmware reaction bound is fixed and is not a dataset entry.** `Treact,fw ≤ 10 ms` bounds the
interval from a **confirmed** fault decision to completion of the reaction sequence above — latch,
assert the additive inhibit, persist, publish, block re-enable. It is a **compile-time constant of the
credited core**.

> **Revision note — decision of 2026-08-06.** An earlier issue of this document defined a
> commissioning-time configuration item **`Treact,cfg`**, range-checked at load time against
> `0 < Treact,cfg ≤ Treact,fw` and delivered over flow **F4** from the non-safety layer. **That
> configuration item and that flow are deleted** and are not reintroduced under another name.

| Property | Statement |
|----------|-----------|
| Where the value lives | A **compile-time constant**, not a dataset entry — so there is no load-time value to validate, no range to enforce, no stale or CRC-failed value to handle and no invalid-value reaction to specify |
| Configurability | **None.** Not at commissioning, not over the non-safety link, not through the dataset, not through any service interface |
| Class | **Class B.** It shall **never** be added to, subtracted from or traded against the Class A quantity `T_STO_resp` (§5.4) |
| Consumer in the design | The execution-assurance monitor `STO-SC_FW-042` (§5.7) uses `Treact,fw` as the bound whose breach is itself a confirmed fault |
| Consumer outside | [D3], as a **fixed product characteristic** — explicitly not a settable one |
| Architectural consequence | **No configuration value crosses from the non-safety domain into the credited layer** (§5.2) |

**Why removing the configuration item is the safer position.** A settable reaction bound would have been
a value originating **outside** the safety boundary on which a credited timing decision depends,
requiring load-time range checking, CRC protection, staleness handling, a documented invalid-value
reaction and its own negative tests — all to permit a value that can only ever be **equal to or tighter
than** the fixed bound the firmware already guarantees. Deleting it removes that mechanism together with
every failure mode it carried, and the safety function loses nothing: the firmware still always reacts
within `Treact,fw`.

> **Alternate-pin-mapping constraint — a safety constraint, not a detail.** The device offers a mapping
> that could route the test stimulus onto the observation inputs. It shall remain **disabled** and is a
> verified configuration item. An unintended remap would make the test loop observe its own stimulus and
> report **PASS with the opto path completely broken** — a false-PASS failure that defeats the primary
> diagnostic.

---

### 5.6 Detection-to-torque-off carrier and its credit status

| Req. No. | STO-SC_FW-040 | Name | Detection-to-Torque-Off Carrier and Its Credit Status |
|----------|---------------|------|--------------------------------------------------------|
| SRS link | STO-SRS_FW-S-029, S-006, S-015 | | |

**Description:** This element states, in one place, **what actually removes torque after the firmware
detects a fault** and **how much credit that carrier has**.

**Two detection contexts, analysed separately.** They differ in which element is suspect, and therefore
in which carriers can still be reasoned about at all:

| Context | Situation | Element under suspicion |
|---------|-----------|--------------------------|
| **Context 1** | A diagnostic detects a dangerous fault **while no STO demand is present** | A diagnosed hardware block, or the Safety-MCU itself |
| **Context 2** | An STO demand **is** present and the demand-time verification of §3.5 mechanism 2 did **not** confirm torque removal (group **G5**) | **The credited hardware demand path — carrier D itself** |

**The problem in one sentence.** `STO-SRS_FW-S-006` allocates the detection-and-reaction obligation to the
**additive inhibit**, while `STO-SRS_FW-S-015` states that the additive inhibit is **not a
guaranteed-available mechanism** and takes **no credit** for it. A requirement whose only named carrier is
explicitly uncredited has, in effect, **no credited carrier**.

| Candidate carrier | What it is | Availability | Credit today |
|-------------------|------------|--------------|--------------|
| **A** — Additive inhibit to the secondary output-enable | Firmware disables the buffer through a path separate from the demand-path enable network | **Build-variant dependent** (§11 **H-4**) | **None claimed** |
| **B** — Drive stop via the non-safety report | Fault published; the RZ/T2M is expected to stop | RZ/T2M is **QM**; the link is **non-safety** | **None — and none is claimable** |
| **C** — Watchdog reset of the Safety-MCU | Credited pins return to inputs; the pull-ups reassert the inhibit | Only for fault classes that stop the token set | Credited **only** for CPU halt / runaway |
| **D** — Hardware demand path | Independent of the firmware entirely | Always | Credited — but it answers a **demand**, not a **detection** |

> **The honest statement — Context 1.** For a diagnostic detection occurring **while no STO demand is
> present**, this design currently has **no carrier with safety credit** that removes torque. What the
> firmware **is** credited for is exactly what invariant I-2 says: **revealing** the fault and **blocking
> unsafe re-enable**.

> **The honest statement — Context 2.** When a demand **is** present and removal is not confirmed, the
> position is **worse, not better**: carrier **D**, the only credited one, is the element whose behaviour
> was not confirmed. Carriers A, B and C **do not acquire credit** merely because D is suspect. **The
> firmware therefore claims nothing additional in Context 2** — it reveals, latches, annunciates
> distinctly and blocks re-enable, exactly as in Context 1.

**Context 2 — what the observation does and does not establish.** This is the most safety-significant
detection in the concept and it is the one most easily over-claimed, so its limits are stated explicitly:

| Question | Answer | Basis |
|----------|--------|-------|
| Does the observation prove torque is still present? | **No.** It proves the **high-impedance evidence was not observed within `T_verify,demand`** | The substitution argument of §3.5 — the firmware never reads torque and never reads the buffer outputs |
| Does it identify which channel failed? | **No.** The buffer-test return is a package-level observation and both feedback legs share one buffer (**CC1**, §2.5) | §3.3, §2.5 |
| With HFT = 1, what must have happened for the evidence to be absent? | **Either** a failure in **both** channels **or** a failure of the **shared observation path**. A single-channel failure is answered by the surviving channel | §2.2, §2.4 |
| Which of the two shall [D1] assume? | **The conservative one**, until fault injection on one channel and on both channels demonstrates the discrimination capability ([D2]) | §11 **H-9**, §10 evidence plan |
| May a Cat 3 «single fault detected at or before the next demand» argument rest on this observation? | **Not yet.** The argument requires the discrimination question above to be answered first | [N4], §11 **H-9** |

| # | Consequence | Where it binds |
|---|-------------|----------------|
| 5 | Context 2 shall be classified as an **independent SIL-relevant fault class**, separate from the ordinary diagnostic fault class in **classification, code range, record, annunciation, reset path and [D1] booking**. Its meaning is «STO demanded, torque removal not confirmed»; it shall be **authorized-reset-only** — not clearable by a power cycle, an ordinary fault reset or any non-safety command, but only by the authorized procedure of [D3] after the cause has been investigated. Maintenance and [D1] shall **never** merge it with Context 1 | §5.5, [D1], [D3] |
| 6 | [D1] shall book Context 2 against the **residual double-failure / shared-path population**, not against the single-failure population, and shall state the assumption it carries | [D1], §11 **H-9** |
| 7 | [D3] shall state the residual as a **condition of use**: the drive can reveal a non-confirmed removal and block re-enable, but has **no credited means of its own** to remove torque once the credited path has failed. Where the application cannot tolerate that, an external means is the machine builder's responsibility | [D3] |
| 8 | The **discrimination question is a hardware/architecture question** and is an explicit part of **H-9** | §11 **H-9** |

| # | Consequence | Where it binds |
|---|-------------|----------------|
| 1 | `Treact,fw ≤ 10 ms` is a **latency to the internal reaction**, not a torque-off time | §5.4.2 |
| 2 | The «no MTTR term for detected faults» policy presumes the drive actually stops. Until a credited carrier exists, [D1] shall **either** retain a fault-accumulation term for firmware-detected faults **or** credit them for annunciation and blocked re-enable only | §3.8, [D1] |
| 3 | [D3] shall **not** tell the integrator that a firmware-detected fault removes torque, **in either context** | [D3] |
| 4 | Nominating a credited carrier is a **hardware** decision, not a firmware one, **for both contexts** | §11 **H-9** |

**Verification:** review of [D1] for consequences 2 and 6 and of [D3] for consequences 3 and 7 is an
**entry condition of Gate 1**; fault injection holding a buffer output-enable active during a demand, on
**one** channel and on **both**, establishes what Context 2 can distinguish ([D2]). **This element is not
closed by the firmware side alone.**

---

### 5.7 Diagnostic execution assurance

| Req. No. | STO-SC_FW-042 | Name | Diagnostic Execution Assurance |
|----------|---------------|------|---------------------------------|
| SRS link | STO-SRS_FW-DIAG-014, DIAG-009, DIAG-011 | | |

**Description:** Every DC figure in [D1] presumes that the diagnostic **actually executed** within its
stated interval. Several mechanisms in this concept legitimately allow a diagnostic **not** to run:

| Mechanism | Where | Legitimate reason |
|-----------|-------|-------------------|
| Test aborted and marked **invalid — not FAIL** | §3.3 | A demand arriving mid-test; the result would be meaningless |
| Buffer test needs a **suitable window** | §3.5 | Must not disturb torque |
| Permit-baseline self-test steps **deferred** | §4 scenarios S-C…S-E | A demand was already present |
| Non-interference deferral | §5.4.3 | Class C may postpone Class B |

**Each is individually correct and collectively unbounded**, because *not executed* is not *failed*. The
required mechanism, for **every** credited diagnostic:

| Item | Rule |
|------|------|
| `t_since_last_success` | Time since the last **successful completion** — not since the last attempt |
| Bound per diagnostic | A configured maximum, derived from and **≤** that diagnostic's interval in §5.4.2, with a stated margin |
| Counters | Attempts, successful completions, aborted-invalid, deferred, skipped — monotonic, persisted across resets where the diagnostic spans resets |
| Reaction on breach | A confirmed, **latched** fault with the normal reaction of §5.5. **Not** a warning and **not** a retry |
| Reaction on abort-rate breach | An abort/skip ratio above threshold is likewise a confirmed fault — a diagnostic that is usually aborted is a diagnostic that is not there |
| `Tdefer,max` | Measured in **accumulated permit time**, so a continuous demand does not consume it (scenario S-D) |
| Annunciation | Counters and the stale/deferred condition are published, so the condition is **visible before** it becomes a fault |

> **What this element does not do.** It does not make a diagnostic run — it makes the **absence** of a
> diagnostic detectable and bounded. **It adds no DC of its own**; it is the precondition that makes the
> other DC claims admissible.

---

### 5.8 Proof-test support and the not-covered-online population

| Req. No. | STO-SC_FW-045 | Name | Proof-Test Support and the Not-Covered-Online Population |
|----------|---------------|------|-----------------------------------------------------------|
| SRS link | STO-SRS_FW-S-012, S-009, DIAG-001 (group G10) | | |

**Why this element exists.** Group **G10** of §5.4.2 declares a population that is **not covered
online** and is booked instead against the periodic proof test at **PTI = 5 years**, with a **target**
proof-test coverage of **≥ 99 %**. `STO-SRS_FW-S-012` obliges the firmware to *support* that test. Without
a design element the obligation has nowhere to land, and the G10 residual would be an assertion with no
mechanism behind it.

**What the firmware provides, and what it explicitly does not.**

> **Decision of 2026-08-06 — there is no proof-test mode.** An earlier issue of this element specified
> an **authorized, authenticated proof-test mode** and a **deterministic on-request stimulus interface**.
> **Both are deleted.** The firmware provides **no** privileged, service-only or maintenance operating
> mode of any kind, and **no** interface through which an external party can command a diagnostic to run.
> The proof test is executed by the **normal power-on self-test** (`STO-SC_FW-009` … `-011`, §3.3–§3.5)
> together with the hardware-side steps of `SRS-HW-S-024`, both of which already take place in a state
> where torque is impossible. The firmware's remaining role is **passive record-keeping**.

| # | Rationale for deleting the mode |
|---|---------------------------------|
| R1 | A privileged mode is by construction a **second path into the credited layer** and a candidate path back toward the permit state. Deleting it removes that path rather than defending it with entry conditions, authentication and timeouts that would each need their own evidence |
| R2 | An on-request stimulus interface is a **second stimulus path** in parallel with §3.3/§3.5/§3.6, and would need its own non-interference argument, its own coverage argument and its own negative tests |
| R3 | A mode entered once every **5 years** is a rarely exercised code path with correspondingly weak field evidence — exactly the class of code an SC 2 lifecycle qualifies least well |
| R4 | Reusing the power-on self-test means the proof test exercises the **same** code that runs on **every** start-up, so its correctness is continuously demonstrated in normal service instead of being assumed |
| R5 | The deleted mode carried authentication, authorization, entry-condition, timeout and forced-exit logic. None of it now exists, so none of it can fail |

| # | Firmware provision | Rule |
|---|--------------------|------|
| 1 | **The power-on self-test is the firmware-side proof-test vehicle.** [D3] shall specify the proof test as a **power-cycle-initiated** sequence; no special command, mode or credential is involved | The sequence executed is the ordinary POST of `STO-SC_FW-009`, unmodified and not parameterised for the proof test |
| 2 | **No software path shall bypass, shorten, defer or relax the readiness conditions, the fault latch or the re-enable interlock** for the purpose of a test | Any such path would be the privileged mode under another name |
| 3 | **Machine-readable result reporting** — per-step pass/fail of the self-test, timestamps and the configuration-dataset version and CRC in force | The record is the input to the proof-test evidence; a result without the dataset identity is not evidence |
| 4 | **A persistent record of the last successful self-test**, restored across resets and published | Enables the PTI to be supervised rather than merely assumed |
| 5 | **Reporting is read-only and observation-only** — polled over the non-safety link (flow F3, §5.2), never able to command, acknowledge, clear or influence anything | Preserves `STO-SC_FW-032`: nothing arriving over the link is a credited input |

| # | Explicit non-provision | Reason |
|---|------------------------|--------|
| 6 | The firmware **does not perform** the proof test and **does not declare** proof-test coverage | The test is a **procedure** owned by [D3] and the hardware side; PTC is an output of [D1] |
| 7 | The firmware **claims no additional diagnostic coverage** for the proof-test occasion | Coverage credited in [D1] shall come from the **online** groups only; crediting the same self-test twice — once online as G1 and again as proof-test coverage — would double-count |
| 8 | The firmware **does not enforce the PTI** | It reports the elapsed time since the last successful self-test; enforcement is a condition of use on the operator |
| 9 | The firmware provides **no maintenance, service, engineering, calibration or test mode** | Stated as a negative requirement so that its absence is verifiable rather than merely unimplemented |

**Non-interference constraint.** Because no mode exists, no mode-specific timing behaviour exists either:
the proof test runs the ordinary start-up path and is therefore governed by the **existing** POST bounds
of §5.4 (**G1**) with no additional Class C allowance. Nothing about the proof-test occasion suspends the
execution-assurance counters of `STO-SC_FW-042`.

> **The gap this element does not close.** The **content** of the G10 population and the **coverage
> achieved** by testing it are [D1] and hardware-side outputs. This element guarantees only that the
> firmware makes the test **possible, repeatable and recorded**. **PTC ≥ 99 % remains a target**, and no
> proof-test coverage may be asserted before Gate 3 (§11). **Consequence for [D3]:** the proof-test
> procedure must now be written **entirely as a manual and hardware-side procedure**, with the firmware
> contributing only the power-on self-test result and its record.

**Verification:** procedure review against [D3]; and a **negative test campaign** proving that no
command, command sequence, timing, pin state or dataset entry over any interface places the firmware in
a privileged, service or test mode, causes a diagnostic to run on request, or permits a latched fault to
be left other than by the authorized reset path ([D2]).

---

## 6. Freedom From Interference and Systematic Capability

### 6.1 FFI design

| Req. No. | STO-SC_FW-031 | Name | Freedom From Interference — Structural |
|----------|---------------|------|-----------------------------------------|
| SRS link | STO-SRS_FW-FFI-001, FFI-004, FFI-005 | | |

FFI is achieved **structurally**, not by privilege separation on a shared core.

| Interference threat | Answer |
|--------------------|--------|
| Motion-control application corrupts diagnostic memory | **Impossible** — different silicon, different address space |
| Motion-control application starves the diagnostic task | **Impossible** — different CPU |
| A shared clock failure disables both | Separate crystal + clock security + independent watchdog oscillator + cross-measurement |
| A shared supply failure disables both | Separate rail with its own monitoring; loss of that rail leaves the hardware STO path operative |
| **A shared reset domain disables the Safety-MCU** | **Not answered structurally** — see §6.2. **This is an open gap, not a solved one** |
| Non-credited code inside the Safety-MCU interferes with credited code | Only the **status-reporting** layer is non-credited; bounded worst-case execution time, **static allocation only**, **explicit memory ownership**, and a single one-directional publication buffer |
| Interrupt storm starves the credited cyclic task | Handlers only record events; decisions in the periodic task; **bounded event rate per source**, exceeding it is itself a confirmed fault |
| Build ambiguity between the Safety-MCU and the external Safety PCBA | **Mutually exclusive build variants**; the firmware is not written to tolerate both; the variant is a testable case in the V&V configuration matrix |

**No hardware memory partitioning is required** because the Safety-MCU hosts no unrelated application.
**This is a design constraint, not an observation:** if any additional application is ever linked into
this binary, the FFI argument collapses and must be rebuilt.

---

### 6.2 Reset-domain independence and diagnostic-layer presence

| Req. No. | STO-SC_FW-041 | Name | Reset-Domain Independence and Diagnostic-Layer Presence |
|----------|---------------|------|-----------------------------------------------------------|
| SRS link | STO-SRS_FW-FFI-006, FFI-001 | | |

**Description:** §6.1 establishes independence of **memory, CPU, clock and supply**. It does **not**
establish independence of the **reset domain**: the Safety-MCU reset net is shared with the RZ/T2M domain
through the board supervisor and is reachable from an external connector ([S1]).

**The failure mode.** A QM-side agent — RZ/T2M firmware, a supervisor fault, a service tool, a connector
fault — can hold the Safety-MCU in reset, or reset it repeatedly. While that condition persists:

| Effect | Firmware-detectable? |
|--------|----------------------|
| Every credited diagnostic stops executing | **No** — there is no CPU to notice |
| The additive-inhibit outputs are held safe by the external pull-ups | — (the one benign part: **outputs are safe**) |
| The persisted reset counter never increments — it requires code execution | **No** |
| The report image stops updating | Only by the **QM** RZ/T2M, which carries no credit |
| The DC claimed in [D1] is **entirely absent** | **No** |

> **Why this is the serious half.** The *outputs* stay safe — that is not in question. What is lost is the
> **whole diagnostic layer**, silently. Under EN ISO 13849-1 Category 3 the single-fault detection required
> at or before the next demand is **not generated at all**, and nothing inside the boundary can say so. A
> restart-counter argument does not help: repeated resets are only counted by the code the resets prevent
> from running.

**Required response — stated as an obligation, not as a solved design:**

| # | Obligation | Owner |
|---|-----------|-------|
| 1 | Establish, against [S1], whether any QM-side or externally accessible agent can assert the Safety-MCU reset | Hardware (§11 **H-10**) |
| 2 | If yes, either make the reset **independent** of the QM domain, or provide an **out-of-boundary liveness check** — an aliveness signal observed by a credited element, not by the RZ/T2M | Hardware |
| 3 | Until 1 and 2 are resolved, [D1] shall **not** claim the firmware DC unconditionally; «Safety-MCU present, powered and out of reset» is a **stated precondition** | [D1] |
| 4 | The condition appears in §3.7 as an explicit **not-covered** row and in §4 as scenario **S-H** | This document |
| 5 | The firmware reports a **reset counter** and **uptime** so that an external observer *can* notice, while claiming **no credit** for that observation | Firmware |

> **What the firmware cannot promise.** No firmware measure can close this. A diagnostic layer cannot
> diagnose its own absence; the observation must come from outside the boundary. This element records the
> gap so it is not mistaken for a covered case — it does **not** claim to close it.

**Verification:** obligations 1–2 are an **entry condition of Gate 2**; obligation 5 is verified by test
in [D2].

---

### 6.3 Systematic capability

| Req. No. | STO-SC_FW-030 | Name | Systematic Capability SC 2 |
|----------|---------------|------|-----------------------------|
| SRS link | STO-SRS_FW-S-010, NS-001 | | |

**Description:** The diagnostic firmware is developed at **SC 2** per [N2]. The one-level reduction
relative to the SIL 3 hardware safety function applies to this **diagnostic, non-actuation** firmware. The
supporting rationale — independence of the diagnostic from the diagnosed function; a diagnostic-firmware
failure does not disable the hardware safety function; detection of diagnostic failure by the measures of
§5.5 and §9.4 — is recorded in **[A1]** and is not re-argued here.

> **[A1] must become a controlled, identifiable document.** SC 2 is the **single largest systematic
> concession** in this concept and it rests entirely on an acceptance recorded elsewhere. Until [A1] has a
> document ID, an issue number and a date (§11 **S-8**), the SC 2 claim is **asserted, not evidenced**, and
> no downstream document may cite it as settled.

> **SC 2 does not by itself satisfy EN ISO 13849-1.** PL e requires the SRESW measures of
> EN ISO 13849-1 §4.6.2 / Table 7; the mapping is in §9.2 and is **not** implied by the SC 2 statement.

The RZ/T2M application code follows internal enterprise QM rules only and carries **no** safety credit.

> **What would void SC 2.** Crediting the firmware with any actuation role, or transferring Class A timing
> credit to Class B, re-opens this allocation and mandates the full EN IEC 61508-2 processing-element
> self-test set at the hardware SIL.

---

## 7. Non-Safety Status-Reporting Link

| Req. No. | STO-SC_FW-032 / 033 / 039 | Name | Status Link, Report Image and Wave-2 Provisioning |
|----------|---------------------------|------|----------------------------------------------------|
| SRS link | STO-SRS_FW-FFI-002, FFI-005 | | |

**Description:** The only other processor in the system is the RZ/T2M. The link is a **serial slave
interface with the RZ/T2M as master**; the Safety-MCU **cannot push events**.

```mermaid
sequenceDiagram
    participant RZ as RZ/T2M (master, non-safety)
    participant FW as Safety-MCU (slave, credited core)
    Note over FW: fault confirmed → outputs already safe → latched
    Note over FW: register image updated (version · type · sequence · length · payload · CRC)
    RZ->>FW: poll
    FW-->>RZ: register image
    RZ->>RZ: HMI / EtherCAT display, history log
    Note over RZ,FW: an unpolled event is a reporting loss — never a safety loss
```

| Element | Rule |
|---------|------|
| Purpose | **Status and fault display, history logging only** |
| Credit | **None** — no liveness credit, no DC credit, no safe-state path |
| Decision locality | Demand qualification, fault confirmation, latching and the additive inhibit are **all** taken locally |
| Ordering | Local outputs are safe **before** the event becomes visible for polling |
| Reset / authorization requests | Accepted **only** with an explicit key **and** safe preconditions, subject to the five properties of §5.1 |
| Failure handling | CRC, sequence and timeout errors counted for maintenance; **loss or corruption has no STO safety consequence** |
| Report image | Version + type + sequence + length + payload + CRC — this protects the **report**, not a safety claim, and **shall never be presented as a safety-communication protocol** |
| Payload | Current state, active fault codes, per-diagnostic history, uncontrolled-reset counter, uptime, maintenance and execution-assurance counters, firmware and configuration versions |
| Bus sharing | The reporting net is also driven toward the external Safety PCBA → **mutually exclusive build variants** |
| Wave-2 signals | Signals provisioned for the Wave-2 safety card are **not used** by Wave-1 firmware; the firmware shall not read, drive or depend on them |

> **Boundary guard.** If a credited safety function is ever placed on this link, it re-enters the safety
> boundary and a full safety-communication concept — black/white channel, residual-error-rate budget,
> timeout and fault model, validation — becomes mandatory. That is **explicitly excluded** by this design.

---

## 8. Watchdog, Program Flow and Stuck-Pass Defence

| Req. No. | STO-SC_FW-027 / STO-SC_FW-028 | Name | Windowed Watchdog, Program Flow and Loss-of-Control Behaviour |
|----------|-------------------------------|------|-----------------------------------------------------------------|
| SRS link | STO-SRS_FW-DIAG-012, DIAG-013, S-014, FFI-004 | | |

**Design decision: the watchdog is the independent watchdog in window mode.** A second window watchdog is
**not** part of the concept baseline.

| Property | Design |
|----------|--------|
| Clock | An **independent low-speed oscillator**, separate from the system clock — it keeps counting if the main clock fails, so it detects a hung CPU whose clock has died |
| Arming | **Hardware-started by device configuration**, verified at startup — no software action arms it and software **cannot stop it** |
| Window mode | A refresh is valid **only** inside the configured window. Refreshing **too early** (runaway) or **too late** (stall) forces a reset |
| Stated detection time | Derived from the configured window at the **worst-case oscillator tolerance in both directions**, and stated as such. **Never stated against PST and never described as immediate** |
| Reset path | Re-enters through **safe defaults and reset-cause qualification** — it can never silently clear a latched fault or grant readiness |
| RZ/T2M | Not involved in any way |

> **Oscillator tolerance is a stated limitation, not ignored.** The watchdog oscillator is uncalibrated
> with a wide tolerance band, and the window must contain that band, which **reduces its sensitivity to
> moderate drift**. The compensating measure is the **timebase cross-measurement**: the oscillator period
> is measured against the system clock each cycle; an implausible result **withholds its completion token**
> → the refresh stops → reset to safe. This **addresses** the common-cause case "all time windows drift
> together"; the coverage actually achieved against it is established by fault injection, **not** by this
> argument.

**Three mechanisms form the stuck-pass defence:**

**(1) Token-fed refresh.** Refresh is allowed **only** on a fresh, complete **completion-token set** from
independent diagnostic modules, each token carrying a sequence value, an inverted copy and a timestamp. A
plain boolean "PASS" is **not** an accepted interface, and the **state machine never feeds the watchdog**.

**(2) Program-flow supervision.** Sequence and flow checkpoints across the cyclic schedule satisfy the
[N2] SC 2 program-flow expectation. A checkpoint out of sequence withholds its token.

**(3) Behaviour on loss of CPU control — no vendor hardware credit.** The credited chain is:

| Step | Mechanism | Where the evidence sits |
|------|-----------|--------------------------|
| 1 | Loss of liveness detected by the windowed watchdog, hardware-started and not stoppable by software | Device-option readback |
| 2 | Watchdog expiry resets the MCU; after reset the credited pins are inputs and drive nothing | Reset pin state, verified by test |
| 3 | The **external** pull-ups hold the inhibit level while the MCU is not driving | Schematic — outside the MCU |
| 4 | On restart, safe defaults are applied before anything else and the fault is latched | §5.5 |

> **Detection is bounded by the stated watchdog maximum detection time, not immediate.** A runaway CPU that
> **actively drives** a credited pin to the permit level is not covered by the pull-up alone — only by
> steps 1 to 4, within that detection time. **No reaction time and no diagnostic coverage are claimed for
> the supplementary timer path**, which is tested for **non-interference only**.

> **Coverage is claimed only as fault-injection-substantiated, never as "stuck-pass solved".** The
> fault-injection matrix that must substantiate it — stuck refresh, token starvation, frozen scheduler,
> runaway loop, oscillator drift in **both** directions, refresh attempted outside the window — is defined
> in [D2]. **Until that evidence exists, no coverage figure is attached to these mechanisms.**
>
> **Escalation trigger.** If the substantiated internal coverage proves insufficient, an additional
> **internal diverse** measure — not an inter-processor link — shall be added. The trigger point for that
> decision is fixed together with [D1].

**Interrupt discipline.** Supply-fault and observation-edge handlers **only record an event** and set a
flag; confirmation, latching and the output decision are taken in the periodic task. Each source has a
**bounded event rate**; exceeding it is itself a confirmed fault and is latched.

---

## 9. Measures to Control Systematic Faults

> **Which rating column governs — read this before the tables.** The STO **safety function** is SIL 3; the
> **firmware element** covered by this concept is developed at **SC 2**. The normative expectation for this
> element is therefore the **SIL 2 column** of EN IEC 61508-2 Tables A.15–A.17 and of EN IEC 61508-3
> Annex A. The tables below quote the **SIL 3 column** deliberately and label it as such. Where a measure
> is rated HR at SIL 3 and applied here, that is **voluntary over-fulfilment relative to SC 2**, not
> evidence that the element is SC 3.
>
> 1. **No SIL 3 systematic capability may be inferred from these tables.** Systematic capability is
>    established by the whole lifecycle and by [A1], not by a table.
> 2. **A measure not applied is judged against SC 2** — any «partial» entry is justified against the
>    **SIL 2** expectation.

### 9.1 EN IEC 61508-2 Tables A.15 / A.16 / A.17

| Table | No. | Technique / Measure | Rating — SIL 3 column (element is SC 2) | Applied in the LXM18H firmware |
|-------|-----|---------------------|------------------------------------------|--------------------------------|
| A.15 | 1 | Observance of guidelines and standards | HR | **Yes** — [N2] SC 2 lifecycle; MISRA C:2023 subset; repository coding standard |
| A.15 | 2 | Project management | HR | **Yes** — safety plan, ticket-linked commits, review gates |
| A.15 | 3 | Documentation | HR | **Yes** — SRS, this SC, V&V plan [D2], safety manual [D3] |
| A.15 | 4 | Structured design | HR | **Yes** — three-layer architecture, single-responsibility blocks (§5.2) |
| A.15 | 5 | Use of well-tried components | HR | **Yes** — platform drivers with confidence-from-use evidence; no dynamic constructs |
| A.15 | 6 | Modularisation | HR | **Yes** — credited core separated from platform and reporting layers |
| A.15 | 7 | Computer-aided design tools | R | **Yes** — static analyser and coverage tooling; tool confidence per §10 |
| A.15 | 8 | Simulation | R | **Yes** — timing and fault-injection simulation before target tests |
| A.15 | 9 | Inspection / walk-through / design review | HR | **Yes** — mandatory review of every credited module |
| A.15 | 10 | Semi-formal methods | HR | **Yes** — state machine, sequence diagrams, truth tables |
| A.16 | 1 | Functional testing | HR | **Yes** — every firmware SRS requirement has at least one test case |
| A.16 | 2 | Functional testing under environmental conditions | HR | **Yes** — temperature and supply-corner tests at 0…+55 °C, −10 %…+10 % |
| A.16 | 3 | Interference / EMC immunity testing | HR | **Yes** — n-out-of-m confirmation validated under EMC test (CC5) |
| A.16 | 4 | Static analysis | HR | **Yes** — 100 % Mandatory + Required findings resolved |
| A.16 | 5 | Dynamic analysis and testing | HR | **Yes** — statement + branch coverage on the credited core |
| A.16 | 6 | Fault-injection testing | HR | **Yes** — the fault-injection matrix is the primary DC evidence ([D2]) |
| A.16 | 7 | Black-box testing | HR | **Yes** — boundary-value tests for all timing parameters |
| A.16 | 8 | Field experience | R | Partial — applies to reused platform drivers only |
| A.17 | 1 | Operation and maintenance instructions | HR | **Yes** — [D3] |
| A.17 | 2 | User friendliness | HR | **Yes** — fault codes displayed; no silent degradation |
| A.17 | 3 | Maintenance friendliness | HR | **Yes** — persistent fault history, maintenance counters |
| A.17 | 4 | Limited operation possibilities | HR | **Yes** — no runtime configuration change; readout protection and locked debug; authorized-only fault clear |
| A.17 | 5 | Operation only by skilled operators | HR | **Yes** — field-service unlock procedure restricted and recorded |
| A.17 | 6 | Protection against operator mistakes | HR | **Yes** — clearing the latch never grants enable; separate fault-reset and STO-restart actions |
| A.17 | 7 | Modification protection | HR | **Yes** — signed and CRC-protected image; update abort retains the previous valid image |

### 9.2 EN IEC 61508-3 Annex A and the EN ISO 13849-1 SRESW mapping

| Ref | Technique | SC 2 expectation | Applied |
|-----|-----------|------------------|---------|
| A.1 | Software safety requirements specification | HR — semi-formal | The submitted SRS, tabular with traceability |
| A.2 | Architecture — fault detection, defensive programming, structured | HR | §5.2; token-based evidence; defensive design throughout |
| A.3 | Support tools and language subset | HR | MISRA C:2023 subset; tool confidence per §10 |
| A.4 | Detailed design — structured, modular, no dynamic objects | HR | Static allocation, no recursion, bounded worst-case execution time |
| A.5 / A.6 | Module and integration testing | HR — functional + black box + fault injection | [D2] |
| A.7 | Safety validation | HR | Validation report (separate work product) |
| A.8 | Modification | HR — impact analysis, re-verification, regression | Configuration management |
| A.9 | Verification | HR | Static analysis + structural coverage |
| A.10 | Functional-safety assessment | HR | External assessment; independence per SC 2 |

**Why the SRESW mapping exists.** The product claims **both** SIL 3 ([N1]) **and** PL e Cat 3 ([N4]). The
table above answers the [N2] side at SC 2. It does **not** answer the ISO side: EN ISO 13849-1 §4.6.2 and
Table 7 state their own SRESW measures, and **there is no published equivalence between an IEC 61508
systematic-capability level and an ISO 13849-1 SRESW measure set**. Each measure is therefore mapped
explicitly.

| EN ISO 13849-1 SRESW measure (PL d/e) | Status | Where |
|---------------------------------------|--------|-------|
| Safety-related software specification incl. functional and timing behaviour | **Satisfied** | The submitted SRS; timing in §5.4 |
| V-model development lifecycle | **Satisfied** | §10 |
| Modular and structured design and coding | **Satisfied** | §5.2 |
| Suitable programming-language subset | **Satisfied** | MISRA C:2023 subset |
| Defensive programming | **Satisfied** | §5.5, §5.7, §8, plausibility on every input |
| Code review / walk-through with documented results | **Satisfied** | §9.1 A.15 no. 9 |
| Data-flow and control-flow analysis | **Satisfied** | Program-flow token scheme, §8 |
| Functional testing incl. **black-box** testing of I/O and boundary values | **Satisfied** | §9.1 A.16 nos. 1 and 7; [D2] |
| Testing under environmental and fault conditions | **Satisfied** | §9.1 A.16 nos. 2, 3, 6 |
| Documented configuration management and version identification | **Satisfied** | §10 |
| Protection against unauthorized modification | **Satisfied** | §9.1 A.17 no. 7 |
| **Separation of safety-related from non-safety-related software** | **Satisfied structurally** | §6.1 — separate silicon; reporting layer constrained |
| **Diverse programming or an equivalent measure for PL e** | **Not applied — justification required** | See below |
| **Software-based fault detection in the other channel (Cat 3/4)** | **Partly — see limitation** | Two channels diagnosed by one MCU (**CC2**); shared feedback leg (**CC1**) |

> **The two entries that are not simply «satisfied».**
>
> 1. **Diverse programming.** EN ISO 13849-1 expects diversity or an equivalent measure at PL e for SRESW
>    that **implements** the safety function. The argument offered here is that this firmware **does not
>    implement** the safety function — torque removal is pure hardware (invariant I-1) — so the SRESW
>    measures apply to a **diagnostic** element. That argument is **plausible but not self-evidently
>    accepted**, and it is the same argument that supports SC 2. It shall be presented to, and confirmed
>    by, the external assessor and recorded in **[A1]** (§11 **S-8**). Until then it is an **assumption**.
> 2. **Single diagnostic MCU for two channels.** The Category 3 single-fault-detection requirement is met
>    by the **hardware** 1oo2 structure, not by software diversity. The CCF score and the β factor this
>    implies are a hardware-side obligation carried as §11 **S-7**.
>
> **No PL e SRESW claim shall be presented as complete until entry 1 is confirmed in [A1] and the CCF
> checklist of S-7 is scored.**

### 9.3 EN 61800-5-2 product-standard allocation

**[N3] is the primary certification route for the STO function**; [N1] and [N2] are the supporting state
of the art for the systematic-capability and software-lifecycle argument, and [N4] is the parallel
machinery route. This section makes the primary route explicit by allocating each product-standard
requirement area and naming the design element that answers it.

> **Clause numbers are deliberately not quoted.** The controlled edition of [N3] is not yet confirmed
> (§11 **S-9**), and no clause number shall be cited from an unverified edition. The **clause-reference
> column is a release action of S-9**; the allocation is complete and reviewable without it.

| # | EN 61800-5-2 requirement area | Allocation | Design element answering it | Clause ref. |
|---|-------------------------------|------------|------------------------------|-------------|
| P1 | **STO function definition and safe state** — no torque-producing energy; supply need not be interrupted | **Hardware** | `STO-SC_FW-002` boundary, `STO-SC_FW-003` invariant **I-1**, `STO-SC_FW-007` | S-9 |
| P2 | **Response to the safety-function demand** | **Hardware only** | `STO-SC_FW-024` Class A; firmware contributes **zero** (invariant I-2) | S-9 |
| P3 | **Behaviour on a detected fault** — defined reaction, no unintended restart | **Shared** | `STO-SC_FW-019` / `-021` reaction and restart limitation; `STO-SC_FW-040` credit limits, **both contexts** | S-9 |
| P4 | **Single-fault behaviour / fault tolerance** | **Hardware** (1oo2, HFT = 1, Type B) | `STO-SC_FW-004`, `STO-SC_FW-006` reliability block diagram | S-9 |
| P5 | **Fault detection and diagnostic requirements** | **Firmware** — the credited diagnostic layer | `STO-SC_FW-009` … `-016`, `-027`, `-028`, `-035`, `-042` | S-9 |
| P6 | **Behaviour on loss or degradation of the supply** | **Hardware**, firmware annunciates | `STO-SC_FW-015` / `-016`; supply-validity domain of the pull-up argument | S-9 |
| P7 | **Systematic integrity of the implementation** | **Shared** | `STO-SC_FW-030` (SC 2), §9.1, §9.2 | S-9 |
| P8 | **Periodic proof test** | **Shared** | `STO-SC_FW-045` (§5.8); G10 population in §5.4.2 | S-9 |
| P9 | **Environmental and EMC withstand of the safety function** | **Hardware**, firmware must not be the weak point | §9.1 A.16 environmental and fault-condition testing; confirmation filtering of §5.3 | S-9 |
| P10 | **Information for use / safety manual** — declared values, conditions and limits of use | **Shared** | `STO-SC_FW-034` evidence plan; delivered through [D3] | S-9 |
| P11 | **Marking and declared safety data** | **Product level** | Consumes the declared values of `STO-SC_FW-024` and §5.4.2; **no achieved value is asserted here** | S-9 |

**Two areas are deliberately hardware-only, and that is an architectural decision.** P2 and P4 are the
two places where a firmware claim would convert this design into a software-implemented safety function
and void the SC 2 allocation of `STO-SC_FW-030` and the SRESW argument of §9.2. **No future issue of this
document may reallocate P2 or P4 to firmware without re-opening §9.2 entry 1 and [A1].**

**Where the route is not yet complete:** P8's coverage figure, P4's β factor and P11's declared safety
data are all [D1] outputs; P2's declared value carries the verification obligation of §11 **S-2**; and
every clause reference depends on **S-9**.

---

## 10. Evidence Plan

| Req. No. | STO-SC_FW-034 | Name | Development Process and Evidence Plan |
|----------|---------------|------|-----------------------------------------|
| SRS link | STO-SRS_FW-NS-001…NS-007, S-027, S-028 | | |

**Lifecycle:** V-model per [N2] at SC 2, with the [N4] software measures proportionate to PL e.

```mermaid
flowchart LR
    subgraph LEFT["Specification and design"]
        direction TB
        A1["Firmware SRS"] --> A2["Firmware SC<br/>(this document)"] --> A3["Detailed design"] --> A4["Implementation<br/>MISRA C:2023 subset"]
    end
    subgraph RIGHT["Verification and validation"]
        direction TB
        B4["Module test<br/>+ static analysis"] --> B3["Integration test<br/>+ fault injection"] --> B2["System validation<br/>timing boundary · configuration matrix"] --> B1["Safety validation report<br/>+ assessment"]
    end
    A1 -. "validated by" .-> B1
    A2 -. "verified by" .-> B2
    A3 -. "verified by" .-> B3
    A4 -. "verified by" .-> B4
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    class A1,A2,A3,A4,B1,B2,B3,B4 sw;
```

**Evidence expected by the certification body, its owner and its status.** Stated as obligations — **not
asserted complete**.

| Evidence | Owner | Status at concept submission |
|----------|-------|------------------------------|
| Hardware architecture and STO circuit description | [H2], [S1] | Available |
| Worst-case measured `T_STO_resp` against the declared 100 ms | Hardware test plan | **To be produced** (§11 S-2) |
| Fault-injection matrix substantiating every credited diagnostic | [D2] | **To be produced** — precondition for any DC value |
| Per-group diagnostic timing measurement | [D2] | **To be produced** |
| Timing evidence for the watchdog refresh window at worst-case oscillator tolerance | [D2] | **To be produced** |
| Boundary tests for every configurable timing parameter | [D2] | **To be produced** |
| Structural coverage (statement + branch/decision) on the credited core | [D2] | **To be produced** |
| Requirement-to-test trace closure, bi-directional | [D2] | **To be produced** |
| Configuration-matrix test for the build variant in force | [D2] | **To be produced** |
| FMEDA with DC, SFF, PFH, MTTFD and the proof-test analysis | [D1] | **To be produced** — gated by §11 |
| CCF / β and the EN ISO 13849-1 Annex F checklist score | [D1] / hardware | **To be produced** (§11 S-7) |
| Compiler, linker and static-analyser confidence-from-use or qualification records; frozen tool versions | Tool file | **To be produced.** **If no certified library or compiler is used, no certified-tool claim is made** |
| Platform driver / library confidence-from-use evidence | Tool file | **To be produced** |
| Resource feasibility — per-module worst-case execution time and footprint | [D2] | **To be produced** (§11 S-6) |
| Software safety manual with all conditions of use | [D3] | **To be produced** |
| Systematic-capability acceptance record | **[A1]** | **Not identified** (§11 S-8) |
| Controlled EN standards table with confirmed editions | Standards file | **To be produced** (§11 S-9) |

**Process obligations:** version control with branching and tagging; semantic versioning; ticket-linked
commits; **bi-directional traceability** SRS ↔ SC ↔ code ↔ test; signed and CRC-protected release
artifacts; commissioning verification of both STO channels individually and simultaneously plus the
anti-restart and diagnostic-display checks; authorized field-service unlock and re-lock, recorded.

---

## 11. Open Items and Closure Gates

> **No DC, PFH, SFF, PTC, β, SIL or PL value may be asserted from this document before the items below are
> closed.** Each item has a **single authority**; design documents quote it and do not re-derive it.

### 11.1 Single authority per subject

| Subject | Single authority |
|---------|------------------|
| Systematic-capability allocation (SC 2) and the PL e SRESW argument | **[A1]** |
| STO reaction requirement and `T_STO_resp` | `SRS-HW-S-003` + hardware analysis work product |
| Per-group diagnostic intervals, DC, PFH, PTC and β inputs | **[D1]** |
| Credited configuration values, including device-option and brown-out numbers | The configuration dataset of §5.5 — [D3] states them by reference only |
| Pin, net and polarity semantics | **[S1]** |
| Reset-domain authority over the Safety-MCU | [S1] + hardware architecture (§6.2) |
| The carrier that removes torque after a firmware detection | Hardware architecture (§5.6, item H-9) |

### 11.2 System inputs

| # | Required input | Status | Residual |
|---|----------------|--------|----------|
| **S-1** | Assumed **maximum STO demand rate** | Mode fixed as **high demand**; the rate itself is not supplied | **Open.** A mode classification is not a rate. No DC credit can close until a **numerical** rate is supplied; until then it is a limit of use in [D3] |
| **S-2** | **Worst-case measured `T_STO_resp`** and its tolerance corner | Declared against **100 ms** | **Open.** The measurement is a **verification obligation**; declaring at the limit leaves **zero declared margin** |
| **S-3** | Post-detection handling policy and MTTR | **Stop, torque off, latched**; no degraded operation | Closed on that condition; **reopens** if annunciate-and-continue is ever permitted. Subject to §5.6 / H-9 |
| **S-4** | **PST** consistent with the machine stopping-performance allocation | The drive **declares** the **longest online group** — currently ≈ **1.01 s**; it does not fix PST | **longest online group ≤ PST** is a **condition of use** in [D3], owned by the machine integrator. A single `DTI + Treact,fw` figure is not declared |
| **S-5** | Hardware maximum channel skew `Tskew,hw,max` | `Tmismatch_max` = **1 s** fixed; skew **not established** | **Open.** `Tskew,hw,max < Tmismatch_max` is a **V&V acceptance criterion**. No analysis may reduce `Tmismatch_max` below 1 s without first establishing the skew |
| **S-6** | **Resource feasibility of the credited core** | **None taken.** The budget of §5.3 is an **allocation** | **Open.** Per-module worst-case execution time and footprint estimate required. Shortfall response order: reduce claimed DC in [D1]; raise the base period with a corresponding interval change; raise a hardware change request. Entry condition of **Gate 3** |
| **S-7** | **CCF analysis** — β for IEC 61508 and the EN ISO 13849-1 Annex F checklist score | **None taken.** Contributors CC1…CC6 are **identified** in §2.5 but **not scored** | **Open.** Scoring is a hardware-side obligation. **PL e cannot be claimed until the checklist is scored.** Entry condition of **Gate 2** |
| **S-8** | **Identity and control status of [A1]** | **None taken.** [A1] carries no document ID, issue or date | **Open.** The SC 2 allocation and the PL e SRESW argument both rest on [A1]; a reference without an identity is not evidence. Entry condition of **Gate 3** |
| **S-9** | **Controlled EN standards table** for the EC-Type Examination route | Standards named in §1.4; edition and harmonised status **not yet confirmed** | **Open.** Each standard shall be confirmed by document ID, title, edition/year, amendment status and official harmonised-status check before any resubmission package is issued. **The clause-reference column of §9.3 is part of this item.** Entry condition of **Gate 3** |
| **S-10** | **Values, owners and derivations of five safety-relevant timing parameters that this concept uses but does not quantify** | **None taken.** Each is used normatively above without a number or an owner | **Open.** Broken down below. Entry condition of **Gate 2** |

**Breakdown of S-10.** Each of these five is an input to a stated design element, and none is resolvable
from this document alone.

| S-10 item | Parameter | Where it is used normatively | What is missing | Owner |
|-----------|-----------|------------------------------|-----------------|-------|
| **S-10a** | `T_skew,obs` — skew between the demand edge and its observable evidence | §3.5 inequality `T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample` | A value and a derivation. **This is not S-5**: S-5 is `Tskew,hw,max`, the skew **between the two channels**, a different quantity with a different failure meaning | Hardware analysis + [D2] measurement |
| **S-10b** | `T_sample` — observation sampling granularity | §3.4 and §3.5 parameter sets | A value derived from the credited task period of §5.3, using the **worst case** rather than the nominal | Firmware, closed by on-target measurement ([D2]) |
| **S-10c** | `Tdefer,max` — maximum **accumulated permit time** a deferred self-test step may remain deferred | §3.3 / §3.5 parameter sets, §4 scenarios S-D and S-E, §5.7 | A value. **The §5.7 derivation rule cannot reach it**, because deferred POST steps have no entry in the §5.4.2 group table; a separate derivation basis is required | Firmware, with the [D1] exposure argument |
| **S-10d** | Windowed-watchdog **stated maximum detection time** | Group **G8** of §5.4.2, hazard control **HC3**, §8 | A value, derived from the watchdog window settings and the tolerance of the independent low-speed oscillator (`STO-SC_FW-017`) | Firmware, closed by watchdog fault-injection measurement ([D2]) |
| **S-10e** | **Dark-pulse observation windows** — settling time, sampling validity window, return-to-baseline window, and the diverse-phase offset between the two test loops | §3.3 fields 2 and 3: together they **are** the PASS / FAIL criterion of the opto input-path diagnostic | Values and a derivation basis. Today only the **rules** are stated. The quantities became configuration-dataset entries in this issue but still carry **no value and no owner**; the dark-pulse width itself is **not** part of this item — it is bounded at **≤ 1 ms** by §3.3 | Firmware, closed by worst-case-corner measurement ([D2]) |

> **Consequence while S-10 is open.** `T_verify,demand` = **150 ms** and the **G5** bound of **160 ms** are
> **provisional** — chosen to satisfy the §3.5 inequality under assumed values of S-10a and S-10b. They
> shall be **re-derived, not merely re-checked**, once those values exist, and the G5 row of §5.4.2 updated
> with the result. **No DC credit for G5 may be booked in [D1] before then**, no G8 coverage may be
> booked before S-10d is quantified, and **no G2 coverage may be booked before S-10e is quantified** —
> a PASS criterion whose windows have no values cannot be verified by fault injection.

### 11.3 Hardware semantics

| # | Item | Status / what it blocks |
|---|------|--------------------------|
| **H-1** | Channel-enable / output-enable polarity | **Closed by decision** — `SYS-SC-006` is authoritative. **Residual (hardware documents):** a contradicting sentence in `SRS-HW-S-019` shall be corrected |
| **H-2** | MCU-internal break sources | **Closed by decision** — nothing MCU-internal is credited; retained as an uncredited supplementary measure verified for non-interference only |
| **H-3** | Typical response figure | **Closed by decision** — typical 30 ms, declared 100 ms. **Residual (hardware documents):** superseded figures in the hardware proof-test steps shall be corrected |
| **H-4** | **Build variant** in force and the authority the external Safety PCBA holds over the firmware outputs | **Open.** Blocks the availability argument of the additive inhibit and carrier A of §5.6 |
| **H-5** | Confirmation that no shared element beyond CC1 can mask **both** channel diagnostics | **Open.** Blocks the independence argument behind the two test loops |
| **H-6** | **Pin-assignment conflict** between [H2] and the [S1] netlist for the additive-inhibit outputs | **Firmware position confirmed: this document follows [S1].** **Residual (hardware documents):** [H2] shall be corrected or the netlist re-confirmed before the baselines are frozen together |
| **H-7** | Output-buffer part number | **Closed by decision.** The substitution argument of §3.5 shall be evaluated against the confirmed part's thresholds and tristate behaviour |
| **H-8** | Hardware configuration-lock register | **Closed by decision: not used.** Configuration integrity is a **software readback** (HC8), counted in the diagnostic interval, with coverage derived from the readback alone |
| **H-9** | **Which element carries torque-off after a firmware diagnostic detection**, and whether it can be credited. **Both contexts of §5.6 are in scope:** **Context 1** (detection with no demand present) and **Context 2** (demand present, torque removal not confirmed — group G5), where the credited hardware path itself is the suspect element | **Open.** Candidates enumerated in §5.6; **none is credited today, in either context**. For Context 2 the item shall additionally answer: whether the observation can **distinguish a single-channel from a double-channel failure**; whether any element can be credited with removing torque once the credited path has failed; and which assumption [D1] carries until fault injection demonstrates the discrimination. Blocks the DU → DD booking in §3.8 / [D1] **including G5**, the no-MTTR policy of S-3, the Cat 3 «single fault detected at or before the next demand» argument, and any statement in [D3] that a detected fault removes torque. Entry condition of **Gate 1** |
| **H-10** | **Reset-domain authority over the Safety-MCU** and the supply-rail dependency of the pull-ups and OR gates (CC3, CC4) | **Open.** If a QM-side agent can hold the MCU in reset, the whole diagnostic layer can be removed silently and undetectably. Blocks the unconditional DC claim in [D1]. Entry condition of **Gate 2** |
| **H-11** | **`SRS-HW-S-004` is cited with more than one meaning** | **Open.** Every requirement tracing to it inherits the ambiguity, so **no such trace may be treated as verified**. Blocks requirement-trace closure in [D2]. Entry condition of **Gate 1** |
| **H-12** | **Electrical level corresponding to «active»** for the two channel observations | **Open.** Not covered by H-1. Carried as a configuration-dataset item with startup readback. Blocks the consistency test cases of [D2] |

### 11.4 Closure gates

| Gate | Entry condition | Releases |
|------|-----------------|----------|
| **Gate 1 — allocation freeze** | S-1 numerical demand rate supplied; S-2 worst-case `T_STO_resp` reported and ≤ the declared 100 ms; H-6 corrected in the hardware documents; **H-9** answered **for both contexts** and [D1] / [D3] reviewed against §5.6; **H-11** resolved so that every `SRS-HW-S-004` trace has one meaning | Freezing the Class A / Class B budgets and the FMEDA diagnostic input |
| **Gate 2 — diagnostic-architecture freeze** | H-4 and H-5 closed; the H-3 residual figures corrected; **H-10** answered and the mitigation of §6.2 agreed where applicable; **H-12** confirmed against [S1]; **S-7** CCF checklist scored and β established; **S-10a–S-10e** quantified with named owners, and `T_verify,demand` and the G5 bound **re-derived** from them | Assigning any DC value; fixing the per-group intervals of §5.4.2 |
| **Gate 3 — implementation baseline / external-resubmission package** | Gates 1 and 2 closed; [D2] issued with the fault-injection matrix, timing-boundary tests and trace closure; **S-6** resource feasibility within budget; **S-8** [A1] identified as a controlled document; **S-9** controlled EN standards table issued | SC 2 implementation and the structural-coverage evidence; a resubmission package that no longer depends on unidentified evidence |

---

## 12. Traceability — SC to SRS

| SC element | Name | SRS requirement |
|------------|------|-----------------|
| ~~STO-SC_FW-001~~ | ~~Module diagram~~ — **merged into `STO-SC_FW-002`** in V2.1. Identifier retained, **never reused** | — |
| STO-SC_FW-002 | Safety boundary and module structure | S-001, S-003, S-004 |
| STO-SC_FW-003 | Safety function and firmware credit | S-001, S-005, S-006, S-029 |
| STO-SC_FW-004 | Integrity allocation and operation mode | S-008, S-009, S-010 |
| STO-SC_FW-005 | Safety-MCU hardware safety foundation | S-013, S-014, S-023, DIAG-012, DIAG-013 |
| STO-SC_FW-006 | Reliability block diagram | S-009 |
| STO-SC_FW-007 | Diagnosed-hardware functional block diagram | S-016…S-019 |
| ~~STO-SC_FW-008~~ | ~~STO input stage — function~~ — **merged into `STO-SC_FW-007`** in V2.1. Identifier retained, **never reused** | — |
| STO-SC_FW-009 / 010 | Dual test loops; test/demand discrimination | DIAG-005, DIAG-008, DIAG-009 |
| STO-SC_FW-011 | Channel consistency diagnosis | DIAG-002 |
| STO-SC_FW-012 | Observability constraint | S-019 |
| STO-SC_FW-013 | Credited signal allocation — functional definition (§3.7) | S-015…S-018, S-020, DIAG-005, DIAG-006, DIAG-007, DIAG-011 |
| STO-SC_FW-014 | Output buffer stage and buffer diagnosis | DIAG-007, DIAG-011, S-002 |
| STO-SC_FW-015 / 016 | Rail monitoring | DIAG-006, DIAG-010, S-018 |
| STO-SC_FW-017 | Clock, timebase and scheduler | S-014, NS-005 |
| STO-SC_FW-018 | Pin-mapping constraint | S-021 |
| STO-SC_FW-019 / 020 / 021 | Fault reaction, safe defaults, restart limitation | S-002, S-007, S-024, S-025, S-026 |
| STO-SC_FW-022 | Self-test sequence | DIAG-003…DIAG-007 |
| STO-SC_FW-023 | Runtime diagnostic schedule | DIAG-001, DIAG-008, DIAG-010, DIAG-011, DIAG-012, DIAG-014, NS-005 |
| STO-SC_FW-024 / 025 / 026 / 038 | Timing classes A / B / C and separation rules | S-005, S-006, S-011, FFI-003, DIAG-001 |
| STO-SC_FW-027 / 028 | Windowed watchdog; stuck-pass defence | DIAG-012, DIAG-013, FFI-004 |
| STO-SC_FW-029 | Configuration dataset, options and pin integrity | S-021, S-022, S-023 |
| STO-SC_FW-030 | Systematic capability SC 2 | S-010, NS-001 |
| STO-SC_FW-031 | Freedom from interference — structural | FFI-001, FFI-004, FFI-005 |
| STO-SC_FW-032 / 033 / 039 | Non-safety status link, report image, Wave-2 provisioning | FFI-002, FFI-005 |
| STO-SC_FW-034 | Development process and evidence plan | NS-001…NS-007, S-027, S-028 |
| STO-SC_FW-035 | Consolidated DU → DD mapping | S-009, DIAG-001…DIAG-014 |
| STO-SC_FW-036 | Software architecture | S-001, FFI-001, FFI-002, FFI-003 |
| STO-SC_FW-037 | Diagnostic state machine | S-002, S-007, S-026, DIAG-003 |
| STO-SC_FW-040 | Detection-to-torque-off carrier and its credit status | S-029 |
| STO-SC_FW-041 | Reset-domain independence and diagnostic-layer presence | FFI-006, FFI-001 |
| STO-SC_FW-042 | Diagnostic execution assurance | DIAG-014, DIAG-009, DIAG-011 |
| STO-SC_FW-043 | Common-cause failure structure | S-009, DIAG-008, FFI-006 |
| STO-SC_FW-044 | Operating scenarios and diagnostic availability | DIAG-003, DIAG-008, DIAG-011, DIAG-014 |
| STO-SC_FW-045 | Proof-test support and the not-covered-online population (§5.8) | S-012, S-009, DIAG-001 (group G10) |

> **Trace validity caveat.** Every trace to `SRS-HW-S-004` is subject to open item **H-11** and shall not be
> treated as verified until that clause ambiguity is resolved.

---

*— End of Concept Design Submission —*