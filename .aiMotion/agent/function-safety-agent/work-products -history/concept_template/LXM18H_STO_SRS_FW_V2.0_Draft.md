# Safety Requirement Specification (SRS)

## LXM18H STO SIL 3 / PL e — Firmware Safety Requirements (Safety-MCU)

**Document:** LXM18H_STO_SRS_FW_V2.0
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
| V1.0 | 2026-05-15 | Initial release based on the former shared application-processor diagnostic concept. Retained as historical input only; no technical safety claim is carried forward into V2.0. |
| **V2.0** | **2026-08-05** | **Complete re-issue for the changed safety architecture.** Diagnostics are now hosted on a **dedicated, independent Safety-MCU (`IC24` = STM32C031K4U6)**; the RZ/T2M is removed from the safety boundary entirely and is credited with nothing. All V1.0 requirement text is superseded — V1.0 is retained as a **format** reference only. Re-based on hardware `SMG-IACH-F-085 SRS_HW V1.2 (2026-07-31)`, `SMG-IACH-F-084 SC_HW V1.2 (2026-08-02)` and on the firmware concept `sto-sil3-firmware-concept-design-exrev.md`. |
| **V2.0-a** | **2026-08-05** | **Corrective-action revision following the independent safety assessment [A2].** Adds three requirements — `STO-SRS_FW-S-029` (detection-to-torque-off carrier), `FFI-006` (reset-domain independence and diagnostic-layer presence), `DIAG-014` (diagnostic execution assurance). Corrects the `DIAG-002` discrimination rule, which contradicted the concept truth table. Replaces the single declared diagnostic detection-and-reaction figure with a **per-diagnostic-group** table. Renames the configurable delay item to `Treact,cfg` and bounds it. Defines `T_verify,demand`. Permits POST steps to be **deferred** rather than failed when an STO demand is already present at power-up. Narrows the validity domain of the pull-up argument to «MCU not driving **and `P3.3M` present**». Adds open items **S-6**…**S-8** and **H-9**…**H-12**, and restores the missing **H-8**. Extends §8 with the previously absent reverse traces. **No safety requirement was relaxed in order to close a finding.** |
| **V2.0-b** | **2026-08-06** | **Design-side response to the next independent assessment.** Clarifies that PTC ≥ 99 % is a target inherited from the hardware SRS, not an achieved proof-test-coverage claim in this SRS. Adds open item **S-9** for the controlled EN standards table and makes Gate 3 the implementation-baseline / external-resubmission gate. Strengthens Gate 1 wording for the detection-to-torque-off carrier. **No assessor finding is declared closed by this document.** |

> **Round-1 TÜV guidance applied in this issue.** The implementation approach is confirmed as an
> **independent STO Safety-MCU**. This SRS therefore states the new concept positively instead of
> restating the obsolete implementation details of V1.0: software is described by diagnostic
> function, diagnostic interval, fault reaction and diagnostic-coverage evidence; circuit-level
> signal names are used only where they are required for testability, safety allocation or interface
> control; and architecture-specific claims from the superseded concept are not carried forward as
> active requirements. No requirement identifier is carried over from V1.0; the V1.0 and V2.0
> identifier spaces are disjoint in meaning even where a number repeats.

> **Decisions of 2026-08-05 recorded in this issue.**
>
> | Ref | Decision | Consequence for this specification |
> |-----|----------|-------------------------------------|
> | **D-5** | No vendor hardware safety credit — `IC24` is a general-purpose MCU with no published safety manual or FMEDA | No MCU-internal mechanism is claimed as a CPU-independent safe output; configuration integrity is a **software readback** counted in the DTI |
> | **S-1** | Operating mode = **high demand / continuous** (> 1 demand per year) | Mode confirmed; the **numerical** demand rate is still required before the DC credit can close |
> | **S-2** | Design and declare `T_STO_resp` against **100 ms** | Declared margin is **zero**; the worst-case measurement becomes a verification obligation |
> | **S-3** | Post-detection policy = **stop, torque off**, latched | No degraded-state operation; no MTTR-based accumulation term for detected faults |
> | **S-4** | The drive **declares** its longest online detection-and-reaction group; it does not fix PST | The comparison **longest online group ≤ PST** becomes a condition of use in [D3]. The figure originally recorded here (110 ms) understated the worst online path and is **withdrawn** in V2.0-a — see `DIAG-001` |
> | **S-5** | `Tmismatch_max` = **1 s**; `Tskew,hw,max` not established | The skew constraint becomes a V&V acceptance criterion |
> | **H-1** | Polarity per `SYS-SC-006` — PWM forwarded only while both `STO*_EN` are **low** | `OE` active-low; the `SRS-HW-S-019` wording is to be corrected on the hardware side |
> | **H-3** | `T_STO_resp,typ` = **30 ms** | The 33 ms figure is superseded; legacy 10 ms figures in the hardware documents remain to be corrected |
> | **H-6** | This specification **follows the netlist** for `STM_EN_1/2` | `SYS-SC-015` to be corrected, or the netlist re-confirmed |
> | **H-7** | Buffers = **`SN74LV541ATPWR`** | The `74HCT541` reference is superseded |

> **Corrective actions of 2026-08-05 (response to the independent assessment [A2]).**
>
> The assessor's findings are held in **[A2]** and are **not restated, edited or closed here**. This
> table records only what was changed in **this** document in response, so that a reviewer can compare
> the two sets independently. Closure remains the assessor's decision.
>
> | Finding | Action taken in this document | Where |
> |---------|-------------------------------|-------|
> | `FSA-STO-001` | The «simultaneous inactive levels» discrimination sentence is **corrected** — it contradicted the concept truth table. «active» / «inactive» are defined as the **demand direction**; the electrical level becomes a verified configuration item (**H-12**) | `DIAG-002`, `S-021` |
> | `FSA-STO-002` | New **`S-029`** names the detection-to-torque-off carrier and states that its credit is **none at present**; `S-006` no longer allocates the obligation to an uncredited mechanism (**H-9**) | `S-029`, `S-006`, `S-015` |
> | `FSA-STO-003`, `FSA-STO-008` | The single declared figure is replaced by a **per-diagnostic-group** detection-and-reaction table; the value offered to the integrator is the **longest online group** | `DIAG-001`, `NS-007` |
> | `FSA-STO-004` | New **`FFI-006`**: the reset domain is added to the FFI requirement set; «diagnostic layer absent» is declared **not firmware-detectable** (**H-10**) | `FFI-006`, `FFI-001` |
> | `FSA-STO-005` | Permit-baseline POST steps are **deferred, not failed**, when an STO demand is already present at power-up, within a bounded window | `DIAG-003`, `DIAG-005` |
> | `FSA-STO-006` | `T_verify,demand` defined and bounded from **below** by `T_STO_resp,max` | `DIAG-011`, `S-011` |
> | `FSA-STO-007` | The commissioning-configurable item is renamed **`Treact,cfg`** and range-checked against the fixed `Treact,fw ≤ 10 ms` | `FFI-003`, `S-022` |
> | `FSA-STO-009` | New **`DIAG-014`**: aborted, deferred and skipped diagnostic executions are counted and bounded | `DIAG-014`, `DIAG-009` |
> | `FSA-STO-010` | The pull-up argument is limited to «MCU not driving **and `P3.3M` present**» | `S-002`, `DIAG-013` |
> | `FSA-STO-011` | New open item **S-8** for the identity of the assessment file [A1] | `NS-001`, §9.2 |
> | `FSA-STO-012` | §8 extended with the missing reverse traces; the collapsed `NS-001…007` row is split | §8 |
> | `FSA-STO-013` | The re-enable authorization path over the non-safety link is made explicit, with what is **not** claimed for it | `S-007`, `FFI-002` |
> | `FSA-STO-014` | New open item **S-6** for resource feasibility | `NS-005`, §9.2 |
> | `FSA-STO-015` | New open item **H-11**: `SRS-HW-S-004` is cited with three different meanings, so no trace to it may be treated as verified | §9.3 |
> | `FSA-STO-016` | The missing **H-8** is restored to §9.3 | §9.3 |
> | `FSA-STO-018` | Single authority for the option-byte and BOR numbers | `S-022` |
> | `FSA-STO-019` | [C1] / [C2] marked as **uncontrolled** sources to be replaced | §1.4 |
> | `FSA-STO-020` | New open item **S-7** for CCF / β and the EN ISO 13849-1 Annex F checklist | §9.2 |
> | `FSA-STO-022` | «high demand» and «continuous» separated; **high-demand mode**, PFH | `S-008` |
> | `FSA-STO-023` | Unintended STO activation added as a stated condition of use | `NS-007` |

---

## 1. Introduction

### 1.1 Purpose

This document specifies the **firmware safety requirements** for the diagnostic layer of the Safe
Torque Off (STO) function of the LXM18H Wave-1 servo drive, executing on the dedicated Safety-MCU
`IC24` (STM32C031K4U6) of control board `TME85332_A60_01`.

It is the mandatory input for the firmware Safety Concept `LXM18H_STO_SC_FW_V2.0`, for the firmware
V&V plan, for the software safety manual, and for the diagnostic-coverage input to the FMEDA.

### 1.2 Scope and safety position

- **In scope:** the credited diagnostic firmware on the Safety-MCU, its safe defaults, its fault
  reaction, its additive inhibit outputs, its self-supervision, and the non-safety status-reporting
  channel to the RZ/T2M in so far as it must not interfere.
- **Out of scope:** the hardware STO path itself (specified by `SRS-HW-*`), the RZ/T2M motion-control
  application, EtherCAT/FSoE, HMI, Wave-2 safety card, and machine-level hazard analysis.

> **Safety position — the single most important statement in this document.**
> Torque removal is **hardware-borne**. The certified STO safety function is the dual-channel
> hard-wired path `CN5` demand → opto input stage → `STO1_EN` / `STO2_EN` → output-buffer `OE1` →
> gate drive removed. An unpowered, halted, reset or misbehaving Safety-MCU **cannot prevent** torque
> removal on a valid STO demand.
> The firmware specified here is credited for **diagnostic coverage (DC) only** and for **blocking
> unsafe re-enable**. It is **not** an actuation channel and is **not** part of the STO response
> time. This is consistent with `SRS-HW-S-004` (two independent shutoff measures) and with
> `SRS-HW-S-007` (all FMEDA-credited DC originates from the Safety-MCU; the RZ/T2M contributes none).

> **SRS abstraction and signal-name rule.** Requirements are written at the functional level first.
> Physical signal names are used only where they are required for testability, safety allocation or
> interface control. Every unavoidable signal name shall be defined by function, direction, active
> state or polarity, owner and source document in `STO-SRS_FW-S-022`, the SC, or a controlled
> detailed-design artifact.

### 1.3 Requirement ID convention

| Prefix | Meaning |
|--------|---------|
| `STO-SRS_FW-S-xxx` | Safety requirement |
| `STO-SRS_FW-DIAG-xxx` | Diagnostic requirement (contributes to the credited DC) |
| `STO-SRS_FW-FFI-xxx` | Freedom-from-interference requirement |
| `STO-SRS_FW-NS-xxx` | Non-safety / process requirement |

Each requirement block carries a **SC source** (firmware Safety Concept design element and/or the
concept-design work product) and a **HW source** (the hardware SRS/SC requirement it is allocated
from). `FW-SR-nn` references point to the requirement set of the firmware concept design
`sto-sil3-firmware-concept-design-exrev.md`.

### 1.4 Referenced documents

| Ref | Document |
|-----|----------|
| [N1] | EN IEC 61508 parts 1–4, 6, 7 — functional safety of E/E/PE systems; supporting state-of-the-art for SIL / SC argument |
| [N2] | EN IEC 61508-3 — software requirements (systematic capability); applicable edition to be verified before release |
| [N3] | EN 61800-5-2 — safety requirements for adjustable-speed power drive systems (STO); applicable edition to be verified before release |
| [N4] | EN ISO 13849-1 / EN ISO 13849-2 — PL e and SRP/CS validation; applicable editions to be verified before release |
| [N5] | EN IEC 62061 — safety of machinery, functional safety of safety-related control systems; applicable edition to be verified before release |
| [N6] | EN ISO 13855 — positioning of safeguards / machine stopping performance; applicable edition to be verified before release |
| [H1] | `SMG-IACH-F-085_LXM18H_SRS_HW_V1.2` (2026-07-31) — Hardware SRS |
| [H2] | `SMG-IACH-F-084_LXM18H_SC_HW_V1.2` (2026-08-02) — Hardware Safety Concept |
| [C1] | `sto-sil3-firmware-concept-design-exrev.md` — Firmware concept design (FW-SR-01…23) |
| [C2] | `sto-sil3-system-concept-design.md` — System concept design (Class A/B/C timing) |
| [S1] | Control-board schematic / netlist `TME85332_A60_01` (Rev A60, v3.0_0729) |
| [S2] | STM32C031 datasheet and reference manual RM0490 |
| [A1] | External safety-assessment file recording acceptance of the SC 2 allocation — **document ID, issue and date to be supplied** (§9 S-8) |
| [A2] | Independent safety assessment of `LXM18H_STO_SRS_FW_V2.0` and `LXM18H_STO_SC_FW_V2.0`, findings `FSA-STO-001`…`025` (2026-08-05) |
| [D1] | FMEDA (to be produced) |
| [D2] | Firmware V&V plan incl. fault-injection matrix (to be produced) |
| [D3] | Software safety manual (to be produced) |

The exact edition, amendment status and harmonised status of [N1]…[N6] shall be verified against the
official EN / OJEU or CEN / CENELEC source before release. This draft does not claim that the listed
edition status is already frozen.

**Control status of the references.** A safety requirement may only be traced to a controlled
document:

| Ref | Control status | Consequence |
|-----|----------------|-------------|
| [A1] | **Not identified** — no document ID, issue or date | The SC 2 allocation of `NS-001` is **asserted, not evidenced**, until this is supplied (§9 **S-8**) |
| [C1], [C2] | **Uncontrolled working documents** — no ID, issue, approval or change control | They are legitimate **design inputs** but are **not** acceptable as the sole authority for any requirement. Each shall be replaced by a controlled equivalent, or its content absorbed into this SRS or into the SC, before the baseline is frozen (§9 **S-8**) |
| [H1], [H2], [S1], [S2] | Controlled | Usable as requirement sources |

---

## 2. Safety-Related Requirements

### 2.1 Standards compliance

#### STO-SRS_FW-NS-001 — Standards Compliance

| Req. No. | STO-SRS_FW-NS-001 | Name | Standards Compliance |
|----------|-------------------|------|----------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | SC §7.4 | HW source | [H1] §2.1, [H2] §7 |

**Description:** The diagnostic firmware shall be developed, verified and validated according to the
EN IEC 61508-3 software lifecycle expectations of [N1]/[N2] at the systematic capability defined in
`STO-SRS_FW-S-010`, and according to the software and validation measures of [N4] proportionate to
PL e. Where [H2] `SYS-SC-015` states that the Safety-MCU firmware complies with an IEC 61508-3 / EN
IEC 61508-3 SC 2 lifecycle, this document is the software requirement baseline for that claim.

---

### 2.2 Description of the safety function

#### STO-SRS_FW-S-001 — Firmware Safety Boundary

| Req. No. | STO-SRS_FW-S-001 | Name | Firmware Safety Boundary |
|----------|------------------|------|--------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-002, STO-SC_FW-003; [C1] §2 | HW source | SRS-HW-S-004, SRS-HW-DIAG-001, SYS-SC-007 |

**Description:** The firmware safety boundary shall contain, and shall be limited to:

1. the diagnostic core (two independent opto test loops, A/B consistency, supply monitoring, output-buffer diagnosis);
2. program-flow and watchdog supervision including stuck-pass defence;
3. safe-default and fault-reaction logic, including the additive inhibit outputs `STM_EN_1` / `STM_EN_2`;
4. the credited configuration dataset and its integrity checks.

Explicitly **outside** the boundary: the RZ/T2M motion-control firmware, EtherCAT / HMI reporting,
the SPI status-reporting payloads, and any firmware-driven **enable** function.

**Verification:** Design review against [S1]; boundary claims re-verified by the output-fault
injection matrix of `STO-SRS_FW-S-003`.

---

#### STO-SRS_FW-S-002 — Safe State and Safe Defaults

| Req. No. | STO-SRS_FW-S-002 | Name | Safe State and Safe Defaults |
|----------|------------------|------|------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-014, STO-SC_FW-020; [C1] FW-SR-01 | HW source | SRS-HW-S-002, SRS-HW-S-019 |

**Description:** The safe state of the drive is **no torque**: all six PWM lanes blocked at the
output-buffer stage so that no gate drive reaches the IGBT bridge. This state is produced by
hardware.

The firmware shall, on **every** power-up, reset and watchdog restart, drive its internal PWM
permission to `DISABLED` and both additive-inhibit outputs to the inhibit level **before** any
RZ/T2M communication, any diagnostic stimulus and any state-machine execution.

While the CPU is not yet executing, the same direction shall be held by the hardware pull-ups on
`STM_EN_1` / `STM_EN_2`, which are **external to the MCU**. The TIM1 idle states of
`STO-SRS_FW-DIAG-013` act in the same direction but are **not credited**.

**Validity domain of the pull-up — binding.** The pull-ups `R68 ∥ R431` are referenced to **`P3.3M`**,
which is also the Safety-MCU's own supply. The pull-up may therefore be credited **only** for the case
«the MCU is not driving **and `P3.3M` is present**» — after reset, before the first instruction, or on
an internal MCU failure. It shall **not** be credited for loss of `P3.3M` itself: in that case the
pull-up reference collapses together with the MCU, and the `74LVC1G32` OR gates `IC17` / `IC19` — also
supplied from `P3.3M` — lose their defined output as well. Loss of `P3.3M` is covered **solely** by the
independent hardware `OE1` path (`SRS-HW-S-019`). The rail dependency shall be confirmed against [S1]
and carried as a common-cause cut-set (§9 **H-10**).

**Verification:** Power-up/reset oscilloscope capture of `STM_EN_1/2`; code inspection of the startup
order; a `P3.3M`-collapse test that demonstrates torque removal **without** relying on `STM_EN_1/2`.

---

#### STO-SRS_FW-S-003 — Non-Interference with the Hardware STO Path

| Req. No. | STO-SRS_FW-S-003 | Name | Non-Interference with the Hardware STO Path |
|----------|------------------|------|---------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-002; [C1] FW-SR-02 | HW source | SRS-HW-S-002, SRS-HW-S-012, SRS-HW-S-020 |

**Description:** **No firmware-controlled output — for any commanded state and for any credible MCU
output failure — shall override, mask or delay a valid hardware STO demand.** The credible output
failure set shall include at minimum: stuck-high, stuck-low, high-impedance, reverse configuration,
wrong pull, mode overwrite, alternate-function misconfiguration, MCU unpowered with peripherals
powered, and power-sequencing skew.

The invariant is **non-override of a demand**, not "the output never leaves the safe level": normal
running legitimately drives the permission outputs out of the inhibit state.

**Verification:** Output-fault injection matrix per [D2], executed against the **confirmed** OR / OE
polarity truth table: per `SYS-SC-006` the buffers forward PWM **only while both `STO*_EN` are logic
low**, therefore `STO*_EN` low = permit, `STO*_EN` high = inhibit, `OE1` / `OE2` active-low (§9 item
H-1). No FMEDA credit shall be taken for any firmware diagnostic before this verification has passed.

---

#### STO-SRS_FW-S-004 — Single-Failure Rule

| Req. No. | STO-SRS_FW-S-004 | Name | Single-Failure Rule |
|----------|------------------|------|---------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-002; [C1] FW-SR-13 | HW source | SRS-HW-S-008, SYS-SC-009 |

**Description:** A single firmware fault or a single Safety-MCU hardware fault shall not prevent
**either** hardware STO channel from reaching its safe state, and shall not by itself produce an
operation permission.

**Verification:** Fault injection; design review of the fault-latch-to-output-driver edge.

---

#### STO-SRS_FW-S-005 — STO Response Time — Firmware Exclusion

| Req. No. | STO-SRS_FW-S-005 | Name | STO Response Time — Firmware Exclusion |
|----------|------------------|------|----------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-024 (Class A); [C1] §7.2, [C2] §8.1 | HW source | SRS-HW-S-003, SRS-HW-S-004, SYS-SC-006, SYS-SC-016 |

**Description:** The STO response time `T_STO_resp` — from the `CN5` demand crossing the guaranteed-off
input threshold to removal of the last active gate-drive edge at `CN8` — is a **hardware** quantity:

| Quantity | Value | Source |
|----------|-------|--------|
| `T_STO_resp,max` (system requirement) | **≤ 100 ms** over the full component tolerance, supply (−10 %…+10 %) and temperature (0…+55 °C) range | SRS-HW-S-003 |
| **Declared** `T_STO_resp` | **100 ms** — adopted 2026-08-05 (§9 item S-2). The requirement limit is declared directly; the machine integrator shall size stopping performance against 100 ms | This document / [D3] |
| `T_STO_resp,typ` (reference only, **never** the declared figure) | **30 ms** per SRS-HW-S-003 — confirmed 2026-08-05 (§9 item H-3); the 33 ms hardware-analysis figure is **superseded** | SRS-HW-S-003 |
| Worst-case measured maximum | Not yet measured — a **verification obligation** against the declared 100 ms | [D2], HW test plan |

The firmware shall contribute **nothing** to this budget. No firmware timing figure shall be quoted,
allocated or optimised as part of `T_STO_resp`, and the term "response time" shall not be used for any
firmware quantity.

**Zero declared margin.** Declaring at the requirement limit leaves no margin between the declared
value and the requirement. The worst-case measurement shall therefore demonstrate **≤ 100 ms across
the full tolerance corner**; the 30 ms typical shall **not** be presented as margin.

**This is not the diagnostic time.** `T_STO_resp` answers *"a demand arrived on a healthy system — how
long until torque is gone"*. The diagnostic quantity `DTI + Treact,fw` of `STO-SRS_FW-S-006` answers
*"a fault occurred — how long until it is found and acted on"*. Different trigger event, different end
event, different deliverer, different consuming standard. The two shall **never be added**, and the
interval between the 30 ms typical and the 100 ms requirement shall **never** be spent on the
diagnostic budget.

**Verification:** Documentary — the firmware V&V report shall not contain a `T_STO_resp` contribution.

---

#### STO-SRS_FW-S-006 — Diagnostic Fault Reaction Time

| Req. No. | STO-SRS_FW-S-006 | Name | Diagnostic Fault Reaction Time |
|----------|------------------|------|--------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-025 (Class B); [C1] FW-SR-07/08 | HW source | **SRS-HW-S-004**, SRS-HW-DIAG-001(d), SRS-HW-DIAG-002, SRS-HW-DIAG-005 |

**Description:** From **confirmed** detection of a safety-related diagnostic fault, the firmware shall
assert the additive torque inhibit (`STM_EN_1` and `STM_EN_2` to the inhibit level) and latch the
fault within

`Treact,fw ≤ 10 ms`

This is the firmware allocation of the 10 ms internal-diagnostic-fault response limit of
`SRS-HW-S-004` / `SRS-HW-DIAG-001(d)`. `Treact,fw` is a **Class B** (diagnostic) quantity; it is
**not** part of `T_STO_resp` (`STO-SRS_FW-S-005`).

> **`SRS-HW-S-004` is cited in this document with three different meanings** — two independent shutoff
> measures, the 10 ms **diagnostic** limit above, and a legacy 10 ms **hardware** path figure. Until
> the clause structure is resolved against [S1] (§9 **H-11**), **this trace shall not be treated as
> verified**, and the 10 ms figure above shall be read as the **diagnostic** limit only.

**The carrier of the reaction, and what it is worth.** This requirement obliges the firmware to assert
the additive inhibit and latch. It does **not** establish that torque is thereby removed:
`STO-SRS_FW-S-015` states that the additive inhibit is **not a guaranteed-available mechanism** and
takes **no credit** for it. The credited outcome of this requirement is therefore **bounded fault
revelation and blocked re-enable**, not torque-off. Which element carries detection → torque-off, and
with what credit, is specified in **`STO-SRS_FW-S-029`** and is open item **H-9**. No document shall
present this requirement as a torque-off guarantee.

The total detection-and-reaction time is **not a single number**: it is stated per diagnostic group in
`STO-SRS_FW-DIAG-001`. `Treact,fw` is the reaction component common to every group.

**Separation from the STO response time.** The two quantities are kept in separate books:

| Aspect | `T_STO_resp` — `STO-SRS_FW-S-005` | `DTI + Treact,fw` — this requirement |
|--------|------------------------------------|---------------------------------------|
| Triggered by | A **valid STO demand** on a healthy system | A **dangerous fault** in the STO circuit, with no demand present |
| Ends at | Torque removed at `CN8` | Fault confirmed, inhibit asserted, fault latched — inside the Safety-MCU boundary |
| Delivered by | Hardware only; the firmware share is **zero** | Firmware only |
| Declared value | **100 ms** | **Per diagnostic group** — see `STO-SRS_FW-DIAG-001`. The longest online group is the discrepancy group at ≈ **1.01 s** |
| Used for | Machine stopping performance and safety distances, EN ISO 13855 | The fault-exposure window in [D1] and the `≤ PST` comparison of `STO-SRS_FW-DIAG-001` |
| Consequence of exceeding it | A demand answered too slowly — an **immediate** hazard | A fault hidden too long — an **accumulated** hazard, expressed as PFH |

A fault already present when a demand arrives does **not** extend the demand response: with HFT = 1 the
**surviving channel alone** removes torque within `T_STO_resp`. The diagnostic time bounds how long the
drive may run **with** the fault, not how fast it answers the demand.

**Boundary of `Treact,fw`.** `Treact,fw` ends at the assertion of the additive inhibit and the setting
of the fault latch. It is **not** a torque-removal time at `CN8`, and no claim is made here that a
diagnostic detection removes torque within any diagnostic budget. The credited use of the diagnostic
timing is **bounded fault revelation**, not torque actuation.

**Verification:** Fault injection with oscilloscope capture from the injected fault to the
`STM_EN_1/2` edge; worst-case corner and worst-case code path at `SYSCLK` = 48 MHz.

---

#### STO-SRS_FW-S-007 — Fault Latching, Anti-Restart and Controlled Reset

| Req. No. | STO-SRS_FW-S-007 | Name | Fault Latching, Anti-Restart and Controlled Reset |
|----------|------------------|------|---------------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-019, STO-SC_FW-021; [C1] FW-SR-07/17 | HW source | SRS-HW-S-005, SRS-HW-S-010, SRS-HW-S-020, SRS-HW-DIAG-002 |

**Description:** On any confirmed diagnostic failure, watchdog event or program-flow error the
firmware shall:

1. reach the safe output state **first** (register-level output + latch), then record;
2. **latch** the fault permanently — the latch shall not be self-clearing and shall not be clearable
   by software alone;
3. persist the fault so that it is **restored, not cleared**, by any subsequent reset;
4. block motor re-enable until an authorized external reset procedure is executed.

Clearing the latch shall **never by itself** produce an operation permission. Re-enable shall require,
in sequence: removal of the fault/STO condition, an explicit external authorization request, and a
full pass of the startup self-tests. A held-high (level) reset request shall be rejected; only a
fresh reset **edge** is accepted. *Fault reset* and *STO restart* shall be separate actions.

**The authorization request arrives over a non-safety channel.** The external authorization and the
fault-reset request reach the Safety-MCU only over the **non-safety** SPI link
(`STO-SRS_FW-FFI-002`), whose master is the **QM** RZ/T2M. **No integrity, no residual-error rate and
no safety-communication credit is claimed for that channel.** Its use is admissible only because all
of the following shall hold, and each shall be verified by negative test in [D2]:

| # | Required property |
|---|-------------------|
| 1 | An authorization can only **release** an interlock, never assert one; a spurious or corrupted command cannot create a hazard that the hardware path would otherwise prevent |
| 2 | The authorization is **necessary but not sufficient**: `READY` additionally requires no latched fault, all POST steps executed and passed (`STO-SRS_FW-DIAG-003`), no deferred step outstanding, and the STO demand released |
| 3 | Only a fresh **edge** is accepted; a stuck-asserted, held or replayed request is rejected |
| 4 | The request carries a key, is accepted only in defined safe preconditions, and is protected by the sequence/CRC checks of `STO-SRS_FW-FFI-002`; rejected requests are counted and reported |
| 5 | Torque still requires the **hardware** permit — the RZ/T2M cannot produce torque by communicating with the Safety-MCU |

**Verification:** Fault injection + power-cycle test; negative tests for level-held reset and for
"clear latch ⇒ enable"; negative tests for spurious, replayed and out-of-context authorization,
including authorization while a fault is latched and while a POST step is deferred.

---

#### STO-SRS_FW-S-008 — Operation Mode

| Req. No. | STO-SRS_FW-S-008 | Name | Operation Mode |
|----------|------------------|------|----------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-004 | HW source | SRS-HW-S-006 |

**Description:** The STO function operates in **high-demand mode** per EN IEC 61508-4 / IEC 61508-4
3.5.16 — the demand rate exceeds one per year — and **PFH** is the quantitative metric.
**Continuous mode is not claimed**; the two are distinct modes and shall not be written as one.
Independently of the demand mode, all diagnostic monitoring and the auxiliary fault reaction shall
execute **continuously** in the power-on, running and fault phases — here «continuously» describes the
execution schedule, not the EN IEC 61508 / IEC 61508 mode of operation.

---

#### STO-SRS_FW-S-009 — Safety Integrity Parameters and Firmware Allocation

| Req. No. | STO-SRS_FW-S-009 | Name | Safety Integrity Parameters and Firmware Allocation |
|----------|------------------|------|------------------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-004; [C1] §1.3 | HW source | SRS-HW-S-008, SRS-HW-S-009, SYS-SC-009 |

**Description:** The STO safety function targets:

| Parameter | Target | Owner of the evidence |
|-----------|--------|------------------------|
| Safety integrity level | SIL 3 (high demand) | FMEDA [D1] |
| Performance level / category | PL e, Category 3 | FMEDA [D1] |
| Architecture | 1oo2, HFT = 1, Type B subsystem. A diagnostic suffix is **not** used unless [D1] / [H2] establishes that the diagnostic path independently achieves the claimed safe effect | [H2] SYS-SC-009, [D1] |
| SFF | ≥ 90 % | FMEDA [D1] |
| DC (overall) | ≥ 90 % | FMEDA [D1] |
| PFH | < 1 × 10⁻⁷ /h | FMEDA [D1] |
| MTTFD per channel | ≥ 30 years | FMEDA [D1] |
| Mission time / service life | 20 years, 8760 h/year | SRS-HW-S-001 |
| PTI | 5 years | SRS-HW-S-007 |
| Ambient | 0 °C … +55 °C | SRS-HW-S-001 |

**Firmware allocation.** The firmware is credited **only** with diagnostic coverage and with blocking
unsafe re-enable. This document asserts **no** achieved DC, SFF, PFH, SIL or PL value; every such
value is an FMEDA / V&V output. Where a diagnostic in §4 is credited, the DC actually claimed shall be
substantiated by the fault-injection evidence of [D2].

**Architecture notation rule.** The presence of diagnostics does not by itself justify writing
`1oo2D`. The architecture term used in this SRS shall match the credited behaviour demonstrated in
[D1] and [H2].

---

#### STO-SRS_FW-S-010 — Systematic Capability

| Req. No. | STO-SRS_FW-S-010 | Name | Systematic Capability |
|----------|------------------|------|------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-030; [C1] §1.3, §11 | HW source | [H2] SYS-SC-015 |

**Description:** The diagnostic firmware shall be developed at **systematic capability SC 2**
(EN IEC 61508-3 / IEC 61508-3). The one-level reduction from the SIL 3 hardware safety function has
been accepted by the external assessor for this diagnostic (non-actuation) firmware; the supporting
rationale is held in **[A1]** and shall not be re-argued in design documents. The RZ/T2M application
code is **QM** (internal enterprise rules only) and is credited with nothing.

**SC 2 does not by itself discharge EN ISO 13849-1.** PL e requires the SRESW measures of
EN ISO 13849-1 §4.6.2 / Table 7, for which there is **no published equivalence** to an IEC 61508
systematic-capability level. The measure-by-measure mapping is held in `LXM18H_STO_SC_FW_V2.0` §7.6;
the two measures not simply satisfied — diverse programming, and a single diagnostic MCU serving both
channels — shall be confirmed in **[A1]**. Until [A1] carries a document ID, issue and date
(§9 **S-8**), both the SC 2 claim and the PL e SRESW argument are **asserted, not evidenced**.

**Verification:** Lifecycle audit against §6 and [D3]; confirmation of the §7.6 mapping recorded in
[A1].

---

#### STO-SRS_FW-S-011 — Timing Class Separation

| Req. No. | STO-SRS_FW-S-011 | Name | Timing Class Separation |
|----------|------------------|------|-------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-024/025/026; [C1] §7.2, [C2] §8 | HW source | SRS-HW-S-003, SRS-HW-S-004 |

**Description:** Three classes of time shall be kept apart and shall never be merged:

| Class | Meaning | Credited to |
|-------|---------|-------------|
| **A** | Safety-function timing — `T_STO_resp` (`STO-SRS_FW-S-005`) | Hardware only |
| **B** | Diagnostic timing — `DTI`, `Treact,fw`, `Tmismatch_max` | Firmware, for DC only |
| **C** | Non-interference constraints — test-pulse width, test window, A/B skew, event rates | Firmware, no credit |

**No analysis, tuning, optimisation or measurement result may transfer timing credit from Class A to
Class B.** Any such transfer re-classifies the firmware as an actuation channel, voids the SC 2
allocation of `STO-SRS_FW-S-010`, and makes the full EN IEC 61508-2 / IEC 61508-2
processing-element self-test set mandatory.

**Budget-shortfall rule:** if the Class B budget cannot be met, the **DC credit shall be reduced in
the FMEDA** — the safety requirement shall not be relaxed. If the Class A budget cannot be met, a
**hardware change request** shall be raised.

**The single permitted dependency.** Exactly one Class-B quantity may be **sized from** a Class-A
quantity, and it shall be the only one:

`T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`

where `T_verify,demand` is the demand-time no-PWM verification window of `STO-SRS_FW-DIAG-011`. This
dependency runs in the direction that makes Class B **more permissive** — it gives the hardware more
time before the firmware is allowed to report a fault — and therefore transfers **no credit**: it does
not shorten, guarantee or vouch for `T_STO_resp`. Any **further** Class-A → Class-B dependency, and any
Class-B → Class-A dependency, is a defect and shall be raised as a change request rather than absorbed
into the implementation.

**Verification:** review of every timing artifact against this rule; boundary test showing that a
healthy drive answering a demand at `T_STO_resp` = 100 ms produces **no** `BUF_FAULT`.

---

#### STO-SRS_FW-DIAG-001 — Diagnostic Test Interval (DTI)

| Req. No. | STO-SRS_FW-DIAG-001 | Name | Diagnostic Test Interval (DTI) |
|----------|---------------------|------|--------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-025; [C1] FW-SR-08, §7.1 | HW source | **SRS-HW-DIAG-001** |

**Description:**

| Item | Requirement | Source |
|------|-------------|--------|
| Power-on self-test | Complete within **≤ 500 ms** of power application, before motor enable is permitted | SRS-HW-DIAG-001(a) |
| Runtime monitoring cycle | Feedback signals `STO1_TEST_FB` / `STO2_TEST_FB` and supply monitors `P5M_STO_DET` / `P5M_DET` / `*_DET2` sampled with `T_mon ≤ 20 ms` | SRS-HW-DIAG-001(c), SRS-HW-DIAG-005 |
| Buffer test | Executed at every motor enable/disable cycle, minimum once per day for continuously running drives, **plus** online periodic execution per `STO-SRS_FW-DIAG-011` | SRS-HW-DIAG-001(b) |
| Configurable DTI range | **2 ms … 100 ms** | [C1] §7.1 |
| Confirmation | The worst-case n-out-of-m confirmation time is **part of** the DTI, not additional to it | [C1] §7.1 |
| PFH consistency | The DTI used here shall be the **same interval** used in the PFH/PFHd calculation of [D1] | [C1] §7.2 |

The DTI lower bound is **2 ms** (not 1 ms) so that the 1 ms confirmation window is not the entire
budget. The 100 ms upper bound is a **Class B** parameter and is **unrelated** to the `≤ 100 ms`
Class A requirement of `STO-SRS_FW-S-005` despite the identical figure.

**Demand-rate adequacy:** the diagnostic rate shall exceed the assumed maximum STO demand rate with an
order-of-magnitude margin. The operating mode is fixed as **high demand / continuous** (> 1 demand per
year, `SRS-HW-S-006`), but a mode classification is **not** a rate: the **numerical** maximum demand
rate remains a system input (§9 item S-1). Until it is supplied, no DC credit can be closed, and the
assumed rate shall be carried as a **limit of use** in [D3].

**Detection and reaction time shall be stated per diagnostic group, never as one figure.** The
credited diagnostics span more than seven orders of magnitude in interval, from one 62.5 µs tick to the
5-year proof-test interval. A single scalar understates the slow groups by a factor of ten or more and
misleads the machine integrator:

| # | Diagnostic group | Detection interval | **Detection + reaction** |
|---|------------------|--------------------|--------------------------|
| G1 | Input acquisition, filtering, A/B sampling | 1 tick … `T_mon` ≤ 20 ms | **≤ 30 ms** |
| G2 | Dark-pulse test loops (channels A and B) | `DTI` 2…100 ms | **≤ 110 ms** at DTI = 100 ms |
| G3 | Supply monitors | `T_mon` ≤ 20 ms | **≤ 30 ms** |
| G4 | **A/B discrepancy** (`STO-SRS_FW-DIAG-002`) | `Tmismatch_max` = **1 s** | **≈ 1.01 s — longest online group** |
| G5 | Demand-time no-PWM verification (`DIAG-011`) | per demand, `T_verify,demand` ≈ 150 ms | **≤ 160 ms after each demand** |
| G6 | Online buffer test | ≥ once per 24 h | **≤ 24 h + 10 ms** |
| G7 | Image CRC, configuration / pin-mode readback | background sweep period per [D2] | **sweep + 10 ms** |
| G8 | Windowed IWDG (`DIAG-012`) | stated maximum detection time | **stated max detection time** |
| G9 | Execution assurance (`DIAG-014`) | per-diagnostic bound | **bound + 10 ms** |
| G10 | **Not covered online** | **PTI = 5 years** | **PTI**, PTC ≥ 99 % |

Each group shall carry **its own** interval into [D1]. Averaging the groups, or applying one group's
interval to another group's failure population, is **prohibited**.

**Process safety time:** this document does **not** fix PST. The firmware **declares** the **longest
online group** — currently G4 at ≈ **1.01 s**. Confirming **longest online group ≤ PST** for the
application is a **condition of use** stated in [D3] and owned by the machine integrator. PST shall
**never** be derived from this diagnostic budget (§9 item S-4). The previously declared single figure
of 110 ms understated the worst online path and is **withdrawn**; where a shorter declared figure is
needed, `Tmismatch_max` shall be reduced — which requires `Tskew,hw,max` first (§9 item S-5) — and
**not** obtained by re-labelling.

**Verification:** Timing-boundary tests over the configurable range; per-group measurement of
detection-to-reaction; trace of **each group's** interval into [D1].

---

#### STO-SRS_FW-DIAG-002 — Channel Discrepancy Monitoring

| Req. No. | STO-SRS_FW-DIAG-002 | Name | Channel Discrepancy Monitoring |
|----------|---------------------|------|--------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-011; [C1] FW-SR-05 | HW source | **SRS-HW-DIAG-002** |

**Description:** The firmware shall compare the two channel observations `STO1_TEST_FB` and
`STO2_TEST_FB` against the **confirmed polarity truth table** (§9 item H-1) and shall latch a
`SAFF` channel-discrepancy fault when the two channels disagree for longer than `Tmismatch_max`.

| Parameter | Requirement |
|-----------|-------------|
| `Tmismatch_max` | **1 s** — the fixed discrepancy window of `SRS-HW-DIAG-002`, adopted 2026-08-05 |
| `Tskew,hw,max` | **Not established**, by decision (§9 item S-5). The constraint `Tskew,hw,max < Tmismatch_max` shall therefore be discharged **by test**: no spurious discrepancy latch across the tolerance corner. **No analysis may reduce `Tmismatch_max` below 1 s** unless the skew is first established |
| Reaction | Latch `SAFF`; assert additive inhibit within `Treact,fw ≤ 10 ms` (`STO-SRS_FW-S-006`); block re-enable; forward the fault code to the RZ/T2M for HMI / EtherCAT display |
| Total fault reaction | `Tmismatch_max + Treact,fw` ≈ **1.01 s** — group G4 of `STO-SRS_FW-DIAG-001`, the **longest online** detection-and-reaction path. This is the value used for PFH and DC calculation in [D1] and the value declared to the machine integrator |

**Discrimination rule — stated in the demand direction, never in electrical levels.** The two terms
used below have exactly the meaning defined in `LXM18H_STO_SC_FW_V2.0` §3.3: **active** = the channel
observation is in the **STO-demanded** direction; **inactive** = it is in the **permit** direction.

| `STO1_TEST_FB` | `STO2_TEST_FB` | Interpretation |
|---|---|---|
| inactive | inactive | Normal operation, **no demand** |
| **active** | **active** | **Valid STO demand** — both channels agree; **not** a fault |
| active | inactive | **Discrepancy** — start the `Tmismatch_max` timer |
| inactive | active | **Discrepancy** — start the `Tmismatch_max` timer |

> **Correction notice (V2.0-a, finding `FSA-STO-001`).** The V2.0 text of this requirement stated that
> «simultaneous **inactive** levels on both channels are a valid STO demand». That is the **opposite**
> of the concept truth table, in which simultaneous **inactive** observations mean *no demand* and
> simultaneous **active** observations are the valid demand. The sentence also mixed the demand
> direction with an electrical level. It is corrected above and **no document in this set shall
> paraphrase this table in electrical terms**.
>
> The **electrical level at the MCU pin** that corresponds to «active» is a separate fact from the
> `STO*_EN` polarity resolved by H-1: it is determined by `IC13` and the tap point. It is a
> configuration-dataset item (`STO-SRS_FW-S-021`), read back and compared at startup, and it is
> carried as open item **H-12** until confirmed against [S1]. **The A/B consistency test cases of [D2]
> shall not be written until H-12 is confirmed.**

**Constraint (observability):** on Rev A60 the Safety-MCU has **no `STO*_EN` readback pin** and there
is **no EDM**. The check is therefore **channel-A-against-channel-B**, never enable-against-feedback.
No design or verification artifact may be written as if `STO*_EN` were readable.

**Verification:** Fault injection per channel; boundary tests at `Tmismatch_max` ± tolerance.

---

#### STO-SRS_FW-S-012 — Support of the Proof Test

| Req. No. | STO-SRS_FW-S-012 | Name | Support of the Proof Test |
|----------|------------------|------|---------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-026 | HW source | SRS-HW-S-007, SRS-HW-S-024 |

**Description:** PTI = **5 years**; proof-test coverage target **≥ 99 %** is inherited from
`SRS-HW-S-007` and is **not** an achieved proof-test-coverage claim in this SRS. Dangerous failure
modes not covered online shall be listed, with their proof-test steps and coverage rationale, in the
software safety manual [D3] and in the FMEDA / proof-test analysis [D1]. The online coverage required
by `STO-SRS_FW-DIAG-008…013` shall be used to **minimise** the proof-test scope. The firmware shall
not require any periodic maintenance action other than those listed in [D3].

During the proof test the firmware shall not obstruct the sequence of `SRS-HW-S-024`: in particular,
step 6 (simulated `P5M_STO` undervoltage) shall raise a diagnostic fault for notification while the
certified hardware safe state is maintained by hardware means.

---

## 3. Technical Data

### 3.1 Platform

#### STO-SRS_FW-S-013 — Safety-MCU Platform

| Req. No. | STO-SRS_FW-S-013 | Name | Safety-MCU Platform |
|----------|------------------|------|---------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-005; [C1] §1.1 | HW source | SRS-HW-DIAG-002, SYS-SC-015 |

**Description:** The firmware shall execute on `IC24` = **STM32C031K4U6** (Arm Cortex-M0+, 16 KB
Flash, 12 KB SRAM **with parity**, LQFP-32), supplied from `P3.3M` (`VDD/VDDA` pin 4, `VSS/VSSA`
pin 5), on control board `TME85332_A60_01`.

`IC24` is a **general-purpose microcontroller**. No safety manual, FMEDA or safety-analysis report is
published for the STM32C0 family, therefore **no MCU-internal hardware mechanism shall be credited as
a safe-state actuator**, and no diagnostic coverage shall be claimed for one. Device features may be
configured as supplementary measures, but the design shall be correct and the coverage claim complete
without them.

The Safety-MCU shall host **no application other than this safety-diagnostic function**. No hardware
memory-protection partitioning is required; the non-credited status-reporting code shall nevertheless
be constrained by bounded WCET, static allocation and explicit memory ownership
(`STO-SRS_FW-FFI-001`).

**Loss of `P3.3M`** shall leave the hardware STO path fully operative (`SRS-HW-S-019`); the firmware
shall raise `SAFF` on recovery.

**Reset domain.** `IC24` pin 6 `PF2-NRST` carries the net `FUSA_RST`, which is **shared** with the
RZ/T2M domain through the supervisor `IC2` and is reachable from connector `CN11.6`. The consequences
for the safety argument, and the obligations that follow, are specified in **`STO-SRS_FW-FFI-006`**
(open item **H-10**). The platform independence claimed above covers memory, CPU, clock and supply —
it does **not** cover reset.

---

#### STO-SRS_FW-S-014 — Clock, Timebase and Clock Security

| Req. No. | STO-SRS_FW-S-014 | Name | Clock, Timebase and Clock Security |
|----------|------------------|------|------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-017; [C1] FW-SR-09/23 | HW source | — |

**Description:**

- `SYSCLK` shall be the **48 MHz HSE** from the `OSC2A` crystal on `PC14`/`PC15`, with the **clock
  security system (CSS) enabled**. The STM32C0 family has no PLL, so the crystal is the only route to
  48 MHz other than the internal 48 MHz RC.
- A CSS trip shall latch a fault and trigger the fault reaction of `STO-SRS_FW-S-024`. No credit is
  taken for any automatic hardware routing of the CSS trip to the output pins.
- The **LSI** shall clock the windowed IWDG (`STO-SRS_FW-DIAG-012`); the **HSI** shall serve as CSS
  fallback and as the diverse reference for the timebase cross-measurement.
- All worst-case execution time (WCET) results shall be established at 48 MHz **by measurement on
  target**, not by estimate.

---

### 3.2 Inputs and outputs

> All pin assignments below are taken from the `TME85332_A60_01` netlist and are **configuration
> items** under `STO-SRS_FW-S-023`. Where [H2] `SYS-SC-015` states `STM_EN_1(PB5) / STM_EN_2(PB6)`,
> that statement contradicts the netlist and is recorded as an open item (§9 item H-6); this
> document uses the netlist-confirmed assignment.

#### STO-SRS_FW-S-015 — Credited Safety Outputs

| Req. No. | STO-SRS_FW-S-015 | Name | Credited Safety Outputs |
|----------|------------------|------|-------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-013; [C1] §5.1, FW-SR-19 | HW source | SRS-HW-S-004, SYS-SC-015 |

**Description:** The **only** physical credited outputs of the firmware are:

| Signal | Pin | Resource | Path | Semantics |
|--------|-----|----------|------|-----------|
| `STM_EN_1` | 30 / `PB6` | **`TIM1_CH3`** | → `IC17` (`74LVC1G32` OR) → `SF_MCU1_EN` → `IC10.OE2` | **Additive inhibit only** |
| `STM_EN_2` | 31 / `PB7` | **`TIM1_CH4`** | → `IC19` (`74LVC1G32` OR) → `SF_MCU2_EN` → `IC11.OE2` | **Additive inhibit only** |

"Additive inhibit" means: the output can command **only toward** the no-torque state and is **not
required** for the hardware to reach the safe state.

**Availability limitation.** The OR second input is the external Safety-PCBA signal `SF_MCU*_1` via
`CN11`, and the external card can additionally clamp `STM_EN_1/2` through `Q6`/`Q7` by raising
`GPI01_FS`/`GPI02_FS`. The additive inhibit is therefore **not a guaranteed-available mechanism** and
shall not be credited as one. The build variant in force shall be an explicit, testable configuration
(§9 item H-4).

**Consequence — no requirement may be allocated to this mechanism as its credited carrier.** Because
this output is explicitly uncredited, `STO-SRS_FW-S-006` cannot discharge a torque-off obligation
through it. What actually carries detection → torque-off, and with what credit, is specified in
**`STO-SRS_FW-S-029`** (open item **H-9**).

---

#### STO-SRS_FW-S-016 — Test Stimulus Outputs

| Req. No. | STO-SRS_FW-S-016 | Name | Test Stimulus Outputs |
|----------|------------------|------|-----------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-009, STO-SC_FW-013 | HW source | SRS-HW-DIAG-001 signal glossary, SYS-SC-015 |

**Description:**

| Signal | Pin | Function |
|--------|-----|----------|
| `STM_STO1_TEST` → `Q1` → `STO1_TEST` | 19 / `PA9` | Channel A opto-path dark-pulse stimulus (loop 1 only) |
| `STM_STO2_TEST` → `Q2` → `STO2_TEST` | 21 / `PA10` | Channel B opto-path dark-pulse stimulus (loop 2 only), **independent** of loop 1 |
| `STM_BUF_TEST_1` | 10 / `PA3` | Output-buffer channel-A test stimulus, applied to unused buffer channels only |
| `STM_BUF_TEST_2` | 14 / `PA7` | Output-buffer channel-B test stimulus, applied to unused buffer channels only |

Buffer-test pulse width shall be narrower than the IGBT minimum dead time and shall not disturb motor
torque (`SYS-SC-015`, `SRS-HW-DIAG-001(b)`).

---

#### STO-SRS_FW-S-017 — Digital Safety Inputs

| Req. No. | STO-SRS_FW-S-017 | Name | Digital Safety Inputs |
|----------|------------------|------|-----------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-013 | HW source | SRS-HW-DIAG-002, SRS-HW-DIAG-004, SRS-HW-DIAG-005 |

**Description:**

| Signal | Pin | Function |
|--------|-----|----------|
| `STO1_TEST_FB` | 22 / `PA11` | Channel A observation — **carries both the test response and the real demand state**; via shared buffer `IC13` (`74LVC2G17`, `P5M_STO`), tapped **upstream** of the `STO1_EN` RC network |
| `STO2_TEST_FB` | 23 / `PA12` | Channel B observation — same properties |
| `STM_BUF_TEST_FB_1` | 7 / `PA0` | Output-buffer channel-A test return |
| `STM_BUF_TEST_FB_2` | 12 / `PA5` | Output-buffer channel-B test return |
| `P5M_STO_DET` (`IC55`) | 28 / `PB4` | Channel-A 5 V rail **digital** comparator flag; normal high, abnormal low; EXTI |
| `P5M_DET` (`IC52`) | 29 / `PB5` | Channel-B 5 V rail **digital** comparator flag; normal high, abnormal low; EXTI |
| `GPI01_FS` | 32 / `PB8` | Arbitration net — **input only** (`STO-SRS_FW-S-022`) |
| `GPI02_FS` | 1 / `PB9` | Arbitration net — **input only** (`STO-SRS_FW-S-022`) |

Each input class shall have its **own** filtering / debouncing rule (window, minimum pulse, edge vs
level). A single uniform debounce shall **not** be applied to all inputs, so that filtering neither
delays detection, nor misses narrow pulses, nor masks an oscillating fault, nor collides with a test
window.

---

#### STO-SRS_FW-S-018 — Analog Safety Inputs

| Req. No. | STO-SRS_FW-S-018 | Name | Analog Safety Inputs |
|----------|------------------|------|----------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-015, STO-SC_FW-016; [C1] FW-SR-06/20 | HW source | SRS-HW-DIAG-005, SYS-SC-012 |

**Description:**

| Signal | Pin | Nominal | Function |
|--------|-----|---------|----------|
| `P5M_STO_DET2` (`R115`/`R116`) | 15 / `PB0` | ≈ 1.49 V | Channel-A 5 V_STO rail range measurement — effective |
| `P3.3M_DET2` (`R414`/`R415` = 10 kΩ/10 kΩ) | 16 / `PB1` | mid-scale ≈ 0x800 | 3.3 V rail signal-path plausibility — **ratiometric, blind to rail deviation on its own** |
| `P5M_DET2` (`R416`/`R417`) | 17 / `PB2` | ≈ 1.49 V | Channel-B 5 V rail range measurement — effective |
| `VREFINT` | internal | per device calibration | Absolute measurement of `VDDA` = `P3.3M` |

The two 5 V rails therefore have **diverse** observation (fast digital edge + independent analog
range). The `P3.3M` rail has **no digital detector**; it is covered by `STO-SRS_FW-DIAG-010`.

---

#### STO-SRS_FW-S-019 — Observability Constraint: No `OE1` Readback

| Req. No. | STO-SRS_FW-S-019 | Name | Observability Constraint: No `OE1` Readback |
|----------|------------------|------|----------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-012; [C1] §2 | HW source | [S1] netlist |

**Description:** `IC24` has **no pin** on `STO1_EN`, `STO2_EN`, `SF_MCU1_EN` or `SF_MCU2_EN`, and
`STO1_TEST_FB` / `STO2_TEST_FB` are tapped **upstream** of the `STO*_EN` RC network. The firmware
therefore has **no direct observation of the actual `OE1` level**.

No requirement, design element, diagnostic or verification case shall be written or credited as if
`OE1` were read back. The only indirect observation of the buffer output-enable state is the
buffer-test return (`STO-SRS_FW-DIAG-011`), through the substitution argument recorded in the Safety
Concept.

---

#### STO-SRS_FW-S-020 — Arbitration Pins are Input-Only

| Req. No. | STO-SRS_FW-S-020 | Name | Arbitration Pins are Input-Only |
|----------|------------------|------|----------------------------------|
| History | 2026-08-05: created for V2.0; renumbered from draft S-022 | | |
| SC source | STO-SC_FW-013; [C1] FW-SR-21 | HW source | [S1] netlist |

**Description:** `GPI01_FS` (`PB8`) and `GPI02_FS` (`PB9`) share their net with `CN11` and with the
bases of `Q6`/`Q7`, whose collectors clamp `STM_EN_1` / `STM_EN_2`. The firmware shall configure both
as high-impedance inputs, shall **never** drive them, and shall verify their mode registers at
startup and periodically. A "configured as output" condition is a **confirmed fault**. Driving them
active would disable the firmware's own additive-inhibit path; this case is part of the output-fault
injection matrix of `STO-SRS_FW-S-003`.

---

#### STO-SRS_FW-S-021 — Pin-Remap Configuration Item

| Req. No. | STO-SRS_FW-S-021 | Name | Pin-Remap Configuration Item |
|----------|------------------|------|-------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-018; [C1] FW-SR-22 | HW source | [S2] RM0490 SYSCFG |

**Description:** The design uses `PA9`, `PA10`, `PA11`, `PA12` as **four independent pads** (pins 19,
21, 22, 23). `SYSCFG_CFGR1.PA11_RMP` and `SYSCFG_CFGR1.PA12_RMP` shall remain **disabled (default)**.
The expected values are part of the configuration dataset (`STO-SRS_FW-S-023`) and shall be read back
at startup (`STO-SRS_FW-DIAG-004`).

**Rationale:** an unintended remap would move the `PA9`/`PA10` I/O onto the feedback pads and silently
couple the test stimulus into the feedback path — a fault that could produce a **false PASS**. On
mismatch the firmware shall enter the safe state and refuse `READY`.

---

#### STO-SRS_FW-S-022 — Configuration Dataset

| Req. No. | STO-SRS_FW-S-022 | Name | Configuration Dataset |
|----------|------------------|------|-----------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-029; [C1] FW-SR-10/14 | HW source | SRS-HW-S-021 |

**Description:** The credited board/diagnostic configuration — pin map, polarities, OE active levels,
the `74LVC1G32` OR fail-safe direction, thresholds, timing parameters, the expected option-byte image
and the **expected GPIO configuration image of every credited pin** (mode, pull, speed, output type,
alternate function) — shall be a **single, centrally managed, compile-time-generated, read-only**
dataset, versioned and CRC-protected, verified at startup. It shall **not** be runtime-changeable and
shall **not** exist as scattered hard-coded constants.

The dataset shall additionally contain:

| Item | Rule |
|------|------|
| **Observation polarity** | The electrical level at each MCU pin corresponding to **active** for `STO1_TEST_FB` / `STO2_TEST_FB` — read back and compared at startup; open item **H-12** |
| **`Treact,cfg`** | The commissioning-time delay-time value. It is **not** `Treact,fw`: `Treact,fw ≤ 10 ms` is a fixed requirement and is not configurable. `Treact,cfg` shall be range-checked at load time against `0 < Treact,cfg ≤ Treact,fw`; a violation makes the dataset **invalid** — safe state and refuse `READY` — and shall **never** be silently clamped |
| **`T_verify,demand`** | The demand-time verification window of `STO-SRS_FW-DIAG-011`, bounded from below per `STO-SRS_FW-S-011` |
| **`Tdefer,max`** and per-diagnostic execution bounds | The bounds evaluated by `STO-SRS_FW-DIAG-014` |
| **POST step classification** | Each POST step marked demand-independent or permit-baseline-dependent (`STO-SRS_FW-DIAG-003`) |

**Single authority.** The **numeric values** of the option bytes, including the BOR level, are defined
in this dataset and **nowhere else**. Where [D3] or any other document states such a value it does so
**by reference**; a restated number that diverges from the dataset is a **document defect** and the
dataset governs.

The GPIO configuration registers of the credited pins shall be **re-read on the diagnostic schedule**
and compared against that image. A mismatch is a **confirmed fault**: latch and enter the safe state.
This check shall be counted in the **diagnostic test interval** and its execution time shall be part
of the Class B budget. **No hardware configuration-lock register is used and no hardware-lock credit
may be taken** — the coverage of this failure mode is derived from the software readback alone.

On CRC failure the firmware shall **downgrade to the safe state and refuse `READY`**.

Consistent with `SRS-HW-S-021`: no software parameter, configuration command or firmware-upgrade
operation may shield, bypass or modify the STO hardware safety logic.

---

#### STO-SRS_FW-S-023 — Option Bytes, Debug and Boot Protection

| Req. No. | STO-SRS_FW-S-023 | Name | Option Bytes, Debug and Boot Protection |
|----------|------------------|------|------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-029; [C1] FW-SR-12/18 | HW source | SRS-HW-S-021 |

**Description:** Production firmware shall enforce and verify at startup:

| Option | Required production value |
|--------|---------------------------|
| `IWDG_SW` | **Hardware mode** — IWDG started by hardware, not stoppable by software |
| `nBOOT_SEL` / boot selection | Fixed to **main-Flash boot**; BOOT0 mis-boot prevented |
| Readout protection (RDP) | Level per the configuration dataset (`STO-SRS_FW-S-022`) |
| Debug interface | Locked per the RDP level |
| BOR level | Per the configuration dataset (`STO-SRS_FW-S-022`) |
| SRAM parity | **Enabled** |
| Reset mode | Per the configuration dataset (`STO-SRS_FW-S-022`) |

The **numeric values** live in the configuration dataset only; [D3] describes them and shall not
restate them. Any mismatch → safe state, refuse `READY`. The field-service unlock / re-lock procedure
shall be defined in [D3].

---

## 4. Operational Readiness and Fault Behaviour

### 4.1 Power-on self-test (POST)

#### STO-SRS_FW-DIAG-003 — POST Completion

| Req. No. | STO-SRS_FW-DIAG-003 | Name | POST Completion |
|----------|---------------------|------|-----------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-022 | HW source | **SRS-HW-DIAG-006**, SRS-HW-DIAG-001(a) |

**Description:** The firmware shall complete the full STO-loop power-on self-test within **≤ 500 ms**
of power application, **before** motor enable is permitted. `READY` shall not be entered unless **all**
POST steps pass. The POST shall cover, as a minimum:

- STO channel open-circuit / short-circuit detection;
- `P5M_STO` and `P5M` over-voltage / under-voltage;
- output-buffer response to the test pulse;
- `STO1_TEST_FB` / `STO2_TEST_FB` feedback mismatch.

Any POST failure shall be treated as a safety-related fault: latch, block motor enable, assert the
additive inhibit. Outputs shall remain safe for the **whole** startup window, and the window duration
shall be stated in [D3].

**Power-up with an STO demand already present is a normal case, not a POST failure.** A machine is
routinely energised with the guard open, so both channels may already be in the demand state when the
Safety-MCU starts. The dark-pulse test loops then have **no permit baseline to depart from** and
cannot produce an observable transition; failing them would latch a fault on a healthy drive at every
such start-up. The firmware shall therefore:

| # | Requirement |
|---|-------------|
| 1 | Classify every POST step in the configuration dataset as **demand-independent** or **permit-baseline-dependent** (`STO-SRS_FW-S-022`) |
| 2 | Execute all demand-independent steps unconditionally; failure of any of them is a POST failure as above |
| 3 | Mark permit-baseline-dependent steps **DEFERRED — not executed and not failed** — while a qualified STO demand is present |
| 4 | **Refuse `READY`** while any step is DEFERRED, and enter `STO_ACTIVE`; the drive shall not be enabled |
| 5 | Execute the deferred steps as soon as the demand is released, **before** granting `READY` |
| 6 | Treat a step still outstanding after **`Tdefer,max`** of **accumulated permit time** as a confirmed fault (`STO-SRS_FW-DIAG-014`), so that a demand pattern cannot hide an untested channel indefinitely |
| 7 | Publish the DEFERRED condition in the report register image, so the state is never silent |

The **≤ 500 ms** budget applies to the steps actually executed.

**Verification:** POST executed with an STO demand asserted before power-up — no fault shall be
latched, `READY` shall be refused, the deferred steps shall run on release, and `Tdefer,max` expiry
shall latch a fault.

---

#### STO-SRS_FW-DIAG-004 — POST — Startup Integrity Gate

| Req. No. | STO-SRS_FW-DIAG-004 | Name | POST — Startup Integrity Gate |
|----------|---------------------|------|--------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-022; [C1] FW-SR-12 | HW source | SRS-HW-DIAG-006 |

**Description:** Before `READY` the firmware shall establish, in order: safe defaults
(`STO-SRS_FW-S-002`); reset-cause read-and-clear (`STO-SRS_FW-S-026`); MCU startup self-diagnostics;
configuration-dataset CRC (`STO-SRS_FW-S-022`); option-byte readback (`STO-SRS_FW-S-023`); pin-mode
readback including the remap check (`STO-SRS_FW-S-021`) and the arbitration-pin mode check
(`STO-SRS_FW-S-020`). Any mismatch → safe state, refuse `READY`.

---

#### STO-SRS_FW-DIAG-005 — POST — Dual Independent Test Loops

| Req. No. | STO-SRS_FW-DIAG-005 | Name | POST — Dual Independent Test Loops |
|----------|---------------------|------|-------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-009, STO-SC_FW-010 | HW source | SRS-HW-DIAG-004, SRS-HW-DIAG-006 |

**Description:** POST shall execute both dynamic opto test loops — loop 1 (`STM_STO1_TEST` →
`STO1_TEST_FB`) and loop 2 (`STM_STO2_TEST` → `STO2_TEST_FB`) — and shall store per-channel results
**separately before any combined decision**. Failure of either loop → refuse `READY`.

Both loops are **permit-baseline-dependent** in the sense of `STO-SRS_FW-DIAG-003`: if a qualified STO
demand is already present at power-up they shall be **DEFERRED, not failed**, `READY` shall be refused,
and they shall run when the demand is released, subject to `Tdefer,max`.

---

#### STO-SRS_FW-DIAG-006 — POST — Supply Check

| Req. No. | STO-SRS_FW-DIAG-006 | Name | POST — Supply Check |
|----------|---------------------|------|---------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-015, STO-SC_FW-016 | HW source | SRS-HW-DIAG-005, SRS-HW-DIAG-006 |

**Description:** POST shall verify `P5M_STO` and `P5M` through **both** the digital detectors and the
analog range monitors and shall cross-check the two observations for plausibility; and shall verify
`P3.3M` per `STO-SRS_FW-DIAG-010`. Any out-of-range or implausible combination → refuse `READY`.

---

#### STO-SRS_FW-DIAG-007 — POST — Output-Buffer Test

| Req. No. | STO-SRS_FW-DIAG-007 | Name | POST — Output-Buffer Test |
|----------|---------------------|------|---------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-013, STO-SC_FW-014 | HW source | SRS-HW-DIAG-006, SYS-SC-015 |

**Description:** POST shall drive `STM_BUF_TEST_1` / `STM_BUF_TEST_2` and verify the returns on
`STM_BUF_TEST_FB_1` / `STM_BUF_TEST_FB_2`. Mismatch → latch, refuse `READY`.

---

### 4.2 Run mode

#### STO-SRS_FW-DIAG-008 — Runtime — Online Opto Test Loops

| Req. No. | STO-SRS_FW-DIAG-008 | Name | Runtime — Online Opto Test Loops |
|----------|---------------------|------|-----------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-009, STO-SC_FW-010; [C1] FW-SR-03/04/15 | HW source | SRS-HW-DIAG-001, SRS-HW-DIAG-004 |

**Description:** Both test loops shall run **online** in `READY` and `DRIVE_RUNNING`, not only at
startup, within the DTI of `STO-SRS_FW-DIAG-001`.

Verification shall be **time-correlated**: a response is valid only inside the settling + sampling
window, and the feedback must **return to baseline**. Per-channel results shall remain separate until
the combined decision.

**Independence and its limit.** The loops are independent in stimulus (`PA9`/`Q1` vs `PA10`/`Q2`) and
in opto/node path. Their feedback legs **share** the external buffer `IC13` and its `P5M_STO` supply —
a hardware common-cause point. That shared element shall be treated as an HW-FMEDA / DFA cut-set item;
the firmware detects it only as both-channel feedback loss or as a `P5M_STO` supply fault, and shall
**not** be credited with detecting it as an independent per-channel fault.

**Reaction:** latch `OPTO_A_FAULT` / `OPTO_B_FAULT`, outputs safe within `Treact,fw`.

---

#### STO-SRS_FW-DIAG-009 — Runtime — Test-Pulse / Real-Demand Discrimination

| Req. No. | STO-SRS_FW-DIAG-009 | Name | Runtime — Test-Pulse / Real-Demand Discrimination |
|----------|---------------------|------|----------------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-010, STO-SC_FW-026; [C1] FW-SR-04/16 | HW source | SRS-HW-DIAG-001(b), SYS-SC-006 |

**Description:**

| Parameter | Requirement |
|-----------|-------------|
| Test-pulse width | **≈ 200 µs candidate**, hard limit **≤ 10 ms**, and narrower than the IGBT minimum dead time for the buffer test |
| Real-demand qualification filter | A demand-direction level lasting **≥ 10 ms** is a real STO demand, **unconditionally** |
| Independence | The real-demand detection path shall be **independent of the test-window logic** |
| Collision handling | A qualified demand arriving inside a test window shall be processed as a demand; the running test shall be **aborted and marked invalid — not FAIL** |
| **Bounding of aborts** | «Invalid» is not «executed». Aborted executions shall be **counted**, and the time since the last **successful** execution shall be bounded, per `STO-SRS_FW-DIAG-014`. An unbounded abort rate would silently violate the DTI of `STO-SRS_FW-DIAG-001` while the firmware still reported healthy |

**Two independent non-interference arguments** shall both be recorded, and the firmware limit shall
**not** be relaxed on the strength of the hardware one:

1. **Firmware:** the test pulse is two orders of magnitude shorter than the demand filter, so it can
   never be qualified as a demand and can never release STO or produce torque.
2. **Hardware (structural):** the `STO*_EN` network is a low-pass whose time constant is orders of
   magnitude longer than the test pulse, so the excursion a 200 µs pulse can produce at `OE1` stays
   far below the confirmed `OE` effective level of **2 V**. The numeric attenuation and its tolerance
   sensitivity live in the hardware analysis evidence and are not restated here. Consistent with
   `SRS-HW-DIAG-001(b)` and `SYS-SC-006`, the pulse width shall stay below 10 % of the `STO1/2_EN`
   filter time constant.

---

#### STO-SRS_FW-DIAG-010 — Runtime — Supply Monitoring

| Req. No. | STO-SRS_FW-DIAG-010 | Name | Runtime — Supply Monitoring |
|----------|---------------------|------|-----------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-015, STO-SC_FW-016; [C1] FW-SR-06/20 | HW source | **SRS-HW-DIAG-005**, SRS-HW-S-019 |

**Description:** The firmware shall monitor the STO supplies **continuously online** with
`T_mon ≤ 20 ms`:

| Rail | Mechanism | Reaction |
|------|-----------|----------|
| `P5M_STO` (Ch A, 5 V) | Digital `P5M_STO_DET` (EXTI, high-priority) **+** independent range monitor `P5M_STO_DET2` | Latch `SUPPLY_FAULT` |
| `P5M` (Ch B, 5 V) | Digital `P5M_DET` (EXTI) **+** independent range monitor `P5M_DET2` | Latch `SUPPLY_FAULT` |
| `P3.3M` (MCU rail) | **Two-part check, both parts must pass:** (a) **absolute** — sample `VREFINT`, compute `VDDA = P3.3M = V_CAL × VREFINT_CAL / VREFINT_meas`, window-check with n-out-of-m confirmation; (b) **signal-path plausibility** — `P3.3M_DET2` shall read mid-scale (≈ 0x800) within tolerance | Latch `SUPPLY_FAULT` on failure of **either** part |

**Rationale for the two-part `P3.3M` check:** `VDD/VDDA` — and therefore `VREF+` — **is** `P3.3M`
itself, so the divided input `P3.3M / 2` yields a **constant** ADC reading and cannot on its own reveal
a rail deviation. Part (b) detects divider, track and ADC-input faults that would otherwise leave part
(a) unverifiable.

The `IC2` supervisor remains the **hardware** undervoltage backstop and shall not be claimed as a
firmware diagnostic. If the `VREFINT` calibration accuracy proves insufficient for the required
window, a **hardware change request** shall be raised rather than the requirement relaxed.

---

#### STO-SRS_FW-DIAG-011 — Runtime — Output-Buffer Diagnosis

| Req. No. | STO-SRS_FW-DIAG-011 | Name | Runtime — Output-Buffer Diagnosis |
|----------|---------------------|------|------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-013, STO-SC_FW-014; [C1] FW-SR-15 | HW source | SRS-HW-DIAG-001(b), SYS-SC-015, SYS-SC-016 |

**Description:** Output-buffer diagnosis shall comprise **both**:

1. **Periodic buffer test** — `STM_BUF_TEST_*` stimulus / return within a validated non-interrupting
   window, at every motor enable/disable cycle and at least once per day for continuously running
   drives, plus online periodic execution inside the DTI. Availability of a suitable window is **not
   guaranteed**; unavailable windows shall be counted and bounded per `STO-SRS_FW-DIAG-014`;
2. **Demand-time verification** — whenever STO is active, the firmware shall verify the **absence of
   PWM activity at the buffer output side**, so that a buffer output-enable stuck-enabled fault is
   detected **at every demand**.

**The verification window `T_verify,demand` is bounded from below, not from above.** The check is
started by the **qualified demand**, but the hardware it observes is permitted to take up to
`T_STO_resp,max` to reach the observed state. Therefore:

`T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`

with `T_STO_resp,max` = the declared **100 ms** (`STO-SRS_FW-S-005`), `T_skew,obs` the observation-path
delay through `IC13` and the input filter, and `T_sample` one confirmation window. The design value is
**`T_verify,demand` = 150 ms**, held as a configuration item (`STO-SRS_FW-S-022`) and subject to
confirmation of `T_skew,obs`. Setting it shorter than `T_STO_resp,max` would report `BUF_FAULT` on
**every** legitimate demand on a healthy drive. This is the **single permitted** Class-A → Class-B
dependency of `STO-SRS_FW-S-011`; it transfers no credit in either direction.

Exceeding `T_verify,demand` means the observation did not confirm torque removal — it does **not** mean
torque is still present. The reaction is the normal diagnostic reaction, subject to
`STO-SRS_FW-S-029`.

**Observation limit (substitution argument).** No Safety-MCU pin reads the `OE1` level or the buffer
output nets directly. The observation is made through the buffer-test return: the test bit shares the
**same output-enable** as the six PWM bits of the same package, so driving the test input active while
reading the return **inactive** proves the package is in high impedance, and the 10 kΩ pull-downs on
the buffer outputs guarantee a defined level while it is. **Per-bit stuck-active failures are not
covered by this observation** — they are covered by the second series buffer in the hardware
architecture. This argument shall be recorded as such and demonstrated by fault injection (forcing
`OE1`/`OE2` enabled under an STO demand); it shall **not** be paraphrased as "the firmware reads the
buffer output".

**Part basis.** The buffers `IC10` / `IC11` are **`SN74LV541ATPWR`** — confirmed 2026-08-05 (§9 item
H-7); the earlier `74HCT541` reference is superseded. The substitution argument above shall be
evaluated against the `SN74LV541A` input thresholds and tristate/pull behaviour.

**Reaction:** latch `BUF_FAULT`, outputs safe within `Treact,fw`.

---

#### STO-SRS_FW-DIAG-012 — Runtime — Windowed Watchdog and Stuck-Pass Defence

| Req. No. | STO-SRS_FW-DIAG-012 | Name | Runtime — Windowed Watchdog and Stuck-Pass Defence |
|----------|---------------------|------|-----------------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-027, STO-SC_FW-028; [C1] FW-SR-09, §9 | HW source | — |

**Description:** The firmware shall provide program-flow / sequence supervision and shall detect a
frozen or runaway scheduler and a silent halt using the **Independent Watchdog (IWDG) in window
mode**:

| Property | Requirement |
|----------|-------------|
| Clock | **LSI**, independent of the main system clock, so the watchdog keeps counting if the main clock stops |
| Arming | **Hardware-started via option byte** (`IWDG_SW` = hardware); not stoppable by software |
| Window | Refresh valid **only** inside the configured `[min, max]` window; refreshing too early (runaway) or too late (stall) forces a reset |
| Stated detection time | A **maximum detection time** shall be stated, derived from the configured window at the **worst-case LSI tolerance in both directions**. It shall **not** be stated against PST |
| Refresh rule | **Token-fed:** refresh only on a **fresh, complete completion-token set** from independent diagnostic modules. A plain boolean "PASS" shall **not** be an accepted interface, and the state machine shall **not** feed the watchdog |
| Timebase cross-check | The LSI period shall be measured against the system clock by timer capture each cycle; an out-of-plausibility result shall **withhold its completion token**, stopping the refresh |
| Reset path | The IWDG reset shall re-enter through safe defaults and reset-cause qualification; it shall never silently clear a latched fault or grant `READY` |
| Independence of RZ/T2M | Liveness supervision shall not rely on the RZ/T2M in any way |

**Coverage claim limitation.** No diagnostic-coverage figure shall be attached to this mechanism until
the fault-injection matrix of [D2] — stuck refresh, token starvation, frozen scheduler, runaway loop,
LSI drift in **both** directions, refresh attempted outside the window — has been executed. Coverage is
claimed as fault-injection-substantiated, never as "stuck-pass solved" by architecture description.

---

#### STO-SRS_FW-DIAG-013 — Runtime — Behaviour on Loss of CPU Control

| Req. No. | STO-SRS_FW-DIAG-013 | Name | Runtime — Behaviour on Loss of CPU Control |
|----------|---------------------|------|----------------------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-028; [C1] FW-SR-19 | HW source | — |

**Description:** Because `IC24` is a general-purpose MCU with no published safety manual or FMEDA
(`STO-SRS_FW-S-013`), **no MCU-internal hardware mechanism shall be credited** with bringing the
credited outputs to the inhibit level. On loss of CPU control the firmware shall rely on the
following chain, in this order:

1. The windowed IWDG of `STO-SRS_FW-DIAG-012`, hardware-started and not stoppable by software, shall
   detect the loss of liveness and reset the MCU.
2. After reset the credited pins shall be inputs and shall drive nothing.
3. The **external** pull-ups on `STM_EN_1` / `STM_EN_2` shall hold the inhibit level while the MCU is
   not driving **and `P3.3M` is present**. This chain shall **not** be credited for loss of `P3.3M`
   itself: the pull-ups are referenced to `P3.3M`, which is also the MCU supply, and the `IC17` /
   `IC19` OR gates are supplied from the same rail. Loss of `P3.3M` is covered solely by the hardware
   `OE1` path (`SRS-HW-S-019`) — see `STO-SRS_FW-S-002` and §9 item **H-10**.
4. On restart the safe defaults of `STO-SRS_FW-S-002` shall be applied before anything else and the
   fault shall be latched (`STO-SRS_FW-S-026`).

`STM_EN_1` (`PB6`) and `STM_EN_2` (`PB7`) shall additionally be driven as **`TIM1_CH3` / `TIM1_CH4`**
outputs with idle states set to the inhibit level (`OIS3 = OIS4 = 1`, matching the `R68 ∥ R431`
pull-up to `P3.3M`). This configuration is a **supplementary measure only**. While TIM1 owns these
pins the firmware shall change them **only** through the timer's forced-output modes, never through
the GPIO output register.

**Credit limitation:** **no** diagnostic coverage and **no** reaction time shall be claimed for the
TIM1 break path. Verification of that path is limited to **non-interference** — it shall never be
capable of driving a credited pin to the permit level. The detection time for loss of CPU control is
the **stated watchdog maximum detection time**; it shall not be described as immediate.

**Verification:** Watchdog-reset path test (reset → pin state → pull-up level measured on
`STM_EN_1/2`); runaway-loop and frozen-scheduler injection; negative test showing the TIM1
configuration cannot assert a permit level.

---

#### STO-SRS_FW-DIAG-014 — Diagnostic Execution Assurance

| Req. No. | STO-SRS_FW-DIAG-014 | Name | Diagnostic Execution Assurance |
|----------|---------------------|------|---------------------------------|
| History | 2026-08-05: created for V2.0-a in response to `FSA-STO-009` | | |
| SC source | STO-SC_FW-042 | HW source | SRS-HW-DIAG-001 |

**Description:** Every diagnostic-coverage figure in [D1] presumes that the diagnostic **actually
executed** within its stated interval. Several mechanisms in this specification legitimately allow a
diagnostic **not** to run — an aborted-and-invalid test (`STO-SRS_FW-DIAG-009`), an unavailable
non-interrupting buffer-test window (`STO-SRS_FW-DIAG-011`), a deferred permit-baseline POST step
(`STO-SRS_FW-DIAG-003`), and non-interference deferral. Each is individually correct and collectively
**unbounded**: because «not executed» is not «failed», a diagnostic could be postponed indefinitely
while the firmware still reported healthy, silently violating the interval of `STO-SRS_FW-DIAG-001`
and rendering the DC in [D1] unearned.

The firmware shall therefore, for **every** credited diagnostic:

| # | Requirement |
|---|-------------|
| 1 | Maintain `t_since_last_success` — the time since the last **successful completion**, not since the last attempt |
| 2 | Compare it against a per-diagnostic bound held in the configuration dataset, derived from and **≤** that diagnostic's interval in the group table of `STO-SRS_FW-DIAG-001`, with a stated margin |
| 3 | Maintain counters for attempts, successful completions, aborted-invalid, deferred and skipped-no-window executions, persisted across resets where the diagnostic spans resets |
| 4 | Latch a **confirmed fault** `DIAG_STALE_FAULT` when a bound is exceeded, with the reaction of `STO-SRS_FW-S-024` within `Treact,fw`. This shall **not** be implemented as a warning or as a retry |
| 5 | Latch a confirmed fault when the abort/skip ratio exceeds a configured threshold — a diagnostic that is usually aborted is a diagnostic that is not there |
| 6 | Apply `Tdefer,max`, measured in **accumulated permit time**, to deferred permit-baseline POST steps, so that a continuous demand does not consume the allowance |
| 7 | Publish the counters and the stale / deferred condition in the report register image, so that the condition is **visible before** it becomes a fault |

**Scope limit.** This requirement does not make a diagnostic run; it makes the **absence** of a
diagnostic detectable and bounded. **No diagnostic coverage shall be claimed for it** — it is the
precondition that makes the other DC claims admissible.

**Verification:** Fault injection holding a buffer-test window permanently unavailable; a demand held
asserted across a full `Tdefer,max`; continuous test collisions. Each shall produce
`DIAG_STALE_FAULT` within the configured bound. Recorded in [D2].

---

### 4.3 Fault mode

#### STO-SRS_FW-S-024 — Fault Reaction Sequence

| Req. No. | STO-SRS_FW-S-024 | Name | Fault Reaction Sequence |
|----------|------------------|------|-------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-019; [C1] §8 | HW source | SRS-HW-S-005, SRS-HW-DIAG-002 |

**Description:** On a confirmed diagnostic fault, supply fault, or program-flow / IWDG event the
firmware shall execute, in this fixed order:

1. **Reach the safe state** — register-level output of the additive inhibit + set the fault latch,
   within `Treact,fw ≤ 10 ms`;
2. **Record** — persist the minimal fault record (`STO-SRS_FW-S-025`);
3. **Publish** — make the fault event and full context available in the SPI-slave register image for
   the RZ/T2M master to poll, for HMI and EtherCAT display;
4. **Block** re-enable until the authorized reset procedure of `STO-SRS_FW-S-007`.

**Post-detection policy (confirmed 2026-08-05, §9 item S-3):** the reaction is **stop and torque off**,
**latched**. There shall be **no continued operation in a degraded state** and no annunciate-and-continue
mode. Consequently no MTTR-based fault-accumulation term applies to **detected** faults; **undetected**
faults remain covered by the proof test (PTI = 5 years, `STO-SRS_FW-S-012`) and not by this policy.

**ISR discipline:** the supply-fault ISR shall be minimal and non-blocking — latch and force outputs
safe only. No Flash operation shall be performed in a fault ISR. Variables shared with an ISR shall be
`volatile`.

---

#### STO-SRS_FW-S-025 — Fault Persistence

| Req. No. | STO-SRS_FW-S-025 | Name | Fault Persistence |
|----------|------------------|------|-------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-019; [C1] §8 | HW source | SRS-HW-S-010, SRS-HW-NS-001 |

**Description:** The persistent carrier shall be a **reserved Flash area** holding a **minimal fault
record only**: fault code, reset cause, uncontrolled-reset counter, CRC. The sequence is fixed as
**safe state first, persistence second**. Any persistence failure shall not weaken the fault latch or
the safe output state. Detailed log structure, wear budget and write-sequence evidence are maintained
in the implementation and V&V artifacts and summarised in [D3].

---

#### STO-SRS_FW-S-026 — Reset-Cause Qualification and Restart Limitation

| Req. No. | STO-SRS_FW-S-026 | Name | Reset-Cause Qualification and Restart Limitation |
|----------|------------------|------|---------------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-021; [C1] FW-SR-17 | HW source | SRS-HW-S-010, SRS-HW-S-020 |

**Description:** At every startup the firmware shall read and then clear the MCU reset-cause flags.

| Reset cause | Path |
|-------------|------|
| Power-on / BOR, `NRST` pin, authorized commanded reset | Normal startup path |
| **Uncontrolled reset** — IWDG, hard-fault escalation, unexpected software reset | Direct to `DIAGNOSTIC_FAULT` after safe defaults |

A previously latched fault shall be **restored, not cleared**, by any reset. The firmware shall
maintain a **consecutive-uncontrolled-reset counter**; above a configured threshold the fault becomes
**permanent**, clearable only by an authorized external procedure defined in [D3].

---

#### STO-SRS_FW-S-029 — Detection-to-Torque-Off Carrier and Its Credit Status

| Req. No. | STO-SRS_FW-S-029 | Name | Detection-to-Torque-Off Carrier and Its Credit Status |
|----------|------------------|------|--------------------------------------------------------|
| History | 2026-08-05: created for V2.0-a in response to `FSA-STO-002` | | |
| SC source | STO-SC_FW-040 | HW source | **SRS-HW-S-004** (subject to §9 item H-11) |

**Description:** This requirement states, in one place, **what removes torque after the firmware
detects a fault** and **how much safety credit that carrier has**.

**The gap it records.** `STO-SRS_FW-S-006` obliges the firmware to assert the additive inhibit within
`Treact,fw ≤ 10 ms`, while `STO-SRS_FW-S-015` states that the additive inhibit is **not a
guaranteed-available mechanism** and takes **no credit** for it. A requirement whose only named carrier
is explicitly uncredited has, in effect, **no credited carrier**.

| Carrier | Mechanism | Availability | Credit today |
|---------|-----------|--------------|--------------|
| A | Additive inhibit to `OE2` (`STO-SRS_FW-S-015`) | Build-variant dependent (§9 item H-4) | **None claimed** |
| B | Drive stop requested through the non-safety link (`STO-SRS_FW-FFI-002`) | RZ/T2M is QM; link is non-safety | **None — and none is claimable** |
| C | Watchdog reset of `IC24` (`STO-SRS_FW-DIAG-012`) | Only for fault classes that stop the token set | Credited for CPU halt / runaway only |
| D | Hardware `OE1` demand path | Always | Credited — but it answers a **demand**, not a **detection** |

**Requirements:**

| # | Requirement |
|---|-------------|
| 1 | For a diagnostic detection occurring while **no** STO demand is present, the firmware shall claim **only** what `STO-SRS_FW-S-001` credits it with: **revealing** the fault, **latching** it, and **blocking re-enable**. It shall **not** be specified, described or verified as removing torque |
| 2 | `Treact,fw` shall be understood and measured as a **latency to the internal reaction**, never as a torque-off time |
| 3 | [D1] shall **either** retain a fault-accumulation term for firmware-detected faults **or** credit them for annunciation and blocked re-enable only, until a credited carrier exists. The «no MTTR term for detected faults» policy of `STO-SRS_FW-S-024` presumes the drive actually stops |
| 4 | [D3] shall **not** tell the machine integrator that a firmware-detected fault removes torque (`STO-SRS_FW-NS-007` condition 5) |
| 5 | Nomination of a credited carrier is a **hardware** decision and is carried as §9 item **H-9**; it is an entry condition of Gate 1 |

**Verification:** Documentary — review of [D1] against requirement 3 and of [D3] against requirement 4;
review of every artifact that cites `Treact,fw` against requirement 2. This requirement cannot be
closed by the firmware side alone.

---

## 5. Freedom From Interference (FFI)

> **FFI concept change.** In V2.0 freedom from interference is achieved **structurally** — separate
> silicon, separate supply rail, separate clock, and a single application on the Safety-MCU — not by
> privilege separation on a shared core. The requirements below are therefore about **boundary
> discipline**, not about memory-protection configuration.

#### STO-SRS_FW-FFI-001 — Single-Application Safety-MCU

| Req. No. | STO-SRS_FW-FFI-001 | Name | Single-Application Safety-MCU |
|----------|--------------------|------|-------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-031; [C1] §1.3, §4.3 | HW source | SRS-HW-S-012 |

**Description:** The Safety-MCU shall host **only** the safety-diagnostic function. No motion-control,
communication-stack or user application shall be linked into the same binary.

The non-credited status-reporting code shall not interfere with the credited task and shall be
constrained by: bounded WCET inside the per-tick budget, **static allocation only** (no dynamic memory,
no recursion), and **explicit memory ownership** — the credited core and the reporting layer shall not
share mutable state except through a single, defined, one-directional publication buffer.

---

#### STO-SRS_FW-FFI-002 — RZ/T2M Link is Non-Safety

| Req. No. | STO-SRS_FW-FFI-002 | Name | RZ/T2M Link is Non-Safety |
|----------|--------------------|------|----------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-032, STO-SC_FW-033; [C1] FW-SR-11, §10 | HW source | SRS-HW-S-012, SRS-HW-NS-001, SRS-HW-DIAG-004 |

**Description:** The link to the RZ/T2M is **SPI1 with the RZ/T2M as master and the Safety-MCU as
slave** (`PA1`/`PA2`/`PA6`, chip-select `SPI_SSL01_STM` on `PA4`). The Safety-MCU **cannot initiate a
transfer**; all reporting is **master-polled**.

| Rule | Requirement |
|------|-------------|
| Purpose | Status / fault display and history logging **only** |
| Credit | **None** — no liveness credit, no DC credit, no safe-state path |
| Safety timing | No safety timing shall depend on this link |
| Decision locality | **All** runtime safety decisions — demand qualification, fault confirmation, latching, additive inhibit — shall be taken **locally inside the Safety-MCU boundary** |
| Robustness | Register image with version, type, sequence, length, payload and **CRC-16** — this protects the *report*, not a safety claim |
| Ordering | Local outputs shall already be safe **before** the event is published for polling; an unpolled event is a reporting loss, never a safety loss |
| Reset requests | A reset command from the RZ/T2M shall be accepted **only** with an explicit key **and** safe preconditions |
| **Re-enable authorization** | The external authorization for `READY → DRIVE_RUNNING` and for fault reset also arrives on this link. It shall satisfy the five properties of `STO-SRS_FW-S-007`, of which the two structural ones are: an authorization can only **release** an interlock, never assert one; and it is **necessary but not sufficient**. **No residual-error-rate budget, black/white-channel argument or safety-communication credit is claimed for it** — the argument is consequence-bounding, not integrity-bounding, and shall be verified by the negative tests of [D2] |
| Failure handling | CRC / sequence / timeout errors shall be counted for maintenance; **loss or corruption of the link shall have no STO safety consequence** |

**Boundary guard:** if a credited safety function is ever placed on this link, it re-enters the safety
boundary and a full safety-communication concept (black/white channel, residual-error-rate budget,
timeout/fault model, validation) becomes mandatory. That is **explicitly excluded**.

---

#### STO-SRS_FW-FFI-003 — `Treact,cfg` Delay-Time Configuration Item

| Req. No. | STO-SRS_FW-FFI-003 | Name | `Treact,cfg` Delay-Time Configuration Item |
|----------|--------------------|------|-----------------------------------------|
| History | 2026-08-05: created for V2.0; V2.0-a: renamed from `Treact` and bounded | | |
| SC source | STO-SC_FW-029, STO-SC_FW-036; [C1] FW-SR-14, §7.2 | HW source | SRS-HW-S-021 |

**Description:** The **`Treact,cfg`** delay-time setting shall be supplied at **commissioning**, held
**read-only**, versioned and CRC-protected, and shall **not** be runtime-changeable over the link. On a
missing, stale, CRC-failed or out-of-range value the firmware shall **downgrade to the safe state and
refuse `READY`**. The Class B budget shall be re-verified whenever the configuration changes. Because
the value is never accepted from the link at runtime, the link remains non-safety.

**`Treact,cfg` is not `Treact,fw`.** `Treact,fw ≤ 10 ms` (`STO-SRS_FW-S-006`) is a **fixed requirement**
and is **not** configurable. The item specified here is bounded by it:

`0 < Treact,cfg ≤ Treact,fw`

A dataset violating that range is **invalid** — safe state and refuse `READY` — and shall **never** be
silently clamped. The V2.0 name `Treact` for both quantities is withdrawn.

**Verification:** load-time range-check tests at, below and above the bound; confirmation that no
document uses the bare name `Treact` for either quantity.

---

#### STO-SRS_FW-FFI-004 — Interrupt Discipline and Event-Rate Bounds

| Req. No. | STO-SRS_FW-FFI-004 | Name | Interrupt Discipline and Event-Rate Bounds |
|----------|--------------------|------|---------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-028; [C1] §9 | HW source | — |

**Description:** Supply-fault and feedback-edge EXTI handlers shall only **record an event** (source +
timestamp) and set a flag. Confirmation, latching and the output decision shall be taken in the
periodic task, so that n-out-of-m confirmation stays on **one** code path and an interrupt storm cannot
starve the credited cyclic task.

Each EXTI source shall have a **bounded event rate**; exceeding it is itself a confirmed fault
(oscillating / chattering input) and shall be latched.

---

#### STO-SRS_FW-FFI-005 — Build-Variant Exclusivity

| Req. No. | STO-SRS_FW-FFI-005 | Name | Build-Variant Exclusivity |
|----------|--------------------|------|---------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-032; [C1] §10 | HW source | [H2] SYS-SC-008 |

**Description:** `SPI_MISO0_FS` is also driven by the non-tristate buffer `IC64` toward the external
Safety PCBA. `IC24` and the external Safety PCBA are therefore **mutually exclusive build variants**.
The firmware shall **not** be written to tolerate both being present. The variant in force shall be
stated explicitly in [D3] and shall be exercised as a **testable** case in the V&V configuration
matrix — never as an implicit assumption.

---

#### STO-SRS_FW-FFI-006 — Reset-Domain Independence and Diagnostic-Layer Presence

| Req. No. | STO-SRS_FW-FFI-006 | Name | Reset-Domain Independence and Diagnostic-Layer Presence |
|----------|--------------------|------|----------------------------------------------------------|
| History | 2026-08-05: created for V2.0-a in response to `FSA-STO-004` | | |
| SC source | STO-SC_FW-041 | HW source | [S1] netlist, SRS-HW-S-012 |

**Description:** `STO-SRS_FW-FFI-001` establishes independence of **memory, CPU, clock and supply**. It
does **not** establish independence of the **reset domain**. `IC24` pin 6 `PF2-NRST` carries the net
`FUSA_RST`, which is shared with the RZ/T2M domain through the supervisor `IC2` and is reachable from
connector `CN11.6`.

**Failure mode.** A QM-side agent — RZ/T2M firmware, a supervisor fault, a service tool or a connector
fault — may hold `IC24` in reset or reset it repeatedly. While that condition persists:

| Effect | Firmware-detectable? |
|--------|----------------------|
| Every credited diagnostic stops executing | **No** — there is no CPU to notice |
| `STM_EN_1/2` are held at the inhibit level by the external pull-ups | — (outputs remain safe) |
| The Flash-persisted uncontrolled-reset counter of `STO-SRS_FW-S-026` never increments — it requires code execution | **No** |
| The report register image stops updating | Only by the **QM** RZ/T2M, which carries no credit |
| The diagnostic coverage claimed in [D1] is **entirely absent** | **No** |

The outputs remain safe; what is lost, silently, is the **whole diagnostic layer**. Under
EN ISO 13849-1 Category 3 the single-fault detection required at or before the next demand is not
generated at all, and nothing inside the boundary can report the loss.

**Requirements:**

| # | Requirement | Owner |
|---|-------------|-------|
| 1 | It shall be established against [S1] whether any QM-side or externally accessible agent can assert `FUSA_RST`, including the `IC2` behaviour and the `CN11.6` accessibility | Hardware (§9 item **H-10**) |
| 2 | If it can, either the reset of `IC24` shall be made **independent** of the QM domain, or an **out-of-boundary liveness check** shall be provided — an aliveness signal from `IC24` observed by a credited element, **not** by the RZ/T2M | Hardware |
| 3 | Until 1 and 2 are resolved, [D1] shall **not** claim the firmware diagnostic coverage unconditionally: «Safety-MCU present, powered and out of reset» shall be a **stated precondition** of that coverage | [D1] |
| 4 | The condition shall appear as an explicit **not-covered** entry in the DU → DD mapping, and as a condition of use in [D3] (`STO-SRS_FW-NS-007` condition 7) | [D1], [D3] |
| 5 | The firmware shall publish a **reset counter** and an **uptime** value in the report register image so that an external observer *can* notice the condition, while claiming **no credit** for that observation | Firmware |

**What the firmware cannot promise.** No firmware measure can close this: a diagnostic layer cannot
diagnose its own absence, and the observation must come from outside the boundary. This requirement
records the gap so that it is not mistaken for a covered case.

**Verification:** Requirements 1–2 are an entry condition of **Gate 2**. Requirement 5 is verified by
test in [D2]: assert `FUSA_RST` externally and confirm that outputs stay safe, that no false healthy
report is produced, and that the reset counter and uptime reveal the event after release.

---

## 6. Non-Functional Requirements

#### STO-SRS_FW-NS-002 — Coding Standard and Static Analysis

| Req. No. | STO-SRS_FW-NS-002 | Name | Coding Standard and Static Analysis |
|----------|-------------------|------|-------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-034 | HW source | — |

**Description:** All credited code shall comply with a **MISRA C:2023** subset, with **no dynamic
memory, no recursion, no exceptions and no variadic functions**, formatted per the repository
`.clang-format`, with Doxygen on public APIs. Static analysis shall resolve **100 %** of Mandatory and
Required findings; Advisory deviations shall be individually justified and recorded.

---

#### STO-SRS_FW-NS-003 — Structural Coverage

| Req. No. | STO-SRS_FW-NS-003 | Name | Structural Coverage |
|----------|-------------------|------|---------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-034 | HW source | — |

**Description:** **Statement and branch/decision coverage** shall be achieved on the credited core.
MC/DC is **not mandated at SC 2** but is recommended for the most critical decision logic (demand
qualification, fault confirmation, latch, output driver). Coverage shortfalls shall be individually
justified.

The instrumented and the production build shall be shown to be **timing-comparable**, or the coverage
run shall be declared non-representative of the timing budget of `STO-SRS_FW-NS-005`; coverage
instrumentation shall never be used as evidence that the budget of §9 item **S-6** is met.

---

#### STO-SRS_FW-NS-004 — Tool Qualification

| Req. No. | STO-SRS_FW-NS-004 | Name | Tool Qualification |
|----------|-------------------|------|--------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-034 | HW source | — |

**Description:** Compiler, linker and static analyser shall be covered by confidence-from-use evidence
or by tool qualification per EN IEC 61508-3 / IEC 61508-3 §7.4.4. The exact tool versions used for the
production binary shall be recorded and frozen; no other version shall be used for production builds.

---

#### STO-SRS_FW-NS-005 — Resource and Timing Budget

| Req. No. | STO-SRS_FW-NS-005 | Name | Resource and Timing Budget |
|----------|-------------------|------|-----------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-023; [C1] §7.1 | HW source | — |

**Description:**

| Item | Budget |
|------|--------|
| Base sampling / computation period | **62.5 µs** (16 kHz) |
| Per-tick cycle budget | **3000 CPU cycles** at 48 MHz |
| Credited cyclic task incl. ISR preemption | **≤ 60 %** of the tick (≤ 1800 cycles) |
| Fault confirmation | **n-out-of-m** over consecutive 62.5 µs samples; candidate 12-of-16 within a **1 ms** confirmation window |

All budgets shall be **verified by measurement on target**, not by estimate. The per-module WCET
breakdown is maintained in the implementation and V&V artifacts.

**The budget is an allocation, not a demonstration.** 1800 cycles per 62.5 µs tick on a Cortex-M0+ with
Flash wait states, and the whole credited core within **16 KB Flash / 12 KB SRAM**, are **asserted and
not yet demonstrated**. A per-module WCET and footprint estimate for the full credited workload — F1
acquisition and per-input filtering, two diagnostic engines, A/B consistency, ADC and `VREFINT`
handling, token management, background image CRC, periodic GPIO-configuration readback, execution
assurance, watchdog service and the reporting layer — shall be produced and compared against these
budgets (§9 item **S-6**, entry condition of Gate 3).

If a budget cannot be met, the response shall be, in this order of preference: (a) reduce the claimed
DC in [D1]; (b) raise the base period with a corresponding change to the affected group intervals of
`STO-SRS_FW-DIAG-001`; (c) raise a hardware change request. Each shall carry an impact analysis. **A
credited diagnostic shall never be dropped, thinned or lengthened silently to fit the budget.**

---

#### STO-SRS_FW-NS-006 — Configuration Management and Traceability

| Req. No. | STO-SRS_FW-NS-006 | Name | Configuration Management and Traceability |
|----------|-------------------|------|--------------------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-034 | HW source | SRS-HW-S-023 |

**Description:** Version control with branching and tagging; semantic versioning; every commit linked
to a ticket ID; **bi-directional traceability** SRS ↔ SC ↔ code ↔ test. Release artifacts shall be
signed and CRC-protected.

---

#### STO-SRS_FW-NS-007 — Software Safety Manual

| Req. No. | STO-SRS_FW-NS-007 | Name | Software Safety Manual |
|----------|-------------------|------|------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-034; [C1] §11 | HW source | SRS-HW-S-023, SRS-HW-S-024 |

**Description:** [D3] shall document at minimum: diagnostic limitations and what is **not** covered
online; timing assumptions and the stated watchdog maximum detection time; re-enable and fault-reset
rules; the debug/boot protection and field-service unlock/re-lock procedure; the permanent-fault clear
procedure; the Flash fault-record wear budget; the build variant in force; and the proof-test steps
allocated to firmware.

[D3] shall additionally state the following **conditions and limits of use**:

| # | Condition / limit of use | Origin |
|---|--------------------------|--------|
| 1 | The **declared** STO response time is **100 ms**. The machine integrator shall size stopping performance and safety distances against 100 ms, not against the 30 ms typical | `STO-SRS_FW-S-005`, §9 item S-2 |
| 2 | The drive **declares** its diagnostic detection-and-reaction time **per diagnostic group**; the value the integrator shall use is the **longest online group**, currently the channel-discrepancy group at ≈ **1.01 s**. The integrator shall confirm **longest online group ≤ PST**. The drive does not fix PST. The previously stated single figure of 110 ms is **withdrawn** | `STO-SRS_FW-DIAG-001`, §9 item S-4 |
| 3 | The **assumed maximum STO demand rate** under which the diagnostic interval is adequate shall be stated as a numerical limit of use; operation above it invalidates the DC argument | `STO-SRS_FW-DIAG-001`, §9 item S-1 |
| 4 | Detected faults lead to **stop and torque off, latched**. There is no degraded-operation mode; the drive shall be repaired before re-enable | `STO-SRS_FW-S-024`, §9 item S-3 |
| 5 | A firmware-detected fault is **revealed and re-enable is blocked**; [D3] shall **not** state that it removes torque, because the detection-to-torque-off carrier is currently **uncredited** | `STO-SRS_FW-S-029`, §9 item H-9 |
| 6 | **Unintended STO activation.** A diagnostic fault causes an **immediate, unannounced** torque-off. For applications with suspended or gravity-loaded axes, or where an uncontrolled stop is itself hazardous, the machine builder shall provide external means (brake, counterweight, mechanical retention) — the drive provides **no controlled-stop-before-STO** behaviour and gives no advance warning | `STO-SRS_FW-S-024` |
| 7 | The firmware diagnostic coverage is claimed **only while the Safety-MCU is present, powered and out of reset**. That condition is **not firmware-detectable**; where the installation can assert `FUSA_RST` from outside the safety boundary, the integrator shall prevent it | `STO-SRS_FW-FFI-006`, §9 item H-10 |
| 8 | Diagnostics may be **deferred** while STO is continuously demanded; a drive left in permanent demand will refuse `READY` rather than run untested | `STO-SRS_FW-DIAG-003`, `DIAG-014` |

---

## 7. Requirements for Installation and Maintenance

#### STO-SRS_FW-S-027 — Firmware Update Protection

| Req. No. | STO-SRS_FW-S-027 | Name | Firmware Update Protection |
|----------|------------------|------|----------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-034 | HW source | SRS-HW-S-021 |

**Description:** The safety firmware binary shall be CRC-protected and signed. Any integrity failure
during update shall abort the update and retain the previous valid image. No firmware-upgrade
operation shall be able to shield, bypass or modify the STO hardware safety logic.

---

#### STO-SRS_FW-S-028 — Commissioning and Field Service

| Req. No. | STO-SRS_FW-S-028 | Name | Commissioning and Field Service |
|----------|------------------|------|----------------------------------|
| History | 2026-08-05: created for V2.0 | | |
| SC source | STO-SC_FW-034 | HW source | SRS-HW-S-023, SRS-HW-S-024 |

**Description:** Commissioning shall include a full STO function verification (both channels
individually and simultaneously), the anti-restart check and the diagnostic display check. Field
service that requires debug unlock shall follow the authorized procedure of [D3] and shall re-lock
before returning the drive to service; the action shall be recorded.

---

## 8. Traceability Matrix (Summary)

| SRS requirement | SC design element | HW source | Verification method |
|-----------------|-------------------|-----------|---------------------|
| STO-SRS_FW-S-001 | STO-SC_FW-002/003 | SRS-HW-S-004, SYS-SC-007 | Design review |
| STO-SRS_FW-S-002 | STO-SC_FW-014/020 | SRS-HW-S-002, S-019 | Oscilloscope + inspection |
| STO-SRS_FW-S-003 | STO-SC_FW-002 | SRS-HW-S-002, S-012, S-020 | Output-fault injection matrix |
| STO-SRS_FW-S-004 | STO-SC_FW-002 | SRS-HW-S-008 | Fault injection |
| STO-SRS_FW-S-005 | STO-SC_FW-024 | SRS-HW-S-003 | Documentary + HW measurement |
| STO-SRS_FW-S-006 | STO-SC_FW-025 | **SRS-HW-S-004** | Fault injection + timing |
| STO-SRS_FW-S-007 | STO-SC_FW-019/021 | SRS-HW-S-005, S-010, S-020 | Fault injection + power cycle |
| STO-SRS_FW-S-008 | STO-SC_FW-004 | SRS-HW-S-006 | Review |
| STO-SRS_FW-S-009 | STO-SC_FW-004 | SRS-HW-S-008, S-009 | FMEDA |
| STO-SRS_FW-S-010 | STO-SC_FW-030 | SYS-SC-015 | Lifecycle audit |
| STO-SRS_FW-S-011 | STO-SC_FW-024/025/026 | SRS-HW-S-003, S-004 | Review |
| STO-SRS_FW-S-012 | STO-SC_FW-026 | SRS-HW-S-007, S-024 | Proof-test procedure review |
| STO-SRS_FW-S-013 | STO-SC_FW-005 | SYS-SC-015 | Review |
| STO-SRS_FW-S-014 | STO-SC_FW-017 | — | Measurement + fault injection (CSS) |
| STO-SRS_FW-S-015 | STO-SC_FW-013 | SYS-SC-015 | Netlist review + fault injection |
| STO-SRS_FW-S-016 | STO-SC_FW-009/013 | SRS-HW-DIAG-001 | Integration test |
| STO-SRS_FW-S-017 | STO-SC_FW-013 | SRS-HW-DIAG-002/004/005 | Netlist review + integration test |
| STO-SRS_FW-S-018 | STO-SC_FW-015/016 | SRS-HW-DIAG-005 | Integration test |
| STO-SRS_FW-S-019 | STO-SC_FW-012 | [S1] | Design review |
| STO-SRS_FW-S-020 | STO-SC_FW-013 | [S1] | Negative test |
| STO-SRS_FW-S-021 | STO-SC_FW-018 | [S2] | Startup readback test |
| STO-SRS_FW-S-022 | STO-SC_FW-029 | SRS-HW-S-021 | CRC corruption test |
| STO-SRS_FW-S-023 | STO-SC_FW-029 | SRS-HW-S-021 | Option-byte mismatch test |
| STO-SRS_FW-S-024 | STO-SC_FW-019 | SRS-HW-S-005 | Fault injection + timing |
| STO-SRS_FW-S-025 | STO-SC_FW-019 | SRS-HW-S-010 | Power-cycle test |
| STO-SRS_FW-S-026 | STO-SC_FW-021 | SRS-HW-S-010, S-020 | Reset-cause injection |
| STO-SRS_FW-S-027 | STO-SC_FW-034 | SRS-HW-S-021 | Update abort test |
| STO-SRS_FW-S-028 | STO-SC_FW-034 | SRS-HW-S-023, S-024 | Procedure review |
| STO-SRS_FW-S-029 | **STO-SC_FW-040** | SRS-HW-S-004 (see H-11) | Documentary review of [D1] and [D3] |
| STO-SRS_FW-DIAG-001 | STO-SC_FW-025 | **SRS-HW-DIAG-001** | Timing-boundary test + FMEDA trace |
| STO-SRS_FW-DIAG-002 | STO-SC_FW-011 | **SRS-HW-DIAG-002** | Fault injection + boundary test |
| STO-SRS_FW-DIAG-003 | STO-SC_FW-022 | **SRS-HW-DIAG-006** | Startup timing measurement |
| STO-SRS_FW-DIAG-004 | STO-SC_FW-022 | SRS-HW-DIAG-006 | Negative test per item |
| STO-SRS_FW-DIAG-005 | STO-SC_FW-009/010 | SRS-HW-DIAG-004/006 | Fault injection |
| STO-SRS_FW-DIAG-006 | STO-SC_FW-015/016 | SRS-HW-DIAG-005/006 | Fault injection |
| STO-SRS_FW-DIAG-007 | STO-SC_FW-013/014 | SRS-HW-DIAG-006 | Fault injection |
| STO-SRS_FW-DIAG-008 | STO-SC_FW-009/010 | SRS-HW-DIAG-001/004 | Fault injection |
| STO-SRS_FW-DIAG-009 | STO-SC_FW-010/026 | SRS-HW-DIAG-001(b) | Timing-boundary + torque-disturbance test |
| STO-SRS_FW-DIAG-010 | STO-SC_FW-015/016 | **SRS-HW-DIAG-005** | Rail injection test |
| STO-SRS_FW-DIAG-011 | STO-SC_FW-013/014 | SRS-HW-DIAG-001(b) | Fault injection (OE forced enabled) |
| STO-SRS_FW-DIAG-012 | STO-SC_FW-027/028 | — | Watchdog fault-injection matrix |
| STO-SRS_FW-DIAG-013 | STO-SC_FW-028 | — | Watchdog-reset path test; TIM1 non-interference negative test |
| STO-SRS_FW-DIAG-014 | **STO-SC_FW-042** | SRS-HW-DIAG-001 | Diagnostic-starvation injection |
| STO-SRS_FW-FFI-001 | STO-SC_FW-031 | SRS-HW-S-012 | Architecture review + WCET |
| STO-SRS_FW-FFI-002 | STO-SC_FW-032/033 | SRS-HW-S-012, NS-001 | Link-loss / corruption test; authorization negative tests |
| STO-SRS_FW-FFI-003 | STO-SC_FW-029/036 | SRS-HW-S-021 | Invalid-config test; `Treact,cfg` range-check test |
| STO-SRS_FW-FFI-004 | STO-SC_FW-028 | — | Interrupt-storm test |
| STO-SRS_FW-FFI-005 | STO-SC_FW-032/039 | SYS-SC-008 | Configuration-matrix test |
| STO-SRS_FW-FFI-006 | **STO-SC_FW-041** | [S1], SRS-HW-S-012 | External reset assertion test |
| STO-SRS_FW-NS-001 | STO-SC_FW-030/034 | [H1] §2.1 | Lifecycle audit |
| STO-SRS_FW-NS-002 | STO-SC_FW-034 | — | Static-analysis report |
| STO-SRS_FW-NS-003 | STO-SC_FW-034 | — | Coverage report |
| STO-SRS_FW-NS-004 | STO-SC_FW-034 | — | Tool-confidence evidence |
| STO-SRS_FW-NS-005 | **STO-SC_FW-017/023** | — | On-target WCET and footprint measurement |
| STO-SRS_FW-NS-006 | STO-SC_FW-034 | SRS-HW-S-023 | Traceability audit |
| STO-SRS_FW-NS-007 | STO-SC_FW-034 | SRS-HW-S-023, S-024 | Safety-manual review |

**Reverse trace — SC design elements without a direct one-to-one requirement.** `STO-SRS_FW-NS-006`
requires **bi-directional** traceability, so every SC element shall appear on this page:

| SC design element | Traced to | Note |
|-------------------|-----------|------|
| STO-SC_FW-006 (reliability block diagram) | S-009 | Analysis artifact; verified in [D1] |
| STO-SC_FW-023 (runtime diagnostic schedule) | DIAG-001, DIAG-008, DIAG-010, DIAG-011, DIAG-012, DIAG-014, NS-005 | Schedule realising the intervals |
| STO-SC_FW-035 (consolidated DU → DD mapping) | S-009, DIAG-001…DIAG-014 | FMEDA input; verified in [D1] |
| STO-SC_FW-036 (software architecture) | S-001, FFI-001, FFI-002, FFI-003 | Architecture review |
| STO-SC_FW-037 (diagnostic state machine) | S-002, S-007, S-026, DIAG-003 | State-transition test matrix |
| STO-SC_FW-038 (class-separation rules) | S-011 | Review of every timing artifact |
| STO-SC_FW-039 (Wave-2 provisioning) | FFI-005 | Configuration-matrix test |
| STO-SC_FW-040 (detection-to-torque-off carrier) | **S-029** | Added V2.0-a |
| STO-SC_FW-041 (reset-domain independence) | **FFI-006** | Added V2.0-a |
| STO-SC_FW-042 (diagnostic execution assurance) | **DIAG-014** | Added V2.0-a |

> **HW-source consistency.** Where a requirement header names a HW source that differs from the row
> above, the **requirement header governs** and the row shall be corrected. Reconciling the two is a
> [D2] trace-closure activity; it is additionally blocked for every `SRS-HW-S-004` trace by §9 item
> **H-11**.

---

## 9. Open Items

> No DC, PFH, SFF, SIL or PL value may be asserted from this document before the items below are
> closed. Each item has a **single authority**; design documents quote it and do not re-derive it.

### 9.1 Single authority per subject

| Subject | Single authority |
|---------|------------------|
| Systematic-capability allocation (SC 2) and the PL e SRESW argument | **[A1]** external assessment file |
| STO reaction requirement and `T_STO_resp` | `SRS-HW-S-003` + hardware analysis work product |
| Per-group diagnostic intervals, DC and PFH inputs | FMEDA [D1] |
| Credited configuration values, **including the option-byte and BOR numbers** | The `STO-SRS_FW-S-022` dataset — [D3] states them by reference only |
| Pin, net and polarity semantics | Control-board schematic / netlist [S1] |
| **Reset-domain authority over `IC24`** | [S1] + hardware architecture (`STO-SRS_FW-FFI-006`) |
| **The carrier that removes torque after a firmware detection** | Hardware architecture (`STO-SRS_FW-S-029`, item H-9) |

### 9.2 System inputs — status after the 2026-08-05 decisions

| # | Required input | Decision taken | Residual |
|---|----------------|----------------|----------|
| **S-1** | Assumed **maximum STO demand rate** (the mission profile itself is supplied by `SRS-HW-S-001`) | Operating mode fixed as **high demand / continuous** (> 1 demand per year), consistent with `SRS-HW-S-006` | **Still open.** A mode classification is not a rate. The Class B criterion is defined *relative to the demand rate*, so no DC credit can be closed until a **numerical** rate is supplied (`STO-SRS_FW-DIAG-001`). Until then it is carried as an assumed limit of use in [D3] |
| **S-2** | **Worst-case measured `T_STO_resp`** and the tolerance corner at which it occurs | Design and **declare against 100 ms** | The measurement becomes a **verification obligation**, not a design input: worst case shall be shown ≤ 100 ms over the full corner. Declaring at the limit leaves **zero declared margin** (`STO-SRS_FW-S-005`) |
| **S-3** | Post-detection handling policy and **MTTR** | Policy = **stop, torque off**, latched, **no degraded-state operation** (`STO-SRS_FW-S-024`) | Closed on that condition. No MTTR-based accumulation term applies to **detected** faults. The item **reopens** if annunciate-and-continue is ever permitted. Undetected faults remain covered by PTI = 5 years |
| **S-4** | **PST** consistent with the machine stopping-performance allocation (PTI = 5 years is supplied by `SRS-HW-S-007`) | The drive does **not** fix PST; it **declares** the **longest online** detection-and-reaction group — currently the discrepancy group at ≈ **1.01 s** | **longest online group ≤ PST** is a **condition of use** in [D3], owned by the machine integrator. PST shall never be derived from our own diagnostic budget. The previously stated 110 ms understated the worst online path and is **withdrawn** (`STO-SRS_FW-DIAG-001`) |
| **S-5** | Hardware maximum channel skew `Tskew,hw,max` | `Tmismatch_max` = **1 s** (the fixed `SRS-HW-DIAG-002` value); `Tskew,hw,max` **not established** | The constraint `Tskew,hw,max < Tmismatch_max` becomes a **V&V acceptance criterion** — no spurious discrepancy latch across the corner (`STO-SRS_FW-DIAG-002`). No analysis may reduce `Tmismatch_max` below 1 s without first establishing the skew. Since the discrepancy group is the **declared** figure, this is the only legitimate way to improve it |
| **S-6** | **Resource feasibility of the credited core** on the STM32C031K4U6 — 16 KB Flash, 12 KB SRAM, 1800 cycles per 62.5 µs tick at 48 MHz with Flash wait states | **None taken.** The budget of `STO-SRS_FW-NS-005` is an **allocation**, not a demonstration | **Open.** A per-module WCET and footprint estimate for the full credited workload shall be produced and compared with the budget. Shortfall response order: reduce claimed DC in [D1]; raise the base period with a corresponding group-interval change; raise a hardware change request. **No credited diagnostic shall be dropped or thinned silently.** Entry condition of **Gate 3** |
| **S-7** | **Common-cause failure analysis** — the β factor for IEC 61508 and the EN ISO 13849-1 Annex F CCF checklist score (≥ 65 points required for Cat 2/3/4) | **None taken.** No CCF measure, β value or checklist score appears in this specification | **Open.** Firmware-visible contributors are identified — the shared `IC13` / `P5M_STO` return leg (`STO-SRS_FW-DIAG-008`), the shared `P3.3M` rail for the pull-ups and the OR gates (`STO-SRS_FW-S-002`), a single diagnostic MCU serving both channels, and the shared reset domain (`STO-SRS_FW-FFI-006`) — but scoring them is a hardware-side obligation. **PL e cannot be claimed until the checklist is scored.** Entry condition of **Gate 2** |
| **S-8** | **Identity and control status of [A1]**, and replacement of the uncontrolled sources [C1] / [C2] | **None taken.** [A1] is cited but carries no document ID, issue or date | **Open.** The SC 2 allocation of `STO-SRS_FW-S-010` and the PL e SRESW argument both rest on [A1]; a reference without an identity is not evidence. [C1] and [C2] shall be replaced by controlled equivalents, or their content absorbed into this SRS or the SC, before the baseline is frozen. Entry condition of **Gate 3** |
| **S-9** | **Controlled EN standards table** for the EC-Type Examination route | **None taken.** [N1]…[N6] name EN standards, but their exact edition, amendment and harmonised status are still verified only as a release action | **Open.** Before any TÜV resubmission package is issued, a controlled standards table shall identify each standard by document ID, title, edition/year, amendment status, harmonised/OJEU or CEN/CENELEC check result, and role in the safety argument. Entry condition of **Gate 3** |

### 9.3 Hardware semantics — status after the 2026-08-05 decisions

| # | Item | Status / what it blocks |
|---|------|--------------------------|
| **H-1** | OE / demand polarity truth table | **Closed by decision.** [H2] `SYS-SC-006` is authoritative: PWM is forwarded **only while both `STO*_EN` are logic low** → low = permit, high = inhibit, `OE` active-low (`STO-SRS_FW-S-003`). The `74LVC1G32` OR fail-safe direction no longer conditions the boundary claim, since the additive path carries no credit. **Residual (hardware documents):** the [H1] `SRS-HW-S-019` sentence "`STO1_EN` goes low or high-Z → buffer tristated" contradicts this and shall be corrected |
| **H-2** | ~~TIM1 internal break sources and latch behaviour~~ — **closed by decision (2026-08-05): no MCU-internal hardware mechanism is credited** (`STO-SRS_FW-S-013`), so confirming the break-source set is no longer closure-blocking. The configuration is retained as a supplementary measure and is verified for non-interference only | — (no longer blocking) |
| **H-3** | Typical response figure | **Closed by decision: `T_STO_resp,typ` = 30 ms** (`SRS-HW-S-003`); the 33 ms hardware-analysis figure is superseded. The **declared** value is 100 ms (§9 item S-2). **Residual (hardware documents):** the superseded **10 ms** figure still appears in `SRS-HW-S-024` proof-test steps 1/2 and in the opening sentence of `SRS-HW-S-004`, and the enable-network time constant is still unreconciled with the 30 ms typical; both are hardware-side actions |
| **H-4** | The **build variant** in force (`IC24` fitted vs external Safety PCBA fitted) and the authority the external card holds over `STM_EN_*` through `GPI0x_FS` / `Q6` / `Q7` | **Open.** The availability of the additive inhibit (`STO-SRS_FW-S-015`, `STO-SRS_FW-FFI-005`) |
| **H-5** | Confirmation that no shared element can mask **both** channel diagnostics beyond `IC13` + `P5M_STO` | **Open.** The independence argument behind the two test loops (`STO-SRS_FW-DIAG-008`) |
| **H-6** | **Pin-assignment conflict:** [H2] `SYS-SC-015` states `STM_EN_1(PB5) / STM_EN_2(PB6)`; the [S1] netlist gives `PB6` = `STM_EN_1` (`TIM1_CH3`), `PB7` = `STM_EN_2` (`TIM1_CH4`), `PB5` = `P5M_DET` | **Firmware position confirmed: this document follows [S1], the netlist.** **Residual (hardware documents):** `SYS-SC-015` shall be corrected, or the netlist re-confirmed, before the hardware and firmware baselines are frozen together (`STO-SRS_FW-S-015`, `STO-SRS_FW-S-017`, `STO-SRS_FW-DIAG-013`) |
| **H-7** | ~~Output-buffer part number~~ — **closed by decision (2026-08-05): `IC10` / `IC11` = `SN74LV541ATPWR`.** The earlier `74HCT541` reference is superseded; the buffer-test substitution argument of `STO-SRS_FW-DIAG-011` shall use the `SN74LV541A` input thresholds and tristate/pull behaviour | — (no longer blocking) |
| **H-8** | ~~Availability of `GPIOx_LCKR` on STM32C0~~ — **closed by decision (2026-08-05): `GPIOx_LCKR` is not used.** The GPIO configuration check of `STO-SRS_FW-S-022` is a **software readback** against the CRC-protected golden image, counted in the diagnostic interval, with coverage derived from the readback alone. *(Item was present in the Safety Concept but omitted from this list in V2.0; restored in V2.0-a.)* | — (no longer blocking) |
| **H-9** | **Which element carries torque-off after a firmware diagnostic detection**, and whether it can be credited | **Open — opened 2026-08-05.** Candidates are enumerated in `STO-SRS_FW-S-029`; **none is credited today**. Blocks: the DU → DD booking in [D1], the «no MTTR term for detected faults» policy of item S-3, and any statement in [D3] that a detected fault removes torque. Entry condition of **Gate 1** |
| **H-10** | **Reset-domain authority over `IC24`** — can a QM-side agent, the supervisor `IC2`, or anything reachable from `CN11.6` hold `FUSA_RST` asserted? And is the `P3.3M` rail dependency of `IC17` / `IC19` and of the `R68 ∥ R431` pull-ups as assumed? | **Open — opened 2026-08-05.** If yes, the whole firmware diagnostic layer can be removed silently and undetectably (`STO-SRS_FW-FFI-006`). Blocks: the unconditional DC claim in [D1] and the FFI argument of `STO-SRS_FW-FFI-001`. Entry condition of **Gate 2** |
| **H-11** | **`SRS-HW-S-004` is cited with three different meanings** — two independent shutoff measures; the 10 ms **diagnostic** reaction limit; a legacy 10 ms **hardware** path figure | **Open — opened 2026-08-05.** `STO-SRS_FW-S-005`, `S-006`, `S-011`, `S-015` and `S-029` all trace to it and inherit the ambiguity, so **no such trace may be treated as verified** until the clause structure is resolved against [H1] / [S1]. Blocks: requirement-trace closure in [D2]. Entry condition of **Gate 1** |
| **H-12** | **Electrical level at the `IC24` pin corresponding to «active»** for `STO1_TEST_FB` / `STO2_TEST_FB` | **Open — opened 2026-08-05.** **Not** covered by H-1: H-1 resolved the `STO*_EN` / `OE` polarity; the feedback level is set by `IC13` and the tap point. Carried as a configuration-dataset item with startup readback (`STO-SRS_FW-S-022`, `STO-SRS_FW-DIAG-002`). Blocks: the A/B consistency test cases of [D2] |

### 9.4 Closure gates

| Gate | Entry condition | Releases |
|------|-----------------|----------|
| **Gate 1 — allocation freeze** | The **numerical** maximum STO demand rate (S-1) supplied; the worst-case `T_STO_resp` measurement reported and ≤ the declared 100 ms (S-2); H-6 corrected in the hardware documents; **H-9** answered and [D1] / [D3] reviewed against `STO-SRS_FW-S-029`; **H-11** resolved so that every `SRS-HW-S-004` trace has one meaning | Freezing the Class A / Class B budgets and the FMEDA diagnostic input; removing the critical external-review blocker on the detection-to-torque-off claim |
| **Gate 2 — diagnostic-architecture freeze** | H-4 and H-5 closed; the H-3 residual legacy 10 ms figures corrected in the hardware documents; **H-10** answered and, where applicable, the mitigation of `STO-SRS_FW-FFI-006` agreed; **H-12** confirmed against [S1]; **S-7** CCF checklist scored and β established | Assigning any DC value; fixing the per-group intervals of `STO-SRS_FW-DIAG-001` |
| **Gate 3 — implementation baseline / external-resubmission package** | Gates 1 and 2 closed; [D2] issued with the fault-injection matrix, the timing-boundary tests and requirement-trace closure; **S-6** resource-feasibility evidence produced and within budget; **S-8** [A1] identified as a controlled document and [C1] / [C2] replaced; **S-9** controlled EN standards table issued | SC 2 implementation and the structural-coverage evidence of §6; a TÜV resubmission package that no longer depends on unidentified evidence |

---

*— End of Document —*