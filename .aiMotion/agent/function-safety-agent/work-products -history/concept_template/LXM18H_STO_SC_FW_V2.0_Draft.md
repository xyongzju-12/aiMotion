# Safety Concept (SC)

## LXM18H STO SIL 3 / PL e — Firmware Safety Concept (Safety-MCU)

**Document:** LXM18H_STO_SC_FW_V2.0
**Version:** V2.0 (Draft — issued for internal review, then TÜV review)
**Status:** Draft. Not frozen. Open items and residual actions are consolidated in §9.
**Date:** 2026-08-05
**Classification:** Confidential — Schneider Electric

| Role | Name | Date |
|------|------|------|
| Author | Functional Safety Team — FW | 2026-08-05 |
| Review | (TBD) | |
| Approval | (TBD) | |

| Version | Date | Reason / Changes |
|---------|------|------------------|
| V1.0 | 2026-05-14 | Initial version based on the former shared application-processor diagnostic concept. Retained as historical input only; no technical safety claim is carried forward into V2.0. |
| **V2.0** | **2026-08-05** | **Complete re-issue for the changed safety architecture.** Diagnostics moved to a **dedicated, independent Safety-MCU (`IC24` = STM32C031K4U6)**. The RZ/T2M is removed from the safety boundary and credited with nothing. All V1.0 design elements are superseded — V1.0 is retained as a **format** reference only. Re-based on `SMG-IACH-F-085 SRS_HW V1.2 (2026-07-31)`, `SMG-IACH-F-084 SC_HW V1.2 (2026-08-02)`, the firmware SRS `LXM18H_STO_SRS_FW_V2.0`, and the firmware concept design `sto-sil3-firmware-concept-design-exrev.md`. Systematic capability corrected from SC 3 to **SC 2**; PTI corrected from 20 years to **5 years**; all block diagrams converted from ASCII art to Mermaid. |
| **V2.0-a** | **2026-08-05** | **Corrective-action revision** answering the independent assessment [A2] (findings `FSA-STO-001…025`). Adds design elements `STO-SC_FW-040` (detection-to-torque-off carrier), `041` (reset-domain independence and diagnostic-layer presence), `042` (diagnostic execution assurance); replaces the single declared diagnostic detection-and-reaction figure with a **per-diagnostic-group** table; narrows the validity domain of the pull-up safe-default argument; adds open items **S-6…S-8** and **H-9…H-12**. **No safety requirement was relaxed in order to close a finding.** |
| **V2.0-b** | **2026-08-06** | **Design-side response to the next independent assessment.** Aligns the front-matter S-4 decision with the per-diagnostic-group timing policy; clarifies that PTC ≥ 99 % is a target inherited from the hardware SRS, not an achieved proof-test-coverage claim in this SC; adds open item **S-9** for the controlled EN standards table; and makes Gate 3 the implementation-baseline / external-resubmission gate. **No assessor finding is declared closed by this document.** |

> **Round-1 TÜV guidance applied in this issue.** The implementation approach is confirmed as an
> **independent STO Safety-MCU**. This SC therefore explains the new design directly: the Safety-MCU
> implements diagnostics; the hardware STO path removes torque; the non-safety controller interface
> is outside the credited boundary unless a separate safety-communication argument is provided. The
> software description focuses on diagnostic function, diagnostic timing, fault reaction and evidence
> for diagnostic coverage, rather than presenting the software as a certification label. Design-element
> identifiers are **not** carried over from V1.0; the V1.0 and V2.0 identifier spaces are disjoint in
> meaning even where a number repeats.

> **Decisions of 2026-08-05 recorded in this issue.**
>
> | Ref | Decision | Consequence |
> |-----|----------|-------------|
> | **D-5** | No vendor hardware safety credit — `IC24` is a general-purpose MCU with no published safety manual or FMEDA | No MCU-internal mechanism is a credited safe-state actuator (HC5); `GPIOx_LCKR` is not used and configuration integrity is a **software readback** (HC8) |
> | **S-1** | Operating mode = **high demand / continuous** (> 1 demand per year) | Mode confirmed; the **numerical** demand rate is still required before the DC credit can close |
> | **S-2** | Design and declare `T_STO_resp` against **100 ms** | Declared margin is **zero**; the worst-case measurement becomes a verification obligation |
> | **S-3** | Post-detection policy = **stop, torque off**, latched | No MTTR-based accumulation term for detected faults |
| **S-4** | The drive **declares** the **longest online detection-and-reaction group**; it does not fix PST | **longest online group ≤ PST** becomes a condition of use in [D3]. A single `DTI + Treact,fw` figure is not declared |
> | **S-5** | `Tmismatch_max` = **1 s**; `Tskew,hw,max` not established | The skew inequality becomes a V&V acceptance criterion |
> | **H-1** | Polarity per `SYS-SC-006` — PWM forwarded only while both `STO*_EN` are **low** | `OE` active-low; `SRS-HW-S-019` wording to be corrected |
> | **H-3** | `T_STO_resp,typ` = **30 ms** | The 33 ms figure is superseded; legacy 10 ms figures in the hardware documents still to be corrected |
> | **H-6** | This document **follows the netlist** for `STM_EN_1/2` | `SYS-SC-015` to be corrected, or the netlist re-confirmed |
> | **H-7** | Buffers = **`SN74LV541ATPWR`** | The `74HCT541` reference is superseded |

> **Corrective actions of 2026-08-05 (response to independent assessment [A2]).** The assessment
> findings themselves are held in [A2] and are **not** restated, edited or closed here; this table
> records only what this document changed in response. Closure remains the assessor's decision.
>
> | Finding | Corrective action in this document | Where |
> |---------|-------------------------------------|-------|
> | `FSA-STO-001` | «active / inactive» in the A/B truth table is **defined** as the demand direction, and the electrical level at each MCU pin is made an explicit configuration-dataset item with startup readback; new open item **H-12** | §3.3, §4.10 |
> | `FSA-STO-002` | New `STO-SC_FW-040`: the carrier that actually removes torque **after** a diagnostic detection is named, and its credit status is stated as **none at present**; new open item **H-9**, Gate-1 entry condition | §4.12, §9.3, §9.4 |
> | `FSA-STO-003`, `FSA-STO-008` | The single «declared 110 ms» is replaced by a **per-diagnostic-group** detection-and-reaction table; the value offered to the machine integrator is the **longest online group**, not the DTI group | §4.6.2 |
> | `FSA-STO-004` | New `STO-SC_FW-041`: shared reset domain added to the FFI argument; «diagnostic layer absent» declared **not firmware-detectable**; new open item **H-10**, Gate-2 entry condition | §5.1, §3.8, §9.3, §9.4 |
> | `FSA-STO-005` | POST is allowed to run with an STO demand already present: permit-baseline steps are **deferred, not failed**, with a bounded deferral window | §4.1, §4.4 |
> | `FSA-STO-006` | `T_verify,demand` defined and **bounded from below** by `T_STO_resp,max`; recorded as the single permitted Class-A → Class-B dependency | §3.6, §4.6.2, §4.6.3, §4.6.4 |
> | `FSA-STO-007` | The configurable item is renamed `Treact,cfg` and bounded by the `Treact,fw` requirement | §4.2, §4.10 |
> | `FSA-STO-009` | New `STO-SC_FW-042`: aborted / deferred / skipped diagnostic executions are counted and bounded; «time since last successful execution» is itself a monitored quantity | §4.5, §4.13 |
> | `FSA-STO-010` | The validity domain of the pull-up safe-default argument is narrowed — it holds **only while `P3.3M` is present** | HC5, §4.8 |
> | `FSA-STO-011` | The external assessment file is given a reference tag `[A1]`; an EN ISO 13849-1 SRESW mapping is added; new open item **S-8** | §1.4, §7.6, §9.2 |
> | `FSA-STO-012` | SC → SRS traceability completed for `006`, `023`, `035`…`042` | §10 |
> | `FSA-STO-014`, `FSA-STO-020` | New open items **S-6** (resource feasibility) and **S-7** (CCF / β / ISO 13849 CCF checklist) | §9.2 |
> | `FSA-STO-015` | New open item **H-11**: `SRS-HW-S-004` is cited with three different meanings and shall be disambiguated before any allocation from it is frozen | §9.3 |
> | `FSA-STO-021`, `FSA-STO-022`, `FSA-STO-024`, `FSA-STO-025` | Table column relabelled; operating-mode wording corrected; Flash-CRC self-check limitation stated; `IC13` DCavg consequence stated | §7.1–7.3, §2.2.3, HC2, §3.2.2 |

---

## 1. Introduction

### 1.1 Purpose and scope

This document is the **firmware safety concept** for the diagnostic layer of the LXM18H Wave-1 STO
safety function. It describes the design that implements `LXM18H_STO_SRS_FW_V2.0` and is the input
to the firmware implementation, the V&V plan, the software safety manual and the diagnostic-coverage
section of the FMEDA.

It covers the firmware on Safety-MCU `IC24` of control board `TME85332_A60_01` and, only as the
**diagnosed object**, the hardware it observes. The certified hardware STO path itself is specified
and justified by `SMG-IACH-F-084 SC_HW V1.2`; this document does not re-derive it.

### 1.2 Design-element ID convention

Design elements are identified as **`STO-SC_FW-nnn`**. Each element carries a two-row header block
giving its history and its **SRS link**. Identifiers are **stable labels, not an ordering**: a few
elements added late in the review carry higher numbers than their position in the document.

### 1.3 Diagram colour convention

Aligned with `SMG-IACH-F-084 SC_HW V1.2` §2:

| Colour | Meaning |
|--------|---------|
| **Red / warm fill** | Safety-related, credited for the STO safety function (hardware actuation path) |
| **Cyan / blue fill** | Diagnostic, credited for diagnostic coverage only |
| **Grey fill** | Non-safety, not credited |

### 1.4 Referenced documents

Identical reference set to `LXM18H_STO_SRS_FW_V2.0` §1.4; referenced here by the same tags
`[N1]`…`[N6]`, `[H1]`, `[H2]`, `[C1]`, `[C2]`, `[S1]`, `[S2]`, `[A1]`, `[A2]`, `[D1]`…`[D3]`.

For [N1]…[N6], EN designations are used where the EC-Type Examination route requires EN standards;
exact editions and harmonised status are verified in the SRS controlled-reference table before
release.

| Ref | Document | Control status |
|-----|----------|----------------|
| `[A1]` | External functional-safety assessment file — record of the systematic-capability acceptance (SC 2) | **Document ID, issue and date to be supplied** (§9 S-8). Until supplied, `STO-SC_FW-030` rests on an unreferenced authority |
| `[A2]` | Independent firmware safety assessment of SC V2.0 / SRS V2.0, findings `FSA-STO-001…025` (2026-08-05) | Assessment record; findings are owned by the assessor and are not closed by this document |
| `[C1]`, `[C2]` | Firmware / system concept-design work products | **Uncontrolled working documents.** They may be cited as design rationale but shall be replaced by controlled references before the baseline freeze (§9 S-8) |

---

## 2. Safety Structure

### 2.1 Module diagram

| Req. No. | STO-SC_FW-001 | Name | Module Diagram |
|----------|---------------|------|----------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-001, S-002, S-013 |

**Description:** The STO safety function is realised entirely on the **Control PCBA**
(`TME85332_A60_01`). The Power PCBA carries only the gate-driver IC, the IGBT bridge, current sensing
and bus capacitors, and contains **no safety logic** (`SYS-SC-010`). The safety boundary outputs are
the **already-gated** `PWM_xH` / `PWM_xL` signals leaving the output buffer stage toward `CN8`.

```mermaid
flowchart LR
    subgraph EXT["External"]
        CN5["CN5<br/>STO_A / STO_B<br/>24 V PELV"]
        CN11["CN11<br/>external Safety PCBA<br/>(Wave 2 variant)"]
    end

    subgraph CTRL["Control PCBA TME85332_A60_01"]
        direction TB
        subgraph SAFE["Certified hardware STO path (credited actuation)"]
            direction LR
            OPTOA["Opto input stage A<br/>PC1 / PC2 TLP293"]
            OPTOB["Opto input stage B<br/>PC3 / PC4 TLP293"]
            ENA["Enable chain A<br/>STO1_EN"]
            ENB["Enable chain B<br/>STO2_EN"]
            BUFA["Output buffer IC10<br/>OE1 = STO1_EN<br/>OE2 = SF_MCU1_EN"]
            BUFB["Output buffer IC11<br/>OE1 = STO2_EN<br/>OE2 = SF_MCU2_EN"]
            OPTOA --> ENA --> BUFA
            OPTOB --> ENB --> BUFB
        end
        subgraph DIAG["Diagnostic layer (credited for DC only)"]
            direction LR
            MCU["Safety-MCU IC24<br/>STM32C031K4U6<br/>this document"]
            FB["Feedback buffer IC13<br/>74LVC2G17 · P5M_STO"]
            DET["Supply detectors<br/>IC55 / IC52 · _DET2 dividers"]
        end
        RZT["RZ/T2M main controller<br/>motion control · HMI · EtherCAT"]
        OR1["OR IC17 / IC19<br/>74LVC1G32"]
    end

    PWR["CN8 → Power PCBA<br/>gate driver · IGBT"]

    CN5 --> OPTOA
    CN5 --> OPTOB
    OPTOA -. "opto node" .-> FB
    OPTOB -. "opto node" .-> FB
    FB -- "STO1/2_TEST_FB" --> MCU
    DET -- "_DET / _DET2" --> MCU
    MCU -- "STM_STO1/2_TEST<br/>STM_BUF_TEST_1/2" --> OPTOA
    MCU -- "STM_EN_1 / STM_EN_2<br/>additive inhibit" --> OR1
    CN11 --> OR1
    CN11 -. "GPI01_FS / GPI02_FS<br/>arbitration (clamp Q6/Q7)" .-> MCU
    OR1 --> BUFA
    OR1 --> BUFB
    MCU -. "SPI1 slave · status only<br/>non-safety" .-> RZT
    BUFA --> PWR
    BUFB --> PWR

    classDef s fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef d fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    classDef n fill:#f4f6f8,stroke:#8a97a5,color:#333;
    class OPTOA,OPTOB,ENA,ENB,BUFA,BUFB,OR1,CN5,PWR s;
    class MCU,FB,DET d;
    class RZT,CN11 n;
```

---

### 2.2 Description of function blocks

#### 2.2.1 STO safety function — hardware-borne

| Req. No. | STO-SC_FW-002 | Name | STO Safety Function and Firmware Boundary |
|----------|---------------|------|--------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-001, S-003, S-004 |

**Description:** The safe state is **no torque**. It is produced by the dual-channel hard-wired path

`CN5` demand → opto input stage → `STO1_EN` / `STO2_EN` → output-buffer `OE1` → gate drive removed.

Either channel alone is sufficient to remove torque (`SRS-HW-S-002`). An unpowered, halted, reset or
misbehaving Safety-MCU **cannot prevent** this.

**Firmware boundary — three invariants that this concept must keep true:**

| # | Invariant | Where it is discharged |
|---|-----------|------------------------|
| I-1 | No firmware output, in any commanded state or credible failure mode, overrides / masks / delays a valid STO demand | `STO-SC_FW-013` output map; `STO-SC_FW-020` output driver; output-fault injection matrix in [D2] |
| I-2 | A single firmware or MCU fault does not stop either channel reaching the safe state and does not create an operation permission | `STO-SC_FW-019` fault latch; `STO-SC_FW-028` watchdog reset to the externally pulled-up inhibit level |
| I-3 | Firmware timing never enters the STO response-time budget | `STO-SC_FW-024` / `STO-SC_FW-025` class separation |

> **The boundary claim now depends only on the build variant.** The OE / demand polarity is
> **confirmed** (§3.2, `SYS-SC-006`): `STO*_EN` low = permit, high = inhibit, `OE` active-low. Because
> the additive path is **not credited**, the `74LVC1G32` OR fail-safe direction no longer conditions
> the boundary claim either — an OR failure can only remove the additive inhibit, never the hardware
> `OE1` path. What remains conditional is the **build variant**: the OR gate's second input is the
> external Safety-PCBA `SF_MCU*_1` via `CN11`, and that card can additionally clamp `STM_EN_1/2`
> through `Q6`/`Q7`. The additive inhibit is therefore **not a guaranteed-available mechanism** and is
> not credited as one (§9 H-4).

---

#### 2.2.2 Firmware safety credit

| Req. No. | STO-SC_FW-003 | Name | Firmware Safety Credit — Diagnostic Coverage Only |
|----------|---------------|------|----------------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-001, S-009, S-010 |

**Description:** The firmware is credited with exactly two things:

1. **Diagnostic coverage** of the hardware STO circuit — turning **DU** (dangerous undetected) failure
   modes into **DD** (dangerous detected), per the mapping of `STO-SC_FW-035`;
2. **Blocking unsafe re-enable** — latching detected faults and refusing operation permission.

It is credited with **nothing else**. In particular it is **not** an actuation channel, it does **not**
shorten `T_STO_resp`, and it does **not** provide liveness or diagnostic credit to the RZ/T2M.

This is consistent with `SRS-HW-S-007`: *all* diagnostic-coverage data used in the FMEDA originates
from monitoring logic on the Safety-MCU; the RZ/T2M provides no coverage contribution.

---

#### 2.2.3 Safety integrity allocation

| Req. No. | STO-SC_FW-004 | Name | Safety Integrity Allocation |
|----------|---------------|------|-----------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-008, S-009, S-011 |

**Description:**

| Item | Allocation | Source |
|------|-----------|--------|
| Safety function | STO per EN 61800-5-2 | [N3] |
| Integrity target | SIL 3 in **high-demand mode** (EN IEC 61508-4 / IEC 61508-4 3.5.16 — demand rate > 1/year, **PFH** is the metric), PL e Cat 3. *Continuous mode is **not** claimed; where the phrase «high demand / continuous» appears elsewhere it shall be read as high-demand mode* | `SRS-HW-S-008/009` |
| Architecture | 1oo2, HFT = 1, Type B. A diagnostic suffix is **not** used unless [D1] / [H2] establishes that the diagnostic path independently achieves the claimed safe effect | `SYS-SC-009`, [D1] |
| Quantitative targets | SFF ≥ 90 %, DC ≥ 90 %, PFH < 1 × 10⁻⁷ /h, MTTFD ≥ 30 a/channel | `SRS-HW-S-008/009` |
| Mission profile | 20 years, 8760 h/a, 0…+55 °C, 20 starts/day | `SRS-HW-S-001` |
| PTI / PTC | 5 years / ≥ 99 % **target from the hardware SRS; not an achieved proof-test-coverage claim in this SC** | `SRS-HW-S-007`, [D1], [D3] |
| **Firmware systematic capability** | **SC 2** (EN IEC 61508-3 / IEC 61508-3) | `SYS-SC-015`, external assessment file |
| RZ/T2M application code | **QM** — no safety credit | `SRS-HW-S-007`, `SYS-SC-015` |

**This document asserts no achieved DC, SFF, PFH, PTC, SIL or PL value.** Every such value is an
output of [D1] and [D2], gated by §9. Proof-test coverage is established only by the dangerous-failure
residue, proof-test procedure and coverage rationale in [D1] / [D3].

---

### 2.3 Reliability block diagram

| Req. No. | STO-SC_FW-006 | Name | Reliability Block Diagram — Position of the Firmware |
|----------|---------------|------|-------------------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-009 |

**Description:** The firmware appears in the reliability model as a **diagnostic observer** alongside
the 1oo2 hardware actuation channels. It is never in series with either actuation channel, and this
SC does not use `1oo2D` as an architecture claim unless the credited diagnostic path is later shown in
[D1] / [H2] to independently achieve the claimed safe effect.

```mermaid
flowchart LR
    IN["STO demand<br/>CN5"] --> A["Channel A<br/>opto → STO1_EN → IC10 OE1"]
    IN --> B["Channel B<br/>opto → STO2_EN → IC11 OE1"]
    A --> OUT["Torque removed<br/>gate drive blocked at CN8"]
    B --> OUT
    D["Safety-MCU diagnostics<br/>(this document)<br/>reveals DU faults · does not actuate"]
    D -. "observes A" .-> A
    D -. "observes B" .-> B
    D -. "additive inhibit only<br/>via OE2" .-> OUT
    classDef s fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef d fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    class IN,A,B,OUT s;
    class D d;
```

**Consequence for the model:** a firmware failure is **not** a dangerous failure of the actuation
path. It is a **loss of diagnostic capability**, which increases the DU fraction and therefore
degrades PFH and SFF — it does not create a direct demand-mode dangerous failure. The failure of the
firmware to *detect* is what the FMEDA must account for; the failure of the firmware to *act* is not
a safety-function failure.

---

### 2.4 Safety-MCU hardware safety foundation

| Req. No. | STO-SC_FW-005 | Name | Safety-MCU Hardware Safety Foundation |
|----------|---------------|------|----------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-013, S-014, S-023, DIAG-012, DIAG-013 |

**Description:** `IC24` = **STM32C031K4U6** — Arm Cortex-M0+, 16 KB Flash, 12 KB SRAM with parity,
LQFP-32, supplied from `P3.3M`. The device is a **general-purpose MCU**: the vendor publishes no
safety manual, no FMEDA and no safety-analysis report for the STM32C0 family. **No MCU-internal
hardware mechanism is therefore credited as a safe-state actuator in this concept.** The integrity of
the credited firmware is built from the constraints below, each of which is a binding design
constraint on the implementation.

| # | Constraint | Realisation | Status |
|---|-----------|-------------|--------|
| **HC1** | SRAM integrity | **SRAM parity enabled** by option byte; a parity error raises the device exception, which is handled by the fault reaction of `STO-SC_FW-019`. If the CPU can no longer execute, the watchdog path of HC5 applies. **No credit** is taken for automatic routing of the exception to the output pins | Parity feature confirmed; exception-to-output routing **not credited** |
| **HC2** | Flash / code integrity | CRC over the credited image, verified at startup and periodically in the background; the STM32C0 Flash has **no ECC**, so the CRC is the only code-integrity measure and shall be treated as such in [D1]. **Limitation:** the CRC is computed by the same CPU over the same bus that it protects, so a faulty address path or a faulty CRC unit can produce a **false PASS**. The startup self-diagnostic shall therefore verify the CRC unit against a known-answer vector, and the residual uncovered fraction shall be carried explicitly in [D1] | Confirmed; **self-check limitation stated, not claimed away** |
| **HC3** | Independent liveness | **IWDG in window mode**, clocked by the **LSI**, **hardware-started via option byte** (`IWDG_SW`) so it cannot be stopped by software | Confirmed |
| **HC4** | Clock integrity | **HSE 48 MHz crystal with CSS enabled**; HSI as CSS fallback; LSI/HSI timebase cross-measurement as a diverse plausibility check | Confirmed |
| **HC5** | Output state on loss of CPU control | **External** pull-ups `R68 ∥ R431` **to `P3.3M`** hold `STM_EN_1/2` at the inhibit level whenever the MCU is not driving **and `P3.3M` is present**; loss of CPU control is detected by the windowed IWDG (HC3), whose reset returns the credited pins to inputs. TIM1 idle states (`OIS3 = OIS4 = 1`) are configured **in addition**, as an **uncredited** supplementary measure (`STO-SC_FW-028`) | Pull-up and reset pin state confirmed **within the `P3.3M`-present domain only**. Detection bounded by the **stated watchdog maximum detection time** — not immediate. TIM1 break path **not credited** |
| **HC6** | Supply integrity | Internal BOR at the level fixed in [D3]; external supervisor `IC2` as the hardware undervoltage backstop; firmware-side `VREFINT` + `P3.3M_DET2` monitoring (`STO-SC_FW-016`) | Confirmed |
| **HC7** | Configuration integrity | Readout protection, fixed main-Flash boot (`nBOOT_SEL`), locked debug, `SYSCFG` remap disabled — all read back at startup (`STO-SC_FW-029`) | Confirmed |
| **HC8** | GPIO configuration integrity | **Software readback only.** The mode, pull, speed, output-type and alternate-function registers of every credited pin are re-read on the diagnostic schedule and compared against the CRC-protected golden image of `STO-SC_FW-029`; any mismatch is a **confirmed fault** → latch → safe state. `GPIOx_LCKR` is **not used** and no hardware configuration-lock credit is taken. The check is part of the diagnostic schedule and **counts towards the DTI** | Confirmed — coverage derived from the software readback only |
| **HC9** | Analog integrity | `VREFINT` absolute reference + ADC analog watchdog + signal-path plausibility on `P3.3M_DET2` | Confirmed |
| **HC10** | Determinism | Single application, static allocation, no dynamic memory, no recursion, bounded WCET at 48 MHz | Confirmed |

> **No vendor hardware safety credit.** Because no safety manual and no FMEDA exist for this device
> family, a device feature may be **configured** but not **credited**. The TIM1 idle-state
> configuration of HC5 therefore carries **no diagnostic-coverage figure and no reaction time**, and
> the design shall be correct without it. The credited defences against loss of CPU control are the
> pull-ups on `STM_EN_1/2`, which are **outside** the MCU, together with the hardware-started windowed
> IWDG; the credited defence for configuration integrity is the **software readback** of HC8.
>
> **Limit of the pull-up argument — two limits, both binding.**
>
> 1. **Active drive.** A runaway CPU that **actively drives** a credited pin to the permit level is
>    **not** covered by the pull-up. That case is covered only by the watchdog reset path, and
>    therefore only within the stated watchdog maximum detection time.
> 2. **Shared rail — validity domain.** `R68 ∥ R431` pull to **`P3.3M`**, which is also `IC24`'s own
>    `VDD/VDDA`. The pull-up argument is therefore valid **only for the case «MCU not driving while
>    `P3.3M` is present»** — for example after reset, before the first instruction, or on an internal
>    MCU failure. It is **not** valid for loss of `P3.3M` itself: in that case the pull-up reference
>    collapses together with the MCU, and the `74LVC1G32` OR gates `IC17`/`IC19` — also supplied from
>    `P3.3M` — lose their defined output as well. Loss of `P3.3M` is therefore covered **solely** by
>    the independent hardware `OE1` path (`SRS-HW-S-019`), and **no** part of that case may be
>    credited to the pull-up or to the additive inhibit. The rail dependency of `IC17`/`IC19` shall be
>    confirmed against [S1] and carried as a DFA cut-set (§9 H-10).

---

## 3. Hardware Design as Seen by the Firmware

> This chapter describes the **diagnosed objects** — what the firmware can and cannot observe. It is
> deliberately written from the firmware's point of view. The authoritative hardware design is [H2].

### 3.1 Functional block diagram of the diagnosed hardware

| Req. No. | STO-SC_FW-007 | Name | Diagnosed-Hardware Functional Block Diagram |
|----------|---------------|------|----------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-016, S-017, S-018, S-019 |

**Description:**

```mermaid
flowchart TB
    subgraph CHA["Channel A"]
        direction LR
        A1["Opto PC1 / PC2<br/>TLP293"] --> A2["Enable network<br/>STO1_EN (RC low-pass)"] --> A3["IC10 buffer<br/>OE1 · OE2"]
    end
    subgraph CHB["Channel B"]
        direction LR
        B1["Opto PC3 / PC4<br/>TLP293"] --> B2["Enable network<br/>STO2_EN (RC low-pass)"] --> B3["IC11 buffer<br/>OE1 · OE2"]
    end
    subgraph OBS["What the Safety-MCU can observe"]
        direction LR
        O1["STO1_TEST_FB / STO2_TEST_FB<br/>via IC13 — opto node, UPSTREAM of the RC"]
        O2["STM_BUF_TEST_FB_1 / _2<br/>buffer-package high-Z evidence"]
        O3["P5M_STO_DET / P5M_DET (digital)<br/>P5M_STO_DET2 / P5M_DET2 / P3.3M_DET2 (analog)"]
    end
    BLIND["NOT observable:<br/>STO1_EN · STO2_EN<br/>SF_MCU1_EN · SF_MCU2_EN<br/>buffer output nets"]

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

---

### 3.2 STO input stage and the two test loops

#### 3.2.1 Function

| Req. No. | STO-SC_FW-008 | Name | STO Input Stage — Function |
|----------|---------------|------|-----------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-017 |

**Description:** `CN5` (Pin 1 = `COM`, Pin 2 = `P24S`, Pin 3 = `STO_A`, Pin 4 = `STO_B`) drives two
independent, galvanically isolated opto input stages. Per `SRS-HW-S-017`: STO active (Low) at
`Uin ≤ 5 V`; STO inactive (High) at `Iin > 2 mA`; 60 V continuous / 70 V transient withstand;
reverse-polarity diode; hardware debounce nominal 1 ms (target minimum 1.4 ms); pulses shorter than
1 ms rejected. Open circuit, broken wire, or loss of the external 24 V PELV is an **active STO
demand** by construction.

Each channel is powered from a **dedicated rail**: `P5M_STO` (isolated DC-DC from `P12C`) for
channel A and its buffer `IC10`; `P5M` for channel B and its buffer `IC11` (`SRS-HW-S-018`).

---

#### 3.2.2 Diagnostic design — dual independent test loops

| Req. No. | STO-SC_FW-009 | Name | Dual Independent Opto Test Loops |
|----------|---------------|------|-----------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-005, DIAG-008; STO-SRS_FW-S-016, S-017 |

**Description:** Two structurally independent dark-pulse test loops:

| | Loop 1 (channel A) | Loop 2 (channel B) |
|---|---|---|
| Stimulus pin | `PA9` (pin 19) `STM_STO1_TEST` | `PA10` (pin 21) `STM_STO2_TEST` |
| Injection device | `Q1` → `STO1_TEST` → opto `PC2` | `Q2` → `STO2_TEST` → opto `PC4` |
| Observation pin | `PA11` (pin 22) `STO1_TEST_FB` | `PA12` (pin 23) `STO2_TEST_FB` |
| Result storage | Separate engine, separate counters | Separate engine, separate counters |

Per-channel results are stored **separately before any combined decision**, so that a common decision
path cannot mask a single-channel fault.

> **Independence has a hardware limit — stated, not hidden.** Both feedback legs return through the
> **single** buffer `IC13` (`74LVC2G17`) supplied from `P5M_STO`. The loops are independent in
> stimulus and in opto/node path but **not** on the return leg. `IC13` + `P5M_STO` are a
> **common-cause cut-set** and belong to the HW-FMEDA / DFA, not to the firmware DC claim. The
> firmware detects that shared element only indirectly — both feedback legs stuck or implausible, or
> `P5M_STO` out of range via `STO-SC_FW-015`. **No per-channel independent-fault DC may be credited
> to the shared leg.**
>
> **Consequence for DC<sub>avg</sub>, stated explicitly.** `P5M_STO` is **channel A's** rail. A
> `P5M_STO` failure therefore removes the observation of **both** channels, so the diagnostic coverage
> of **channel B is conditional on channel A's supply**. In the ISO 13849-1 model the two channels do
> **not** have independent DC, and in the IEC 61508 model the `IC13` / `P5M_STO` failure rate must be
> booked against **both** channels' diagnostics. [D1] shall model this explicitly rather than
> averaging two nominally independent DC figures.

**Observation dual-role.** `STO1_TEST_FB` / `STO2_TEST_FB` carry **both** the test response **and**
the real demand state of their channel. The test/demand separation of `STO-SC_FW-010` is therefore
**load-bearing**, not a convenience.

---

#### 3.2.3 Test validity and test/demand discrimination

| Req. No. | STO-SC_FW-010 | Name | Test Validity and Test/Demand Discrimination |
|----------|---------------|------|-----------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-009 |

**Description:**

**Timing diagram — optocoupler / STO input-path dark-pulse diagnostic.**

```mermaid
sequenceDiagram
    autonumber
    participant SM as Diagnostic engine
    participant HW as Opto path
    participant FB as STOx_TEST_FB
    SM->>HW: assert dark pulse (≈200 µs)
    Note over SM,FB: Tsettle — no sampling
    SM->>FB: sample inside Tsample window
    FB-->>SM: expected response level
    SM->>HW: release pulse
    Note over SM,FB: Treturn — feedback must return to baseline
    SM->>SM: PASS only if response AND return both valid
```

| Rule | Value / requirement |
|------|---------------------|
| Time correlation | A response is valid **only** inside the settling + sampling window; the feedback must **return to baseline** afterwards |
| Test pulse width | ≈ **200 µs** candidate; hard limit **≤ 10 ms**; buffer-test pulses narrower than the IGBT minimum dead time |
| Real-demand filter | **≥ 10 ms** demand-direction level = real STO demand, unconditionally |
| Path independence | The real-demand path is **independent of the test-window logic** |
| Collision rule | A qualified demand inside a test window is processed as a demand; the running test is **aborted and marked invalid — not FAIL** |

**Two independent non-interference arguments, both recorded:**

1. **Firmware:** two orders of magnitude between the 200 µs pulse and the 10 ms filter — a test pulse
   can never be qualified as a demand.
2. **Hardware (structural):** the `STO*_EN` network is a low-pass whose time constant is orders of
   magnitude longer than the pulse, so the excursion a 200 µs pulse produces at `OE1` stays far below
   the confirmed `OE` effective level of **2 V**. This satisfies the `SRS-HW-DIAG-001(b)` /
   `SYS-SC-006` rule that the pulse width be below 10 % of the `STO1/2_EN` filter time constant.

**The firmware limit shall not be relaxed on the strength of the hardware argument.** The numeric
attenuation and its tolerance sensitivity live in the hardware analysis evidence and are not restated
here.

---

### 3.3 Enable chain — A/B consistency diagnosis

| Req. No. | STO-SC_FW-011 | Name | Channel Consistency Diagnosis |
|----------|---------------|------|--------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-002 |

**Description:** The enable chain (`STO1_EN` / `STO2_EN`) is **not directly observable**
(`STO-SC_FW-012`). Its `stuck-allow` failure mode is covered **indirectly** by comparing the two
channel observations against the confirmed polarity truth table:

**Definition of the two terms used below — binding for every document in this set.** The observation
`STO*_TEST_FB` is evaluated in the **demand direction**, never in electrical levels:

| Term | Meaning | Never write instead |
|------|---------|---------------------|
| **active** | The channel observation is in the **STO-demanded** direction — that channel is asking for torque removal | «high», «low», «1», «0» |
| **inactive** | The channel observation is in the **permit** direction — that channel is not demanding | «high», «low», «1», «0» |

| `STO1_TEST_FB` | `STO2_TEST_FB` | Interpretation |
|---|---|---|
| inactive | inactive | Normal operation, **no demand** |
| active | active | **Valid STO demand** — both channels agree |
| active | inactive | **Discrepancy** — start `Tmismatch_max` timer |
| inactive | active | **Discrepancy** — start `Tmismatch_max` timer |

**Timing diagram — dual-channel consistency diagnostic.**

```mermaid
sequenceDiagram
    autonumber
    participant A as Channel A observation
    participant B as Channel B observation
    participant SM as Safety-MCU consistency monitor
    A-->>SM: sample active / inactive every tick
    B-->>SM: sample active / inactive every tick
    alt observations agree
        SM->>SM: reset mismatch timer
    else one channel active and the other inactive
        SM->>SM: start or continue Tmismatch_max timer
        SM->>SM: qualify input filtering and skew allowance
        SM->>SM: latch CONSIST_FAULT if timer > Tmismatch_max
    end
```

> **Polarity — confirmed (H-1 closed by decision, 2026-08-05).** `SYS-SC-006` is authoritative: the
> buffer forwards PWM **only while both `STO1_EN` and `STO2_EN` are logic low**. Therefore
> `STO*_EN` **low = permit**, `STO*_EN` **high = inhibit**, and `OE1` / `OE2` are **active-low**
> enables. This is consistent with the additive-inhibit direction — `R68 ∥ R431` pull `STM_EN_1/2`
> **high = inhibit** whenever the MCU is not driving (`STO-SC_FW-020`).
>
> The table above is written in **demand direction** because `STO*_TEST_FB` reaches the MCU through
> the opto and level-shift stages. The **electrical level at each MCU pin that corresponds to
> «active»** is a distinct fact from the `STO*_EN` polarity resolved by H-1: it is set by `IC13` and
> the tap point, not by `SYS-SC-006`. It is therefore a **configuration-dataset item**
> (`STO-SC_FW-029`), read back and compared at startup, and it is carried as open item **H-12** until
> confirmed against [S1].
>
> **No document in this set shall paraphrase this table in electrical terms.** In particular, a
> sentence of the form «simultaneous low levels on both channels are a valid STO demand» is
> **prohibited**: it silently binds the interpretation to an electrical convention that H-1 does not
> establish, and it was the source of finding `FSA-STO-001`. Where the demand direction must be
> named, use **active** / **inactive** exactly as defined above.
>
> **Residual hardware action:** the sentence in `SRS-HW-S-019` reading "`STO1_EN` low or high-Z →
> buffer tristated" contradicts the convention above and shall be corrected on the hardware side
> (§9 H-1).

| Parameter | Value |
|-----------|-------|
| `Tmismatch_max` | **1 s** — the fixed window of `SRS-HW-DIAG-002`. `Tskew,hw,max` is **not established**, by decision (§9 S-5); the inequality `Tskew,hw,max < Tmismatch_max` is therefore a **V&V acceptance criterion**, not a design input |
| Reaction on expiry | Latch `SAFF`, additive inhibit within `Treact,fw ≤ 10 ms`, block re-enable, report to RZ/T2M |
| Value used in [D1] | The **total** `Tmismatch_max + Treact,fw` |

**Additional detection:** abnormally frequent toggling of a feedback signal (chattering / oscillating
input) beyond the bounded event rate of `STO-SC_FW-028` is itself a confirmed fault → `SAFF`
(`SRS-HW` Run-Mode section).

---

### 3.4 Observability constraint

| Req. No. | STO-SC_FW-012 | Name | Observability Constraint — No `OE1` Readback |
|----------|---------------|------|-----------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-019 |

**Description:** Two Rev A60 facts bound everything this concept may claim:

**(a) No `OE1` readback exists.** `IC24` has **no pin** on `STO1_EN`, `STO2_EN`, `SF_MCU1_EN` or
`SF_MCU2_EN`, and the feedback taps sit **upstream** of the `STO*_EN` RC network. Every diagnostic in
this document is written against the signals of `STO-SC_FW-013` and against them only. **No diagnostic
may be written or credited as if `OE1` were read back**, and no EDM function exists.

**(b) `OE2` is not owned by the firmware alone.** The OR gate's second input is `SF_MCU*_1` from
`CN11`, and the external Safety PCBA can clamp `STM_EN_1/2` through `Q6`/`Q7`. This does not affect
the `OE1` hardware path, but the additive inhibit is **not a guaranteed-available mechanism**.

---

### 3.5 Safety-MCU signal allocation

| Req. No. | STO-SC_FW-013 | Name | Safety-MCU Signal Allocation (32 pins) |
|----------|---------------|------|-----------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-015…S-021 |

**Description:** All 32 pins of `IC24` are accounted for. The map is taken from the
`TME85332_A60_01` netlist and cross-checked against the schematic sheets. It is a **configuration
item** under `STO-SC_FW-029`.

| Function | Net | Pin # | MCU pin | Resource | Notes |
|---|---|---|---|---|---|
| Ch A test stimulus | `STM_STO1_TEST` → `Q1` → `STO1_TEST` | 19 | `PA9` | GPIO out | Loop 1 only |
| Ch B test stimulus | `STM_STO2_TEST` → `Q2` → `STO2_TEST` | 21 | `PA10` | GPIO out | Loop 2 only; independent of loop 1 |
| Ch A observation | `STO1_TEST_FB` | 22 | `PA11` | GPIO in / EXTI | Via shared `IC13` (`P5M_STO`); upstream of the RC — **not** an `OE1` readback |
| Ch B observation | `STO2_TEST_FB` | 23 | `PA12` | GPIO in / EXTI | Via shared `IC13` (`P5M_STO`); upstream of the RC — **not** an `OE1` readback |
| Additive inhibit A | `STM_EN_1` → `IC17` OR → `SF_MCU1_EN` → `IC10.OE2` | 30 | `PB6` | **`TIM1_CH3`** | Additive inhibit only; OR 2nd input `SF_MCU1_1` (`CN11`); clamped by `Q6`; pulled to inhibit by `R68 ∥ R431` |
| Additive inhibit B | `STM_EN_2` → `IC19` OR → `SF_MCU2_EN` → `IC11.OE2` | 31 | `PB7` | **`TIM1_CH4`** | Additive inhibit only; OR 2nd input `SF_MCU2_1` (`CN11`); clamped by `Q7` |
| Arbitration input A | `GPI01_FS` | 32 | `PB8` | **GPIO in only** | Shared with `CN11` and `Q6` base — never driven |
| Arbitration input B | `GPI02_FS` | 1 | `PB9` | **GPIO in only** | Shared with `CN11` and `Q7` base — never driven |
| 5 V_STO digital monitor | `P5M_STO_DET` (`IC55`) | 28 | `PB4` | GPIO in / EXTI | Normal high, abnormal low |
| 5 V digital monitor | `P5M_DET` (`IC52`) | 29 | `PB5` | GPIO in / EXTI | Normal high, abnormal low |
| 5 V_STO range monitor | `P5M_STO_DET2` (`R115`/`R116`) | 15 | `PB0` | ADC | ≈ 1.49 V nominal — effective |
| 3.3 V range monitor | `P3.3M_DET2` (`R414`/`R415`) | 16 | `PB1` | ADC | Ratiometric ⇒ constant mid-scale; used **with** `VREFINT` |
| 5 V range monitor | `P5M_DET2` (`R416`/`R417`) | 17 | `PB2` | ADC | ≈ 1.49 V nominal — effective |
| Buffer test A | `STM_BUF_TEST_1` / `STM_BUF_TEST_FB_1` | 10 / 7 | `PA3` / `PA0` | GPIO out / in | Online periodic + demand-time verification |
| Buffer test B | `STM_BUF_TEST_2` / `STM_BUF_TEST_FB_2` | 14 / 12 | `PA7` / `PA5` | GPIO out / in | Online periodic + demand-time verification |
| RZ/T2M report link | `SPI_RSPCK0_FS` / `SPI_MOSI0_FS` / `SPI_MISO0_FS` / `SPI_SSL01_STM` | 8 / 9 / 13 / 11 | `PA1` / `PA2` / `PA6` / `PA4` | **SPI1 slave** | Display/log only — **non-safety**; master-polled |
| Debug | `STM_SWDIO` / `STM_SWCLK` | 24 / 25 | `PA13` / `PA14` | SWD | Locked in production |
| Reset | `FUSA_RST` domain | 6 | `PF2-NRST` | reset | Shared with the RZ/T2M via `IC2`; also reachable from `CN11.6` |
| Clock | `OSC2A` 48 MHz crystal | 2 / 3 | `PC14` / `PC15` | HSE | `SYSCLK = HSE 48 MHz`, CSS enabled |
| Supply | `P3.3M` / `0VM` | 4 / 5 | `VDD/VDDA` / `VSS/VSSA` | — | `VREF+` **is** `P3.3M` — the reason `P3.3M_DET2` alone is blind |
| Unused (no connection) | — | 18, 20, 26, 27 | `PA8`, `PC6`, `PA15`, `PB3` | — | Reserved, driven by nothing |

> **Pad and remap note.** `PA9`, `PA10`, `PA11`, `PA12` are **four separate pads**. Pins 22 and 23
> appear in the datasheet as `PA11[PA9]` / `PA12[PA10]` only because the `SYSCFG` remap can move the
> `PA9`/`PA10` I/O onto them. This design uses the **default, un-remapped** configuration
> (`STO-SC_FW-018`).

> **Pin-assignment conflict — firmware position confirmed.** [H2] `SYS-SC-015` states
> `STM_EN_1(PB5) / STM_EN_2(PB6)`. The netlist gives `PB5` = `P5M_DET`, `PB6` = `STM_EN_1`,
> `PB7` = `STM_EN_2`. **This document follows the netlist.** The hardware document shall be corrected,
> or the netlist re-confirmed, before the hardware and firmware baselines are frozen together
> (§9 H-6).

---

### 3.6 Output buffer stage and buffer diagnosis

| Req. No. | STO-SC_FW-014 | Name | Output Buffer Stage and Buffer Diagnosis |
|----------|---------------|------|-------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-007, DIAG-011; STO-SRS_FW-S-002 |

**Description:** The final shutoff element is a pair of independent octal buffers `IC10` / `IC11`,
**`SN74LV541ATPWR`** — confirmed 2026-08-05 (§9 H-7); the earlier `74HCT541` reference is superseded.
Each has two output-enable inputs, both **active-low**:

| Input | Driven by | Credit |
|-------|-----------|--------|
| `OE1` | `STO1_EN` / `STO2_EN` — hardware STO path | **Credited actuation** |
| `OE2` | `SF_MCU1_EN` / `SF_MCU2_EN` = OR(`STM_EN_*`, `SF_MCU*_1` from `CN11`) | **Additive inhibit only** |

Outputs carry pull-up resistors so that on supply loss the buffer outputs go to a defined
high-impedance / high state (`SYS-SC-016`), and 10 kΩ pull-downs on the buffer output nets give a
defined level while the package is in high impedance.

**Firmware diagnosis has two parts, both required:**

1. **Periodic buffer test** — `STM_BUF_TEST_*` stimulus and `STM_BUF_TEST_FB_*` return, executed at
   every motor enable/disable cycle, at least once per day for continuously running drives, and
   online inside the DTI, always inside a validated non-interrupting window.
2. **Demand-time verification** — whenever STO is active, verify the **absence of PWM activity at the
   buffer output side**, so a stuck-enabled output-enable fault is detected **at every demand**.

**Timing diagram — buffer diagnostic.**

```mermaid
sequenceDiagram
    autonumber
    participant SM as Safety-MCU buffer test
    participant WIN as Non-interrupting test window
    participant BUF as Output-buffer package
    participant FB as Buffer-test return
    SM->>WIN: request validated window
    alt window available
        SM->>BUF: apply test pulse shorter than torque-disturbance limit
        SM->>FB: sample expected echo after settling time
        FB-->>SM: echo present / absent
        SM->>BUF: release pulse
        SM->>SM: PASS only if echo and return-to-baseline are valid
    else window unavailable
        SM->>SM: defer and count skipped-no-window execution
    end
    SM->>SM: latch BUF_FAULT if mismatch or stale-execution bound is exceeded
```

> **The demand-time verification window `T_verify,demand` — the one place where Class A legitimately
> constrains Class B.** The verification is started by the **qualified demand**, but the hardware it
> observes is permitted to take up to `T_STO_resp,max` to reach the observed state. The window is
> therefore bounded from **below**, not from above:
>
> `T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`
>
> with `T_STO_resp,max` = the **declared** 100 ms (`STO-SC_FW-024`), `T_skew,obs` the observation-path
> delay through `IC13` and the input filter, and `T_sample` one confirmation window. **Design value:
> `T_verify,demand` = 150 ms**, subject to confirmation of `T_skew,obs`.
>
> **Why this is not optional.** If `T_verify,demand` were set shorter than `T_STO_resp,max`, every
> legitimate STO demand on a perfectly healthy drive would be reported as `BUF_FAULT` — a systematic
> false-positive that would be discovered only in the field. This dependency is an **explicit,
> single, documented exception** to the class-separation rule of `STO-SC_FW-038`; it transfers **no
> credit** in either direction and is recorded there as such.
>
> **What the window does not do.** Exceeding `T_verify,demand` does **not** mean torque is still
> present — it means the observation did not confirm removal. The reaction is the normal diagnostic
> reaction of `STO-SC_FW-019` (latch, additive inhibit, block re-enable), governed by `Treact,fw` and
> subject to `STO-SC_FW-040`.

> **Substitution argument — how "no PWM at the buffer output" is actually observed.** No Safety-MCU
> pin reads `OE1` or the buffer output nets. The observation is made through the buffer-test return:
> the test bit shares the **same output-enable** as the six PWM bits of the same package, so driving
> the test input active while reading the return **inactive** proves the package is in high impedance,
> and the 10 kΩ pull-downs guarantee a defined level while it is.
> **Per-bit stuck-active failures are not covered by this observation** — they are covered by the
> second series buffer in the hardware architecture. This argument shall be demonstrated by fault
> injection (forcing `OE1`/`OE2` enabled under an STO demand) and shall **never** be paraphrased as
> "the firmware reads the buffer output".

---

### 3.7 Supply monitoring

#### 3.7.1 The two 5 V rails — diverse observation

| Req. No. | STO-SC_FW-015 | Name | 5 V Rail Monitoring (Channel A / Channel B) |
|----------|---------------|------|----------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-006, DIAG-010; STO-SRS_FW-S-018 |

**Description:** All rail-monitoring signals connect **exclusively to the Safety-MCU**
(`SRS-HW-DIAG-005`) — the RZ/T2M has no rail-monitoring input and therefore contributes no coverage.

| Rail | Digital detector | Analog range monitor | Diversity |
|------|------------------|----------------------|-----------|
| `P5M_STO` (Ch A, supplies `IC10` and `IC13`) | `P5M_STO_DET` (`IC55`) on `PB4`, EXTI, high priority | `P5M_STO_DET2` on `PB0`, ≈ 1.49 V nominal | Fast edge **+** independent range — two different failure-detection principles |
| `P5M` (Ch B, supplies `IC11`) | `P5M_DET` (`IC52`) on `PB5`, EXTI | `P5M_DET2` on `PB2`, ≈ 1.49 V nominal | Same |

Sampling cycle `T_mon ≤ 20 ms` (`SRS-HW-DIAG-005`), plus a full POST check. The digital and analog
observations of the same rail are **cross-checked for plausibility**; an implausible combination is
itself a confirmed fault.

**Reaction:** latch `SUPPLY_FAULT`, assert the additive inhibit within `Treact,fw ≤ 10 ms`, transmit
the fault to the RZ/T2M for HMI / EtherCAT display only.

**Fail-safe behaviour that the firmware does NOT have to produce** (`SRS-HW-S-019`): loss of `P5M_STO`
tristates `IC10`'s output while channel B holds (HFT = 1); loss of `P5M` is symmetric. The firmware's
role on a rail fault is **detection and annunciation**, not actuation.

---

#### 3.7.2 The `P3.3M` rail — the ratiometric blind spot and its resolution

| Req. No. | STO-SC_FW-016 | Name | `P3.3M` Rail Monitoring — `VREFINT` + Path Plausibility |
|----------|---------------|------|----------------------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-010; STO-SRS_FW-S-018 |

**Description:** `P3.3M` is the Safety-MCU's own supply and has **no digital detector**. The obvious
monitor is blind:

> `VDD/VDDA` — and therefore `VREF+` — **is** `P3.3M`. The divided input `P3.3M / 2`
> (`R414`/`R415` = 10 kΩ/10 kΩ) is **ratiometric**: it reads a constant mid-scale value regardless of
> the rail voltage. On its own it can never reveal a rail deviation.

The monitor is therefore implemented as **two parts that must both pass**:

| Part | Mechanism | What it detects |
|------|-----------|-----------------|
| **(a) Absolute measurement** | Sample the internal reference `VREFINT` and compute `VDDA = P3.3M = V_CAL × VREFINT_CAL / VREFINT_meas`, window-checked with n-out-of-m confirmation | Actual rail deviation |
| **(b) Signal-path plausibility** | `P3.3M_DET2` on `PB1` shall read mid-scale (≈ 0x800) within tolerance | Divider, track and ADC-input faults that would otherwise leave (a) unverifiable |

A confirmed failure of **either** part latches `SUPPLY_FAULT`.

The `IC2` supervisor remains the **hardware** undervoltage backstop and is **not** claimed as a
firmware diagnostic. If the `VREFINT` calibration accuracy proves insufficient for the required
window, a **hardware change request** shall be raised rather than the requirement relaxed.

---

### 3.8 Consolidated diagnostic mapping (input to the FMEDA)

| Req. No. | STO-SC_FW-035 | Name | Consolidated DU → DD Mapping |
|----------|---------------|------|-------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-009, DIAG-001…DIAG-013 |

**Description:** This table is the **concept-level input to the FMEDA [D1]**. It is **not** a
diagnostic-coverage claim: no DC value is asserted here, and none may be asserted before Gate 2 (§9).

| Target block | DU failure mode | Firmware diagnostic | Active in | DTI class | Reaction |
|---|---|---|---|---|---|
| Opto input stage A | Stuck output / CTR loss | Loop 1 dynamic test (`STO-SC_FW-009`) | POST + `READY` + `DRIVE_RUNNING` (online) | Class B, DTI | Latch `OPTO_A_FAULT` |
| Opto input stage B | Stuck output / CTR loss | Loop 2 dynamic test, independent | POST + `READY` + `DRIVE_RUNNING` (online) | Class B, DTI | Latch `OPTO_B_FAULT` |
| STO input wiring | Open circuit / broken wire / loss of 24 V | Inherent (fail-safe input) **+** A/B consistency for single-channel loss | Continuous | Class B, `Tmismatch_max` | Demand (both) or latch `CONSIST_FAULT` (one) |
| Enable chain | `STO*_EN` stuck-allow | A/B consistency (`STO-SC_FW-011`) — **indirect**, `STO*_EN` is not readable | Continuous | Class B, `Tmismatch_max` ≤ 1 s | Latch `CONSIST_FAULT` |
| Output buffer stage | `OE` stuck-enabled / package stuck-active | Online buffer test **+** demand-time no-PWM verification (`STO-SC_FW-014`) | POST + online + **every demand** | Class B, DTI + demand | Latch `BUF_FAULT` |
| Output buffer stage | **Per-bit** output stuck-active | **Not firmware-covered** — covered by the second series buffer in hardware | — | — | Hardware architecture |
| Supply `P5M_STO` / `P5M` | Rail out of range | Digital EXTI **+** independent analog range, cross-checked (`STO-SC_FW-015`) | Continuous, `T_mon ≤ 20 ms` | Class B | Latch `SUPPLY_FAULT` |
| Supply `P3.3M` | Rail out of range | `VREFINT` absolute **+** `P3.3M_DET2` path plausibility (`STO-SC_FW-016`) | Continuous | Class B | Latch `SUPPLY_FAULT` |
| Feedback buffer `IC13` + `P5M_STO` | Shared-element failure | **Indirect only** — both feedback legs implausible, or `P5M_STO` out of range. **HW-FMEDA / DFA cut-set item** | Continuous | Class B (indirect) | Latch `SUPPLY_FAULT` / `CONSIST_FAULT` |
| Safety-MCU | Halt / stuck-pass / timebase drift | Windowed IWDG + token-conditional refresh + timebase cross-measurement (`STO-SC_FW-027`, `STO-SC_FW-028`) | Continuous | Stated watchdog max detection time | Reset via safe defaults |
| Safety-MCU | SRAM parity error / CPU lockup / CSS trip | **No MCU-internal hardware credit.** Handled as loss of liveness: IWDG expiry → reset → credited pins revert to inputs → **external** pull-ups hold the inhibit level (`STO-SC_FW-028`) | Continuous | Stated watchdog max detection time | Safe defaults on restart; fault latched |
| Safety-MCU | Corrupted GPIO configuration of a credited pin | **Software readback** of the pin configuration registers against the CRC-protected golden image (`STO-SC_FW-029`, HC8) | POST + periodic | Class B, DTI | Latch `CONFIG_FAULT` |
| Safety-MCU | Corrupted configuration / option bytes | Config CRC + option-byte readback + pin-mode readback (`STO-SC_FW-029`) | POST + periodic | POST | Refuse `READY` |
| Safety-MCU | **Held in reset, unpowered or absent** — e.g. a stuck reset asserted from the shared `IC2` domain or from `CN11.6`, or loss of `P3.3M` | **Not firmware-detectable — no credit.** The diagnostic layer cannot diagnose its own absence. Covered only by an out-of-boundary presence check (`STO-SC_FW-041`), which does not yet exist | — | — | **None.** All firmware DC is silently lost while the condition persists |
| Safety-MCU | Diagnostic executes but is repeatedly **aborted, deferred or skipped** (test-window collision, permanent demand, unavailable non-interrupting window) | Execution-assurance counters and «time since last successful execution» per diagnostic (`STO-SC_FW-042`) | Continuous | Class B, per-diagnostic bound | Latch `DIAG_STALE_FAULT` |

> **Two conditions attach to every DD row above.** They are stated here because [D1] cannot book a
> DU → DD transition without them:
>
> 1. **A detected fault must lead somewhere.** Classifying a fault as DD presumes that detection
>    produces either entry to the safe state or a bounded repair. At present the torque-off that
>    follows a firmware detection has **no credited carrier** (`STO-SC_FW-040`, §9 H-9). Until a
>    carrier is nominated, [D1] shall either (a) retain a fault-accumulation term for these rows, or
>    (b) credit them only for **annunciation and blocked re-enable**, which is what
>    `STO-SC_FW-003` actually credits.
> 2. **A diagnostic must actually run.** A DD claim presumes execution within the stated interval;
>    `STO-SC_FW-042` is what makes that presumption checkable.

**Overall coverage argument (structure only, no value).** The claimed DC of the STO subsystem is the
weighted combination of the rows above, evaluated in [D1]. Three rows deliberately carry **no**
firmware credit: per-bit buffer stuck-active (hardware second buffer), the `IC13` / `P5M_STO`
cut-set (DFA), and the TIM1 break path of `STO-SC_FW-005` HC5. Removing those from the claim
is what makes the remaining claim defensible.

---

## 4. Software Design

### 4.1 Diagnostic state machine

| Req. No. | STO-SC_FW-037 | Name | Diagnostic State Machine |
|----------|---------------|------|---------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-002, S-007, S-026, DIAG-003 |

**Description:**

```mermaid
stateDiagram-v2
    [*] --> POWER_ON_INIT
    POWER_ON_INIT --> STARTUP_SELF_TEST : controlled reset cause · outputs safe · MCU self-diag pass
    POWER_ON_INIT --> DIAGNOSTIC_FAULT : uncontrolled reset · restored latched fault · restart limit
    STARTUP_SELF_TEST --> READY : all POST steps pass (≤ 500 ms total)
    STARTUP_SELF_TEST --> STO_ACTIVE : STO demand present at power-up · permit-baseline steps deferred
    STARTUP_SELF_TEST --> DIAGNOSTIC_FAULT : executed startup test fails · or Tdefer,max expires
    READY --> DRIVE_RUNNING : external authorization + no fault
    READY --> STO_ACTIVE : STO demand (10 ms qualified)
    READY --> DIAGNOSTIC_FAULT : online diagnostic fault
    DRIVE_RUNNING --> STO_ACTIVE : STO demand (10 ms qualified)
    DRIVE_RUNNING --> DIAGNOSTIC_FAULT : consistency / supply / watchdog fault · mismatch > Tmismatch_max
    STO_ACTIVE --> STARTUP_SELF_TEST : demand released while deferred POST steps are outstanding
    STO_ACTIVE --> READY : controlled re-enable + diagnostics pass
    STO_ACTIVE --> DIAGNOSTIC_FAULT : channel fails to reach safe state in timeout · PWM still active at buffer
    DIAGNOSTIC_FAULT --> POWER_ON_INIT : controlled reset + authorization + safe preconditions
```

| State | PWM permission | Cyclic action |
|-------|----------------|---------------|
| `POWER_ON_INIT` | Disabled | Safe defaults **first**; read + clear reset cause; init IO / ADC / IWDG / CRC; option-byte and pin-mode readback; MCU self-diagnostics; baseline sample |
| `STARTUP_SELF_TEST` | Disabled | Both independent test loops; supply check incl. `VREFINT`; buffer test — all within **≤ 500 ms**. Steps that require a **permit baseline** are **deferred** if an STO demand is already present (see below) |
| `READY` | Drive-state gated | **Online**: test loops, A/B consistency, supply monitors, buffer-test window, watchdog service |
| `DRIVE_RUNNING` | Enabled if all enables permit | **Online**: 200 µs-class test loops, consistency, supply, buffer test in validated window |
| `STO_ACTIVE` | Disabled | Confirm both channels reach the demanded state within `T_verify,demand`; **verify no PWM at the buffer output**; run the demand-compatible diagnostics; hold any deferred POST step pending; non-releasing diagnostics only |
| `DIAGNOSTIC_FAULT` | Disabled (latched) | Hold safe; persist the minimal fault record; publish `FAULT_EVENT` in the SPI register image; block re-enable |

> **Power-up with an STO demand already present is a normal operating case, not a fault.** A machine
> is routinely energised with the guard open, so `STO_A` / `STO_B` are already in the demand state
> when the Safety-MCU starts. In that condition the dark-pulse test loops have **no permit baseline
> to depart from** and cannot produce an observable transition. Treating that as a POST failure would
> latch a fault on a healthy drive at every such start-up — finding `FSA-STO-005`.
>
> | Rule | Requirement |
> |------|-------------|
> | Classification of POST steps | Every POST step is classified in the configuration dataset as **demand-independent** (admission gate, supply, `VREFINT`, buffer-package high-Z, A/B agreement) or **permit-baseline-dependent** (the two dark-pulse test loops) |
> | Behaviour under a demand present at power-up | Demand-independent steps **execute and must pass**. Permit-baseline-dependent steps are marked **DEFERRED — not executed, not failed** |
> | Consequence | `READY` is **refused** while any step is DEFERRED. The drive **cannot be enabled**; the state entered is `STO_ACTIVE`, which is the safe state anyway |
> | Completion | When the demand is released, the deferred steps run **before** `READY` is granted |
> | Bounded deferral | A deferred step outstanding for longer than **`Tdefer,max`** of accumulated permit time is a **confirmed fault** (`STO-SC_FW-042`), preventing a demand pattern from hiding an untested channel indefinitely |
> | Annunciation | The DEFERRED condition is published in the report register image so that the state is visible, never silent |

> **Output semantics.** The credited output default is **`SAFETY_INHIBIT` active** (fail-to-inhibit).
> Any diagnostic-OK indication means **diagnostic status only — it is not a drive enable**. Drive
> enable is authorized elsewhere. **Clearing the diagnostic latch shall not by itself produce an
> operation permission.** `READY → DRIVE_RUNNING` requires an external authorization request whose
> loss / stuck / duplicate is rejected. `STO_ACTIVE → READY` requires two-channel recovery within
> timeout, a fresh reset **edge** (held-high invalid), and separation of *fault reset* from
> *STO restart*.

> **The authorization request arrives on a non-safety channel — what that is allowed to mean.** The
> only external interfaces of `IC24` are the **non-safety** SPI-slave link (`STO-SC_FW-032`) and the
> read-only arbitration inputs. The external authorization for `READY → DRIVE_RUNNING` and for fault
> reset therefore arrives over a channel with **no safety credit**, which is acceptable **only**
> because of the following structural properties. They are design constraints, not observations:
>
> | # | Property | Why it bounds the consequence |
> |---|----------|-------------------------------|
> | 1 | An authorization can only ever **release** an interlock; it can never assert one | A corrupted or spurious command cannot create a hazard that the hardware STO path would otherwise have prevented — `OE1` is untouched |
> | 2 | The authorization is **necessary but not sufficient** | `DRIVE_RUNNING` additionally requires: no latched fault, all POST steps executed and passed, no deferred step, and the demand released. A command alone changes nothing |
> | 3 | Only a fresh **edge** is accepted | A stuck-asserted request, a replayed frame or a held level is rejected |
> | 4 | Key + safe preconditions + sequence / CRC check | Reduces the probability that bus corruption is interpreted as a valid request; counted for maintenance |
> | 5 | Torque still requires the **hardware** permit | The RZ/T2M cannot produce torque by talking to `IC24`; it must also stop demanding STO, which is a hard-wired input it does not drive |
>
> **What is deliberately not claimed:** no residual-error-rate budget, no black/white-channel argument
> and no safety-communication credit is claimed for this path (`STO-SC_FW-032`). The argument above is
> a **consequence-bounding** argument, not an integrity argument, and it shall be verified by the
> negative tests of [D2] (spurious authorization, replayed authorization, authorization while a fault
> is latched, authorization while a POST step is deferred).

---

### 4.2 Software architecture and partitioning

| Req. No. | STO-SC_FW-036 | Name | Software Architecture — Three Layers, Four Flows |
|----------|---------------|------|----------------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-001, FFI-001, FFI-002 |

**Description:** The architecture is a three-layer functional block diagram whose layering **mirrors
the safety credit**.

| Layer | Role | Safety position |
|-------|------|-----------------|
| **Layer 1 (top)** — STO diagnostic hardware | The **diagnosed object** | The credited actuation (`OE1` chain) is here; firmware only observes and additively inhibits |
| **Layer 2 (middle)** — STO Safety-MCU | The **diagnoser** | Credited for **diagnostic coverage only**, SC 2; never in the torque-removal path |
| **Layer 3 (bottom)** — RZ/T2M main controller | The **observer** | **Outside the STO boundary**; non-safety, not credited |

```mermaid
flowchart TB
    subgraph L1["Layer 1 — STO diagnostic hardware · diagnosed objects · credited actuation (OE1)"]
        direction LR
        SUP["Supply monitors<br/>_DET digital + _DET2 range"]
        OPTO["Opto input stage<br/>test loops A / B"]
        ENA["Enable chain<br/>STO1_EN / STO2_EN"]
        BUF["Output buffer stage<br/>OE1 STO · OE2 additive"]
        BUFT["Buffer-test path<br/>stimulus + return"]
        SUP -. "powers A/B paths" .-> OPTO
        OPTO --> ENA --> BUF
        BUFT -. "diagnoses" .-> BUF
    end

    subgraph L2["Layer 2 — STO Safety-MCU · credited DC firmware · SC 2"]
        direction LR
        GATE["Admission gate<br/>config CRC · option bytes<br/>reset cause"]
        ACQ["Acquisition<br/>per-input filtering /<br/>debouncing"]
        ENG["Diagnostic engines A/B<br/>consistency · supply<br/>independent state"]
        TOK["Completion<br/>token set<br/>(sole evidence path)"]
        SM["Diagnostic<br/>state machine"]
        LATCH["Fault latch<br/>(not self-clearing)"]
        OUT["Output driver<br/>safe defaults first"]
        WDG["Windowed IWDG (LSI)<br/>token-fed refresh<br/>+ timebase cross-check"]
        GATE --> SM
        ACQ --> ENG --> TOK --> SM --> LATCH --> OUT
        TOK --> WDG
        WDG -. "reset re-enters via<br/>safe defaults" .-> OUT
    end

    subgraph L3["Layer 3 — RZ/T2M main controller · outside the STO boundary · non-safety"]
        direction LR
        DISP["STO status display<br/>and fault history log"]
        TCFG["Treact,cfg / delay-time<br/>config item<br/>(commissioning, read-only)"]
    end

    L1 == "F1 · sense and feedback<br/>(credited DC inputs)" ==> L2
    L2 -- "F2 · additive inhibit only<br/>STM_EN_1 / STM_EN_2 → OE2<br/>(NOT the credited actuation)" --> L1
    L2 -- "F3 · status report<br/>(non-safety, not credited)" --> L3
    L3 -. "F4 · Treact,cfg as controlled<br/>configuration item" .-> L2

    L1 ~~~ L2
    L2 ~~~ L3

    classDef hw fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    classDef ns fill:#f4f6f8,stroke:#8a97a5,color:#333;
    class SUP,OPTO,ENA,BUF,BUFT hw;
    class GATE,ACQ,ENG,TOK,SM,LATCH,OUT,WDG sw;
    class DISP,TCFG ns;
```

> **Diagram maintenance note.** The inter-layer edges attach to the **subgraph IDs**, never to inner
> nodes, so the in-layer left-to-right direction is honoured; the invisible ranking links
> `L1 ~~~ L2 ~~~ L3` pin the top-to-bottom layer order against the upward flows F2/F4. Both are
> load-bearing; do not remove them.

**The four flows — the complete inter-layer interface:**

| Flow | Direction | Content | Credit |
|------|-----------|---------|--------|
| **F1** | L1 → L2 | Channel observation (`STO1_TEST_FB` / `STO2_TEST_FB` — carries **both** test response and real demand), buffer-test return, supply monitors, arbitration state (read-only) | **Credited DC input** |
| **F2** | L2 → L1 | `STM_EN_1/2` → OR → `OE2` — the **only** physical credited outputs | **Additive inhibit only**; not required and not credited for reaching the safe state; held at the inhibit level by the external pull-ups whenever the MCU is not driving |
| **F3** | L2 → L3 | Diagnostic status, fault events, fault history, maintenance counters — **read out by the RZ/T2M master over SPI** | **Non-safety**; no liveness or DC credit |
| **F4** | L3 → L2 | **`Treact,cfg`** — the commissioning-time delay-time value. **Renamed** from `Treact` to remove the collision with the fixed requirement `Treact,fw ≤ 10 ms`, which is **not** configurable (finding `FSA-STO-007`) | **Commissioning-time configuration item**, read-only, CRC-protected, range-checked against `0 < Treact,cfg ≤ Treact,fw`; missing/invalid/out-of-range → safe state + refuse `READY` |

**Layer-2 internal blocks.** Two structural rules constitute the stuck-pass defence: **(1)** nothing
reaches the state machine or the watchdog except through the **completion-token set** — a plain
boolean "PASS" is not an accepted interface; **(2)** the watchdog is fed by **tokens**, not by the
state machine, so a state machine stuck in a "healthy" loop cannot keep the watchdog alive.

| Block | Responsibility |
|-------|----------------|
| **Admission gate** | Startup integrity before `READY`: config CRC, option-byte readback, MCU self-diagnostics, reset-cause qualification |
| **Acquisition** | Sample all F1 inputs at the 62.5 µs base period; apply **per-input** filtering / debouncing (window, min-pulse, edge vs level) — never a single uniform debounce |
| **Diagnostic engines A/B** | Two independent test-loop engines with diverse timing and fully separate state, counters and result storage; A/B consistency; supply cross-plausibility |
| **Completion token set** | Per-module, time-bounded evidence (sequence + inverted copy + timestamp); the **sole** path to state machine and watchdog |
| **Diagnostic state machine** | §4.1 states and transitions; holds decisions, never raw evidence |
| **Fault latch** | Latches confirmed faults; not clearable by software alone; **direct edge to the output driver**, so the safe state does not depend on the state machine continuing to run |
| **Output driver / safe defaults** | The **only** block driving credited outputs; applies safe defaults on every power-up, reset and watchdog restart before communication, stimulus or state-machine execution; owns the TIM1 forced-output path |
| **Windowed IWDG** | `STO-SC_FW-027`; refresh only on a fresh, complete token set |
| **Status reporting** | SPI-slave register image / CRC-16 / sequence — **non-safety, not credited** |

**Software classification:**

| Layer | Content | Classification |
|-------|---------|----------------|
| Platform / low-level drivers | GPIO, ADC (incl. `VREFINT`), EXTI, TIM1 (break + forced output), IWDG, CRC unit, ADC analog watchdog, SPI1 slave, option-byte and `SYSCFG` access | Supporting; tool/library evidence per SC 2 |
| **Credited diagnostic core** | Admission gate, acquisition, engines A/B, token set, state machine, fault latch, output driver, watchdog strategy | **Credited (SC 2)** |
| Status reporting | SPI-slave register image, CRC/sequence, maintenance counters | **Non-safety** |
| Application policy | Re-enable authorization, drive-state gating | Supporting; must not weaken safe defaults |

---

### 4.3 Scheduler and clock

| Req. No. | STO-SC_FW-017 | Name | Clock, Timebase and Cyclic Scheduler |
|----------|---------------|------|--------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-014, NS-005 |

**Description:**

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| `SYSCLK` | **48 MHz** from the `OSC2A` HSE crystal, **CSS enabled** | Confirmed hardware baseline. The STM32C0 family has no PLL, so 48 MHz comes from the crystal or the internal 48 MHz RC; the crystal is chosen. All WCET results are established at this frequency |
| Base period | **62.5 µs** (16 kHz) | Gives ≥ 16 samples per 1 ms — enough for n-out-of-m confirmation even at the tightest DTI |
| Per-tick budget | **3000 CPU cycles**; credited cyclic task incl. ISR preemption **≤ 60 %** (≤ 1800 cycles) | Headroom for jitter, Flash wait states and worst-case interrupt nesting. **Verified by measurement on target, never by estimate** |
| Fault confirmation | **n-out-of-m** over consecutive 62.5 µs samples; candidate **12-of-16 within a 1 ms window** | A disturbance shorter than the confirmation window cannot latch a false fault; a real fault confirms within ≤ 1 ms — needed in the servo EMC environment |
| Watchdog clock | **LSI**, independent | Keeps counting if `SYSCLK` stops |
| Diverse reference | **HSI** | CSS fallback and reference for the LSI timebase cross-measurement |

The per-module WCET breakdown behind the tick budget is maintained in the implementation and V&V
artifacts, not in this concept.

> **The budget is an allocation, not a demonstration.** 1800 cycles per 62.5 µs tick on a Cortex-M0+
> with Flash wait states, and the whole credited core inside **16 KB Flash / 12 KB SRAM**, are
> **asserted here and not yet demonstrated**. The workload allocated to that budget — acquisition and
> per-input filtering of the F1 set, two diagnostic engines, A/B consistency, ADC and `VREFINT`
> handling, token management, background image CRC, periodic GPIO-configuration readback, watchdog
> service and the reporting layer — is not obviously small relative to it. Resource feasibility is
> therefore carried as open item **S-6** and is an entry condition of Gate 3. If the budget cannot be
> met, the response is **not** to reduce the diagnostic set silently: it is to reduce the claimed DC
> in [D1], to raise the base period with a corresponding DTI change, or to raise a hardware change
> request — in that order of preference, each with an impact analysis.

---

### 4.4 Power-on self-test sequence

| Req. No. | STO-SC_FW-022 | Name | POST Sequence |
|----------|---------------|------|---------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-003, DIAG-004, DIAG-005, DIAG-006, DIAG-007 |

**Description:** Total budget **≤ 500 ms** from power application to the `READY` decision
(`SRS-HW-DIAG-001(a)`). Outputs are safe for the **whole** window. Any step failing → latch, refuse
`READY`.

```mermaid
flowchart LR
    P0["0 · Safe defaults<br/>STM_EN_* inhibit<br/>PWM permission DISABLED"] --> P1["1 · Reset cause<br/>read + clear<br/>qualify"]
    P1 --> P2["2 · MCU self-diagnostics<br/>CPU · RAM · CRC unit"]
    P2 --> P3["3 · Config dataset CRC"]
    P3 --> P4["4 · Option bytes readback<br/>IWDG_SW · nBOOT_SEL · RDP<br/>BOR · SRAM parity"]
    P4 --> P5["5 · Pin-mode readback<br/>SYSCFG remap · GPI0x_FS input-only"]
    P5 --> P6["6 · Supply check<br/>_DET + _DET2 + VREFINT"]
    P6 --> P7["7 · Test loop A"]
    P7 --> P8["8 · Test loop B"]
    P8 --> P9["9 · Buffer test A / B"]
    P9 --> P10{"all pass?"}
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
configuration on the intended device before any stimulus is applied to the hardware.

**Steps 7 and 8 are permit-baseline-dependent.** If a qualified STO demand is already present when
POST reaches them, they are marked **DEFERRED** — not executed and **not failed** — the machine
enters `STO_ACTIVE`, and `READY` is refused until they have run against a permit baseline (§4.1).
Steps 0–6 and 9 are demand-independent and must pass regardless. The **≤ 500 ms** budget applies to
the steps actually executed; the deferred steps are governed by `Tdefer,max` instead
(`STO-SC_FW-042`).

---

### 4.5 Runtime diagnostic schedule

| Req. No. | STO-SC_FW-023 | Name | Runtime Diagnostic Schedule |
|----------|---------------|------|------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-001, DIAG-008, DIAG-010, DIAG-011, DIAG-012 |

**Description:** All credited diagnostics run **online** in `READY` and `DRIVE_RUNNING` — not only at
startup (`SRS-HW-S-006`, `SRS-HW-DIAG-001(c)`).

| Slice | Period | Constraint |
|-------|--------|------------|
| Input acquisition + per-input filtering | every **62.5 µs** tick | All F1 inputs |
| A/B consistency evaluation | every tick, with `Tmismatch_max` timer | `Tmismatch_max` ≤ 1 s |
| Supply monitors (`_DET` EXTI events + `_DET2` ADC) | `T_mon ≤ 20 ms` | `SRS-HW-DIAG-005` |
| `P3.3M` two-part check (`VREFINT` + path plausibility) | `T_mon ≤ 20 ms` | Both parts must pass |
| Opto test loop A | scheduled inside the DTI, diverse phase from loop B | pulse ≈ 200 µs |
| Opto test loop B | scheduled inside the DTI, diverse phase from loop A | pulse ≈ 200 µs |
| Buffer test A / B | validated non-interrupting window; every enable/disable cycle; ≥ 1×/day; plus online periodic | pulse < IGBT minimum dead time |
| Demand-time no-PWM verification | on **every** STO demand | within the reaction budget |
| Timebase cross-measurement (LSI vs `SYSCLK`) | every cycle | token withheld on implausibility |
| Configuration / pin-mode re-verification | background, periodic | mismatch = confirmed fault |
| **Execution assurance** — per diagnostic: attempts, aborted, deferred, skipped, time since last **successful** completion | counters every tick; bounds evaluated every cycle | `STO-SC_FW-042`; a bound exceeded is a confirmed fault |
| Watchdog refresh | inside the IWDG window | **only** on a fresh complete token set |

**Scheduling rule:** the two opto test loops are scheduled with **diverse phase** so that a
common-mode disturbance cannot align with both, and no two stimulus-producing slices may occupy the
same tick.

---

### 4.6 Timing analysis — the three classes

**Two independent clocks.** The two quantities most often confused in review are the **STO response
time** `T_STO_resp` and the **diagnostic detection-and-reaction time** `DTI + Treact,fw`. They answer
different questions, start on different events, end on different events, are delivered by different
parts of the product and are consumed by different standards. They are kept in **separate books** and
are never added, subtracted or traded against one another.

| Aspect | Class A — `T_STO_resp` | Class B — `DTI + Treact,fw` |
|--------|------------------------|------------------------------|
| Question answered | *The system is healthy and a safety demand arrives — how long until torque is gone?* | *No demand is present and a dangerous fault occurs inside the STO circuit — how long until it is found and acted on?* |
| Start event | A valid STO demand crosses the guaranteed-off input threshold at `CN5` | The **fault occurs**; no demand is present |
| End event | The last active gate-drive edge is removed at `CN8` — torque physically gone | The fault is **confirmed detected**, the inhibit is asserted and the fault is **latched** — an internal event, **not** torque removal at `CN8` |
| Delivered by | **Hardware only:** opto → enable network → buffer `OE1` → PWM blocked | **Firmware only:** diagnostic schedule → confirmation → reaction |
| Firmware share | **Zero** — D-4 | **All of it** |
| Values | typ **30 ms**, requirement **≤ 100 ms**, **declared 100 ms** | **Not a single number.** `Treact,fw` **≤ 10 ms** applies to every group, but the detection interval ranges from one tick to the 5-year PTI — see the per-group table in §4.6.2 |
| Consumed by | The machine integrator, for stopping performance and safety distances under EN ISO 13855 | IEC 61508: the fault-exposure window that turns λ<sub>DU</sub> into λ<sub>DD</sub> in [D1], and the `≤ PST` comparison |
| Number owned by | `SRS-HW-S-003` | `STO-SC_FW-025` and [D1] |
| Consequence of exceeding it | A demand answered too slowly — an **immediate** hazard | A fault hidden too long — an **accumulated** hazard, expressed as PFH |

```mermaid
flowchart LR
  subgraph A["Class A - demand path, hardware, credited"]
    direction LR
    A1["Valid STO demand at CN5"] --> A2["Opto and enable network"] --> A3["Buffer OE1 disables"] --> A4["Torque gone at CN8"]
  end
  subgraph B["Class B - fault path, firmware, DC only"]
    direction LR
    B1["Dangerous fault occurs"] --> B2["Diagnostic samples and confirms, bounded by DTI"] --> B3["Inhibit asserted and fault latched, bounded by Treact,fw"] --> B4["Stop and torque off, latched"]
  end
```

> **What happens when a fault is present and a demand then arrives.** This is exactly the case the two
> clocks are designed to keep apart. A dangerous fault in one channel does **not** extend the answer to
> the demand: the architecture is 1oo2 with HFT = 1, so the **surviving channel alone** removes torque
> within Class A. The diagnostic time never adds to the demand response. What Class B controls is how
> long the drive is permitted to run **with that fault present** before it is revealed — the exposure
> window that appears in the PFH calculation of [D1], not in the response time quoted to the machine.

> **Where `Treact,fw` actually stops.** `Treact,fw` is measured to the **assertion of the additive
> inhibit and the setting of the fault latch**, both observable inside the Safety-MCU boundary. It is
> **not** measured to torque removal at `CN8`, and this concept makes **no claim** that a diagnostic
> detection removes torque within any diagnostic budget. The physical removal that follows is effected
> by the additive inhibit — a path to `OE2` that is separate from the demand-path enable network —
> where the build variant provides it (§9 H-4), and otherwise by the drive stop commanded through the
> non-safety report to the RZ/T2M. **Neither of those is a credited carrier today** — see
> `STO-SC_FW-040` and §9 H-9. The credited use of the diagnostic timing is therefore **bounded fault
> revelation**, not torque actuation.

> **Four operations that are forbidden.**
>
> 1. **Adding the two.** `T_STO_resp + DTI + Treact,fw` has no meaning and shall never be quoted.
> 2. **Funding one from the other.** The interval between the 30 ms typical and the 100 ms requirement
>    is **not** a reserve that may be spent on a longer DTI; and a short DTI is **not** evidence that
>    the hardware demand path is fast.
> 3. **Deriving PST from the diagnostic budget.** PST is a property of the machine and its process. A
>    PST inferred from our own `DTI + Treact,fw` makes the `≤ PST` comparison circular and worthless
>    (§9 S-4).
> 4. **Reading the shared 100 ms as a relationship.** The Class A requirement and the Class B DTI upper
>    bound coincide numerically by accident.

#### 4.6.1 Class A — safety-function timing (hardware, credited)

| Req. No. | STO-SC_FW-024 | Name | Class A Timing — Hardware STO Response |
|----------|---------------|------|-----------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-005, S-011 |

**Description:** Measurement boundary: from the `CN5` demand crossing the guaranteed-off input
threshold, to removal of the last active gate-drive edge at `CN8`.

| Quantity | Value / status | Evidence owner |
|----------|----------------|----------------|
| System requirement `T_STO_resp,max` | **≤ 100 ms** over full tolerance, supply −10 %…+10 %, 0…+55 °C | `SRS-HW-S-003` |
| **Declared** `T_STO_resp` | **100 ms** — adopted 2026-08-05 (§9 S-2). The requirement limit is declared directly; the machine integrator shall size stopping performance against **100 ms** | This document / [D3] |
| Typical reference `T_STO_resp,typ` | **30 ms** (`SRS-HW-S-003`) — confirmed 2026-08-05 (§9 H-3); the 33 ms hardware-analysis figure is **superseded**. **Never the declared figure** | `SRS-HW-S-003` |
| `OE` effective level | **2 V** — confirmed | Hardware analysis |
| Enable-network effective series capacitance | **5 µF** — confirmed | Hardware analysis |
| Worst-case corner and measured maximum | **Not yet measured** — a verification obligation against the declared 100 ms, not a design input | Worst-case measurement report |
| Measurement method | Scope from `STO_A/B` falling edge to `PWM_xH`/`PWM_xL` inactive; 3 measurements per channel; **worst case recorded** | `SRS-HW-S-003` |

**The firmware contributes nothing to this class.** The declared STO response time is **100 ms**; the
30 ms typical shall not be declared or quoted as the response time.

> **Declaring at the requirement limit means the declared margin is zero.** Adopting 100 ms is
> conservative towards the machine — the integrator sizes safety distances against the worst figure the
> drive can present — but it leaves **no margin between the declared value and the requirement**. The
> consequence is a hard verification criterion rather than comfort: the worst-case measurement must
> come out **≤ 100 ms across the full tolerance corner**, otherwise the declaration is invalid and the
> allocation reopens. **The 30 ms typical is not margin and shall never be presented as margin.**
>
> The time constant implied by the corrected network values and the confirmed 30 ms typical are still
> not reconciled; that is a hardware-side action whose outcome this concept shall not pre-empt.
> **This document states no RC or attenuation figure of its own.**

> **Legacy-figure warning.** `SRS-HW-S-024` proof-test step 1/2 still contains the superseded pass
> criterion "motor torque stops within 10 ms", and the opening sentence of `SRS-HW-S-004` still refers
> to "the 10 ms timing requirement … hardware STO path". Both conflict with the current
> `SRS-HW-S-003` figures (30 ms typ / 100 ms max) and shall be corrected in the hardware documents
> (§9 H-3). The 10 ms figure that **is** current applies to the **diagnostic** inhibit path only
> (Class B, `STO-SC_FW-025`).
>
> **`SRS-HW-S-004` is cited in this concept with three different meanings** — (a) the requirement for
> two independent shutoff measures, (b) the 10 ms **diagnostic** reaction limit, and (c) the legacy
> 10 ms **hardware** path figure above. A downstream reader cannot tell which obligation is being
> traced, and the firmware requirements that cite it inherit that ambiguity. Which clause carries which
> obligation shall be resolved against [S1] and is carried as open item **H-11**. **Until it is
> resolved, no `SRS-HW-S-004` trace in this document may be treated as verified.**

---

#### 4.6.2 Class B — diagnostic timing (firmware, credited for DC only)

| Req. No. | STO-SC_FW-025 | Name | Class B Timing — Diagnostic Budget |
|----------|---------------|------|-------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-006, S-011, DIAG-001, DIAG-002 |

**Description:** The firmware neither actuates nor accelerates torque removal, so its diagnostic
interval is **not** governed by the STO reaction time. It is governed by the conditions under which a
DC credit is admissible in an HFT ≥ 1 / Category 3 architecture: a dangerous fault in one channel must
be revealed **before the next demand** and **before a second independent fault can accumulate**.

| Quantity | Rule | Value / parameter |
|----------|------|-------------------|
| POST duration | Complete before motor enable | **≤ 500 ms** (`SRS-HW-DIAG-001a`) |
| Runtime monitoring cycle | Feedback + supply sampling | **`T_mon` ≤ 20 ms** (`SRS-HW-DIAG-001c`, `DIAG-005`) |
| DTI | Sampling + n-out-of-m confirmation + decision are **all inside** the DTI | configurable **2 ms … 100 ms** |
| `Treact,fw` | Confirmed detection → additive inhibit asserted + fault latched | **≤ 10 ms** (`SRS-HW-S-004`), established by worst-case measurement at 48 MHz |
| `Tmismatch_max` | Channel discrepancy window | **1 s** fixed (`SRS-HW-DIAG-002`); `Tskew,hw,max` not established by decision (§9 S-5) |
| Total for [D1] | **Per diagnostic group** — see the table below. There is **no single** «total» | Used group-by-group in the PFH / DC calculation |
| Process safety time | The drive does **not** fix PST. It **declares** the **longest online** detection-and-reaction time — currently the **discrepancy group, ≈ 1.01 s** (`Tmismatch_max` + `Treact,fw`) | Integrator confirms **longest online group ≤ PST**; **condition of use** in [D3] (§9 S-4) |
| `T_verify,demand` | Demand-time no-PWM verification window, bounded from **below** by `T_STO_resp,max` | **≥ 100 ms + margin**; design value **150 ms** (`STO-SC_FW-014`) |
| `Tdefer,max` | Accumulated permit time a deferred POST step may remain outstanding | Configuration item; exceeding it is a confirmed fault (`STO-SC_FW-042`) |
| Demand-rate adequacy | Fault revealed **before the next demand**, with an order-of-magnitude margin | Mode = **high demand / continuous** (confirmed); the **numerical** maximum demand rate is still required (§9 S-1) |
| Fault-accumulation bound | Detection → **stop and torque off**, latched, no continued operation in a degraded state (§9 S-3) | No MTTR-based accumulation term applies to **detected** faults under this policy |
| PFH consistency | The DTI here **is** the interval used in [D1] | traced in [D1] |
| Latent-fault coverage | DU not covered online → **PTI = 5 years** + safety-manual maintenance | `SRS-HW-S-007` |
| Watchdog liveness | MCU halt / runaway revealed within a **stated maximum detection time** from the IWDG window at worst-case LSI tolerance **in both directions** | `STO-SC_FW-027` |
| Startup window | Outputs safe for the **whole** window; duration stated in [D3] | ≤ 500 ms |

> **The 100 ms coincidence is not a relationship.** The Class B DTI upper bound (100 ms) and the
> Class A response requirement (≤ 100 ms) are numerically identical and **completely unrelated**. The
> DTI lower bound is **2 ms**, not 1 ms, so that the 1 ms confirmation window is not the whole budget.

**Detection and reaction time — per diagnostic group.** A single scalar cannot describe this design:
the credited diagnostics span more than seven orders of magnitude in interval, from one 62.5 µs tick
to the 5-year proof-test interval. Quoting one number would understate the slow groups by a factor of
ten or more, and would mislead the machine integrator in the safety manual (finding `FSA-STO-003`,
`FSA-STO-008`). Each group below carries its **own** interval into [D1].

| # | Diagnostic group | What it reveals | Detection interval | + reaction | **Detection + reaction** |
|---|------------------|-----------------|--------------------|-----------|--------------------------|
| G1 | Input acquisition, per-input filtering, A/B **sampling** | Loss/short of an observation at the MCU pin | 1 tick … `T_mon` ≤ **20 ms** | `Treact,fw` ≤ 10 ms | **≤ 30 ms** |
| G2 | Dark-pulse test loops (channels A and B) | Stuck / open test path, stuck feedback | `DTI` **2…100 ms** | ≤ 10 ms | **≤ 110 ms** at DTI = 100 ms |
| G3 | Supply monitors (`P5M`, `P5M_STO`, `P3.3M` via `VREFINT`) | Rail out of range | `T_mon` ≤ **20 ms** | ≤ 10 ms | **≤ 30 ms** |
| G4 | **A/B discrepancy confirmation** | One channel stuck while the other moves | **`Tmismatch_max` = 1 s** (fixed) | ≤ 10 ms | **≈ 1.01 s** — **the longest online group** |
| G5 | Demand-time no-PWM verification | `OE` stuck-enabled, revealed at a demand | **per demand**, window `T_verify,demand` ≈ 150 ms | ≤ 10 ms | **≤ 160 ms after each demand** |
| G6 | Online buffer test (`STO-SC_FW-014` part 1) | Buffer package stuck-active | **≥ once per 24 h** (window-dependent) | ≤ 10 ms | **≤ 24 h + 10 ms** |
| G7 | Background image CRC, configuration / pin-mode readback | Corrupted code or configuration | background sweep period, stated in [D2] | ≤ 10 ms | **sweep period + 10 ms** |
| G8 | Windowed IWDG | CPU halt / runaway | stated maximum detection time at worst-case LSI tolerance | reset | **stated max detection time** |
| G9 | Execution assurance (`STO-SC_FW-042`) | A diagnostic that is not actually running | per-diagnostic bound | ≤ 10 ms | **bound + 10 ms** |
| G10 | **Not covered online** — DU residue | Latent dangerous faults | **PTI = 5 years** | manual | **PTI**, with PTC ≥ 99 % |

> **How this table is used, and how it is not.**
>
> 1. **[D1] uses it group by group.** λ<sub>DU</sub> → λ<sub>DD</sub> is booked per group with that
>    group's own interval. Averaging the groups, or applying G1's 30 ms to G6's 24 h population, is
>    **prohibited**.
> 2. **The safety manual [D3] quotes the longest online group.** The condition of use offered to the
>    machine integrator is therefore **≈ 1.01 s**, not 110 ms. If a shorter figure is needed for a
>    given application, `Tmismatch_max` must be reduced — which requires `Tskew,hw,max` to be
>    established first (§9 S-5). **The figure shall not be improved by re-labelling.**
> 3. **G10 is not a detection time.** The proof-test interval is not a diagnostic; it is the admission
>    that this population is **not** diagnosed online, and it enters [D1] through the PTI/PTC terms.
> 4. **G6 is interval-bounded, not schedule-bounded.** Its once-per-day claim is only valid if a
>    suitable window actually occurs; that is precisely what G9 checks.
> 5. Every figure in the «detection interval» column that is not traceable to a decided requirement is
>    a **design target subject to verification**, not a result.

---

#### 4.6.3 Class C — non-interference constraints

| Req. No. | STO-SC_FW-026 | Name | Class C — Non-Interference Constraints |
|----------|---------------|------|-----------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-011, DIAG-009, FFI-004 |

**Description:** Class C constraints exist so that Class B activity can never disturb Class A. They
carry **no** safety credit of their own.

| Constraint | Rule |
|-----------|------|
| Test pulse vs demand filter | ≈ 200 µs ≪ 10 ms qualification filter; plus the independent structural `STO*_EN` low-pass argument |
| Buffer-test pulse vs torque | Pulse narrower than the IGBT minimum dead time; applied only to unused buffer channels; must not disturb torque |
| Test validity | Response accepted only inside the settling + sampling window; feedback must return to baseline |
| A/B skew | `Tskew,hw,max` is not established (§9 S-5). Acceptance is by test: **no spurious discrepancy latch** across the tolerance corner with `Tmismatch_max` = 1 s |
| EXTI event rate | Each source has a bounded event rate; exceeding it is itself a confirmed fault |
| Cyclic-task headroom | Credited task ≤ 60 % of the tick, so diagnostics cannot starve each other |
| **Demand-time verification window** | `T_verify,demand` **≥ `T_STO_resp,max` + skew + sampling**. A Class-B observation started by a Class-A event must not expire before the Class-A path is allowed to finish, otherwise every healthy demand produces a spurious `BUF_FAULT` |
| **Deferred and aborted executions** | A diagnostic that cannot run in this cycle is **deferred, not failed** — but the deferral is **counted and bounded** (`STO-SC_FW-042`). Non-interference may postpone a diagnostic; it may never delete it |

---

#### 4.6.4 Rules that govern all three classes

| Req. No. | STO-SC_FW-038 | Name | Class-Separation and Shortfall Rules |
|----------|---------------|------|--------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-011 |

**Description:**

> **No-credit-transfer rule.** No analysis, tuning, optimisation or measurement result may transfer
> timing credit from Class A to Class B. Any such transfer re-opens the integrity allocation of
> `STO-SC_FW-004`, re-classifies the firmware as an **actuation channel**, and makes the full
> EN IEC 61508-2 / IEC 61508-2 processing-element self-test set mandatory. If the system requirement is ever tightened
> below the hardware path's demonstrated worst-case capability, this concept must be re-opened.

> **Budget-shortfall rule.** If the **Class B** budget cannot be met, the **DC credit shall be reduced
> in the FMEDA** — the safety requirement shall not be relaxed. If the **Class A** budget cannot be
> met, a **hardware change request** shall be raised. Neither class may be closed by borrowing margin
> from the other.

> **The single permitted Class-A → Class-B dependency — enumerated here so that it stays single.**
> Exactly one Class-B quantity is allowed to be **sized from** a Class-A quantity:
>
> | Dependency | Direction | Rule |
> |------------|-----------|------|
> | `T_verify,demand` ≥ `T_STO_resp,max` + `T_skew,obs` + `T_sample` | Class A **sizes** a Class-B observation window | Permitted, and mandatory |
>
> **Why this is not a credit transfer.** The dependency runs in the direction that makes Class B
> **more permissive**, never Class A faster. It gives the hardware **more** time before the firmware
> is allowed to complain; it does not let the firmware shorten, guarantee or vouch for the hardware
> response. `T_STO_resp` remains delivered by hardware alone, `T_verify,demand` remains uncredited for
> demand response, and no DC is claimed for the hardware path because of it.
>
> **Any further dependency is a defect.** If a second Class-A → Class-B or any Class-B → Class-A
> dependency appears during implementation, it shall be raised as a change to this concept, not
> absorbed into the code.

> **Benchmarking is not compliance evidence.** Published STO response figures for comparable drive
> products span a wide range and depend strongly on where each vendor places the measurement boundary.
> They may be used as **non-normative design reference only**. Acceptance is governed solely by the
> allocated system requirement and by the proven architecture.

---

### 4.7 Fault reaction, safe defaults and persistence

| Req. No. | STO-SC_FW-019 | Name | Fault Reaction, Latch and Persistence |
|----------|---------------|------|----------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-007, S-024, S-025 |

**Description:** Fixed order on any confirmed diagnostic fault, supply fault, or program-flow / IWDG
event:

```mermaid
flowchart LR
    F["Confirmed fault"] --> S1["1 · Safe state<br/>register-level STM_EN_* inhibit<br/>+ set fault latch<br/>(≤ Treact,fw = 10 ms)"]
    S1 --> S2["2 · Persist<br/>minimal record to reserved Flash<br/>code · reset cause · counter · CRC"]
    S2 --> S3["3 · Publish<br/>SPI register image<br/>for master polling"]
    S3 --> S4["4 · Block re-enable<br/>until authorized reset"]
    classDef bad fill:#fdecea,stroke:#c0392b,color:#5a1a12;
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    class F bad;
    class S1,S2,S3,S4 sw;
```

| Rule | Requirement |
|------|-------------|
| Latch | Not self-clearing; **not clearable by software alone**; has a **direct edge to the output driver**, so the safe state does not depend on the state machine continuing to run |
| Persistence carrier | Reserved Flash area, **minimal record only**: fault code, reset cause, uncontrolled-reset counter, CRC |
| Order | **Safe state first, persistence second** — always |
| ISR rule | **No Flash operation in a fault ISR.** The supply-fault ISR is minimal and non-blocking: latch + force outputs safe only. Variables shared with an ISR are `volatile` |
| Persistence failure | Shall not weaken the fault latch or the safe output state |
| Detail | Log structure, wear budget and write-sequence evidence live in the implementation / V&V artifacts and are summarised in [D3] |

---

### 4.8 Safe defaults and the output driver

| Req. No. | STO-SC_FW-020 | Name | Safe Defaults and Output Driver |
|----------|---------------|------|----------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-002, S-015 |

**Description:** The output driver is the **only** block that drives credited outputs. On every
power-up, reset and watchdog restart it applies safe defaults — internal PWM permission `DISABLED`,
`STM_EN_1` and `STM_EN_2` at the inhibit level — **before** communication, stimulus or state-machine
execution.

Three mechanisms hold the same direction, listed credited-first:

| # | Mechanism | Active when |
|---|-----------|-------------|
| 1 | **Credited, within a stated domain** — hardware pull-ups `R68 ∥ R431` **to `P3.3M`** on `STM_EN_1/2` | Whenever the MCU is not driving **and `P3.3M` is present**: before the CPU executes, and after any reset while the pins are inputs. **Not** valid when `P3.3M` itself is lost — the pull-up reference collapses with the MCU it protects, and that case is covered **only** by the hardware `OE1` path (§3.4, §9 H-10) |
| 2 | **Credited** — firmware safe-default write | First instruction block after reset |
| 3 | **Uncredited supplementary** — TIM1 idle states `OIS3 = OIS4 = 1` | As soon as TIM1 is configured. No coverage figure and no reaction time are claimed for the internal break path (`STO-SC_FW-028`) |

While TIM1 owns `PB6`/`PB7`, firmware shall change them **only** through the timer's forced-output
modes, **never** through the GPIO output register.

---

### 4.9 Reset-cause qualification and restart limitation

| Req. No. | STO-SC_FW-021 | Name | Reset-Cause Qualification and Restart Limitation |
|----------|---------------|------|----------------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-007, S-026 |

**Description:**

```mermaid
flowchart TB
    R["Reset"] --> RD["Read + clear reset-cause flags"]
    RD --> Q{"Cause?"}
    Q -- "power-on / BOR<br/>NRST pin<br/>authorized command" --> N["Normal startup path"]
    Q -- "IWDG<br/>hard-fault escalation<br/>unexpected software reset" --> U["Uncontrolled reset"]
    N --> L{"Latched fault<br/>restored from Flash?"}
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

---

### 4.10 Configuration integrity

| Req. No. | STO-SC_FW-029 | Name | Configuration Dataset, Option Bytes and Pin-Mode Integrity |
|----------|---------------|------|--------------------------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-021, S-022, S-023, FFI-003 |

**Description:** One dataset, one authority, one CRC.

| Content of the dataset | Examples |
|------------------------|----------|
| Pin map and polarities | The table of `STO-SC_FW-013`; the OE active levels; the `74LVC1G32` OR fail-safe direction |
| **Observation polarity** | The electrical level at each MCU pin that corresponds to **active** for `STO1_TEST_FB` / `STO2_TEST_FB` (§3.3), read back and compared at startup — open item **H-12** |
| Thresholds | ADC windows for `P5M_STO_DET2`, `P5M_DET2`, `P3.3M_DET2`, `VREFINT` |
| Timing parameters | DTI, `Tmismatch_max`, test-pulse width, confirmation (n, m), **`Treact,cfg`**, `T_verify,demand`, `Tdefer,max` and the per-diagnostic execution-assurance bounds |
| POST step classification | Demand-independent vs permit-baseline-dependent, per §4.1 |
| Expected option-byte image | `IWDG_SW` = hardware, `nBOOT_SEL` main-Flash, RDP level, BOR level, SRAM parity enabled, reset mode |
| Expected `SYSCFG` image | `PA11_RMP` = 0, `PA12_RMP` = 0 |
| Expected **GPIO configuration image** | Mode, pull, speed, output type and alternate function of **every credited pin** of `STO-SC_FW-013` |

> **`Treact,cfg` is not `Treact,fw`.** `Treact,fw ≤ 10 ms` is a **fixed requirement** and is **not**
> configurable. `Treact,cfg` is the commissioning-time delay-time value, and it is range-checked at
> load time against `0 < Treact,cfg ≤ Treact,fw`. A dataset that violates the bound is **invalid** —
> safe state and refuse `READY` — it is never silently clamped. The former single name `Treact` for
> both is withdrawn (finding `FSA-STO-007`).

> **Single authority for the option-byte and BOR values.** The **numeric values** of the option bytes,
> including the BOR level, are defined in **exactly one place**: this configuration dataset. Where
> [D3] or any other document states such a value, it does so **by reference** and shall not restate
> the number. Any divergence between a stated number and the dataset is a **document defect**, and the
> dataset governs.

Properties: **single, centrally managed, compile-time generated, read-only, versioned, CRC-protected**
— never runtime-changeable, never scattered hard-coded constants. Verified at startup and
re-verified periodically in the background. On CRC failure or any readback mismatch: **safe state and
refuse `READY`**.

> **GPIO configuration readback (HC8) is a software measure and carries the whole credit.** The
> configuration registers of the credited pins shall be re-read on the diagnostic schedule and
> compared against the golden image above; a mismatch is a **confirmed fault**, latched, leading to
> the safe state. This check **counts towards the DTI** and its execution time is part of the Class B
> budget. No use is made of a hardware configuration-lock register, and **no hardware-lock credit may
> be taken**, so the coverage of this failure mode is derived from the readback alone.

---

### 4.11 Pin-remap constraint

| Req. No. | STO-SC_FW-018 | Name | `SYSCFG` Pin-Remap Constraint |
|----------|---------------|------|--------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-021 |

**Description:** `PA9`, `PA10`, `PA11`, `PA12` are used as four independent pads.
`SYSCFG_CFGR1.PA11_RMP` and `.PA12_RMP` shall remain **0 (default)**.

**Why this is a safety constraint and not a detail:** an unintended remap would move the `PA9`/`PA10`
I/O onto the feedback pads and silently couple the test stimulus into the feedback path. The test loop
would then observe its own stimulus and report **PASS with the opto path completely broken** — a
false-PASS failure that defeats the primary diagnostic. The register value is therefore a verified
configuration item, checked at startup and periodically.

---

### 4.12 Detection-to-torque-off carrier and its credit status

| Req. No. | STO-SC_FW-040 | Name | Detection-to-Torque-Off Carrier and Its Credit Status |
|----------|---------------|------|--------------------------------------------------------|
| History | 2026-08-05: created for V2.0-a in response to `FSA-STO-002` | SRS Link | STO-SRS_FW-S-029, S-006, S-015 |

**Description:** This element exists to state, in one place, **what actually removes torque after the
firmware detects a fault**, and **how much credit that carrier has**. It is written because the
question was previously answered in three different places with three different degrees of confidence.

**The problem in one sentence.** `STO-SRS_FW-S-006` allocates the `SRS-HW-S-004` detection-and-reaction
obligation to the **additive inhibit**, while `STO-SRS_FW-S-015` states that the additive inhibit is
**not a guaranteed-available mechanism** and takes **no credit** for it. A requirement whose only named
carrier is explicitly uncredited has, in effect, **no credited carrier**.

| Candidate carrier | What it is | Availability | Credit today |
|-------------------|------------|--------------|--------------|
| **A** — Additive inhibit to `OE2` | Firmware asserts `SAFETY_INHIBIT`, disabling the buffer through a path separate from the demand-path enable network | **Build-variant dependent** — not established for every variant (§9 H-4) | **None claimed** (`STO-SC_FW-003`, `STO-SRS_FW-S-015`) |
| **B** — Drive stop via the non-safety report to the RZ/T2M | Fault published in the SPI register image; the RZ/T2M is expected to stop | RZ/T2M is **QM**; the link is **non-safety** | **None — and none is claimable** |
| **C** — Watchdog reset of `IC24` | The credited pins return to inputs and the pull-ups reassert the inhibit | Available, but only for the fault classes that stop the token set | Credited **only** for CPU halt/runaway (`STO-SC_FW-027`), not for arbitrary diagnostic detections |
| **D** — Hardware `OE1` demand path | Independent of the firmware entirely | Always | Credited — but it responds to a **demand**, not to a **diagnostic detection** |

> **The honest statement.** For a diagnostic detection that occurs **while no STO demand is present**,
> this design currently has **no carrier with safety credit** that removes torque. What the firmware
> **is** credited for is exactly what `STO-SC_FW-003` says: **revealing** the fault and **blocking
> unsafe re-enable**. Torque removal in that situation depends on carrier A or B, neither of which is
> credited.

**Consequences that follow, and that shall not be softened:**

| # | Consequence | Where it binds |
|---|-------------|----------------|
| 1 | `Treact,fw ≤ 10 ms` is a **latency to the internal reaction**, not a torque-off time | §4.6.2 |
| 2 | The «no MTTR term for detected faults» policy (§9 S-3) presumes the drive actually stops. Until a credited carrier exists, [D1] shall **either** retain a fault-accumulation term for firmware-detected faults **or** credit them for annunciation and blocked re-enable only | `STO-SC_FW-035`, [D1] |
| 3 | The safety manual [D3] shall **not** tell the integrator that a firmware-detected fault removes torque | [D3] |
| 4 | Nominating a credited carrier is a **hardware** decision, not a firmware one | §9 **H-9** |

**Verification:** review of [D1] for consequence 2, and of [D3] for consequence 3, is an **entry
condition of Gate 1**. This element is **not closed** by the firmware side alone.

---

### 4.13 Diagnostic execution assurance

| Req. No. | STO-SC_FW-042 | Name | Diagnostic Execution Assurance |
|----------|---------------|------|---------------------------------|
| History | 2026-08-05: created for V2.0-a in response to `FSA-STO-009` | SRS Link | STO-SRS_FW-DIAG-014, DIAG-009, DIAG-011 |

**Description:** Every DC figure in [D1] presumes that the diagnostic **actually executed** within its
stated interval. Several mechanisms in this concept legitimately allow a diagnostic **not** to run:

| Mechanism | Where | Legitimate reason |
|-----------|-------|-------------------|
| Test aborted and marked **invalid — not FAIL** | `STO-SC_FW-010` | A collision or a demand arriving mid-test; the result would be meaningless |
| Buffer test needs a **suitable window** | `STO-SC_FW-014` | Must not disturb torque |
| Permit-baseline POST steps **deferred** | §4.1 | An STO demand was already present at power-up |
| Non-interference deferral | `STO-SC_FW-026` | Class C may postpone Class B |

**Each of these is individually correct and collectively unbounded.** Nothing in V2.0 as issued
prevented a diagnostic from being aborted or deferred **indefinitely** while the firmware continued to
report healthy, because *not executed* is not *failed*. The DTI would then be **silently violated** and
the DC in [D1] would be **unearned** — finding `FSA-STO-009`.

**Required mechanism.** For **every** credited diagnostic, the firmware shall maintain and evaluate:

| Item | Rule |
|------|------|
| `t_since_last_success` | Time since the last **successful completion** — not since the last *attempt* |
| Bound per diagnostic | A configured maximum, derived from and **≤** that diagnostic's interval in the §4.6.2 group table, with a stated margin |
| Counters | Attempts, successful completions, aborted-invalid, deferred, skipped-no-window — monotonic, persisted across resets where the diagnostic spans resets |
| Reaction on breach | `t_since_last_success` exceeding the bound is a **confirmed fault** (`DIAG_STALE_FAULT`), latched, with the normal reaction of `STO-SC_FW-019`. It is **not** a warning and **not** a retry |
| Reaction on abort-rate breach | An abort/skip ratio above a configured threshold is likewise a confirmed fault, because a diagnostic that is usually aborted is a diagnostic that is not there |
| `Tdefer,max` | The specific bound for deferred permit-baseline POST steps (§4.1), measured in **accumulated permit time** so that a continuous demand does not consume it |
| Annunciation | Counters and the stale/deferred condition are published in the SPI report image, so the condition is **visible before** it becomes a fault |

> **What this element does not do.** It does not make a diagnostic run — it makes the **absence** of a
> diagnostic detectable and bounded. It adds no DC of its own; it is the precondition that makes the
> other DC claims admissible. Its own execution is trivially self-evident (the counters advance every
> tick), so it does not require a recursive assurance layer.

**Verification:** fault-injection tests that hold a test window permanently unavailable, that keep a
demand asserted across a full `Tdefer,max`, and that force continuous test collisions, shall each
produce `DIAG_STALE_FAULT` within the configured bound. Recorded in [D2].

---

## 5. Freedom From Interference and Systematic Capability

### 5.1 FFI design

| Req. No. | STO-SC_FW-031 | Name | Freedom From Interference — Structural |
|----------|---------------|------|-----------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-FFI-001, FFI-004, FFI-005 |

**Description:** V2.0 achieves FFI **structurally**, which is why the V1.0 MPU-based argument is not
merely replaced but **withdrawn**.

| Interference threat (V1.0 concern) | V2.0 answer |
|-----------------------------------|-------------|
| Motion-control application corrupts diagnostic memory | **Impossible** — different silicon, different address space |
| Motion-control application starves the diagnostic task of CPU time | **Impossible** — different CPU |
| A shared clock failure disables both | Separate crystal + CSS + LSI watchdog + LSI/`SYSCLK` cross-measurement |
| A shared supply failure disables both | Separate rail `P3.3M` with its own monitoring; loss of `P3.3M` leaves the hardware STO path operative |
| **A shared reset domain disables the Safety-MCU** | **Not answered structurally.** `IC24` pin 6 `PF2-NRST` (`FUSA_RST`) is shared with the RZ/T2M domain via `IC2` and is reachable from `CN11.6`. A QM-side or connector-side agent can therefore hold the credited MCU in reset. See `STO-SC_FW-041` — **this is an open gap, not a solved one** |
| Non-credited code inside the Safety-MCU interferes with credited code | Only the **status-reporting** layer is non-credited; it is constrained by bounded WCET inside the tick budget, **static allocation only**, and **explicit memory ownership** — the credited core and the reporting layer share no mutable state except one defined, one-directional publication buffer |
| Interrupt storm starves the credited cyclic task | EXTI handlers only record events; all decisions in the periodic task; **bounded event rate per source**, exceeding it is itself a confirmed fault |
| Build ambiguity between `IC24` and the external Safety PCBA on `SPI_MISO0_FS` | **Mutually exclusive build variants**; the firmware is not written to tolerate both; the variant is a testable case in the V&V configuration matrix |

**No hardware memory partitioning (MPU) is required** because the Safety-MCU hosts no unrelated
application. This is a **design constraint**, not an observation: if any additional application is
ever linked into this binary, the FFI argument collapses and must be rebuilt.

---

### 5.2 Reset-domain independence and diagnostic-layer presence

| Req. No. | STO-SC_FW-041 | Name | Reset-Domain Independence and Diagnostic-Layer Presence |
|----------|---------------|------|-----------------------------------------------------------|
| History | 2026-08-05: created for V2.0-a in response to `FSA-STO-004` | SRS Link | STO-SRS_FW-FFI-006, FFI-001 |

**Description:** The FFI argument of `STO-SC_FW-031` establishes independence of **memory, CPU, clock
and supply**. It does **not** establish independence of the **reset domain**, and the pin map of
`STO-SC_FW-013` shows why that matters:

| Fact | Source |
|------|--------|
| `IC24` pin 6 = `PF2-NRST`, net `FUSA_RST` | `STO-SC_FW-013` |
| `FUSA_RST` is shared with the RZ/T2M reset domain through the supervisor `IC2` | Schematic `TME85332_A60_01` |
| `FUSA_RST` is reachable from connector `CN11.6` | Schematic `TME85332_A60_01` |

**The failure mode.** A QM-side agent (RZ/T2M firmware, a supervisor fault, a service tool, a
connector fault) can hold `IC24` in reset, or repeatedly reset it. While that condition persists:

| Effect | Firmware-detectable? |
|--------|----------------------|
| Every credited diagnostic stops executing | **No** — there is no CPU to notice |
| `STM_EN_1/2` are held at the inhibit level by `R68 ∥ R431` | — (this is the one benign part: the **outputs are safe**) |
| The Flash-persisted reset counter of `STO-SC_FW-021` never increments — it requires code execution | **No** |
| The SPI report image stops updating | Only by the **RZ/T2M**, which is QM and carries no credit |
| The DC claimed in [D1] is **entirely absent** | **No** |

> **Why this is the serious half.** The *outputs* stay safe — that is not in question. What is lost is
> the **whole diagnostic layer**, silently. In the ISO 13849-1 model, Category 3 requires that
> single-fault detection be **generated at or before the next demand**; here it is not generated at
> all, and nothing inside the boundary can say so. The system therefore continues to accumulate
> undetected dangerous faults while presenting no evidence of the loss. A restart-counter argument
> does not help: repeated resets are only counted by the code the resets prevent from running.

**Required response — stated as an obligation, not as a solved design:**

| # | Obligation | Owner |
|---|-----------|-------|
| 1 | Establish, against [S1], whether any QM-side or externally accessible agent can assert `FUSA_RST` — including the `IC2` behaviour and the `CN11.6` accessibility | Hardware (§9 **H-10**) |
| 2 | If yes, either (a) make the reset of `IC24` **independent** of the QM domain, or (b) provide an **out-of-boundary liveness check** — an aliveness signal from `IC24` observed by a credited element, not by the RZ/T2M | Hardware |
| 3 | Until 1 and 2 are resolved, [D1] shall **not** claim the firmware DC unconditionally; the condition «Safety-MCU present, powered and out of reset» is a **stated precondition** of the DC | [D1] |
| 4 | The condition shall appear in `STO-SC_FW-035` as an explicit **not-covered** row | Done, §3.8 |
| 5 | The firmware shall report a **reset-counter** and **uptime** in the SPI image so that a QM-side observer *can* notice, while claiming **no credit** for that observation | Firmware |

> **What the firmware cannot promise.** No firmware measure can close this. A diagnostic layer cannot
> diagnose its own absence; the observation must come from outside the boundary. This element records
> the gap so that it is not mistaken for a covered case — it does **not** claim to close it.

**Verification:** resolution of obligations 1–2 is an **entry condition of Gate 2**. Obligation 5 is
verified by test in [D2].

---

### 5.3 Systematic capability

| Req. No. | STO-SC_FW-030 | Name | Systematic Capability SC 2 |
|----------|---------------|------|-----------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-S-010, NS-001 |

**Description:** The diagnostic firmware is developed at **SC 2** (IEC 61508-3). The external
assessor has accepted the one-level reduction from the SIL 3 hardware safety function for this
diagnostic (non-actuation) firmware. The supporting rationale — independence of the diagnostic from
the diagnosed function; a diagnostic-firmware failure does not disable the hardware safety function;
detection of diagnostic failure by the measures of §4.8 and `STO-SC_FW-027`/`028` — is recorded in
**[A1]** and **is not re-argued here**.

> **[A1] must become a controlled, identifiable document.** SC 2 is the **single largest systematic
> concession** in this concept, and it rests entirely on an acceptance recorded elsewhere. Until [A1]
> has a document ID, an issue number and a date (§9 **S-8**), the SC 2 claim is **asserted, not
> evidenced**, and no downstream document may cite it as settled.

> **SC 2 is an EN IEC 61508 / IEC 61508 construct and does not by itself satisfy EN ISO 13849-1.** PL e requires the
> SRESW measures of EN ISO 13849-1 §4.6.2 / Table 7. The mapping from what is done here to what that
> clause asks for is given in §7.6; it is **not** implied by the SC 2 statement (finding
> `FSA-STO-011`).

The RZ/T2M application code follows internal enterprise QM rules only and carries **no** safety credit
(`SYS-SC-015`).

> **What would void SC 2.** Crediting the firmware with any actuation role, or transferring Class A
> timing credit to Class B, re-opens this allocation and mandates the full EN IEC 61508-2 / IEC 61508-2
> processing-element self-test set at the hardware SIL.

---

## 6. Communication — RZ/T2M Status-Reporting Link

### 6.1 Link design

| Req. No. | STO-SC_FW-032 | Name | SPI-Slave Status Link — Non-Safety |
|----------|---------------|------|-------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-FFI-002, FFI-005 |

**Description:** The system has only one other MCU: the RZ/T2M. The link is **SPI1** with the
**RZ/T2M as master** and the **Safety-MCU as slave** (`SPI_RSPCK0_FS` `PA1`, `SPI_MOSI0_FS` `PA2`,
`SPI_MISO0_FS` `PA6`, chip-select `SPI_SSL01_STM` `PA4`).

```mermaid
sequenceDiagram
    participant RZ as RZ/T2M (master, non-safety)
    participant FW as Safety-MCU (slave, credited core)
    Note over FW: fault confirmed → outputs already safe → latched
    Note over FW: register image updated (version · type · seq · len · payload · CRC-16)
    RZ->>FW: poll (chip-select asserted)
    FW-->>RZ: register image
    RZ->>RZ: HMI / EtherCAT display, history log
    Note over RZ,FW: An unpolled event is a reporting loss — never a safety loss
```

| Element | Rule |
|---------|------|
| Direction / purpose | Master reads slave: **status / fault display and history logging only** |
| Credit | **None** — no heartbeat liveness credit, no DC credit, no safe-state path |
| Slave consequence | The Safety-MCU **cannot push events**; all reporting is master-polled. No safety timing may depend on this link |
| Decision locality | Demand qualification, fault confirmation, latching and the additive inhibit are **all** taken locally |
| Ordering | Local outputs are safe **before** the event becomes visible for polling |
| Reset requests | Accepted **only** with explicit key **and** safe preconditions — the link is not trusted for safety |
| Failure handling | CRC / sequence / timeout errors counted for maintenance; **loss or corruption has no STO safety consequence** |
| Bus sharing | `SPI_MISO0_FS` is also driven by the non-tristate buffer `IC64` toward the external Safety PCBA → **mutually exclusive build variants** |

> **Boundary guard.** If a credited safety function is ever placed on this link, it re-enters the
> safety boundary and a full safety-communication concept (black/white channel, residual-error-rate
> budget, timeout/fault model, validation) becomes mandatory. That is **explicitly excluded** by this
> design.

---

### 6.2 Report register image

| Req. No. | STO-SC_FW-033 | Name | Report Register Image |
|----------|---------------|------|------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-FFI-002 |

**Description:** The register image carries **Version + Type + Sequence + Length + Payload + CRC-16**.
This protects the **report**, not a safety claim — it is a robustness measure against bus errors and
stale reads, and shall never be presented as a safety-communication protocol.

Payload content: current state, active fault codes, per-diagnostic pass/fail history, uncontrolled-reset
counter, maintenance counters, firmware and configuration-dataset versions/CRCs.

---

### 6.3 Signals not used in Wave 1

| Req. No. | STO-SC_FW-039 | Name | Wave-2 Provisioning |
|----------|---------------|------|----------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-FFI-005 |

**Description:** `BK_UP` / `BK_DN`, `SF_MCU1_*` / `SF_MCU2_*` beyond the `OE2` OR input, and the
`SAFE_PCBA` connector are **Wave-2 provisioning** (`SYS-SC-008`) and are **not** used by Wave-1
firmware. The firmware shall not read, drive or depend on them. `GPI01_FS` / `GPI02_FS` are read-only
observability of the arbitration state and are never driven.

---

## 7. Applied Measures to Control Systematic Faults

> **Which rating column governs — read this before the tables.** The STO **safety function** is SIL 3;
> the **firmware element** covered by this concept is developed at **SC 2** (`STO-SC_FW-030`). The
> normative expectation for this element is therefore the **SIL 2 column** of EN IEC 61508-2 / IEC 61508-2
> Tables A.15–A.17 and of EN IEC 61508-3 / IEC 61508-3 Annex A.
>
> The tables below quote the **SIL 3 column** deliberately, and the column is labelled accordingly.
> Where a measure is rated HR at SIL 3 and applied here, that is **voluntary over-fulfilment relative
> to SC 2**, not evidence that the element is SC 3. Two rules follow:
>
> 1. **No SIL 3 systematic capability may be inferred from these tables.** Meeting the SIL 3 column
>    for a set of techniques is necessary, not sufficient — systematic capability is established by
>    the whole lifecycle and by [A1], not by a table.
> 2. **A measure not applied is judged against SC 2.** Any «partial» or «no» entry shall be justified
>    against the **SIL 2** expectation; the SIL 3 rating in the column is not the acceptance criterion.
>
> This note is added in response to finding `FSA-STO-021`.

### 7.1 EN IEC 61508-2 / IEC 61508-2 Table A.15 — avoidance during design and development

| No. | Technique / Measure | See -7 | Rating — SIL 3 column (element is SC 2) | Used / LXM18H firmware implementation |
|-----|---------------------|--------|--------------|----------------------------------------|
| 1 | Observance of guidelines and standards | B.1.4 | HR | **Yes** — EN IEC 61508-3 / IEC 61508-3 SC 2 lifecycle; MISRA C:2023 subset; repository coding standard |
| 2 | Project management | B.1.1 | HR | **Yes** — safety plan, ticket-linked commits, review gates |
| 3 | Documentation | B.1.2 | HR | **Yes** — SRS V2.0, this SC, V&V plan, safety manual |
| 4 | Structured design | B.3.1 | HR | **Yes** — three-layer architecture, single-responsibility blocks (§4.2) |
| 5 | Use of well-tried components | B.3.4 | HR | **Yes** — vendor LL drivers with confidence-from-use evidence; no dynamic constructs |
| 6 | Modularisation | B.3.4 | HR | **Yes** — credited core separated from platform and reporting layers |
| 7 | Computer-aided design tools | B.3.5 | R | **Yes** — static analyser, coverage tooling; tool confidence per `STO-SRS_FW-NS-004` |
| 8 | Simulation | B.3.6 | R | **Yes** — timing and fault-injection simulation before target tests |
| 9 | Inspection / walk-through / design review | B.3.7/8 | HR | **Yes** — mandatory review of every credited module |
| 10 | Semi-formal methods | B.2.3 | HR | **Yes** — state machine (§4.1), sequence diagrams, truth tables |

### 7.2 EN IEC 61508-2 / IEC 61508-2 Table A.16 — avoidance during integration

| No. | Technique / Measure | See -7 | Rating — SIL 3 column (element is SC 2) | Used / LXM18H firmware implementation |
|-----|---------------------|--------|--------------|----------------------------------------|
| 1 | Functional testing | B.5.1 | HR | **Yes** — every FW SRS requirement has at least one test case |
| 2 | Functional testing under environmental conditions | B.6.1 | HR | **Yes** — temperature and supply-corner tests at 0…+55 °C, −10 %…+10 % |
| 3 | Interference surge immunity / EMC testing | B.6.2 | HR | **Yes** — n-out-of-m confirmation validated under EMC test |
| 4 | Static analysis | B.6.4 | HR | **Yes** — 100 % Mandatory + Required findings resolved |
| 5 | Dynamic analysis and testing | B.6.5 | HR | **Yes** — statement + branch coverage on the credited core |
| 6 | Fault-injection testing | B.6.10 | HR | **Yes** — the fault-injection matrix is the primary DC evidence ([D2]) |
| 7 | Black-box testing | B.5.2 | HR | **Yes** — boundary-value tests for all timing parameters |
| 8 | Field experience | B.5.4 | R | Partial — applies to reused platform drivers only |

### 7.3 EN IEC 61508-2 / IEC 61508-2 Table A.17 — avoidance during operation and maintenance

| No. | Technique / Measure | See -7 | Rating — SIL 3 column (element is SC 2) | Used / LXM18H firmware implementation |
|-----|---------------------|--------|--------------|----------------------------------------|
| 1 | Operation and maintenance instructions | B.4.1 | HR | **Yes** — software safety manual [D3] |
| 2 | User friendliness | B.4.2 | HR | **Yes** — fault codes displayed via HMI / EtherCAT; no silent degradation |
| 3 | Maintenance friendliness | B.4.3 | HR | **Yes** — persistent fault history, maintenance counters |
| 4 | Limited operation possibilities | B.4.4 | HR | **Yes** — no runtime configuration change; RDP + locked debug; authorized-only fault clear |
| 5 | Operation only by skilled operators | B.4.5 | HR | **Yes** — field-service unlock procedure restricted and recorded |
| 6 | Protection against operator mistakes | B.4.6 | HR | **Yes** — clearing the latch never grants enable; separate fault-reset and STO-restart actions |
| 7 | Modification protection | B.4.8 | HR | **Yes** — signed + CRC-protected image; update abort retains the previous valid image |

### 7.4 EN IEC 61508-3 / IEC 61508-3 Annex A — software techniques (SC 2)

| Ref | Technique | SC 2 expectation | LXM18H firmware implementation |
|-----|-----------|------------------|--------------------------------|
| A.1 | Software safety requirements specification | HR — semi-formal | `LXM18H_STO_SRS_FW_V2.0` with tabular requirements and traceability |
| A.2 | Software design and development — architecture | HR — fault detection, defensive programming, structured | §4.2; token-based evidence; defensive design throughout |
| A.3 | Support tools and programming language | HR — certified/qualified tools, language subset | MISRA C:2023 subset; tool confidence per `STO-SRS_FW-NS-004` |
| A.4 | Detailed design | HR — structured, modular, no dynamic objects | Static allocation, no recursion, bounded WCET |
| A.5 | Module testing / integration | HR — functional + black box + fault injection | [D2] |
| A.6 | Programmable-electronics integration | HR — functional + black box | [D2] |
| A.7 | Safety validation | HR — functional, black box, fault injection | Validation report (separate work product) |
| A.8 | Modification | HR — impact analysis, re-verification, regression | Configuration management per `STO-SRS_FW-NS-006` |
| A.9 | Verification | HR — formal proof / static analysis / dynamic testing | Static analysis + structural coverage |
| A.10 | Functional-safety assessment | HR | External assessment; independence per SC 2 |

**Structural coverage at SC 2:** statement and branch/decision coverage are required on the credited
core. MC/DC is **not mandated** at SC 2 but is recommended for demand qualification, fault
confirmation, the latch and the output driver.

### 7.5 Software development process

| Req. No. | STO-SC_FW-034 | Name | Software Development Process |
|----------|---------------|------|-------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-NS-001…NS-007, S-027, S-028 |

**Description:** V-model lifecycle per IEC 61508-3 at SC 2, with EN ISO 13849-1 software measures
proportionate to PL e.

```mermaid
flowchart LR
    subgraph LEFT["Specification and design"]
        direction TB
        A1["FW SRS V2.0"] --> A2["FW SC V2.0<br/>(this document)"] --> A3["Detailed design"] --> A4["Implementation<br/>MISRA C:2023 subset"]
    end
    subgraph RIGHT["Verification and validation"]
        direction TB
        B4["Module test<br/>+ static analysis"] --> B3["Integration test<br/>+ fault injection"] --> B2["System validation<br/>timing-boundary · config matrix"] --> B1["Safety validation report<br/>+ assessment"]
    end
    A1 -. "validated by" .-> B1
    A2 -. "verified by" .-> B2
    A3 -. "verified by" .-> B3
    A4 -. "verified by" .-> B4
    classDef sw fill:#e6f4fa,stroke:#1c7ea8,color:#0d3a4d;
    class A1,A2,A3,A4,B1,B2,B3,B4 sw;
```

**Obligations triggered by crediting firmware for DC** — stated as obligations, **not** asserted
complete:

| Obligation | Evidence to produce |
|-----------|---------------------|
| SW safety requirements | `LXM18H_STO_SRS_FW_V2.0` refined to verifiable, traced requirements |
| SW architecture | §4.2 single-application design with **verified interference control**, defensive design, parity and hard-fault handling with watchdog-enforced restart to safe defaults |
| Coding standard | MISRA C:2023 subset; no dynamic memory, recursion, exceptions or variadics; `clang-format`; Doxygen on public APIs |
| Module / integration test | Per-diagnostic unit tests; fault-injection integration tests |
| Structural coverage | Statement + branch/decision on the credited core |
| Tool qualification | Compiler / linker / static-analyser confidence-from-use or qualification; 100 % Mandatory + Required findings resolved |
| Configuration management | Versioned repository, SemVer, ticket-linked commits, bi-directional traceability |
| V&V | V&V plan and validation report — fault injection, timing boundary, configuration matrix, structural coverage, all traced to each requirement |
| Software safety manual | Diagnostic limitations, timing assumptions, stated watchdog detection time, re-enable rules, debug/boot protection and field-service unlock, permanent-fault clear procedure, Flash wear budget, build variant in force |

---

### 7.6 EN ISO 13849-1 SRESW mapping (PL e)

**Why this section exists.** The product claims **both** SIL 3 (EN IEC 61508 / IEC 61508) **and** PL e Cat 3
(EN ISO 13849-1). §7.4 answers the EN IEC 61508-3 / IEC 61508-3 side at SC 2. It does **not** answer the ISO side:
EN ISO 13849-1 §4.6.2 and Table 7 state their own measures for **safety-related embedded software
(SRESW)** at PL d/e, and **there is no published equivalence between an IEC 61508 systematic-capability
level and an ISO 13849-1 SRESW measure set** (finding `FSA-STO-011`). Each measure is therefore mapped
explicitly below.

| EN ISO 13849-1 SRESW measure (PL d/e) | Status | Where it is satisfied |
|---------------------------------------|--------|------------------------|
| Safety-related software specification, incl. functional and timing behaviour | **Satisfied** | `LXM18H_STO_SRS_FW_V2.0`; timing in §4.6 |
| V-model development lifecycle | **Satisfied** | §7.5 |
| Modular and structured design and coding | **Satisfied** | §4.2, three layers, single responsibility |
| Use of a suitable programming-language subset | **Satisfied** | MISRA C:2023 subset |
| Defensive programming | **Satisfied** | §4.8, `STO-SC_FW-028`, `STO-SC_FW-042`, plausibility on every input |
| Code review / walk-through with documented results | **Satisfied** | §7.1 no. 9 |
| Data-flow and control-flow analysis | **Satisfied** | Program-flow token scheme, §8.2 |
| Functional testing incl. **black-box** testing of I/O and boundary values | **Satisfied** | §7.2 nos. 1 and 7; [D2] |
| Testing under environmental and fault conditions | **Satisfied** | §7.2 nos. 2, 3 and 6 |
| Documented software configuration management and version identification | **Satisfied** | §7.5 |
| Protection of the software against unauthorized modification | **Satisfied** | RDP, signed + CRC image, §7.3 no. 7 |
| **Separation of safety-related from non-safety-related software** | **Satisfied structurally** | §5.1 — separate silicon; reporting layer constrained |
| **Diverse programming or equivalent measure for PL e** | **Not applied — justification required** | See below |
| **Software-based measures for fault detection in the other channel (Cat 3/4)** | **Partly — see limitation** | The two channels are diagnosed by one MCU; see `STO-SC_FW-042` and the `IC13` cut-set of §3.2.2 |

> **The two entries that are not simply «satisfied».**
>
> 1. **Diverse programming.** EN ISO 13849-1 expects diversity or an equivalent measure at PL e for
>    SRESW that implements the safety function. The argument offered here is that this firmware
>    **does not implement** the safety function — torque removal is pure hardware (`STO-SC_FW-003`) —
>    so the SRESW measures apply to a **diagnostic** element. That argument is **plausible but not
>    self-evidently accepted**, and it is the same argument that supports SC 2. It shall be presented
>    to, and confirmed by, the external assessor and recorded in **[A1]** (§9 **S-8**). Until then it
>    is an **assumption**, and this document does not treat it as closed.
> 2. **Single diagnostic MCU for two channels.** One `IC24` diagnoses both channels, and the return
>    leg is shared (`IC13` / `P5M_STO`, §3.2.2). The ISO 13849-1 Category 3 requirement for
>    single-fault detection is met by the **hardware** 1oo2 structure, not by software diversity. The
>    CCF score and the β factor that this implies are a hardware-side obligation carried as §9 **S-7**.
>
> **No PL e SRESW claim shall be presented as complete until entry 1 is confirmed in [A1] and the CCF
> checklist of S-7 is scored.**

---

## 8. Watchdog, Program Flow and Stuck-Pass Defence

### 8.1 Windowed IWDG

| Req. No. | STO-SC_FW-027 | Name | Windowed Independent Watchdog |
|----------|---------------|------|--------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-012, S-014 |

**Description:** **Design decision: the watchdog is the IWDG in window mode.** A second window
watchdog (WWDG) is **not** part of the concept baseline.

| Property | Design |
|----------|--------|
| Clock | **LSI** — an independent low-speed RC oscillator, separate from `SYSCLK`. It keeps counting even if the main clock fails or stops, so it detects a hung CPU whose clock has died |
| Arming | **Hardware-started via option byte** (`IWDG_SW` = hardware mode, verified at startup) — no software action arms it, and software **cannot stop it** |
| Window mode | A refresh is valid **only** while the down-counter is below the configured window value. Refreshing **too early** (runaway / too-fast loop) forces an immediate reset; refreshing **too late** (stall) also resets. Every refresh is bounded into a `[min, max]` time window |
| Stated detection time | Derived from the configured window at the **worst-case LSI tolerance in both directions**, and stated as such |
| Reset path | The IWDG reset re-enters through **safe defaults and reset-cause qualification** — it can never silently clear a latched fault or grant `READY` |
| RZ/T2M | Not involved in any way |

> **LSI tolerance is a stated limitation, not ignored.** The LSI is an uncalibrated RC oscillator with
> a wide tolerance band. The IWDG window must be sized to contain that band, which **reduces its
> sensitivity to moderate too-fast / too-slow drift**. The compensating measure is the **timebase
> cross-measurement**: the LSI period is measured against `SYSCLK` by timer capture each cycle; an
> out-of-plausibility result **withholds its completion token** → the refresh stops → reset to safe.
> This **addresses** the common-cause case "all time windows drift together with the system clock"
> that a single watchdog cannot see; the coverage actually achieved against that case is established
> by fault injection, **not** by this argument.

---

### 8.2 Stuck-pass defence and program-flow supervision

| Req. No. | STO-SC_FW-028 | Name | Stuck-Pass Defence, Program Flow and Loss-of-Control Behaviour |
|----------|---------------|------|----------------------------------------------------------------|
| History | 2026-08-05: created for V2.0 | SRS Link | STO-SRS_FW-DIAG-012, DIAG-013, FFI-004 |

**Description:** The watchdog is treated as **internal monitoring**, not as an independent channel.
Three mechanisms together form the defence:

**(1) Token-fed refresh.** Refresh is allowed **only** on a fresh, complete **completion-token set**
from independent diagnostic modules — each token carrying a sequence value, an inverted copy and a
timestamp. A plain boolean "PASS" is **not** an accepted interface, and the **state machine never
feeds the watchdog**, so a state machine stuck in a "healthy" loop cannot keep the watchdog alive.

**(2) Program-flow supervision.** Sequence and flow checkpoints across the cyclic schedule satisfy the
EN IEC 61508-3 / IEC 61508-3 SC 2 program-flow expectation. A checkpoint out of sequence withholds its token.

**(3) Behaviour on loss of CPU control — no vendor hardware credit.** `IC24` is a general-purpose MCU
and no safety manual or FMEDA exists for the STM32C0 family, so **no MCU-internal mechanism is
credited as a safe-state actuator**. `STM_EN_1` (`PB6`) and `STM_EN_2` (`PB7`) are driven as
`TIM1_CH3` / `TIM1_CH4` with idle states at the inhibit level (`OIS3 = OIS4 = 1`, matching the
`R68 ∥ R431` pull-up) as an **uncredited supplementary measure**, and firmware shall change these pins
**only** through the timer's forced-output modes, never through the GPIO output register.

The **credited** chain on loss of CPU control is:

| Step | Mechanism | Where the evidence sits |
|------|-----------|--------------------------|
| 1 | Loss of liveness is detected by the windowed IWDG (`STO-SC_FW-027`), hardware-started via option byte and not stoppable by software | Option-byte readback, `STO-SC_FW-029` |
| 2 | IWDG expiry resets the MCU; after reset the credited pins are inputs and drive nothing | Reset pin state, verified by test |
| 3 | The **external** pull-ups `R68 ∥ R431` hold `STM_EN_1/2` at the inhibit level while the MCU is not driving | Schematic — outside the MCU |
| 4 | On restart, safe defaults are applied before anything else and the fault is latched | `STO-SC_FW-020`, `STO-SC_FW-021` |

> **Detection is bounded by the stated watchdog maximum detection time, not immediate.** No reaction
> time and no diagnostic coverage are claimed for the TIM1 break path. A runaway CPU that **actively
> drives** a credited pin to the permit level is not covered by the pull-up alone — it is covered only
> by steps 1 to 4 above, within that watchdog detection time.

**EXTI discipline.** Supply-fault and feedback-edge handlers **only record an event** (source +
timestamp) and set a flag; confirmation, latching and the output decision are taken in the periodic
task. This keeps n-out-of-m confirmation on **one** code path and prevents an interrupt storm from
starving the credited cyclic task. Each source has a **bounded event rate**; exceeding it is itself a
confirmed fault (oscillating / chattering input) and is latched.

> **Coverage is claimed only as fault-injection-substantiated, never as "stuck-pass solved".** The
> fault-injection matrix that must substantiate it — stuck refresh, token starvation, frozen scheduler,
> runaway loop, LSI drift in **both** directions, and refresh attempted outside the window — is defined
> in [D2]. Until that evidence exists, **no coverage figure is attached to these mechanisms**. The
> uncredited TIM1 configuration is tested for **non-interference only** — it shall never be capable of
> driving a credited pin to the permit level — and contributes nothing to the coverage claim.
>
> **Refresh-window evidence.** The refresh point shall be measured against the IWDG window across the
> defined tolerance and worst-case execution conditions. The acceptance criterion is binary: valid
> refreshes remain inside the configured window; late or missing tokens force a reset. Detailed timing
> plots are maintained in the V&V evidence artifacts.
>
> **Escalation trigger.** If the substantiated internal coverage proves insufficient, an additional
> **internal diverse** measure (not an inter-MCU link) shall be added. The trigger point for that
> decision is fixed together with [D1].

---

## 9. Open Items and Closure Gates

This concept is **not frozen**. No DC, PFH, SFF, SIL or PL value is asserted anywhere in this
document, and none may be asserted before Gate 2.

### 9.1 Single authority per subject

| Subject | Single authority | Re-opens |
|---------|------------------|----------|
| Systematic-capability allocation (SC 2) and the PL e SRESW argument | **[A1]** external assessment file | `STO-SC_FW-004`, `STO-SC_FW-030`, §7.6 |
| STO reaction requirement and `T_STO_resp` | `SRS-HW-S-003` + hardware analysis work product | `STO-SC_FW-024` |
| Class B interval, DC and PFH inputs | FMEDA [D1] | `STO-SC_FW-025`, `STO-SC_FW-035` |
| Credited configuration values, **including the option-byte and BOR numbers** | The `STO-SC_FW-029` dataset — [D3] states them **by reference only** | `STO-SC_FW-013`, `STO-SC_FW-018`, `STO-SC_FW-029` |
| Pin, net and polarity semantics | Schematic / netlist [S1] | `STO-SC_FW-013`, `STO-SC_FW-011` |
| **Reset-domain authority over `IC24`** | Schematic / netlist [S1] + hardware architecture | `STO-SC_FW-041`, `STO-SC_FW-031` |
| **The carrier that removes torque after a firmware detection** | Hardware architecture (H-9) | `STO-SC_FW-040`, `STO-SC_FW-035`, [D1] |

### 9.2 System inputs — status after the 2026-08-05 decisions

| # | Required input | Decision taken | Residual |
|---|----------------|----------------|----------|
| **S-1** | Assumed **maximum STO demand rate** | Operating mode fixed as **high demand / continuous** (> 1 demand per year), consistent with `SRS-HW-S-006` | **Still open.** A mode classification is not a rate. The Class B adequacy criterion — "revealed before the next demand, with an order-of-magnitude margin" — cannot be evaluated without a **numerical** rate. Until it is supplied it shall be carried as an assumed **limit of use** in [D3] and the DC credit cannot close |
| **S-2** | **Worst-case measured `T_STO_resp`** and its tolerance corner | Design and **declare against 100 ms** | The measurement is now a **verification obligation**, not a design input: worst case must be shown ≤ 100 ms over the full corner. Declaring at the limit leaves **zero declared margin** (§4.6.1) |
| **S-3** | Post-detection handling policy and **MTTR** | Policy = **stop, torque off**, latched, **no continued operation in a degraded state** | Closed on that condition. If the policy is ever relaxed to annunciate-and-continue, this item **reopens** and MTTR becomes mandatory. Undetected faults remain covered by PTI = 5 years, not by this policy |
| **S-4** | **PST** consistent with the machine stopping-performance allocation | The drive does **not** fix PST. It **declares** the **longest online** detection-and-reaction group — currently the discrepancy group at **≈ 1.01 s** (§4.6.2) | The comparison **longest online group ≤ PST** is a **condition of use** carried in [D3] and owned by the machine integrator. **PST shall never be derived from our own diagnostic budget** — that would be circular. The previously stated single figure of 110 ms understated the worst online path and is **withdrawn** (`FSA-STO-003`) |
| **S-5** | Hardware maximum channel skew `Tskew,hw,max` | `Tmismatch_max` = **1 s** (the fixed `SRS-HW-DIAG-002` value); `Tskew,hw,max` **not established** | The inequality `Tskew,hw,max < Tmismatch_max` becomes a **V&V acceptance criterion** (no spurious discrepancy latch across the corner). **No analysis may reduce `Tmismatch_max` below 1 s** without first establishing the skew. Because the discrepancy group is now the **declared** figure, reducing `Tmismatch_max` is the only legitimate way to improve it |
| **S-6** | **Resource feasibility of the credited core** on the STM32C031K4U6 — 16 KB Flash, 12 KB SRAM, 1800 cycles per 62.5 µs tick at 48 MHz with Flash wait states | **None taken.** The budget of §4.3 is an **allocation**, not a demonstration | **Open.** A per-module WCET and footprint estimate for the full credited workload shall be produced and compared against the budget. If the budget cannot be met, the response is (a) reduce the claimed DC in [D1], (b) raise the base period with a corresponding DTI change, or (c) raise a hardware change request — **in that order**, each with impact analysis. **Never** silently drop a diagnostic. Entry condition of **Gate 3** |
| **S-7** | **Common-cause failure analysis** — the β factor for IEC 61508 and the EN ISO 13849-1 Annex F CCF checklist score (≥ 65 points required for Cat 2/3/4) | **None taken.** No CCF measure, β value or checklist score appears anywhere in this concept | **Open.** The firmware-visible CCF contributors are identified here — shared `IC13` / `P5M_STO` return leg (§3.2.2), shared `P3.3M` rail for the pull-ups and `IC17`/`IC19` (§3.4), single diagnostic MCU for both channels (§7.6), shared reset domain (`STO-SC_FW-041`) — but scoring them is a hardware-side obligation. **PL e cannot be claimed until the checklist is scored.** Entry condition of **Gate 2** |
| **S-8** | **Identity and control status of the assessment file [A1]** and replacement of the uncontrolled sources [C1] / [C2] | **None taken.** [A1] is cited but has no document ID, issue or date | **Open.** SC 2 and the PL e SRESW argument of §7.6 both rest on [A1]; a reference without an identity is not evidence. [C1] and [C2] shall be replaced by controlled equivalents before the baseline is frozen. Entry condition of **Gate 3** |
| **S-9** | **Controlled EN standards table** for the EC-Type Examination route | **None taken.** [N1]…[N6] name EN standards, but their exact edition, amendment and harmonised status are still verified only as a release action | **Open.** Before any TÜV resubmission package is issued, a controlled standards table shall identify each standard by document ID, title, edition/year, amendment status, harmonised/OJEU or CEN/CENELEC check result, and role in the safety argument. Entry condition of **Gate 3** |

### 9.3 Hardware semantics — status after the 2026-08-05 decisions

| # | Item | Status / what it blocks |
|---|------|--------------------------|
| **H-1** | OE / demand polarity truth table | **Closed by decision.** `SYS-SC-006` is authoritative: PWM is forwarded **only while both `STO*_EN` are logic low** → low = permit, high = inhibit, `OE` active-low (§3.3). The `74LVC1G32` OR fail-safe direction no longer conditions the boundary claim because the additive path is uncredited. **Residual (hardware documents):** the `SRS-HW-S-019` sentence "`STO1_EN` low or high-Z → buffer tristated" contradicts this and shall be corrected |
| **H-2** | ~~TIM1 internal break sources and latch behaviour~~ — **closed by decision (2026-08-05): no MCU-internal hardware mechanism is credited**, therefore confirming the break-source set is no longer closure-blocking. The configuration is retained as an uncredited supplementary measure and is verified for non-interference only | — (no longer blocking) |
| **H-3** | Typical response figure | **Closed by decision: `T_STO_resp,typ` = 30 ms** (`SRS-HW-S-003`); the 33 ms hardware-analysis figure is superseded. Declared value = **100 ms** (§9 S-2). **Residual (hardware documents):** the superseded **10 ms** still appears in `SRS-HW-S-024` proof-test steps 1/2 and in the opening sentence of `SRS-HW-S-004`; both shall be corrected before the proof-test procedure is released |
| **H-4** | The **build variant** in force (`IC24` fitted vs external Safety PCBA fitted) and the authority the external card holds over `STM_EN_*` via `GPI0x_FS` / `Q6` / `Q7` | **Open.** Availability of the additive inhibit; must be an explicit, testable case, never an implicit assumption |
| **H-5** | Confirmation that no shared element can mask **both** channel diagnostics beyond `IC13` + `P5M_STO` | **Open.** The independence argument behind the two test loops |
| **H-6** | **Pin-assignment conflict:** `SYS-SC-015` states `STM_EN_1(PB5) / STM_EN_2(PB6)`; the netlist gives `PB5` = `P5M_DET`, `PB6` = `STM_EN_1` (`TIM1_CH3`), `PB7` = `STM_EN_2` (`TIM1_CH4`) | **Firmware position confirmed: this document follows the netlist.** **Residual (hardware documents):** `SYS-SC-015` shall be corrected, or the netlist re-confirmed, before the hardware and firmware baselines are frozen together |
| **H-7** | ~~Buffer part family~~ — **closed by decision (2026-08-05): `IC10` / `IC11` = `SN74LV541ATPWR`.** The `74HCT541` reference in earlier firmware-side material is superseded; the buffer-test substitution argument of `STO-SC_FW-014` shall use the `SN74LV541A` input thresholds and tristate/pull behaviour | — (no longer blocking) |
| **H-8** | ~~Availability of `GPIOx_LCKR` on STM32C0~~ — **closed by decision (2026-08-05): `GPIOx_LCKR` is not used.** HC8 is realised as a **software readback** against the CRC-protected golden image, counted in the DTI, with coverage derived from the readback alone | — (no longer blocking) |
| **H-9** | **Which element carries torque-off after a firmware diagnostic detection**, and whether it can be credited | **Open — opened 2026-08-05 by `FSA-STO-002`.** Candidates A–D are enumerated in `STO-SC_FW-040`; **none is credited today**. Blocks: the DU → DD booking of `STO-SC_FW-035`, the «no MTTR term for detected faults» policy of S-3, and any statement in [D3] that a detected fault removes torque. Entry condition of **Gate 1** |
| **H-10** | **Reset-domain authority over `IC24`** — can a QM-side agent, the supervisor `IC2`, or anything reachable from `CN11.6` hold `FUSA_RST` asserted? And is the `P3.3M` rail dependency of `IC17` / `IC19` and of the `R68 ∥ R431` pull-ups as assumed in §3.4? | **Open — opened 2026-08-05 by `FSA-STO-004` and `FSA-STO-010`.** If yes, the entire firmware diagnostic layer can be removed silently and undetectably (`STO-SC_FW-041`). Blocks: the unconditional DC claim in [D1] and the FFI argument of `STO-SC_FW-031`. Entry condition of **Gate 2** |
| **H-11** | **`SRS-HW-S-004` is cited with three different meanings** — two independent shutoff measures; the 10 ms **diagnostic** reaction limit; the legacy 10 ms **hardware** path figure | **Open — opened 2026-08-05 by `FSA-STO-015`.** Every firmware requirement that traces to `SRS-HW-S-004` inherits the ambiguity, so **no such trace may be treated as verified** until the clause structure is resolved against [S1]. Blocks: requirement-trace closure in [D2]. Entry condition of **Gate 1** |
| **H-12** | **Electrical level at the `IC24` pin that corresponds to «active»** for `STO1_TEST_FB` / `STO2_TEST_FB` | **Open — opened 2026-08-05 by `FSA-STO-001`.** This is **not** covered by H-1: H-1 resolved the `STO*_EN` / `OE` polarity via `SYS-SC-006`; the feedback level is set by `IC13` and the tap point. It is carried as a configuration-dataset item with startup readback (§3.3, `STO-SC_FW-029`) and shall be confirmed against [S1]. Blocks: the A/B consistency test cases in [D2] |

### 9.4 Closure gates

| Gate | Entry condition | Releases |
|------|-----------------|----------|
| **Gate 1 — allocation freeze** | The **numerical** maximum STO demand rate (S-1) supplied; the worst-case `T_STO_resp` measurement reported and ≤ the declared 100 ms (S-2); H-6 corrected in the hardware documents; **H-9** answered — a carrier for detection → torque-off nominated with its credit status, and [D1] / [D3] reviewed for the two consequences of `STO-SC_FW-040`; **H-11** resolved so that every `SRS-HW-S-004` trace has one meaning | Freezing the Class A / Class B budgets and the FMEDA input of `STO-SC_FW-035`; removing the critical external-review blocker on the detection-to-torque-off claim |
| **Gate 2 — diagnostic-architecture freeze** | H-4 and H-5 closed; the H-3 residual legacy 10 ms figures corrected in the hardware documents; **H-10** answered and, if a QM-side agent can hold `IC24` in reset, the mitigation of `STO-SC_FW-041` agreed; **H-12** confirmed against [S1]; **S-7** CCF checklist scored and β established | Assigning any DC value; fixing the per-group intervals of §4.6.2 |
| **Gate 3 — implementation baseline / external-resubmission package** | Gates 1 and 2 closed; [D2] issued with the fault-injection matrix, the timing-boundary tests and requirement-trace closure; **S-6** resource-feasibility evidence produced and within budget; **S-8** [A1] identified as a controlled document and [C1] / [C2] replaced; **S-9** controlled EN standards table issued | SC 2 implementation and the structural-coverage evidence of §7; a TÜV resubmission package that no longer depends on unidentified evidence |

---

## 10. Traceability Matrix (SC → SRS)

| SC design element | Name | SRS requirement(s) | Verification |
|-------------------|------|--------------------|--------------|
| STO-SC_FW-001 | Module diagram | S-001, S-002, S-013 | Design review vs [S1] |
| STO-SC_FW-002 | Safety function and firmware boundary | S-001, S-003, S-004 | Output-fault injection matrix |
| STO-SC_FW-003 | Firmware safety credit | S-001, S-009, S-010 | Design review + FMEDA scope check |
| STO-SC_FW-004 | Safety integrity allocation | S-008, S-009, S-011 | FMEDA |
| STO-SC_FW-005 | Safety-MCU hardware safety foundation | S-013, S-014, S-023, DIAG-012, DIAG-013 | Datasheet review; option-byte and pin-configuration readback tests; watchdog-reset path test |
| STO-SC_FW-006 | Reliability block diagram | S-009 | FMEDA review |
| STO-SC_FW-007 | Diagnosed-hardware block diagram | S-016…S-019 | Netlist review |
| STO-SC_FW-008 | STO input stage function | S-017 | Integration test |
| STO-SC_FW-009 | Dual independent test loops | DIAG-005, DIAG-008, S-016, S-017 | Fault injection per channel |
| STO-SC_FW-010 | Test validity / demand discrimination | DIAG-009 | Timing-boundary + torque-disturbance test |
| STO-SC_FW-011 | Channel consistency diagnosis | DIAG-002 | Fault injection + boundary test |
| STO-SC_FW-012 | Observability constraint | S-019 | Design review |
| STO-SC_FW-013 | Safety-MCU signal allocation | S-015…S-021 | Netlist cross-check + startup readback |
| STO-SC_FW-014 | Output buffer and buffer diagnosis | DIAG-007, DIAG-011, S-002 | Fault injection (OE forced enabled) |
| STO-SC_FW-015 | 5 V rail monitoring | DIAG-006, DIAG-010, S-018 | Rail injection test |
| STO-SC_FW-016 | `P3.3M` monitoring (`VREFINT` + path) | DIAG-010, S-018 | Rail injection + divider fault injection |
| STO-SC_FW-017 | Clock, timebase and scheduler | S-014, NS-005 | Measurement on target + CSS fault injection |
| STO-SC_FW-018 | `SYSCFG` pin-remap constraint | S-021 | Startup readback + negative test |
| STO-SC_FW-019 | Fault reaction, latch, persistence | S-007, S-024, S-025 | Fault injection + power cycle |
| STO-SC_FW-020 | Safe defaults and output driver | S-002, S-015 | Oscilloscope at power-up / reset |
| STO-SC_FW-021 | Reset-cause qualification | S-007, S-026 | Reset-cause injection |
| STO-SC_FW-022 | POST sequence | DIAG-003…DIAG-007 | Startup timing measurement + per-step negative test |
| STO-SC_FW-023 | Runtime diagnostic schedule | DIAG-001, DIAG-008, DIAG-010, DIAG-011, DIAG-012 | Timing-boundary test |
| STO-SC_FW-024 | Class A timing | S-005, S-011 | Documentary + hardware worst-case measurement |
| STO-SC_FW-025 | Class B timing | S-006, S-011, DIAG-001, DIAG-002 | Fault injection + timing measurement |
| STO-SC_FW-026 | Class C non-interference | S-011, DIAG-009, FFI-004 | Interference and interrupt-storm tests |
| STO-SC_FW-027 | Windowed IWDG | DIAG-012, S-014 | Watchdog fault-injection matrix |
| STO-SC_FW-028 | Stuck-pass defence and loss-of-control behaviour | DIAG-012, DIAG-013, FFI-004 | Fault injection (tokens, scheduler, watchdog reset path); TIM1 configuration tested for non-interference only |
| STO-SC_FW-029 | Configuration and option-byte integrity | S-021, S-022, S-023, FFI-003 | CRC corruption + option-byte mismatch tests |
| STO-SC_FW-030 | Systematic capability SC 2 | S-010, NS-001 | Lifecycle audit |
| STO-SC_FW-031 | Freedom from interference | FFI-001, FFI-004, FFI-005 | Architecture review + WCET + configuration matrix |
| STO-SC_FW-032 | SPI-slave status link | FFI-002, FFI-005 | Link-loss / corruption test |
| STO-SC_FW-033 | Report register image | FFI-002 | Protocol test |
| STO-SC_FW-034 | Software development process | NS-001…NS-007, S-027, S-028 | Process audit |
| STO-SC_FW-035 | Consolidated DU → DD mapping | S-009, DIAG-001…DIAG-013 | FMEDA input review |
| STO-SC_FW-036 | Software architecture | S-001, FFI-001, FFI-002 | Architecture review |
| STO-SC_FW-037 | Diagnostic state machine | S-002, S-007, S-026, DIAG-003 | State-transition test matrix |
| STO-SC_FW-038 | Class-separation and shortfall rules | S-011 | Review of every timing artifact |
| STO-SC_FW-039 | Wave-2 provisioning | FFI-005 | Configuration-matrix test |
| STO-SC_FW-040 | Detection-to-torque-off carrier and its credit status | S-029, S-006, S-015 | Review of [D1] and [D3] — Gate 1 entry condition |
| STO-SC_FW-041 | Reset-domain independence and diagnostic-layer presence | FFI-006, FFI-001 | Reset-assertion test from the QM domain; reset-counter and uptime reporting test |
| STO-SC_FW-042 | Diagnostic execution assurance | DIAG-014, DIAG-009, DIAG-011 | Starvation tests: permanently unavailable window, permanent demand, continuous test collision |

---

*— End of Document —*