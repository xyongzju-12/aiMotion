# Safety Requirement Specification (SRS) — Concept Design Submission

## LXM18H STO SIL 3 / PL e — Firmware Safety Requirements (Safety-MCU)

**Document:** LXM18H_STO_SRS_FW — firmware safety requirement specification
**Version:** **V2.1** (concept design submission issue)
**Status:** Concept design — **not frozen**. Open items and closure gates are consolidated in §9.
**Date:** 2026-08-06
**Classification:** Confidential — Schneider Electric

| Role | Name | Date |
|------|------|------|
| Author | Functional Safety Team — FW | 2026-08-06 |
| Internal review | (to be recorded before issue) | |
| Approval for concept submission | (to be recorded before issue) | |

| Version | Date | Reason / Changes |
|---------|------|------------------|
| V1.0 | 2026-05-15 | Initial release based on the former shared application-processor diagnostic concept. Retained as historical input only; no technical safety claim is carried forward. |
| **V2.1** | **2026-08-06** | **Concept design submission issue** for the changed safety architecture: the diagnostic layer is hosted on a dedicated, independent Safety-MCU and the RZ/T2M is outside the safety boundary and credited with nothing. Requirements are stated at functional level; circuit-level implementation detail is delegated to the Safety Concept and to the controlled configuration dataset; every quantitative safety figure is presented as a target with a named evidence owner and closure gate. **Design-side response to the independent assessment of 2026-08-06** introduced: the demand-present branch of `STO-SRS_FW-S-029`; the product-standard clause allocation of §1.7; open item **S-10** for the previously unowned timing parameters; and the correction of two broken Safety-Concept cross-references. **Three simplification decisions taken by the project on the same date, each removing an attack surface rather than adding one:** (a) the demand-present non-confirmation is classified as an **independent SIL-relevant fault class** with authorized-reset-only handling; (b) the **`Treact,cfg` configuration item is deleted** — the firmware reaction bound is fixed at `Treact,fw ≤ 10 ms` and is not configurable; (c) **no dedicated proof-test or maintenance mode exists** in the firmware. **A fourth decision of the same date tightens rather than relaxes:** the test-pulse hard limit of `STO-SRS_FW-DIAG-009` is reduced from `≤ 10 ms` to **`≤ 1 ms`**, because the former limit was numerically **equal** to the `≥ 10 ms` real-demand qualification filter and was therefore self-contradictory at its own limit; ≈ 200 µs is retained explicitly as the **design candidate**, and the dark-pulse observation windows become dataset entries carried as new open item **S-10e**. **No safety requirement was relaxed to produce this issue, and no assessment finding is declared closed by the author.** |

> **No achieved safety value is asserted anywhere in this document — binding.** No achieved **DC, SFF,
> PFH, PTC, SIL or PL** value is claimed here. Every such value is an output of [D1] and [D2] and is
> gated by §9. Where a figure appears it is a **target**, an **assumption**, a **condition of use** or a
> **declared value with a stated verification obligation**, and is labelled as such.

---

## 1. Introduction

### 1.1 Purpose

This document specifies the **firmware safety requirements** for the diagnostic layer of the Safe
Torque Off (STO) function of the LXM18H Wave-1 servo drive, executing on the **dedicated Safety-MCU**
of control board `TME85332_A60_01` ([S1]).

It is the input for the firmware Safety Concept **[SC]**, for the firmware V&V plan [D2], for the
software safety manual [D3], and for the diagnostic-coverage input to the FMEDA [D1].

### 1.2 Scope and safety position

- **In scope:** the credited diagnostic firmware on the Safety-MCU, its safe defaults, its fault
  reaction, its additive inhibit outputs, its self-supervision, and the non-safety status-reporting
  channel to the RZ/T2M in so far as it must not interfere.
- **Out of scope:** the hardware STO path itself (specified by `SRS-HW-*`), the RZ/T2M motion-control
  application, EtherCAT / FSoE, HMI, the Wave-2 safety card, and machine-level hazard analysis.

> **Safety position — the governing statement of this document.**
> Torque removal is **hardware-borne**. The certified STO safety function is the dual-channel
> hard-wired path: STO demand at `CN5` → opto input stage → channel enable → output-buffer primary
> output-enable → gate drive removed. An unpowered, halted, reset or misbehaving Safety-MCU
> **cannot prevent** torque removal on a valid STO demand.
> The firmware specified here is credited for **diagnostic coverage (DC)** and for **blocking unsafe
> re-enable**. It is **not** an actuation channel and contributes **nothing** to the STO response
> time. This is consistent with `SRS-HW-S-004` (two independent shutoff measures) and `SRS-HW-S-007`
> (all FMEDA-credited DC originates from the Safety-MCU; the RZ/T2M contributes none).

### 1.3 Abstraction rule for this issue

Requirements are written at the **functional level**. A physical signal name is used only where it is
required for **testability**, **safety allocation** or **interface control**, and every such name is
defined by function, direction, active state and owner in §4.2. Pin numbers, register fields, component
reference designators, device part numbers and detailed diagnostic sequences are **not** requirements:
they are held in the Safety Concept [SC], in the controlled configuration dataset
(`STO-SRS_FW-S-022`) and in the detailed design, and are traced from here.

**Two deliberate exceptions**, each retained because it is a genuine requirement input rather than a
realisation detail:

| Exception | Why it is a requirement input | Where the detail lives |
|-----------|-------------------------------|------------------------|
| Control-board identity `TME85332_A60_01` | **Interface control** — the netlist [S1] is the single authority for pin, net and polarity semantics, so the board identity is what makes every signal statement checkable | [S1] |
| Safety-MCU program-memory and RAM capacity (`STO-SRS_FW-S-013`) | **Safety allocation** — it is the budget basis of the resource-feasibility item §9 **S-6**; without it that open item has no reference against which to close | [S2], configuration dataset |

**No component reference designator and no device part number is used in this document.** Where an
earlier issue named one, the functional description now governs and [S1] is the authority.

### 1.4 Requirement ID convention

| Prefix | Meaning |
|--------|---------|
| `STO-SRS_FW-S-xxx` | Safety requirement |
| `STO-SRS_FW-DIAG-xxx` | Diagnostic requirement (contributes to the credited DC) |
| `STO-SRS_FW-FFI-xxx` | Freedom-from-interference requirement |
| `STO-SRS_FW-NS-xxx` | Non-safety / process requirement |

Each requirement carries a **SC source** (Safety Concept design element) and a **HW source** (the
hardware requirement it is allocated from).

### 1.5 Referenced standards — controlled table

The EC-Type Examination route uses EN standards. The table below is the controlled reference frame for
this submission. **The edition, amendment and harmonised status of each entry is confirmed against the
official EN / OJEU or CEN / CENELEC source as a release action and is carried as open item S-9.**

| Ref | Standard | Role in the safety argument | Edition / harmonised status |
|-----|----------|------------------------------|------------------------------|
| [N1] | EN IEC 61508 parts 1–4, 6, 7 | Supporting state of the art for the SIL and systematic-capability argument | To be confirmed (S-9) |
| [N2] | EN IEC 61508-3 | Software lifecycle and systematic capability of the diagnostic firmware | To be confirmed (S-9) |
| [N3] | EN 61800-5-2 | Product standard — definition and requirements of the STO function | To be confirmed (S-9) |
| [N4] | EN ISO 13849-1 / EN ISO 13849-2 | PL e / Category 3 route, SRESW measures and validation | To be confirmed (S-9) |
| [N6] | EN ISO 13855 | Machine stopping performance and safety distances — consumer of the declared response time (`STO-SRS_FW-S-005`) | To be confirmed (S-9) |

> **Retired reference identifier.** **[N5]** is retired and shall not be reissued. It previously listed
> EN IEC 62061 as a standard **not exercised** by this document; the entry has been removed because no
> requirement here was derived from it. Reference identifiers are **not renumbered and not reused**, so
> the gap between [N4] and [N6] is intentional. The drive-level route remains **[N3] with [N4]**;
> whether the machine-level integrator additionally invokes EN IEC 62061 is outside this boundary.

### 1.6 Referenced project documents and their control status

| Ref | Document | Control status | Consequence |
|-----|----------|----------------|-------------|
| **[SC]** | **`LXM18H_STO_SC_FW` V2.1 — Firmware Safety Concept, concept design submission issue** (file stem `LXM18H_STO_SC_FW_V2.0_submission.md`) | **Companion submission item; concept design — not frozen** | The design-side counterpart of this document. Every `STO-SC_FW-nnn` reference resolves there. The V2.0 working draft of that document is superseded and is not a submission item |
| [H1] | `SMG-IACH-F-085_LXM18H_SRS_HW_V1.2` (2026-07-31) — Hardware SRS | Controlled | Usable as requirement source |
| [H2] | `SMG-IACH-F-084_LXM18H_SC_HW_V1.2` (2026-08-02) — Hardware Safety Concept | Controlled | Usable as requirement source |
| [S1] | Control-board schematic / netlist `TME85332_A60_01` (Rev A60) | Controlled | Authority for pin, net and polarity semantics |
| [S2] | Safety-MCU device documentation | Controlled | Device capability reference |
| [A1] | External safety-assessment file recording acceptance of the SC 2 allocation | **Not identified** — no document ID, issue or date | The SC 2 allocation of `STO-SRS_FW-S-010` and the PL e SRESW argument are **asserted, not evidenced**, until supplied (§9 S-8) |
| [D1] | FMEDA — **to be produced** | Future evidence | Owner of every DC, SFF, PFH, PTC and architecture-metric value |
| [D2] | Firmware V&V plan incl. fault-injection matrix — **to be produced** | Future evidence | Owner of all fault-injection, timing and coverage evidence |
| [D3] | Software safety manual — **to be produced** | Future evidence | Owner of every condition of use listed in `STO-SRS_FW-NS-007` |

### 1.7 Product-standard allocation — EN 61800-5-2

**[N3] is the primary certification route for the STO function; [N1] / [N2] are supporting state of the
art for the systematic-capability and software-lifecycle argument.** The table below makes that route
explicit by allocating each product-standard requirement area to hardware, to firmware, or to both, and
by naming the firmware requirement that answers it.

> **Clause numbers are deliberately not quoted.** The controlled edition of [N3] is not yet confirmed
> (§9 **S-9**), and Round-1 guidance forbids citing an edition or clause that has not been checked. The
> **clause reference column is a release action of S-9**; the allocation itself is complete and
> reviewable without it.

| # | EN 61800-5-2 requirement area | Allocation | Firmware requirement answering it | Clause ref. |
|---|-------------------------------|------------|-----------------------------------|-------------|
| P1 | **STO function definition and safe state** — no torque-producing energy; supply need not be interrupted | **Hardware** | `S-002` states the safe state and that hardware produces it; `S-001` bounds the firmware out of it | S-9 |
| P2 | **Response to the safety-function demand** | **Hardware only** | `S-005` — firmware contributes **zero**; declared `T_STO_resp` = 100 ms | S-9 |
| P3 | **Behaviour on detected fault** — defined reaction, no unintended restart | **Shared** | `S-024` reaction sequence; `S-007` latch and anti-restart; `S-029` states the credit limit of the carrier | S-9 |
| P4 | **Single-fault behaviour / fault tolerance** | **Hardware** (1oo2, HFT = 1) | `S-004`; firmware must not degrade it (`S-003`) | S-9 |
| P5 | **Fault detection and diagnostic requirements** | **Firmware** (the credited diagnostic layer) | `DIAG-001` … `DIAG-014` | S-9 |
| P6 | **Behaviour on loss or degradation of the supply** | **Hardware**, firmware annunciates | `DIAG-010`; `S-002` validity domain of the pull-up argument | S-9 |
| P7 | **Systematic integrity of the implementation** | **Shared** | `S-010` (SC 2 per [N2]); `NS-001` … `NS-006` | S-9 |
| P8 | **Periodic proof test** | **Shared** | `S-012`; not-covered-online population in `DIAG-001` G10 | S-9 |
| P9 | **Environmental and EMC withstand of the safety function** | **Hardware**, firmware must not be the weak point | `NS-005` confirmation filtering validated under EMC; [SC] §9.1 | S-9 |
| P10 | **Information for use / safety manual** — declared values, conditions and limits of use | **Shared** | `NS-007` (8 conditions of use), delivered through [D3] | S-9 |
| P11 | **Marking and declared safety data** | **Product level** | Consumes the declared values of `S-005` and `DIAG-001`; **no achieved value is asserted here** | S-9 |

**Two areas are deliberately shown as hardware-only.** P2 and P4 are the two places where a firmware
claim would silently convert this design into a software-implemented safety function and void the SC 2
allocation of `S-010`. Their allocation is a **binding architectural decision**, not an editorial one.

---

## 2. Safety-Related Requirements

### 2.1 Standards compliance

#### STO-SRS_FW-NS-001 — Standards Compliance

| Req. No. | STO-SRS_FW-NS-001 | Name | Standards Compliance |
|----------|-------------------|------|----------------------|
| SC source | STO-SC_FW-030, STO-SC_FW-034 | HW source | [H1] §2.1, [H2] §7 |

**Description:** The diagnostic firmware shall be developed, verified and validated according to the
EN IEC 61508-3 software lifecycle expectations of [N1] / [N2] at the systematic capability defined in
`STO-SRS_FW-S-010`, and according to the software and validation measures of [N4] proportionate to
PL e. This document is the software requirement baseline for that claim.

**Evidence owner:** lifecycle audit records; [A1] for the systematic-capability acceptance.

---

### 2.2 Safety function, boundary and safe state

#### STO-SRS_FW-S-001 — Firmware Safety Boundary

| Req. No. | STO-SRS_FW-S-001 | Name | Firmware Safety Boundary |
|----------|------------------|------|--------------------------|
| SC source | STO-SC_FW-002, STO-SC_FW-003 | HW source | SRS-HW-S-004, SRS-HW-DIAG-001, SYS-SC-007 |

**Description:** The firmware safety boundary shall contain, and shall be limited to:

1. the diagnostic core — two independent opto test loops, channel A/B consistency, supply monitoring
   and output-buffer diagnosis;
2. program-flow and watchdog supervision including stuck-pass defence;
3. safe-default and fault-reaction logic, including the additive inhibit outputs;
4. the credited configuration dataset and its integrity checks.

Explicitly **outside** the boundary: the RZ/T2M motion-control firmware, EtherCAT / HMI reporting, the
status-reporting payloads, and any firmware-driven **enable** function.

**Verification / evidence owner:** design review against [S1]; boundary re-confirmed by the
output-fault injection matrix required by `STO-SRS_FW-S-003` ([D2]).

---

#### STO-SRS_FW-S-002 — Safe State and Safe Defaults

| Req. No. | STO-SRS_FW-S-002 | Name | Safe State and Safe Defaults |
|----------|------------------|------|------------------------------|
| SC source | STO-SC_FW-014, STO-SC_FW-020 | HW source | SRS-HW-S-002, SRS-HW-S-019 |

**Description:** The safe state of the drive is **no torque**: all PWM lanes blocked at the
output-buffer stage so that no gate drive reaches the bridge. **This state is produced by hardware.**

The firmware shall, on **every** power-up, reset and watchdog restart, drive its internal PWM
permission to `DISABLED` and both additive-inhibit outputs to the inhibit level **before** any
communication with the RZ/T2M, any diagnostic stimulus and any state-machine execution.

While the CPU is not yet executing, the same direction shall be held by hardware pull-ups that are
**external to the Safety-MCU**.

**Validity domain of the pull-up argument — binding.** The pull-ups are referenced to the Safety-MCU's
own 3.3 V supply rail. The pull-up may therefore be credited **only** for the case «the MCU is not
driving **and** its supply rail is present» — after reset, before the first instruction, or on an
internal MCU failure. It shall **not** be credited for loss of that rail itself: in that case the
pull-up reference collapses together with the MCU, and the OR gates in the additive-inhibit path lose
their defined output as well. Loss of the rail is covered **solely** by the independent hardware
demand path (`SRS-HW-S-019`). The rail dependency is carried as a common-cause cut-set (§9 H-10).

**Verification / evidence owner:** power-up and reset capture of the inhibit outputs; startup-order
inspection; a rail-collapse test demonstrating torque removal **without** relying on the firmware
outputs ([D2]).

---

#### STO-SRS_FW-S-003 — Non-Interference with the Hardware STO Path

| Req. No. | STO-SRS_FW-S-003 | Name | Non-Interference with the Hardware STO Path |
|----------|------------------|------|---------------------------------------------|
| SC source | STO-SC_FW-002 | HW source | SRS-HW-S-002, SRS-HW-S-012, SRS-HW-S-020 |

**Description:** **No firmware-controlled output — for any commanded state and for any credible MCU
output failure — shall override, mask or delay a valid hardware STO demand.** The credible output
failure set shall include at minimum: stuck-high, stuck-low, high impedance, reverse configuration,
wrong pull, mode overwrite, alternate-function misconfiguration, MCU unpowered with peripherals
powered, and power-sequencing skew.

The invariant is **non-override of a demand**, not "the output never leaves the safe level": normal
running legitimately drives the permission outputs out of the inhibit state.

**Polarity basis.** Per `SYS-SC-006` the buffers forward PWM **only while both channel enables are in
the permit state**; the buffer output-enables are active-low. This convention is authoritative for
every diagnostic and every test case.

**Verification / evidence owner:** output-fault injection matrix in [D2]. **No FMEDA credit shall be
taken for any firmware diagnostic before this verification has passed.**

---

#### STO-SRS_FW-S-004 — Single-Failure Rule

| Req. No. | STO-SRS_FW-S-004 | Name | Single-Failure Rule |
|----------|------------------|------|---------------------|
| SC source | STO-SC_FW-002 | HW source | SRS-HW-S-008, SYS-SC-009 |

**Description:** A single firmware fault or a single Safety-MCU hardware fault shall not prevent
**either** hardware STO channel from reaching its safe state, and shall not by itself produce an
operation permission.

**Verification / evidence owner:** fault injection ([D2]); design review of the fault-latch to
output-driver edge.

---

### 2.3 Timing requirements

#### STO-SRS_FW-S-005 — STO Response Time — Firmware Exclusion

| Req. No. | STO-SRS_FW-S-005 | Name | STO Response Time — Firmware Exclusion |
|----------|------------------|------|----------------------------------------|
| SC source | STO-SC_FW-024 (Class A) | HW source | SRS-HW-S-003, SRS-HW-S-004, SYS-SC-006, SYS-SC-016 |

**Description:** The STO response time `T_STO_resp` — from the demand at `CN5` crossing the
guaranteed-off input threshold to removal of the last active gate-drive edge at `CN8` — is a
**hardware** quantity:

| Quantity | Value | Status | Source |
|----------|-------|--------|--------|
| `T_STO_resp,max` (system requirement) | **≤ 100 ms** over full component tolerance, supply −10 %…+10 %, 0…+55 °C | Requirement | SRS-HW-S-003 |
| **Declared** `T_STO_resp` | **100 ms** | **Declared to the machine integrator**; the integrator sizes stopping performance against 100 ms | This document / [D3] |
| `T_STO_resp,typ` | **30 ms** | Reference only — **never** the declared figure and **never** margin | SRS-HW-S-003 |
| Worst-case measured maximum | Not yet measured | **Verification obligation** against the declared 100 ms | [D2] / hardware test plan |

The firmware shall contribute **nothing** to this budget. No firmware timing figure shall be quoted,
allocated or optimised as part of `T_STO_resp`, and the term "response time" shall not be used for any
firmware quantity.

**Zero declared margin.** Declaring at the requirement limit leaves no margin between the declared
value and the requirement. The worst-case measurement shall demonstrate **≤ 100 ms across the full
tolerance corner** (§9 S-2).

**Verification / evidence owner:** documentary — the firmware V&V report shall contain no
`T_STO_resp` contribution; the measurement is a hardware-side obligation.

---

#### STO-SRS_FW-S-006 — Diagnostic Fault Reaction Time

| Req. No. | STO-SRS_FW-S-006 | Name | Diagnostic Fault Reaction Time |
|----------|------------------|------|--------------------------------|
| SC source | STO-SC_FW-025 (Class B) | HW source | SRS-HW-S-004, SRS-HW-DIAG-001(d), SRS-HW-DIAG-002 |

**Description:** From **confirmed** detection of a safety-related diagnostic fault, the firmware shall
assert the additive torque inhibit and latch the fault within

`Treact,fw ≤ 10 ms`

`Treact,fw` is a **Class B** (diagnostic) quantity. It is **not** part of `T_STO_resp`.

**Boundary of `Treact,fw` — binding.** `Treact,fw` ends at the assertion of the additive inhibit and
the setting of the fault latch, both **internal** to the Safety-MCU boundary. It is **not** a
torque-removal time, and no claim is made that a diagnostic detection removes torque within any
diagnostic budget. The credited outcome of this requirement is **bounded fault revelation and blocked
re-enable**. What carries detection → torque-off, and with what credit, is specified in
`STO-SRS_FW-S-029` and is open item **H-9**.

**Total detection-and-reaction time is not a single number.** It is stated **per diagnostic group** in
`STO-SRS_FW-DIAG-001`; `Treact,fw` is the reaction component common to every group.

**Separation from the STO response time — the two clocks:**

| Aspect | `T_STO_resp` (`STO-SRS_FW-S-005`) | `DTI + Treact,fw` (this requirement) |
|--------|------------------------------------|---------------------------------------|
| Triggered by | A **valid STO demand** on a healthy system | A **dangerous fault**, no demand present |
| Ends at | Torque removed at `CN8` | Fault confirmed, inhibit asserted, fault latched — inside the MCU boundary |
| Delivered by | Hardware only; firmware share is **zero** | Firmware only |
| Declared value | **100 ms** | **Per diagnostic group**; the longest online group is the channel-discrepancy group at ≈ **1.01 s** |
| Consumed by | Machine stopping performance and safety distances per **[N6]** | The fault-exposure window in [D1] and the `≤ PST` comparison |
| Consequence if exceeded | A demand answered too slowly — an **immediate** hazard | A fault hidden too long — an **accumulated** hazard, expressed as PFH |

A fault already present when a demand arrives does **not** extend the demand response: with HFT = 1 the
**surviving channel alone** removes torque within `T_STO_resp`.

**Note on the `SRS-HW-S-004` citation.** `SRS-HW-S-004` is currently cited with more than one meaning
in the hardware document set. Until the clause structure is disambiguated (§9 **H-11**), the 10 ms
figure above shall be read as the **diagnostic** limit only, and this trace shall not be treated as
verified.

**Verification / evidence owner:** fault injection from the injected fault to the inhibit-output edge,
worst-case corner and worst-case code path ([D2]).

---

#### STO-SRS_FW-S-011 — Timing Class Separation

| Req. No. | STO-SRS_FW-S-011 | Name | Timing Class Separation |
|----------|------------------|------|-------------------------|
| SC source | STO-SC_FW-024/025/026, STO-SC_FW-038 | HW source | SRS-HW-S-003, SRS-HW-S-004 |

**Description:** Three classes of time shall be kept apart and shall never be merged:

| Class | Meaning | Credited to |
|-------|---------|-------------|
| **A** | Safety-function timing — `T_STO_resp` | Hardware only |
| **B** | Diagnostic timing — detection interval, `Treact,fw`, `Tmismatch_max` | Firmware, for DC only |
| **C** | Non-interference constraints — test-pulse width, test window, channel skew, event rates | Firmware, no credit |

**No analysis, tuning, optimisation or measurement result may transfer timing credit from Class A to
Class B.** Any such transfer re-classifies the firmware as an actuation channel, voids the SC 2
allocation of `STO-SRS_FW-S-010`, and makes the full EN IEC 61508-2 processing-element self-test set
mandatory.

**Budget-shortfall rule:** if the Class B budget cannot be met, the **DC credit shall be reduced in
[D1]** — the safety requirement shall not be relaxed. If the Class A budget cannot be met, a
**hardware change request** shall be raised.

**The single permitted dependency.** Exactly one Class-B quantity may be **sized from** a Class-A
quantity:

`T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`

where `T_verify,demand` is the demand-time verification window of `STO-SRS_FW-DIAG-011`. This
dependency runs in the direction that makes Class B **more permissive** and therefore transfers **no
credit**: it does not shorten, guarantee or vouch for `T_STO_resp`. Any further Class-A → Class-B
dependency, and any Class-B → Class-A dependency, is a defect and shall be raised as a change request.

**Verification / evidence owner:** review of every timing artifact against this rule; boundary test
showing that a healthy drive answering a demand at 100 ms produces **no** buffer fault ([D2]).

---

### 2.4 Integrity allocation

#### STO-SRS_FW-S-008 — Operation Mode

| Req. No. | STO-SRS_FW-S-008 | Name | Operation Mode |
|----------|------------------|------|----------------|
| SC source | STO-SC_FW-004 | HW source | SRS-HW-S-006 |

**Description:** The STO function operates in **high-demand mode** per EN IEC 61508-4 — the demand
rate exceeds one per year — and **PFH** is the quantitative metric. **Continuous mode is not claimed.**
Independently of the demand mode, the diagnostic monitoring and the auxiliary fault reaction execute
**continuously** in the power-on, running and fault phases; here «continuously» describes the
execution schedule, not the mode of operation.

---

#### STO-SRS_FW-S-009 — Safety Integrity Targets and Firmware Allocation

| Req. No. | STO-SRS_FW-S-009 | Name | Safety Integrity Targets and Firmware Allocation |
|----------|------------------|------|---------------------------------------------------|
| SC source | STO-SC_FW-004 | HW source | SRS-HW-S-008, SRS-HW-S-009, SYS-SC-009 |

**Description:** The STO safety function carries the following **targets**. None of them is asserted
as achieved by this document.

| Parameter | Target | Evidence owner |
|-----------|--------|----------------|
| Safety integrity level | SIL 3 (high demand) | [D1] |
| Performance level / category | PL e, Category 3 | [D1] + CCF scoring (§9 S-7) |
| Architecture | 1oo2, HFT = 1, Type B. A diagnostic suffix is **not** used unless [D1] / [H2] establishes that the diagnostic path independently achieves the claimed safe effect | [H2], [D1] |
| SFF | ≥ 90 % | [D1] |
| DC (overall) | ≥ 90 % | [D1] |
| PFH | < 1 × 10⁻⁷ /h | [D1] |
| MTTFD per channel | ≥ 30 years | [D1] |
| Mission time | 20 years, 8760 h/year | SRS-HW-S-001 |
| PTI | 5 years | SRS-HW-S-007 |
| PTC | ≥ 99 % — **target inherited from `SRS-HW-S-007`; not an achieved proof-test-coverage claim** | [D1], [D3] |
| Ambient | 0 °C … +55 °C | SRS-HW-S-001 |

**Firmware allocation.** The firmware is credited **only** with diagnostic coverage and with blocking
unsafe re-enable. Where a diagnostic in §3 is credited, the DC actually claimed shall be substantiated
by the fault-injection evidence of [D2].

**Architecture notation rule.** The presence of diagnostics does not by itself justify writing
`1oo2D`. The architecture term shall match the credited behaviour demonstrated in [D1] and [H2].

---

#### STO-SRS_FW-S-010 — Systematic Capability

| Req. No. | STO-SRS_FW-S-010 | Name | Systematic Capability |
|----------|------------------|------|------------------------|
| SC source | STO-SC_FW-030 | HW source | [H2] SYS-SC-015 |

**Description:** The diagnostic firmware shall be developed at **systematic capability SC 2**
(EN IEC 61508-3). The one-level reduction relative to the SIL 3 hardware safety function applies to
this **diagnostic, non-actuation** firmware; the supporting rationale is held in **[A1]**. The RZ/T2M
application code is **QM** and is credited with nothing.

**SC 2 does not by itself discharge EN ISO 13849-1.** PL e requires the SRESW measures of
EN ISO 13849-1 §4.6.2 / Table 7, for which there is **no published equivalence** to an IEC 61508
systematic-capability level. The measure-by-measure mapping is held in **[SC] §9.2**. Until
[A1] carries a document ID, issue and date (§9 **S-8**), both the SC 2 claim and the PL e SRESW
argument are **asserted, not evidenced**.

**Verification / evidence owner:** lifecycle audit; confirmation of the SRESW mapping recorded in [A1].

---

#### STO-SRS_FW-S-012 — Support of the Proof Test

| Req. No. | STO-SRS_FW-S-012 | Name | Support of the Proof Test |
|----------|------------------|------|---------------------------|
| SC source | STO-SC_FW-045 | HW source | SRS-HW-S-007, SRS-HW-S-024 |

**Description:** PTI = **5 years**. The proof-test coverage target **≥ 99 %** is inherited from
`SRS-HW-S-007` and is **not** an achieved proof-test-coverage claim in this document. Dangerous failure
modes not covered online shall be listed, with their proof-test steps and coverage rationale, in [D3]
and in the proof-test analysis of [D1]. The online coverage required by `STO-SRS_FW-DIAG-008…013` shall
be used to **minimise** the proof-test scope. The firmware shall not require any periodic maintenance
action other than those listed in [D3].

During the proof test the firmware shall not obstruct the sequence of `SRS-HW-S-024`; where a step
simulates a supply fault, the firmware shall raise a diagnostic fault for notification while the
certified hardware safe state is maintained by hardware means.

**No dedicated proof-test or maintenance mode shall exist — binding.** The firmware shall provide **no**
authorized, privileged or service-only operating mode for the proof test, and **no** on-request
stimulus interface. The proof test shall be carried out using the **normal** power-on self-test
(`STO-SRS_FW-DIAG-003`) and the hardware steps of `SRS-HW-S-024`, both of which already run in a state
where torque is impossible.

| # | Rationale for the prohibition |
|---|-------------------------------|
| 1 | A privileged mode is, by construction, **a second path into the credited layer** and a candidate path back toward the permit state. Removing it removes that path entirely rather than defending it |
| 2 | An on-request stimulus interface would be a **second stimulus path** in parallel with the diagnostics of §3, requiring its own non-interference argument, its own coverage argument and its own negative tests |
| 3 | A mode entered only every 5 years is a **rarely exercised code path** with correspondingly weak field evidence — exactly the class of code the SC 2 lifecycle is least able to qualify |
| 4 | Reusing the power-on self-test means the proof test exercises the **same** code that runs on every start-up, so its correctness is continuously demonstrated in normal service |

**What the firmware shall provide instead** is limited to passive record-keeping, which creates no new
interface: a persistent, published record of the last successful power-on self-test including its
result, its timestamp and the version and CRC of the configuration dataset in force, restored across
resets, so that the proof-test evidence can be assembled without any special mode.

**Verification / evidence owner:** proof-test procedure review against [D1] and [D3]; a negative test
demonstrating that **no** command or command sequence over any interface places the firmware in a
privileged or service mode ([D2]).

---

### 2.5 Fault handling and restart

#### STO-SRS_FW-S-007 — Fault Latching, Anti-Restart and Controlled Reset

| Req. No. | STO-SRS_FW-S-007 | Name | Fault Latching, Anti-Restart and Controlled Reset |
|----------|------------------|------|---------------------------------------------------|
| SC source | STO-SC_FW-019, STO-SC_FW-021 | HW source | SRS-HW-S-005, SRS-HW-S-010, SRS-HW-S-020, SRS-HW-DIAG-002 |

**Description:** On any confirmed diagnostic failure, watchdog event or program-flow error the
firmware shall:

1. reach the safe output state **first**, then record;
2. **latch** the fault permanently — not self-clearing, not clearable by software alone;
3. persist the fault so that it is **restored, not cleared**, by any subsequent reset;
4. block motor re-enable until an authorized external reset procedure is executed.

Clearing the latch shall **never by itself** produce an operation permission. Re-enable shall require,
in sequence: removal of the fault and STO condition, an explicit external authorization request, and a
full pass of the startup self-tests. A held (level) reset request shall be rejected; only a fresh reset
**edge** is accepted. *Fault reset* and *STO restart* shall be separate actions.

**The authorization request arrives over a non-safety channel.** The external authorization and the
fault-reset request reach the Safety-MCU only over the **non-safety** link (`STO-SRS_FW-FFI-002`),
whose master is the **QM** RZ/T2M. **No integrity, no residual-error rate and no safety-communication
credit is claimed for that channel.** Its use is admissible only because all of the following hold:

| # | Required property |
|---|-------------------|
| 1 | An authorization can only **release** an interlock, never assert one; a spurious or corrupted command cannot create a hazard the hardware path would otherwise prevent |
| 2 | The authorization is **necessary but not sufficient**: readiness additionally requires no latched fault, all self-test steps executed and passed, no deferred step outstanding, and the STO demand released |
| 3 | Only a fresh **edge** is accepted; a stuck, held or replayed request is rejected |
| 4 | The request carries a key, is accepted only in defined safe preconditions, and is protected by the sequence and CRC checks of `STO-SRS_FW-FFI-002`; rejected requests are counted and reported |
| 5 | Torque still requires the **hardware** permit — the RZ/T2M cannot produce torque by communicating with the Safety-MCU |

**Verification / evidence owner:** fault injection and power-cycle tests; negative tests for level-held
reset, for "clear latch ⇒ enable", and for spurious, replayed and out-of-context authorization ([D2]).

---

#### STO-SRS_FW-S-024 — Fault Reaction Sequence

| Req. No. | STO-SRS_FW-S-024 | Name | Fault Reaction Sequence |
|----------|------------------|------|-------------------------|
| SC source | STO-SC_FW-019 | HW source | SRS-HW-S-005, SRS-HW-DIAG-002 |

**Description:** On a confirmed diagnostic fault, supply fault or program-flow / watchdog event the
firmware shall execute, in this fixed order:

1. **Reach the safe state** — assert the additive inhibit and set the fault latch, within
   `Treact,fw ≤ 10 ms`;
2. **Record** — persist the minimal fault record (`STO-SRS_FW-S-025`);
3. **Publish** — make the fault event and context available in the report register image for the
   RZ/T2M to poll, for HMI and EtherCAT display;
4. **Block** re-enable until the authorized reset procedure of `STO-SRS_FW-S-007`.

**Fault classes — two, and they shall not be merged.** The reaction sequence above is identical for
both classes; the **classification, the code range, the record entry and the reset path** are not:

| Class | Meaning | Reset path |
|-------|---------|------------|
| **Ordinary diagnostic fault** | A credited diagnostic of §3 detected a failure. The credited hardware path is **not** itself the suspect element | The authorized reset procedure of `STO-SRS_FW-S-007` |
| **SIL-relevant fault — «STO demanded, torque removal not confirmed»** | Context 2 of `STO-SRS_FW-S-029`: a demand was present and the high-impedance evidence was **not** observed within `T_verify,demand`. The credited path itself is the suspect element | **Authorized reset only.** Not clearable by a power cycle, by an ordinary fault reset or by any non-safety command — only by the authorized procedure named in [D3], after the cause has been investigated |

**Post-detection policy:** the reaction is **stop and torque off, latched**. There shall be **no
continued operation in a degraded state** and no annunciate-and-continue mode. Consequently no
MTTR-based fault-accumulation term applies to **detected** faults; **undetected** faults remain covered
by the proof test (PTI = 5 years), not by this policy. This policy presumes the drive actually stops —
see `STO-SRS_FW-S-029`.

**Interrupt discipline:** a fault interrupt handler shall be minimal and non-blocking — latch and force
outputs safe only; no non-volatile-memory operation shall be performed in it.

---

#### STO-SRS_FW-S-025 — Fault Persistence

| Req. No. | STO-SRS_FW-S-025 | Name | Fault Persistence |
|----------|------------------|------|-------------------|
| SC source | STO-SC_FW-019 | HW source | SRS-HW-S-010, SRS-HW-NS-001 |

**Description:** The persistent carrier shall hold a **minimal fault record only**: fault code, reset
cause, uncontrolled-reset counter and a CRC. The sequence is fixed as **safe state first, persistence
second**. Any persistence failure shall not weaken the fault latch or the safe output state. Log
structure, wear budget and write-sequence evidence are detailed-design and V&V artifacts, summarised in
[D3].

---

#### STO-SRS_FW-S-026 — Reset-Cause Qualification and Restart Limitation

| Req. No. | STO-SRS_FW-S-026 | Name | Reset-Cause Qualification and Restart Limitation |
|----------|------------------|------|---------------------------------------------------|
| SC source | STO-SC_FW-021 | HW source | SRS-HW-S-010, SRS-HW-S-020 |

**Description:** At every startup the firmware shall read and then clear the reset-cause information.

| Reset cause | Path |
|-------------|------|
| Power-on / brown-out, external reset pin, authorized commanded reset | Normal startup path |
| **Uncontrolled reset** — watchdog, hard-fault escalation, unexpected software reset | Direct to the fault state after safe defaults |

A previously latched fault shall be **restored, not cleared**, by any reset. The firmware shall maintain
a **consecutive-uncontrolled-reset counter**; above a configured threshold the fault becomes
**permanent**, clearable only by an authorized external procedure defined in [D3].

---

#### STO-SRS_FW-S-029 — Detection-to-Torque-Off Carrier and Its Credit Status

| Req. No. | STO-SRS_FW-S-029 | Name | Detection-to-Torque-Off Carrier and Its Credit Status |
|----------|------------------|------|--------------------------------------------------------|
| SC source | STO-SC_FW-040 | HW source | SRS-HW-S-004 (subject to §9 H-11) |

**Description:** This requirement states, in one place, **what removes torque after the firmware
detects a fault** and **how much safety credit that carrier has**.

`STO-SRS_FW-S-006` obliges the firmware to assert the additive inhibit within `Treact,fw ≤ 10 ms`,
while `STO-SRS_FW-S-015` states that the additive inhibit is **not a guaranteed-available mechanism**
and takes **no credit** for it. A requirement whose only named carrier is uncredited has, in effect,
**no credited carrier**.

**Two detection contexts exist and they are not equivalent.** They shall be specified, verified and
booked into [D1] separately:

| Context | What has been detected | Which carriers are still available |
|---------|------------------------|-------------------------------------|
| **Context 1 — no STO demand present** | A dangerous fault in the diagnosed hardware or in the Safety-MCU, with the safety function **not** currently called | A, B, C — all uncredited or class-limited. D is intact but is not triggered, because there is no demand |
| **Context 2 — STO demand present and the observation did not confirm torque removal** (`STO-SRS_FW-DIAG-011` mechanism 2) | The safety function was called and its outcome was **not confirmed** | **D is the element under suspicion.** A, B, C are unchanged in credit |

| Carrier | Mechanism | Availability | Credit today |
|---------|-----------|--------------|--------------|
| A | Additive inhibit to the secondary buffer output-enable (`STO-SRS_FW-S-015`) | Build-variant dependent (§9 H-4) | **None claimed** |
| B | Drive stop requested through the non-safety link (`STO-SRS_FW-FFI-002`) | RZ/T2M is QM; link is non-safety | **None — and none is claimable** |
| C | Watchdog reset of the Safety-MCU (`STO-SRS_FW-DIAG-012`) | Only for fault classes that stop the token set | Credited for CPU halt / runaway only |
| D | Hardware demand path | Always | Credited — but it answers a **demand**, not a **detection** |

**Requirements:**

| # | Requirement |
|---|-------------|
| 1 | For a diagnostic detection occurring while **no** STO demand is present (**Context 1**), the firmware shall claim **only** what `STO-SRS_FW-S-001` credits it with: **revealing** the fault, **latching** it and **blocking re-enable**. It shall **not** be specified, described or verified as removing torque |
| 2 | `Treact,fw` shall be understood and measured as a **latency to the internal reaction**, never as a torque-off time |
| 3 | [D1] shall **either** retain a fault-accumulation term for firmware-detected faults **or** credit them for annunciation and blocked re-enable only, until a credited carrier exists |
| 4 | [D3] shall **not** tell the machine integrator that a firmware-detected fault removes torque (`STO-SRS_FW-NS-007` condition 5) |
| 5 | Nomination of a credited carrier is a **hardware** decision, carried as §9 item **H-9**; it is an entry condition of Gate 1 |

**Requirements specific to Context 2 — demand present, torque removal not confirmed.** This is the most
safety-significant detection in the concept, because the element that has failed is the **credited**
one. It is therefore specified separately and shall **not** be treated as covered by requirements 1–5.

| # | Requirement |
|---|-------------|
| 6 | **The observation shall be interpreted conservatively.** `STO-SRS_FW-DIAG-011` mechanism 2 observes the **package high-impedance evidence** of the output buffers through the substitution argument; it does **not** measure torque and it does **not** resolve which channel failed. Exceeding `T_verify,demand` shall therefore be specified as **«removal not confirmed»**, never as **«torque still present»** and never as **«channel X failed»** |
| 7 | **The firmware reaction is unchanged and is not enlarged by the context.** The reaction is that of `STO-SRS_FW-S-024`: latch, assert the additive inhibit within `Treact,fw`, persist, publish, block re-enable. **No additional torque-off credit shall be claimed for this context**, because carriers A, B and C do not gain credit merely because carrier D is suspect |
| 8 | **The fault shall be classified as an independent, SIL-relevant fault class** — not a variant of the ordinary diagnostic fault. It shall carry its own fault code meaning «STO demanded, torque removal not confirmed», its own entry in the fault record, and **authorized-reset-only** handling: it shall **not** be clearable by a power cycle, by an ordinary fault reset or by any non-safety command, but only by the authorized procedure named in [D3], after the cause has been investigated. Maintenance, annunciation and [D1] treatment of this class shall never be merged with Context 1 |
| 9 | **[D1] shall book this detection against the residual double-failure population, not against the single-failure population.** With HFT = 1 a single-channel failure is answered by the surviving channel, so a non-confirmation implies either a **double-channel** failure or a **failure of the shared observation path**. [D1] shall state which of the two it assumes, and the assumption shall be conservative until the discrimination capability is demonstrated by fault injection ([D2]) |
| 10 | **[D3] shall state the residual as a condition of use:** the drive can **reveal** a non-confirmed torque removal and block re-enable, but it has **no credited means of its own** to remove torque once the credited hardware path has failed. Where the application cannot tolerate that residual, the machine builder shall provide an external means (for example a contactor in the motor circuit or supply disconnection) |
| 11 | **The discrimination question is a hardware/architecture question**, carried as an explicit extension of §9 item **H-9**: whether the observation can be made to distinguish a single-channel from a double-channel failure, and whether any element can be credited with removing torque in Context 2 |

**Verification / evidence owner:** documentary review of [D1] against requirements 3 and 9 and of [D3]
against requirements 4 and 10; fault injection forcing a demand with the buffer output-enable held
active, on **one** channel and on **both** channels, to establish what the observation can and cannot
distinguish ([D2]). **This requirement cannot be closed by the firmware side alone.**

---

## 3. Diagnostic Requirements

> Each diagnostic requirement below states **purpose, trigger, interval, confirmation, reaction and
> evidence owner**. Where a field is not meaningful for a given requirement it is stated as **«not
> applicable» with the reason** rather than omitted, so that a missing field is never mistaken for an
> oversight. Waveform detail, stimulus sequences and register-level realisation are Safety Concept and
> detailed-design content and are not repeated here.

### 3.1 Diagnostic interval and the declared timing policy

#### STO-SRS_FW-DIAG-001 — Diagnostic Test Interval and Per-Group Declaration

| Req. No. | STO-SRS_FW-DIAG-001 | Name | Diagnostic Test Interval and Per-Group Declaration |
|----------|---------------------|------|-----------------------------------------------------|
| SC source | STO-SC_FW-025 | HW source | SRS-HW-DIAG-001 |

**Purpose:** bound the fault-exposure window that turns λ<sub>DU</sub> into λ<sub>DD</sub> in [D1].

| Item | Requirement | Source |
|------|-------------|--------|
| Power-on self-test | Complete within **≤ 500 ms** of power application, before motor enable is permitted | SRS-HW-DIAG-001(a) |
| Runtime monitoring cycle | Channel observations and supply monitors sampled with `T_mon ≤ 20 ms` | SRS-HW-DIAG-001(c), SRS-HW-DIAG-005 |
| Buffer test | At every motor enable/disable cycle, minimum once per day for continuously running drives, plus online periodic execution | SRS-HW-DIAG-001(b) |
| Configurable DTI range | **2 ms … 100 ms**; the lower bound is 2 ms so that the confirmation window is not the whole budget | Configuration dataset |
| Confirmation | The worst-case confirmation time is **part of** the DTI, not additional to it | Configuration dataset |
| PFH consistency | The interval used here shall be the **same interval** used in [D1] | [D1] |

The 100 ms DTI upper bound is a **Class B** parameter and is **unrelated** to the ≤ 100 ms Class A
requirement despite the identical figure.

**Demand-rate adequacy — which groups the rule applies to, and which it cannot apply to.** The operating
mode is fixed as high demand, but a mode classification is **not** a rate: the **numerical** maximum
demand rate remains a system input (§9 **S-1**). Until it is supplied, no DC credit can be closed and the
assumed rate shall be carried as a **limit of use** in [D3].

| Group class | Rule | Rationale |
|-------------|------|-----------|
| **Demand-rate-scaled groups — G1, G2, G3, G4, G7, G8, G9** | The diagnostic rate shall exceed the assumed maximum STO demand rate with an **order-of-magnitude margin** | These groups bound the fault-exposure window of failure modes that must be revealed **between** demands |
| **Demand-triggered group — G5** | Executes on **every** demand by construction, so the margin rule is **inapplicable and unnecessary** | The diagnostic and the demand are the same event |
| **Non-scaled groups — G6, G10** | The margin rule **shall not** be applied. G6 (≥ 1 / 24 h) and G10 (PTI = 5 years) are **not** demand-rate-scaled and cannot be made so | Their failure populations are booked into [D1] through their **own** intervals and, for G10, through the proof test. Applying the margin rule to them would make the rule unsatisfiable for any realistic demand rate |

> **This distinction is binding.** A blanket «diagnostic rate ≫ demand rate» statement applied across the
> whole group table would be self-contradictory the moment S-1 supplies a number. Each group carries its
> own interval into [D1] and is judged against that interval alone.

**Detection and reaction time shall be stated per diagnostic group, never as one figure.** The credited
diagnostics span more than seven orders of magnitude in interval. A single scalar understates the slow
groups and would mislead the machine integrator.

| # | Diagnostic group | Detection interval | **Detection + reaction** |
|---|------------------|--------------------|--------------------------|
| G1 | Input acquisition, filtering, channel sampling | 1 tick … `T_mon` ≤ 20 ms | **≤ 30 ms** |
| G2 | Dark-pulse test loops (channels A and B) | `DTI` 2…100 ms | **≤ 110 ms** at DTI = 100 ms |
| G3 | Supply monitors | `T_mon` ≤ 20 ms | **≤ 30 ms** |
| G4 | **Channel A/B discrepancy** (`DIAG-002`) | `Tmismatch_max` = **1 s** | **≈ 1.01 s — longest online group** |
| G5 | Demand-time no-PWM verification (`DIAG-011`) | per demand, window ≈ 150 ms | **≤ 160 ms after each demand** |
| G6 | Online buffer test | ≥ once per 24 h | **≤ 24 h + 10 ms** |
| G7 | Image CRC, configuration readback | background sweep period, stated in [D2] | **sweep + 10 ms** |
| G8 | Windowed watchdog (`DIAG-012`) | stated maximum detection time | **stated max detection time** |
| G9 | Execution assurance (`DIAG-014`) | per-diagnostic bound | **bound + 10 ms** |
| G10 | **Not covered online — DU residue** | **PTI = 5 years** | **PTI**; **PTC target ≥ 99 %, coverage evidence in [D1] / [D3]** |

Each group shall carry **its own** interval into [D1]. Averaging the groups, or applying one group's
interval to another group's failure population, is **prohibited**. G10 is not a detection time: it is
the admission that this population is not diagnosed online.

**Process safety time:** this document does **not** fix PST. The firmware **declares** the **longest
online group** — currently G4 at ≈ **1.01 s**. Confirming **longest online group ≤ PST** is a
**condition of use** stated in [D3] and owned by the machine integrator. PST shall **never** be derived
from this diagnostic budget (§9 **S-4**). Where a shorter declared figure is needed, `Tmismatch_max`
shall be reduced — which requires `Tskew,hw,max` to be established first (§9 **S-5**) — and **not**
obtained by re-labelling.

**Evidence owner:** per-group timing measurement in [D2]; trace of each group's interval into [D1].

---

### 3.2 Channel diagnostics

#### STO-SRS_FW-DIAG-002 — Channel Discrepancy Monitoring

| Req. No. | STO-SRS_FW-DIAG-002 | Name | Channel Discrepancy Monitoring |
|----------|---------------------|------|--------------------------------|
| SC source | STO-SC_FW-011 | HW source | SRS-HW-DIAG-002 |

**Purpose:** reveal the `stuck-allow` failure mode of a channel enable, which is not directly
observable.
**Trigger:** continuous, every acquisition tick.
**Interval:** `Tmismatch_max` = **1 s** — the fixed window of `SRS-HW-DIAG-002`.
**Confirmation:** the two channel observations are compared against the polarity truth table; the
mismatch timer runs while they disagree.
**Reaction:** latch a channel-discrepancy fault; assert the additive inhibit within `Treact,fw`; block
re-enable; report the fault code for display.

**Discrimination rule — stated in the demand direction, never in electrical levels.** «active» = the
channel observation is in the **STO-demanded** direction; «inactive» = it is in the **permit**
direction.

| Channel A observation | Channel B observation | Interpretation |
|---|---|---|
| inactive | inactive | Normal operation, **no demand** |
| **active** | **active** | **Valid STO demand** — both channels agree; **not** a fault |
| active | inactive | **Discrepancy** — start the `Tmismatch_max` timer |
| inactive | active | **Discrepancy** — start the `Tmismatch_max` timer |

**No document in this set shall paraphrase this table in electrical terms.** The **electrical level at
the MCU pin** corresponding to «active» is a distinct fact from the channel-enable polarity: it is set
by the feedback buffer and the tap point, it is a configuration-dataset item (`STO-SRS_FW-S-022`) read
back at startup, and it is carried as open item **H-12** until confirmed against [S1].

**Skew constraint:** `Tskew,hw,max` is **not established** (§9 **S-5**). The constraint
`Tskew,hw,max < Tmismatch_max` shall be discharged **by test** — no spurious discrepancy latch across
the tolerance corner. **No analysis may reduce `Tmismatch_max` below 1 s** unless the skew is first
established.

**Observability constraint:** the Safety-MCU has **no channel-enable readback** and there is **no EDM**.
The check is therefore **channel-A-against-channel-B**, never enable-against-feedback.

**Evidence owner:** per-channel fault injection and boundary tests at `Tmismatch_max` ± tolerance ([D2]).

---

#### STO-SRS_FW-DIAG-008 — Online Opto Test Loops

| Req. No. | STO-SRS_FW-DIAG-008 | Name | Online Opto Test Loops |
|----------|---------------------|------|-------------------------|
| SC source | STO-SC_FW-009, STO-SC_FW-010 | HW source | SRS-HW-DIAG-001, SRS-HW-DIAG-004 |

**Purpose:** reveal a stuck or degraded opto input path in each channel.
**Trigger:** power-on self-test **and online** in the ready and running states — not only at startup.
**Interval:** within the DTI of `STO-SRS_FW-DIAG-001`; the two loops are scheduled with **diverse
phase** so that a common-mode disturbance cannot align with both.
**Confirmation:** the response is valid **only** inside the settling and sampling window, and the
observation must **return to baseline**; per-channel results remain separate until the combined
decision.
**Reaction:** latch the per-channel opto fault; outputs safe within `Treact,fw`.

**Independence and its limit — stated, not hidden.** The loops are independent in stimulus and in
opto/node path. Their feedback legs **share** an external buffer and its supply rail — a hardware
common-cause point. That shared element is a **HW-FMEDA / DFA cut-set item**; the firmware detects it
only as both-channel feedback loss or as a supply fault, and shall **not** be credited with detecting it
as an independent per-channel fault.

**Evidence owner:** fault injection per channel ([D2]); cut-set treatment in [D1].

---

#### STO-SRS_FW-DIAG-009 — Test-Pulse / Real-Demand Discrimination

| Req. No. | STO-SRS_FW-DIAG-009 | Name | Test-Pulse / Real-Demand Discrimination |
|----------|---------------------|------|------------------------------------------|
| SC source | STO-SC_FW-010, STO-SC_FW-026 | HW source | SRS-HW-DIAG-001(b), SYS-SC-006 |

**Purpose:** guarantee that a diagnostic stimulus can never be interpreted as, or interfere with, a
real STO demand.

| Parameter | Requirement |
|-----------|-------------|
| Test-pulse width | **Design candidate ≈ 200 µs.** Hard limit **≤ 1 ms**, set by **two constraints that apply simultaneously — the stricter governs**: (a) ≤ **one tenth** of the real-demand qualification filter below, so the pulse cannot be qualified as a demand **at the limit**, not merely at the candidate; (b) ≤ **10 %** of the channel-enable filter time constant. **The limit shall not be raised toward the qualification filter.** Buffer-test pulses shall additionally be narrower than the bridge minimum dead time |
| Real-demand qualification filter | A demand-direction level lasting **≥ 10 ms** is a real STO demand, **unconditionally** |
| Independence | The real-demand detection path shall be **independent of the test-window logic** |
| Collision handling | A qualified demand arriving inside a test window shall be processed as a demand; the running test shall be **aborted and marked invalid — not FAIL** |
| Bounding of aborts | «Invalid» is not «executed». Aborted executions shall be **counted and bounded** per `STO-SRS_FW-DIAG-014` |

**Two independent non-interference arguments** shall both be recorded, and the firmware limit shall
**not** be relaxed on the strength of the hardware one:

1. **Firmware:** the test pulse is bounded at **≤ 1 ms** against a **≥ 10 ms** qualification filter, so
   **at least one order of magnitude** separates them **at the hard limit** — and two orders at the
   200 µs design candidate — and the pulse can never be qualified as a demand. **This argument shall be
   made against the limit, not against the candidate**, so that a later change of the candidate value
   cannot invalidate it.
2. **Hardware (structural):** the channel-enable network is a low-pass whose time constant is orders of
   magnitude longer than the test pulse, so the excursion the pulse can produce at the buffer
   output-enable stays far below its effective threshold. The numeric attenuation lives in the hardware
   analysis evidence and is not restated here. The pulse width shall stay below 10 % of the
   channel-enable filter time constant.

**Evidence owner:** timing-boundary and torque-disturbance tests ([D2]); hardware analysis for
argument 2.

---

### 3.3 Supply and buffer diagnostics

#### STO-SRS_FW-DIAG-010 — Supply Monitoring

| Req. No. | STO-SRS_FW-DIAG-010 | Name | Supply Monitoring |
|----------|---------------------|------|-------------------|
| SC source | STO-SC_FW-015, STO-SC_FW-016 | HW source | SRS-HW-DIAG-005, SRS-HW-S-019 |

**Purpose:** reveal an out-of-range STO supply rail.
**Trigger:** power-on self-test and continuous online monitoring.
**Interval:** `T_mon ≤ 20 ms`.

| Rail | Mechanism | Confirmation |
|------|-----------|--------------|
| Channel A 5 V rail | Digital detector (interrupt-driven) **+** independent analog range monitor | The digital and analog observations are cross-checked for plausibility; an implausible combination is itself a confirmed fault |
| Channel B 5 V rail | Digital detector **+** independent analog range monitor | As above |
| Safety-MCU 3.3 V rail | **Two-part check, both parts must pass:** (a) an **absolute** measurement against the internal voltage reference, window-checked with confirmation; (b) a **signal-path plausibility** check of the divided input | Failure of **either** part latches a supply fault |

**Rationale for the two-part rail check:** the MCU's analog reference **is** the monitored rail, so a
divided input of that rail is ratiometric and reads a constant value regardless of the rail voltage.
Part (b) detects divider, track and analog-input faults that would otherwise leave part (a)
unverifiable.

**Reaction:** latch a supply fault; assert the additive inhibit within `Treact,fw`; report for display.

**Boundary note:** the external supervisor remains the **hardware** undervoltage backstop and shall not
be claimed as a firmware diagnostic. If the reference calibration accuracy proves insufficient for the
required window, a **hardware change request** shall be raised rather than the requirement relaxed.

**Evidence owner:** rail injection tests ([D2]).

---

#### STO-SRS_FW-DIAG-011 — Output-Buffer Diagnosis

| Req. No. | STO-SRS_FW-DIAG-011 | Name | Output-Buffer Diagnosis |
|----------|---------------------|------|--------------------------|
| SC source | STO-SC_FW-013, STO-SC_FW-014 | HW source | SRS-HW-DIAG-001(b), SYS-SC-015, SYS-SC-016 |

**Purpose:** reveal a buffer output-enable stuck in the enabled state.
**Trigger:** two mechanisms, both required —

1. **Periodic buffer test** — stimulus and return inside a validated non-interrupting window, at every
   motor enable/disable cycle, at least once per day for continuously running drives, plus online
   periodic execution inside the DTI. Availability of a suitable window is **not guaranteed**;
   unavailable windows shall be counted and bounded per `STO-SRS_FW-DIAG-014`;
2. **Demand-time verification** — whenever STO is active, verify the **absence of PWM activity at the
   buffer output side**, so a stuck-enabled fault is detected **at every demand**.

**Interval:** DTI for mechanism 1; **every demand** for mechanism 2.

**Confirmation — the verification window is bounded from below, not from above:**

`T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`

with `T_STO_resp,max` = the declared **100 ms**. Design value **150 ms**, held as a configuration item.
Setting it shorter than `T_STO_resp,max` would report a buffer fault on **every** legitimate demand on a
healthy drive. This is the **single permitted** Class-A → Class-B dependency of `STO-SRS_FW-S-011`.

**Reaction:** latch the **independent SIL-relevant fault class** of `STO-SRS_FW-S-029` — not the
ordinary buffer-fault class — and assert the additive inhibit within the fixed bound `Treact,fw`.
Exceeding `T_verify,demand` means the observation did not confirm torque removal — it does **not** mean
torque is still present, and it does **not** identify which channel failed. **This is Context 2 of
`STO-SRS_FW-S-029`**, which specifies the conservative interpretation, the independent SIL-relevant fault
classification and its authorized-reset-only handling, the [D1] booking rule and the condition of use
that follow. Mechanism 2 shall not be specified or verified independently of it.

**Observation limit — substitution argument.** No Safety-MCU input reads the buffer output-enable level
or the buffer output nets directly. The observation is made through the buffer-test return: the test bit
shares the **same output-enable** as the PWM bits of the same package, so driving the test input active
while reading the return **inactive** proves the package is in high impedance, and the pull-downs on the
buffer outputs guarantee a defined level while it is. **Per-bit stuck-active failures are not covered by
this observation** — they are covered by the second series buffer in the hardware architecture. This
argument shall **not** be paraphrased as "the firmware reads the buffer output".

**Evidence owner:** fault injection forcing the output-enable active under an STO demand ([D2]).

---

### 3.4 Startup, supervision and execution assurance

#### STO-SRS_FW-DIAG-003 — Power-On Self-Test Completion and Deferral Rule

| Req. No. | STO-SRS_FW-DIAG-003 | Name | Power-On Self-Test Completion and Deferral Rule |
|----------|---------------------|------|--------------------------------------------------|
| SC source | STO-SC_FW-022 | HW source | SRS-HW-DIAG-006, SRS-HW-DIAG-001(a) |

**Purpose:** establish that the diagnostic layer and the diagnosed hardware are healthy before motor
enable is permitted.
**Trigger:** every power-up and reset.
**Interval:** complete within **≤ 500 ms** of power application, before motor enable.
**Confirmation:** readiness shall not be entered unless **all** executed steps pass. The self-test shall
cover as a minimum: STO channel open- and short-circuit detection; supply over- and under-voltage;
output-buffer response to the test pulse; channel feedback mismatch.
**Reaction:** any failure is a safety-related fault — latch, block motor enable, assert the additive
inhibit. Outputs shall remain safe for the **whole** startup window.

**Power-up with an STO demand already present is a normal case, not a self-test failure.** A machine is
routinely energised with the guard open, so both channels may already be in the demand state when the
Safety-MCU starts. The dark-pulse test loops then have **no permit baseline to depart from**. The
firmware shall therefore:

| # | Requirement |
|---|-------------|
| 1 | Classify every self-test step in the configuration dataset as **demand-independent** or **permit-baseline-dependent** |
| 2 | Execute all demand-independent steps unconditionally; failure of any of them is a self-test failure |
| 3 | Mark permit-baseline-dependent steps **DEFERRED — not executed and not failed** — while a qualified STO demand is present |
| 4 | **Refuse readiness** while any step is deferred; the drive shall not be enabled |
| 5 | Execute the deferred steps as soon as the demand is released, **before** granting readiness |
| 6 | Treat a step still outstanding after **`Tdefer,max`** of **accumulated permit time** as a confirmed fault (`STO-SRS_FW-DIAG-014`), so that a demand pattern cannot hide an untested channel indefinitely |
| 7 | Publish the deferred condition in the report register image, so the state is never silent |

The ≤ 500 ms budget applies to the steps actually executed.

**Evidence owner:** self-test executed with an STO demand asserted before power-up; deferral and
`Tdefer,max` expiry tests ([D2]).

---

#### STO-SRS_FW-DIAG-004 — Startup Integrity Gate

| Req. No. | STO-SRS_FW-DIAG-004 | Name | Startup Integrity Gate |
|----------|---------------------|------|-------------------------|
| SC source | STO-SC_FW-022 | HW source | SRS-HW-DIAG-006 |

**Purpose:** establish that the firmware is running the intended configuration on the intended device
before any stimulus is applied to the hardware.
**Trigger:** every startup, before any diagnostic stimulus.
**Interval:** once per startup, inside the ≤ 500 ms budget of `STO-SRS_FW-DIAG-003`. The periodic
re-execution of the same checks during operation belongs to `STO-SRS_FW-S-022` and is counted in the
Class B budget there.
**Confirmation, in order:** safe defaults; reset-cause read and clear; MCU startup self-diagnostics;
configuration-dataset CRC; option-image readback; pin-configuration readback including the remap and
arbitration-input checks.
**Reaction:** any mismatch → safe state, refuse readiness.

**Evidence owner:** negative test per item ([D2]).

---

#### STO-SRS_FW-DIAG-005 / DIAG-006 / DIAG-007 — Self-Test Coverage Items

> **Common pattern fields for `DIAG-005`, `DIAG-006` and `DIAG-007`.**
> **Trigger:** power-on self-test, as steps of `STO-SRS_FW-DIAG-003`.
> **Interval:** once per startup, inside the ≤ 500 ms budget; the corresponding **online** executions are
> specified by `DIAG-008` (loops), `DIAG-010` (rails) and `DIAG-011` (buffer) and are **not** duplicated
> here.
> **Reaction:** latch the corresponding fault and **refuse readiness**; outputs remain safe for the whole
> startup window.

| Req. No. | Name | Purpose (fault model) | Confirmation |
|----------|------|------------------------|--------------|
| `STO-SRS_FW-DIAG-005` | Dual independent test loops | Stuck or degraded opto input path in either channel, present at startup | Both opto test loops shall be executed with results stored **separately before any combined decision**. Failure of either loop refuses readiness. Both loops are permit-baseline-dependent per `DIAG-003` |
| `STO-SRS_FW-DIAG-006` | Supply check | Out-of-range or implausibly reported STO supply rail, present at startup | Both 5 V rails shall be verified through **both** the digital detectors and the analog range monitors, cross-checked for plausibility; the MCU rail shall be verified per `DIAG-010`. Any out-of-range or implausible combination refuses readiness |
| `STO-SRS_FW-DIAG-007` | Output-buffer test | Output-buffer package unable to reach or evidence high impedance, present at startup | The buffer test stimulus and return shall be verified. Mismatch → latch, refuse readiness |

**Evidence owner:** fault injection per item ([D2]).

---

#### STO-SRS_FW-DIAG-012 — Windowed Watchdog and Stuck-Pass Defence

| Req. No. | STO-SRS_FW-DIAG-012 | Name | Windowed Watchdog and Stuck-Pass Defence |
|----------|---------------------|------|-------------------------------------------|
| SC source | STO-SC_FW-027, STO-SC_FW-028 | HW source | — |

**Purpose:** reveal a frozen or runaway scheduler and a silent CPU halt.
**Trigger:** continuous.
**Interval:** a **stated maximum detection time**, derived from the configured window at the
**worst-case oscillator tolerance in both directions**. It shall **not** be stated against PST and shall
not be described as immediate.

| Property | Requirement |
|----------|-------------|
| Clock | An **independent low-speed oscillator**, separate from the system clock, so the watchdog keeps counting if the main clock stops |
| Arming | **Hardware-started by configuration**; not stoppable by software |
| Window | Refresh valid **only** inside the configured window; refreshing too early (runaway) or too late (stall) forces a reset |
| Refresh rule | **Token-fed:** refresh only on a **fresh, complete completion-token set** from independent diagnostic modules. A plain boolean "PASS" shall **not** be an accepted interface, and the state machine shall **not** feed the watchdog |
| Timebase cross-check | The watchdog oscillator period shall be measured against the system clock each cycle; an implausible result shall **withhold its completion token**, stopping the refresh |
| Reset path | The watchdog reset shall re-enter through safe defaults and reset-cause qualification; it shall never silently clear a latched fault or grant readiness |
| Independence | Liveness supervision shall not rely on the RZ/T2M in any way |

**Coverage claim limitation.** **No diagnostic-coverage figure shall be attached to this mechanism**
until the fault-injection matrix of [D2] — stuck refresh, token starvation, frozen scheduler, runaway
loop, oscillator drift in **both** directions, refresh attempted outside the window — has been executed.

**Evidence owner:** watchdog fault-injection matrix ([D2]).

---

#### STO-SRS_FW-DIAG-013 — Behaviour on Loss of CPU Control

| Req. No. | STO-SRS_FW-DIAG-013 | Name | Behaviour on Loss of CPU Control |
|----------|---------------------|------|-----------------------------------|
| SC source | STO-SC_FW-028 | HW source | — |

**Purpose:** define the credited chain when the CPU can no longer execute correctly.
**Trigger:** continuous — this requirement is not a scheduled test but the **behaviour** that shall hold
whenever liveness is lost.
**Interval:** governed by `STO-SRS_FW-DIAG-012`; the credited detection latency is the **stated maximum
detection time** of the windowed watchdog (value and derivation owned by §9 **S-10**).
**Confirmation:** none of its own — the confirming mechanism is the watchdog window of `DIAG-012`; a
second confirmation stage would only delay the reset and is therefore deliberately **not applicable**.
**Reaction:** watchdog reset → credited pins revert to inputs → external pull-ups hold the inhibit level
→ safe defaults and fault latch on restart, as detailed below.

Because the Safety-MCU is a general-purpose device with no published safety manual or FMEDA
(`STO-SRS_FW-S-013`), **no MCU-internal hardware mechanism shall be credited** with bringing the
credited outputs to the inhibit level. The credited chain is:

1. the windowed watchdog of `STO-SRS_FW-DIAG-012`, hardware-started and not stoppable by software,
   detects the loss of liveness and resets the MCU;
2. after reset the credited outputs are inputs and drive nothing;
3. the **external** pull-ups hold the inhibit level while the MCU is not driving **and its supply rail
   is present** — this chain is **not** credited for loss of that rail itself (see `STO-SRS_FW-S-002`
   and §9 **H-10**);
4. on restart the safe defaults of `STO-SRS_FW-S-002` are applied before anything else and the fault is
   latched.

A timer-based idle-state configuration of the credited outputs may be applied **in addition**, as a
**supplementary measure only**. **No diagnostic coverage and no reaction time shall be claimed for it**;
its verification is limited to **non-interference** — it shall never be capable of driving a credited
output to the permit level.

**Evidence owner:** watchdog-reset path test; runaway-loop and frozen-scheduler injection; negative test
of the supplementary measure ([D2]).

---

#### STO-SRS_FW-DIAG-014 — Diagnostic Execution Assurance

| Req. No. | STO-SRS_FW-DIAG-014 | Name | Diagnostic Execution Assurance |
|----------|---------------------|------|---------------------------------|
| SC source | STO-SC_FW-042 | HW source | SRS-HW-DIAG-001 |

**Purpose:** make the **absence** of a diagnostic detectable and bounded.

Every diagnostic-coverage figure in [D1] presumes that the diagnostic **actually executed** within its
stated interval. Several mechanisms in this specification legitimately allow a diagnostic **not** to run
— an aborted-and-invalid test (`DIAG-009`), an unavailable non-interrupting buffer-test window
(`DIAG-011`), a deferred permit-baseline self-test step (`DIAG-003`), and non-interference deferral.
Each is individually correct and collectively **unbounded**, because «not executed» is not «failed».

The firmware shall therefore, for **every** credited diagnostic:

| # | Requirement |
|---|-------------|
| 1 | Maintain `t_since_last_success` — the time since the last **successful completion**, not since the last attempt |
| 2 | Compare it against a per-diagnostic bound held in the configuration dataset, derived from and **≤** that diagnostic's interval in the group table of `DIAG-001`, with a stated margin |
| 3 | Maintain counters for attempts, successful completions, aborted-invalid, deferred and skipped executions, persisted across resets where the diagnostic spans resets |
| 4 | Latch a **confirmed fault** when a bound is exceeded, with the reaction of `STO-SRS_FW-S-024` within `Treact,fw`. This shall **not** be implemented as a warning or as a retry |
| 5 | Latch a confirmed fault when the abort or skip ratio exceeds a configured threshold — a diagnostic that is usually aborted is a diagnostic that is not there |
| 6 | Apply `Tdefer,max`, measured in **accumulated permit time**, to deferred self-test steps |
| 7 | Publish the counters and the stale or deferred condition in the report register image, so the condition is **visible before** it becomes a fault |

**Scope limit.** **No diagnostic coverage shall be claimed for this requirement** — it is the
precondition that makes the other DC claims admissible.

**Evidence owner:** diagnostic-starvation injection ([D2]).

---

## 4. Platform and Interface Requirements

### 4.1 Platform

#### STO-SRS_FW-S-013 — Safety-MCU Platform

| Req. No. | STO-SRS_FW-S-013 | Name | Safety-MCU Platform |
|----------|------------------|------|---------------------|
| SC source | STO-SC_FW-005 | HW source | SRS-HW-DIAG-002, SYS-SC-015 |

**Description:** The firmware shall execute on the **dedicated Safety-MCU** of control board
`TME85332_A60_01` — a 32-bit microcontroller with **16 KB program memory and 12 KB RAM with parity**,
supplied from the board 3.3 V rail. The exact device type, reference designator and pin assignment are
**configuration items** held in [SC] and in the configuration dataset, and are governed by [S1].

> **Why the memory figures are stated here.** They are the **budget basis** of §9 **S-6** (resource
> feasibility) and of `STO-SRS_FW-NS-005`; without them S-6 has no reference against which to close.
> This is the declared exception of §1.3 — they are a **requirement input**, not an implementation
> detail, and they are the only device attributes stated in this document.

The Safety-MCU is a **general-purpose microcontroller**. No safety manual, FMEDA or safety-analysis
report is published for the device family, therefore **no MCU-internal hardware mechanism shall be
credited as a safe-state actuator**, and no diagnostic coverage shall be claimed for one. Device
features may be configured as supplementary measures, but the design shall be correct and the coverage
claim complete without them.

The Safety-MCU shall host **no application other than this safety-diagnostic function**.

**Loss of the MCU supply rail** shall leave the hardware STO path fully operative (`SRS-HW-S-019`); the
firmware shall latch a fault on recovery.

**Reset domain.** The Safety-MCU reset net is **shared** with the RZ/T2M domain through the board
supervisor and is reachable from an external connector. The consequences are specified in
`STO-SRS_FW-FFI-006` (open item **H-10**). The platform independence claimed above covers memory, CPU,
clock and supply — it does **not** cover reset.

---

#### STO-SRS_FW-S-014 — Clock, Timebase and Clock Security

| Req. No. | STO-SRS_FW-S-014 | Name | Clock, Timebase and Clock Security |
|----------|------------------|------|------------------------------------|
| SC source | STO-SC_FW-017 | HW source | — |

**Description:**

- The system clock shall be the **48 MHz external crystal** source with the **clock security system
  enabled**.
- A clock-security trip shall latch a fault and trigger the fault reaction of `STO-SRS_FW-S-024`. **No
  credit** is taken for any automatic hardware routing of that trip to the output pins.
- An **independent low-speed oscillator** shall clock the windowed watchdog; the internal high-speed
  oscillator shall serve as clock-security fallback and as the diverse reference for the timebase
  cross-measurement.
- All worst-case execution time results shall be established **by measurement on target**, not by
  estimate.

---

### 4.2 Credited interface — functional signal dictionary

> This section defines the signals that are **safety-allocated or testability-relevant**. Pin numbers,
> MCU resource assignments and net-level routing are **configuration items** held in the Safety Concept
> and in the configuration dataset (`STO-SRS_FW-S-022`), and are governed by the netlist [S1].

#### STO-SRS_FW-S-015 — Credited Safety Outputs

| Req. No. | STO-SRS_FW-S-015 | Name | Credited Safety Outputs |
|----------|------------------|------|-------------------------|
| SC source | STO-SC_FW-013 | HW source | SRS-HW-S-004, SYS-SC-015 |

**Description:** The **only** physical credited outputs of the firmware are the two **additive inhibit**
signals, one per channel, which reach the **secondary** output-enable of the corresponding output buffer
through an OR gate.

"Additive inhibit" means: the output can command **only toward** the no-torque state and is **not
required** for the hardware to reach the safe state.

| Property | Requirement |
|----------|-------------|
| Direction | Output, inhibit-asserting only |
| Safe direction | Held at the inhibit level by external pull-ups whenever the MCU is not driving and its supply rail is present |
| Owner of the electrical definition | [S1] netlist; recorded in the configuration dataset |

**Availability limitation.** The OR gate's second input is driven by the external Safety-PCBA in the
Wave-2 build variant, and that card can additionally clamp the firmware outputs. The additive inhibit is
therefore **not a guaranteed-available mechanism** and shall not be credited as one. The build variant in
force shall be an explicit, testable configuration (§9 **H-4**).

**Consequence — no requirement may be allocated to this mechanism as its credited carrier.** Because this
output is explicitly uncredited, `STO-SRS_FW-S-006` cannot discharge a torque-off obligation through it;
see `STO-SRS_FW-S-029` and open item **H-9**.

---

#### STO-SRS_FW-S-016 / S-017 / S-018 — Diagnostic Interface Signals

| Req. No. | Signal class | Function | Direction | Requirement | SC source | HW source |
|----------|--------------|----------|-----------|-------------|-----------|-----------|
| `STO-SRS_FW-S-016` | Channel test stimulus (A, B) | Dark-pulse stimulus into the opto path of each channel | Output | The two stimuli shall be **independent**; pulse width per `STO-SRS_FW-DIAG-009` | STO-SC_FW-009, STO-SC_FW-013 | SRS-HW-DIAG-004 |
| `STO-SRS_FW-S-017` | Channel observation (A, B) | Carries **both** the test response **and** the real demand state of its channel | Input | Tapped **upstream** of the channel-enable filter network; routed through a shared feedback buffer, which is a common-cause cut-set (`STO-SRS_FW-DIAG-008`) | STO-SC_FW-010, STO-SC_FW-012, STO-SC_FW-013 | SRS-HW-DIAG-004, [S1] |
| `STO-SRS_FW-S-017` | Buffer test stimulus / return (A, B) | Output-buffer high-impedance evidence | Output / input | Pulse narrower than the bridge minimum dead time; applied only to unused buffer channels | STO-SC_FW-014, STO-SC_FW-013 | SRS-HW-DIAG-005 |
| `STO-SRS_FW-S-018` | Supply digital detectors | Fast out-of-range flags for the two 5 V rails | Input, interrupt-capable | Per `STO-SRS_FW-DIAG-010` | STO-SC_FW-015, STO-SC_FW-013 | SRS-HW-DIAG-006 |
| `STO-SRS_FW-S-018` | Supply analog range monitors | Independent range measurement of the two 5 V rails and the MCU rail | Input, analog | Per `STO-SRS_FW-DIAG-010`; the MCU-rail input is ratiometric and shall be used **only** together with the internal reference | STO-SC_FW-015, STO-SC_FW-016, STO-SC_FW-013 | SRS-HW-DIAG-006 |
| `STO-SRS_FW-S-020` | Arbitration inputs | Observability of the external Safety-PCBA arbitration state | **Input only** | See `STO-SRS_FW-S-020` | STO-SC_FW-013, STO-SC_FW-039 | [S1] |
| `STO-SRS_FW-FFI-002` | Status link | Non-safety reporting to the RZ/T2M | Slave interface | See `STO-SRS_FW-FFI-002` | STO-SC_FW-032, STO-SC_FW-033 | [H1] |

Each input class shall have its **own** filtering or debouncing rule — window, minimum pulse, edge
versus level. A single uniform debounce shall **not** be applied to all inputs, so that filtering neither
delays detection, nor misses narrow pulses, nor masks an oscillating fault, nor collides with a test
window.

---

#### STO-SRS_FW-S-019 — Observability Constraint

| Req. No. | STO-SRS_FW-S-019 | Name | Observability Constraint — No Enable Readback |
|----------|------------------|------|------------------------------------------------|
| SC source | STO-SC_FW-012 | HW source | [S1] |

**Description:** The Safety-MCU has **no input** on the channel enables or on the buffer output-enable
nets, and the channel observations are tapped **upstream** of the channel-enable filter network. The
firmware therefore has **no direct observation of the actual buffer output-enable level**.

**No requirement, design element, diagnostic or verification case shall be written or credited as if the
buffer output-enable were read back.** The only indirect observation is the buffer-test return, through
the substitution argument of `STO-SRS_FW-DIAG-011`.

---

#### STO-SRS_FW-S-020 — Arbitration Inputs are Input-Only

| Req. No. | STO-SRS_FW-S-020 | Name | Arbitration Inputs are Input-Only |
|----------|------------------|------|------------------------------------|
| SC source | STO-SC_FW-013 | HW source | [S1] |

**Description:** The arbitration signals share their nets with the external Safety-PCBA connector and
with devices that can clamp the firmware's additive-inhibit outputs. The firmware shall configure both
as high-impedance inputs, shall **never** drive them, and shall verify their configuration at startup and
periodically. A "configured as output" condition is a **confirmed fault**.

---

### 4.3 Configuration integrity

#### STO-SRS_FW-S-021 — Pin-Function Configuration Constraint

| Req. No. | STO-SRS_FW-S-021 | Name | Pin-Function Configuration Constraint |
|----------|------------------|------|----------------------------------------|
| SC source | STO-SC_FW-018 | HW source | [S2] |

**Description:** The device offers an alternate-pin-mapping function that could route the test stimulus
onto the observation inputs. That mapping shall remain **disabled**, its expected value shall be part of
the configuration dataset, and it shall be read back at startup and periodically.

**Rationale — why this is a safety constraint and not a detail:** an unintended remap would couple the
test stimulus directly into the feedback path, so the test loop would observe its own stimulus and report
**PASS with the opto path completely broken** — a false-PASS failure that defeats the primary diagnostic.
On mismatch the firmware shall enter the safe state and refuse readiness.

---

#### STO-SRS_FW-S-022 — Configuration Dataset

| Req. No. | STO-SRS_FW-S-022 | Name | Configuration Dataset |
|----------|------------------|------|-----------------------|
| SC source | STO-SC_FW-029 | HW source | SRS-HW-S-021 |

**Description:** The credited board and diagnostic configuration shall be a **single, centrally managed,
compile-time-generated, read-only** dataset, versioned and CRC-protected, verified at startup. It shall
**not** be runtime-changeable and shall **not** exist as scattered hard-coded constants.

| Content | Rule |
|---------|------|
| Signal map, polarities and buffer output-enable active levels | Single authority for every credited signal semantic |
| **Observation polarity** | The electrical level corresponding to **active** for each channel observation — read back and compared at startup; open item **H-12** |
| Thresholds | Window limits for the analog rail monitors and the internal reference |
| Timing parameters | DTI, `Tmismatch_max`, test-pulse width, the **dark-pulse settling time, sampling validity window, return-to-baseline window and the diverse-phase offset of the two test loops** (values open — §9 **S-10e**), confirmation counts, `T_verify,demand`, `Tdefer,max` and the per-diagnostic execution-assurance bounds. **`Treact,fw` is not among them** — it is a fixed requirement, not a dataset entry (`STO-SRS_FW-FFI-003`) |
| Self-test step classification | Each step marked demand-independent or permit-baseline-dependent |
| Expected device option image | Watchdog hardware-start, fixed main-memory boot, readout protection level, brown-out level, RAM parity enabled, reset mode |
| Expected pin-configuration image | Mode, pull, speed, output type and alternate function of **every credited pin** |

**Single authority.** The **numeric values** of the device options, including the brown-out level, are
defined in this dataset and **nowhere else**. Where [D3] or any other document states such a value it
does so **by reference**; a restated number that diverges from the dataset is a **document defect** and
the dataset governs.

The pin-configuration registers of the credited signals shall be **re-read on the diagnostic schedule**
and compared against the image. A mismatch is a **confirmed fault**: latch and enter the safe state. This
check shall be counted in the **diagnostic test interval** and its execution time shall be part of the
Class B budget. **No hardware configuration-lock register is used and no hardware-lock credit may be
taken** — the coverage of this failure mode is derived from the software readback alone.

On CRC failure the firmware shall **enter the safe state and refuse readiness**.

Consistent with `SRS-HW-S-021`: no software parameter, configuration command or firmware-upgrade
operation may shield, bypass or modify the STO hardware safety logic.

---

#### STO-SRS_FW-S-023 — Device Option, Debug and Boot Protection

| Req. No. | STO-SRS_FW-S-023 | Name | Device Option, Debug and Boot Protection |
|----------|------------------|------|-------------------------------------------|
| SC source | STO-SC_FW-029 | HW source | SRS-HW-S-021 |

**Description:** Production firmware shall enforce and verify at startup: watchdog in **hardware-start**
mode; boot fixed to **main program memory**; readout protection and debug lock at the configured level;
brown-out level as configured; **RAM parity enabled**; reset mode as configured.

The **numeric values** live in the configuration dataset only; [D3] describes them and shall not restate
them. Any mismatch → safe state, refuse readiness. The field-service unlock and re-lock procedure shall be
defined in [D3].

---

## 5. Freedom From Interference (FFI)

> **FFI concept.** Freedom from interference is achieved **structurally** — separate silicon, separate
> supply rail, separate clock and a single application on the Safety-MCU — not by privilege separation on
> a shared core. The requirements below are therefore about **boundary discipline**.

#### STO-SRS_FW-FFI-001 — Single-Application Safety-MCU

| Req. No. | STO-SRS_FW-FFI-001 | Name | Single-Application Safety-MCU |
|----------|--------------------|------|-------------------------------|
| SC source | STO-SC_FW-031 | HW source | SRS-HW-S-012 |

**Description:** The Safety-MCU shall host **only** the safety-diagnostic function. No motion-control,
communication-stack or user application shall be linked into the same binary.

The non-credited status-reporting code shall not interfere with the credited task and shall be constrained
by bounded worst-case execution time inside the per-tick budget, **static allocation only** — no dynamic
memory, no recursion — and **explicit memory ownership**: the credited core and the reporting layer shall
share no mutable state except through a single, defined, one-directional publication buffer.

**This is a design constraint, not an observation.** If any additional application is ever linked into this
binary, the FFI argument collapses and shall be rebuilt.

---

#### STO-SRS_FW-FFI-002 — RZ/T2M Link is Non-Safety

| Req. No. | STO-SRS_FW-FFI-002 | Name | RZ/T2M Link is Non-Safety |
|----------|--------------------|------|----------------------------|
| SC source | STO-SC_FW-032, STO-SC_FW-033 | HW source | SRS-HW-S-012, SRS-HW-NS-001, SRS-HW-DIAG-004 |

**Description:** The link to the RZ/T2M is a **serial slave interface with the RZ/T2M as master**. The
Safety-MCU **cannot initiate a transfer**; all reporting is **master-polled**.

| Rule | Requirement |
|------|-------------|
| Purpose | Status and fault display, history logging **only** |
| Credit | **None** — no liveness credit, no DC credit, no safe-state path |
| Safety timing | No safety timing shall depend on this link |
| Decision locality | **All** runtime safety decisions — demand qualification, fault confirmation, latching, additive inhibit — shall be taken **locally inside the Safety-MCU boundary** |
| Robustness | Register image with version, type, sequence, length, payload and CRC — this protects the *report*, not a safety claim |
| Ordering | Local outputs shall already be safe **before** the event is published; an unpolled event is a reporting loss, never a safety loss |
| Reset and authorization requests | Accepted **only** with an explicit key **and** safe preconditions, and only subject to the five properties of `STO-SRS_FW-S-007` |
| Failure handling | CRC, sequence and timeout errors shall be counted for maintenance; **loss or corruption of the link shall have no STO safety consequence** |

**Boundary guard:** if a credited safety function is ever placed on this link, it re-enters the safety
boundary and a full safety-communication concept becomes mandatory. That is **explicitly excluded**.

---

#### STO-SRS_FW-FFI-003 — Fixed Firmware Reaction Bound (no configuration item)

| Req. No. | STO-SRS_FW-FFI-003 | Name | Fixed Firmware Reaction Bound (no configuration item) |
|----------|--------------------|------|--------------------------------------------------------|
| SC source | STO-SC_FW-025, STO-SC_FW-036 | HW source | SRS-HW-S-021 |

**Description:** The firmware reaction bound shall be **fixed at `Treact,fw` ≤ 10 ms** and shall **not
be configurable by any means** — not at commissioning, not over the non-safety link, not through the
configuration dataset, and not through any service or diagnostic interface. `Treact,fw` bounds the
interval from a **confirmed** fault decision to completion of the reaction sequence of
`STO-SRS_FW-S-024`: latch, assert the additive inhibit, persist, publish, block re-enable.

> **Revision note — decision of 2026-08-06.** An earlier issue of this document defined a
> commissioning-time configuration item **`Treact,cfg`**, bounded by `0 < Treact,cfg ≤ Treact,fw`. **That
> configuration item is deleted.** The parameter is **not** reintroduced under another name, and no
> requirement, diagnostic or dataset entry in this document refers to it.

| # | Requirement |
|---|-------------|
| 1 | `Treact,fw` shall be a **compile-time constant of the credited core**, not a dataset entry, so there is no load-time value to validate, no range to enforce and no stale or CRC-failed value to handle |
| 2 | The execution-assurance monitor of `STO-SRS_FW-DIAG-014` shall use **`Treact,fw`** as the bound whose breach is itself a confirmed fault |
| 3 | `Treact,fw` is a **Class B** quantity. It shall **never** be added to, subtracted from or traded against the Class A quantity `T_STO_resp` |
| 4 | [D3] shall declare `Treact,fw` as a **fixed product characteristic**, explicitly **not** a settable one |
| 5 | **No configuration data shall flow from the non-safety domain into the credited layer.** With this item deleted, the interface from the RZ/T2M to the Safety-MCU carries **no** value that any credited decision depends on (`STO-SRS_FW-FFI-002`) |

**Why the configuration item was removed, and why that is the safer position.** A settable reaction
bound would have been a value originating **outside** the safety boundary on which a credited timing
decision depends — requiring load-time range checking, CRC protection, staleness handling, a documented
invalid-value reaction and its own negative tests, all to permit a value that can only ever be **equal
to or tighter than** the fixed bound the firmware already guarantees. Removing it deletes that entire
mechanism together with its failure modes; nothing that the safety function needs is lost, because the
firmware still always reacts within `Treact,fw`.

**Evidence owner:** design review confirming the constant is not reachable from any dataset or
interface; reaction-latency measurement against `Treact,fw` at the worst-case corner; a negative test
demonstrating that no command or dataset entry can alter the bound ([D2]).

---

#### STO-SRS_FW-FFI-004 — Interrupt Discipline and Event-Rate Bounds

| Req. No. | STO-SRS_FW-FFI-004 | Name | Interrupt Discipline and Event-Rate Bounds |
|----------|--------------------|------|---------------------------------------------|
| SC source | STO-SC_FW-028 | HW source | — |

**Description:** Supply-fault and observation-edge interrupt handlers shall only **record an event** and
set a flag. Confirmation, latching and the output decision shall be taken in the periodic task, so that
confirmation stays on **one** code path and an interrupt storm cannot starve the credited cyclic task.

Each interrupt source shall have a **bounded event rate**; exceeding it is itself a confirmed fault —
an oscillating or chattering input — and shall be latched.

---

#### STO-SRS_FW-FFI-005 — Build-Variant Exclusivity

| Req. No. | STO-SRS_FW-FFI-005 | Name | Build-Variant Exclusivity |
|----------|--------------------|------|---------------------------|
| SC source | STO-SC_FW-032, STO-SC_FW-039 | HW source | [H2] SYS-SC-008 |

**Description:** The Safety-MCU and the external Safety PCBA share a reporting net and are therefore
**mutually exclusive build variants**. The firmware shall **not** be written to tolerate both being
present. The variant in force shall be stated explicitly in [D3] and shall be exercised as a **testable**
case in the V&V configuration matrix — never as an implicit assumption.

---

#### STO-SRS_FW-FFI-006 — Reset-Domain Independence and Diagnostic-Layer Presence

| Req. No. | STO-SRS_FW-FFI-006 | Name | Reset-Domain Independence and Diagnostic-Layer Presence |
|----------|--------------------|------|----------------------------------------------------------|
| SC source | STO-SC_FW-041 | HW source | [S1], SRS-HW-S-012 |

**Description:** `STO-SRS_FW-FFI-001` establishes independence of **memory, CPU, clock and supply**. It
does **not** establish independence of the **reset domain**: the Safety-MCU reset net is shared with the
RZ/T2M domain through the board supervisor and is reachable from an external connector.

**Failure mode.** A QM-side agent — RZ/T2M firmware, a supervisor fault, a service tool or a connector
fault — may hold the Safety-MCU in reset or reset it repeatedly. While that condition persists:

| Effect | Firmware-detectable? |
|--------|----------------------|
| Every credited diagnostic stops executing | **No** — there is no CPU to notice |
| The additive-inhibit outputs are held safe by the external pull-ups | — (outputs remain safe) |
| The persisted uncontrolled-reset counter never increments — it requires code execution | **No** |
| The report register image stops updating | Only by the **QM** RZ/T2M, which carries no credit |
| The diagnostic coverage claimed in [D1] is **entirely absent** | **No** |

The outputs remain safe; what is lost, silently, is the **whole diagnostic layer**. Under
EN ISO 13849-1 Category 3 the single-fault detection required at or before the next demand is not
generated at all, and nothing inside the boundary can report the loss.

**Requirements:**

| # | Requirement | Owner |
|---|-------------|-------|
| 1 | It shall be established against [S1] whether any QM-side or externally accessible agent can assert the Safety-MCU reset | Hardware (§9 **H-10**) |
| 2 | If it can, either the reset shall be made **independent** of the QM domain, or an **out-of-boundary liveness check** shall be provided — an aliveness signal observed by a credited element, **not** by the RZ/T2M | Hardware |
| 3 | Until 1 and 2 are resolved, [D1] shall **not** claim the firmware diagnostic coverage unconditionally: «Safety-MCU present, powered and out of reset» shall be a **stated precondition** of that coverage | [D1] |
| 4 | The condition shall appear as an explicit **not-covered** entry in the DU → DD mapping and as a condition of use in [D3] | [D1], [D3] |
| 5 | The firmware shall publish a **reset counter** and an **uptime** value so that an external observer *can* notice the condition, while claiming **no credit** for that observation | Firmware |

**What the firmware cannot promise.** No firmware measure can close this: a diagnostic layer cannot
diagnose its own absence, and the observation must come from outside the boundary. This requirement
records the gap so that it is not mistaken for a covered case.

**Evidence owner:** requirements 1–2 are an entry condition of **Gate 2**; requirement 5 is verified by
external reset assertion test in [D2].

---

## 6. Non-Functional Requirements

| Req. No. | Name | Requirement | SC source | Evidence owner |
|----------|------|-------------|-----------|----------------|
| `STO-SRS_FW-NS-002` | Coding standard and static analysis | All credited code shall comply with a **MISRA C:2023** subset with **no dynamic memory, no recursion, no exceptions and no variadic functions**. Static analysis shall resolve **100 %** of Mandatory and Required findings; Advisory deviations shall be individually justified | STO-SC_FW-030, [SC] §9.2 | Static-analysis report |
| `STO-SRS_FW-NS-003` | Structural coverage | **Statement and branch/decision coverage** shall be achieved on the credited core. MC/DC is **not mandated at SC 2** but is recommended for demand qualification, fault confirmation, the latch and the output driver. Coverage instrumentation shall never be used as evidence that the timing budget is met | STO-SC_FW-030, [SC] §9.2 | Coverage report |
| `STO-SRS_FW-NS-004` | Tool qualification | Compiler, linker and static analyser shall be covered by confidence-from-use evidence or by tool qualification per EN IEC 61508-3 §7.4.4. Exact tool versions shall be recorded and frozen. **If no certified library is used, no certified-library claim is made** | STO-SC_FW-030 | Tool-confidence evidence |
| `STO-SRS_FW-NS-005` | Resource and timing budget | Base period **62.5 µs**; per-tick budget **3000 CPU cycles**; credited cyclic task including interrupt preemption **≤ 60 %** of the tick; fault confirmation by n-out-of-m over consecutive samples within a **1 ms** window. **All budgets shall be verified by measurement on target, never by estimate** | STO-SC_FW-036, STO-SC_FW-042 | On-target measurement (§9 **S-6**) |
| `STO-SRS_FW-NS-006` | Configuration management and traceability | Version control with branching and tagging; semantic versioning; ticket-linked commits; **bi-directional traceability** SRS ↔ SC ↔ code ↔ test; signed and CRC-protected release artifacts | STO-SC_FW-030, STO-SC_FW-034 | Traceability audit |

> **The resource budget is an allocation, not a demonstration.** The per-tick cycle budget and the total
> program-memory and RAM footprint are **asserted and not yet demonstrated**. A per-module worst-case
> execution time and footprint estimate for the full credited workload shall be produced and compared
> against these budgets (§9 **S-6**, entry condition of Gate 3). If a budget cannot be met the response
> shall be, in this order: reduce the claimed DC in [D1]; raise the base period with a corresponding
> change to the affected group intervals; raise a hardware change request. Each shall carry an impact
> analysis. **A credited diagnostic shall never be dropped, thinned or lengthened silently to fit the
> budget.**

---

#### STO-SRS_FW-NS-007 — Software Safety Manual Content and Conditions of Use

| Req. No. | STO-SRS_FW-NS-007 | Name | Software Safety Manual Content and Conditions of Use |
|----------|-------------------|------|-------------------------------------------------------|
| SC source | STO-SC_FW-034 | HW source | SRS-HW-S-023, SRS-HW-S-024 |

**Description:** [D3] shall document at minimum: diagnostic limitations and what is **not** covered
online; timing assumptions and the stated watchdog maximum detection time; re-enable and fault-reset
rules; debug and boot protection and the field-service unlock/re-lock procedure; the permanent-fault
clear procedure; the fault-record wear budget; the build variant in force; and the proof-test steps
allocated to firmware.

[D3] shall additionally state the following **conditions and limits of use**:

| # | Condition / limit of use | Origin |
|---|--------------------------|--------|
| 1 | The **declared** STO response time is **100 ms**. The machine integrator shall size stopping performance and safety distances against 100 ms, not against the 30 ms typical | `S-005`, §9 S-2 |
| 2 | The drive **declares** its diagnostic detection-and-reaction time **per diagnostic group**; the value the integrator shall use is the **longest online group**, currently ≈ **1.01 s**. The integrator shall confirm **longest online group ≤ PST**. The drive does not fix PST | `DIAG-001`, §9 S-4 |
| 3 | The **assumed maximum STO demand rate** under which the diagnostic interval is adequate shall be stated as a numerical limit of use; operation above it invalidates the DC argument | `DIAG-001`, §9 S-1 |
| 4 | Detected faults lead to **stop and torque off, latched**. There is no degraded-operation mode; the drive shall be repaired before re-enable | `S-024`, §9 S-3 |
| 5 | A firmware-detected fault is **revealed and re-enable is blocked**; [D3] shall **not** state that it removes torque, because the detection-to-torque-off carrier is currently **uncredited** | `S-029`, §9 H-9 |
| 6 | **Unintended STO activation.** A diagnostic fault causes an **immediate, unannounced** torque-off. For suspended or gravity-loaded axes, or where an uncontrolled stop is itself hazardous, the machine builder shall provide external means — the drive provides **no controlled-stop-before-STO** behaviour and gives no advance warning | `S-024` |
| 7 | The firmware diagnostic coverage is claimed **only while the Safety-MCU is present, powered and out of reset**. That condition is **not firmware-detectable**; where the installation can assert the reset from outside the safety boundary, the integrator shall prevent it | `FFI-006`, §9 H-10 |
| 8 | Diagnostics may be **deferred** while STO is continuously demanded; a drive left in permanent demand will refuse readiness rather than run untested | `DIAG-003`, `DIAG-014` |

---

## 7. Installation and Maintenance Requirements

| Req. No. | Name | Requirement |
|----------|------|-------------|
| `STO-SRS_FW-S-027` | Firmware update protection | The safety firmware binary shall be CRC-protected and signed. Any integrity failure during update shall abort the update and retain the previous valid image. No firmware-upgrade operation shall be able to shield, bypass or modify the STO hardware safety logic |
| `STO-SRS_FW-S-028` | Commissioning and field service | Commissioning shall include a full STO function verification of both channels individually and simultaneously, the anti-restart check and the diagnostic display check. Field service requiring debug unlock shall follow the authorized procedure of [D3] and shall re-lock before returning the drive to service; the action shall be recorded |

---

## 8. Traceability Overview

> Bi-directional traceability is required by `STO-SRS_FW-NS-006`. The table below is the concept-level
> trace; requirement-to-test trace closure is a [D2] activity.

| SRS requirement | SC design element | HW source | Verification method |
|-----------------|-------------------|-----------|---------------------|
| S-001 | STO-SC_FW-002/003 | SRS-HW-S-004, SYS-SC-007 | Design review |
| S-002 | STO-SC_FW-014/020 | SRS-HW-S-002, S-019 | Capture + inspection + rail-collapse test |
| S-003 | STO-SC_FW-002 | SRS-HW-S-002, S-012, S-020 | Output-fault injection matrix |
| S-004 | STO-SC_FW-002 | SRS-HW-S-008 | Fault injection |
| S-005 | STO-SC_FW-024 | SRS-HW-S-003 | Documentary + hardware measurement |
| S-006 | STO-SC_FW-025 | SRS-HW-S-004 (see H-11) | Fault injection + timing |
| S-007 | STO-SC_FW-019/021 | SRS-HW-S-005, S-010, S-020 | Fault injection + power cycle |
| S-008 | STO-SC_FW-004 | SRS-HW-S-006 | Review |
| S-009 | STO-SC_FW-004 | SRS-HW-S-008, S-009 | FMEDA [D1] |
| S-010 | STO-SC_FW-030 | SYS-SC-015 | Lifecycle audit + [A1] |
| S-011 | STO-SC_FW-024/025/026/038 | SRS-HW-S-003, S-004 | Review + boundary test |
| S-012 | **STO-SC_FW-045** | SRS-HW-S-007, S-024 | Proof-test procedure review + negative test that no privileged mode exists |
| S-013 | STO-SC_FW-005 | SYS-SC-015 | Review |
| S-014 | STO-SC_FW-017 | — | Measurement + clock-security injection |
| S-015 | STO-SC_FW-013 | SYS-SC-015 | Netlist review + fault injection |
| S-016…S-018 | STO-SC_FW-009/013/015/016 | SRS-HW-DIAG-001/002/004/005 | Integration test |
| S-019 | STO-SC_FW-012 | [S1] | Design review |
| S-020 | STO-SC_FW-013 | [S1] | Negative test |
| S-021 | STO-SC_FW-018 | [S2] | Startup readback test |
| S-022 / S-023 | STO-SC_FW-029 | SRS-HW-S-021 | CRC and option mismatch tests |
| S-024 / S-025 / S-026 | STO-SC_FW-019/021 | SRS-HW-S-005, S-010, S-020 | Fault injection, power cycle, reset-cause injection |
| S-027 / S-028 | STO-SC_FW-034 | SRS-HW-S-021, S-023, S-024 | Update abort test + procedure review |
| S-029 | **STO-SC_FW-040** | SRS-HW-S-004 (see H-11) | Documentary review of [D1] and [D3] |
| DIAG-001 | STO-SC_FW-025 | SRS-HW-DIAG-001 | Timing-boundary test + FMEDA trace |
| DIAG-002 | STO-SC_FW-011 | SRS-HW-DIAG-002 | Fault injection + boundary test |
| DIAG-003 / DIAG-004 | STO-SC_FW-022 | SRS-HW-DIAG-006 | Startup timing + negative tests |
| DIAG-005 / DIAG-006 / DIAG-007 | STO-SC_FW-009/010/013/014/015/016 | SRS-HW-DIAG-004/005/006 | Fault injection |
| DIAG-008 / DIAG-009 | STO-SC_FW-009/010/026 | SRS-HW-DIAG-001/004 | Fault injection + timing boundary |
| DIAG-010 | STO-SC_FW-015/016 | SRS-HW-DIAG-005 | Rail injection test |
| DIAG-011 | STO-SC_FW-013/014 | SRS-HW-DIAG-001(b) | Fault injection with output-enable forced |
| DIAG-012 / DIAG-013 | STO-SC_FW-027/028 | — | Watchdog fault-injection matrix |
| DIAG-014 | **STO-SC_FW-042** | SRS-HW-DIAG-001 | Diagnostic-starvation injection |
| FFI-001 | STO-SC_FW-031 | SRS-HW-S-012 | Architecture review + timing |
| FFI-002 | STO-SC_FW-032/033 | SRS-HW-S-012, NS-001 | Link-loss and authorization negative tests |
| FFI-003 | STO-SC_FW-025/036 | SRS-HW-S-021 | Design review + negative test that the bound is not settable |
| FFI-004 | STO-SC_FW-028 | — | Interrupt-storm test |
| FFI-005 | STO-SC_FW-032/039 | SYS-SC-008 | Configuration-matrix test |
| FFI-006 | **STO-SC_FW-041** | [S1], SRS-HW-S-012 | External reset assertion test |
| NS-001…NS-007 | STO-SC_FW-030/034 + STO-SC_FW-017/023 | [H1] §2.1, SRS-HW-S-021/023/024 | Lifecycle audit, static analysis, coverage, tool confidence, on-target measurement, traceability audit, safety-manual review |

**Reverse trace — SC elements without a one-to-one requirement:** `STO-SC_FW-006` (reliability block
diagram) → S-009; `STO-SC_FW-023` (runtime schedule) → DIAG-001/008/010/011/012/014, NS-005;
`STO-SC_FW-035` (DU → DD mapping) → S-009, DIAG-001…014; `STO-SC_FW-036` (software architecture) →
S-001, FFI-001…003; `STO-SC_FW-037` (state machine) → S-002, S-007, S-026, DIAG-003; `STO-SC_FW-038`
(class separation) → S-011; `STO-SC_FW-039` (Wave-2 provisioning) → FFI-005; `STO-SC_FW-040` → S-029;
`STO-SC_FW-041` → FFI-006; `STO-SC_FW-042` → DIAG-014; `STO-SC_FW-043` (CCF structure) → S-009,
DIAG-008, §9 **S-7**; `STO-SC_FW-044` (operating scenarios) → DIAG-001, DIAG-014, S-029;
`STO-SC_FW-045` (proof-test support) → S-012.

> **Superseded SC identifiers.** `STO-SC_FW-001` and `STO-SC_FW-008` were **merged** into
> `STO-SC_FW-002` and `STO-SC_FW-007` respectively in the V2.1 issue of [SC]. They are **retained,
> struck through, in the [SC] §12 trace table** — the identifiers are **not reused** and no requirement
> in this document traces to them.

> **Trace validity caveat.** Every trace to `SRS-HW-S-004` is subject to open item **H-11** and shall not
> be treated as verified until that clause ambiguity is resolved.

---

## 9. Open Items and Closure Gates

> **No DC, PFH, SFF, PTC, SIL or PL value may be asserted from this document before the items below are
> closed.** Each item has a **single authority**; design documents quote it and do not re-derive it.

### 9.1 Single authority per subject

| Subject | Single authority |
|---------|------------------|
| Systematic-capability allocation (SC 2) and the PL e SRESW argument | **[A1]** external assessment file |
| STO reaction requirement and `T_STO_resp` | `SRS-HW-S-003` + hardware analysis work product |
| Per-group diagnostic intervals, DC, PFH and PTC inputs | FMEDA [D1] |
| Credited configuration values, including device option and brown-out numbers | The `STO-SRS_FW-S-022` dataset — [D3] states them by reference only |
| Pin, net and polarity semantics | Control-board schematic / netlist [S1] |
| Reset-domain authority over the Safety-MCU | [S1] + hardware architecture (`STO-SRS_FW-FFI-006`) |
| The carrier that removes torque after a firmware detection | Hardware architecture (`STO-SRS_FW-S-029`, item H-9) |

### 9.2 System inputs

| # | Required input | Status | Residual |
|---|----------------|--------|----------|
| **S-1** | Assumed **maximum STO demand rate** | Operating mode fixed as **high demand**; the rate itself is not supplied | **Open.** A mode classification is not a rate. No DC credit can close until a **numerical** rate is supplied; until then it is a limit of use in [D3] |
| **S-2** | **Worst-case measured `T_STO_resp`** and its tolerance corner | Declared against **100 ms** | **Open.** The measurement is a **verification obligation**; declaring at the limit leaves **zero declared margin** |
| **S-3** | Post-detection handling policy and MTTR | Policy = **stop, torque off, latched**, no degraded operation | Closed on that condition. The item **reopens** if annunciate-and-continue is ever permitted. Subject to S-029 / H-9 |
| **S-4** | **PST** consistent with the machine stopping-performance allocation | The drive **declares** the **longest online** group — currently ≈ **1.01 s**; it does not fix PST | **longest online group ≤ PST** is a **condition of use** in [D3], owned by the machine integrator. PST shall never be derived from our own diagnostic budget |
| **S-5** | Hardware maximum channel skew `Tskew,hw,max` | `Tmismatch_max` = **1 s** fixed; skew **not established** | **Open.** `Tskew,hw,max < Tmismatch_max` is a **V&V acceptance criterion**. No analysis may reduce `Tmismatch_max` below 1 s without first establishing the skew |
| **S-6** | **Resource feasibility of the credited core** | **None taken.** The budget of `NS-005` is an **allocation**, not a demonstration | **Open.** Per-module worst-case execution time and footprint estimate required. Shortfall response order: reduce claimed DC in [D1]; raise the base period with a corresponding interval change; raise a hardware change request. **No credited diagnostic shall be dropped or thinned silently.** Entry condition of **Gate 3** |
| **S-7** | **Common-cause failure analysis** — β for IEC 61508 and the EN ISO 13849-1 Annex F checklist score | **None taken** | **Open.** Firmware-visible contributors are identified in the Safety Concept, but scoring them is a hardware-side obligation. **PL e cannot be claimed until the checklist is scored.** Entry condition of **Gate 2** |
| **S-8** | **Identity and control status of [A1]** | **None taken.** [A1] carries no document ID, issue or date | **Open.** The SC 2 allocation and the PL e SRESW argument both rest on [A1]; a reference without an identity is not evidence. Entry condition of **Gate 3** |
| **S-9** | **Controlled EN standards table** for the EC-Type Examination route | Standards named in §1.5; edition and harmonised status **not yet confirmed** | **Open.** Before any TÜV resubmission package is issued, each standard shall be confirmed by document ID, title, edition/year, amendment status and official harmonised-status check. **The clause-reference column of §1.7 is part of this item.** Entry condition of **Gate 3** |
| **S-10** | **Values, owners and derivations of five safety-relevant timing parameters that are used but not yet quantified** | **None taken.** Each is referenced normatively in this document without a number or an owner | **Open.** Listed individually below. Entry condition of **Gate 2** |

**Breakdown of S-10.** These five parameters are not editorial gaps: each one is an input to a stated
requirement, and each is currently unresolvable from this document alone.

| S-10 item | Parameter | Where it is used normatively | What is missing | Owner |
|-----------|-----------|------------------------------|-----------------|-------|
| **S-10a** | `T_skew,obs` — observation-path skew between the demand edge and its observable evidence | `STO-SRS_FW-S-011` and `STO-SRS_FW-DIAG-011` inequality `T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample` | A value and a derivation. **This is not S-5**: S-5 covers `Tskew,hw,max`, the skew **between the two channels**, which is a different quantity with a different failure meaning | Hardware analysis + [D2] measurement |
| **S-10b** | `T_sample` — observation sampling granularity | Same inequality | A value derived from the credited task period of `NS-005`, and confirmation that the worst case, not the nominal, is used | Firmware, closed by on-target measurement ([D2]) |
| **S-10c** | `Tdefer,max` — maximum accumulated permit time a deferred self-test step may remain deferred | `STO-SRS_FW-S-022`, `STO-SRS_FW-DIAG-003` and `STO-SRS_FW-DIAG-014` requirement 6 | A value. **The derivation rule of `DIAG-014` requirement 2 cannot reach it**, because POST steps have no entry in the `DIAG-001` group table; a separate derivation basis is therefore required | Firmware, with the [D1] exposure argument |
| **S-10d** | Windowed-watchdog **stated maximum detection time** | `DIAG-001` group **G8**, `STO-SRS_FW-DIAG-012`, `STO-SRS_FW-DIAG-013` and the [SC] hazard-control table | A value, derived from the watchdog window settings and the independent low-speed oscillator tolerance of `STO-SRS_FW-S-014` | Firmware, closed by watchdog fault-injection measurement ([D2]) |
| **S-10e** | **Dark-pulse observation windows** — settling time, sampling validity window, return-to-baseline window, and the diverse-phase offset between the two test loops | `STO-SRS_FW-DIAG-008`: the validity window and the return to baseline together **are** the PASS criterion, and the two loops are required to run at diverse phase | Values and a derivation basis. Only the **rules** are stated today. The quantities became dataset entries (`STO-SRS_FW-S-022`) in this issue but still carry **no value and no owner**. The test-pulse width itself is **not** part of this item — it is bounded at **≤ 1 ms** by `STO-SRS_FW-DIAG-009` | Firmware, closed by worst-case-corner measurement ([D2]) |

> **Consequence while S-10 is open.** `T_verify,demand` = 150 ms and the G5 bound of 160 ms are
> **provisional**: they were chosen to satisfy the inequality under assumed values of S-10a and S-10b.
> **They shall be re-derived, not merely re-checked, once those values exist**, and the G5 row of
> `DIAG-001` shall be updated with the result. No DC credit for G5 may be booked in [D1] before then,
> and **no G2 coverage may be booked before S-10e is quantified** — a PASS criterion whose windows have
> no values cannot be verified by fault injection.

### 9.3 Hardware semantics

| # | Item | Status / what it blocks |
|---|------|--------------------------|
| **H-1** | Channel-enable / output-enable polarity | **Closed by decision.** `SYS-SC-006` is authoritative. **Residual (hardware documents):** the contradicting `SRS-HW-S-019` sentence shall be corrected |
| **H-2** | **MCU-internal break sources (internal timer break)** | **Closed by decision** — no MCU-internal mechanism is credited; retained as an uncredited supplementary measure verified for non-interference only |
| **H-3** | Typical response figure | **Closed by decision:** `T_STO_resp,typ` = 30 ms; declared value = 100 ms. **Residual (hardware documents):** superseded 10 ms figures remain in the hardware proof-test steps and shall be corrected |
| **H-4** | The **build variant** in force and the authority the external Safety PCBA holds over the firmware outputs | **Open.** Blocks the availability argument of the additive inhibit |
| **H-5** | Confirmation that no shared element can mask **both** channel diagnostics beyond the shared feedback buffer and its rail | **Open.** Blocks the independence argument behind the two test loops |
| **H-6** | **Pin-assignment conflict** between [H2] and the [S1] netlist for the additive-inhibit outputs | **Firmware position confirmed: this document follows [S1].** **Residual (hardware documents):** [H2] shall be corrected or the netlist re-confirmed before the baselines are frozen together |
| **H-7** | Output-buffer part number | **Closed by decision.** The substitution argument shall be evaluated against the confirmed part's thresholds and tristate behaviour |
| **H-8** | Availability of a hardware configuration-lock register | **Closed by decision:** not used. Configuration integrity is a **software readback**, counted in the diagnostic interval, with coverage derived from the readback alone |
| **H-9** | **Which element carries torque-off after a firmware diagnostic detection**, and whether it can be credited. **Two contexts, both in scope:** (a) **Context 1** — detection with **no** demand present; (b) **Context 2** — demand present and torque removal **not confirmed** (`STO-SRS_FW-DIAG-011` mechanism 2 / group G5), where the credited hardware path itself is the element under suspicion | **Open.** Candidates are enumerated in `STO-SRS_FW-S-029`; **none is credited today, in either context**. For Context 2 the item shall additionally answer: whether the observation can **distinguish a single-channel from a double-channel failure**; whether any element can be credited with removing torque once the credited path has failed; and which assumption [D1] shall carry until fault injection demonstrates the discrimination. Blocks: the DU → DD booking in [D1] **including the G5 booking**, the no-MTTR policy of S-3, the Cat 3 «single fault detected at or before the next demand» argument, and any statement in [D3] that a detected fault removes torque. Entry condition of **Gate 1** |
| **H-10** | **Reset-domain authority over the Safety-MCU**, and the supply-rail dependency of the pull-ups and OR gates | **Open.** If a QM-side agent can hold the MCU in reset, the whole firmware diagnostic layer can be removed silently and undetectably. Blocks the unconditional DC claim in [D1]. Entry condition of **Gate 2** |
| **H-11** | **`SRS-HW-S-004` is cited with more than one meaning** — two independent shutoff measures, the 10 ms diagnostic reaction limit, and a legacy hardware path figure | **Open.** Every requirement tracing to it inherits the ambiguity, so **no such trace may be treated as verified**. Blocks requirement-trace closure in [D2]. Entry condition of **Gate 1** |
| **H-12** | **Electrical level corresponding to «active»** for the two channel observations | **Open.** Not covered by H-1. Carried as a configuration-dataset item with startup readback. Blocks the channel-consistency test cases of [D2] |

### 9.4 Closure gates

| Gate | Entry condition | Releases |
|------|-----------------|----------|
| **Gate 1 — allocation freeze** | Numerical maximum STO demand rate (S-1) supplied; worst-case `T_STO_resp` reported and ≤ the declared 100 ms (S-2); H-6 corrected in the hardware documents; **H-9** answered **for both contexts** and [D1] / [D3] reviewed against `S-029` requirements 1–11; **H-11** resolved so that every `SRS-HW-S-004` trace has one meaning | Freezing the Class A / Class B budgets and the FMEDA diagnostic input |
| **Gate 2 — diagnostic-architecture freeze** | H-4 and H-5 closed; the H-3 residual legacy figures corrected; **H-10** answered and the mitigation of `FFI-006` agreed where applicable; **H-12** confirmed against [S1]; **S-7** CCF checklist scored and β established; **S-10a–S-10e** quantified with named owners, and `T_verify,demand` and the G5 bound **re-derived** from them | Assigning any DC value; fixing the per-group intervals of `DIAG-001` |
| **Gate 3 — implementation baseline / external-resubmission package** | Gates 1 and 2 closed; [D2] issued with the fault-injection matrix, timing-boundary tests and requirement-trace closure; **S-6** resource-feasibility evidence within budget; **S-8** [A1] identified as a controlled document; **S-9** controlled EN standards table issued | SC 2 implementation and the structural-coverage evidence of §6; a resubmission package that no longer depends on unidentified evidence |

---

*— End of Concept Design Submission —*