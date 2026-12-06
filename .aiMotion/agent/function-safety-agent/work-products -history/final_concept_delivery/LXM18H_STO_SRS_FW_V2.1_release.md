# Safety Requirement Specification (SRS) — Concept Design Submission

## LXM18H STO SIL 3 / PL e — Firmware Safety Requirements (Safety-MCU)

**Document:** LXM18H_STO_SRS_FW — firmware safety requirement specification
**Version:** **V3.0** (consolidated concept design submission issue)
**Status:** Concept design — **not frozen**. Open items and closure gates are consolidated in §7.
**Date:** 2026-08-06
**Classification:** Confidential — Schneider Electric

| Role | Name | Date |
|------|------|------|
| Author | Functional Safety Team — FW | 2026-08-06 |
| Internal review | (to be recorded before issue) | |
| Approval for concept submission | (to be recorded before issue) | |

| Version | Date | Reason / Changes |
|---------|------|------------------|
| V1.0 | 2026-05-15 | Initial release based on the former shared application-processor diagnostic concept. Historical input only. |
| V2.1 | 2026-08-06 | Concept design submission issue for the changed safety architecture: the diagnostic layer is hosted on a dedicated Safety-MCU; the RZ/T2M is outside the safety boundary and credited with nothing. |
| **V3.0** | **2026-08-06** | **Consolidated issue.** The V2.1 requirement set is consolidated from **29 to 15** safety requirements, from 14 to 9 diagnostic requirements and from 6 to 4 freedom-from-interference requirements, and the supporting narrative is reduced to its normative content. **No requirement was relaxed, weakened or dropped: every normative statement of V2.1 is carried into a surviving requirement.** Surviving identifiers keep their V2.1 numbers, so gaps in the numbering are intentional and identifiers are not reused. V2.1 remains on file as the superseded full issue. **No assessment finding is declared closed by this issue.** |

> **No achieved safety value is asserted anywhere in this document — binding.** No achieved **DC, SFF,
> PFH, PTC, SIL or PL** value is claimed. Every such value is an output of [D1] and [D2] and is gated by
> §7. Where a figure appears it is a **target**, an **assumption**, a **condition of use** or a
> **declared value with a stated verification obligation**, and is labelled as such.

---

## 1. Introduction

### 1.1 Purpose, scope and safety position

This document specifies the **firmware safety requirements** for the diagnostic layer of the Safe
Torque Off (STO) function of the LXM18H Wave-1 servo drive, executing on the **dedicated Safety-MCU** of
control board `TME85332_A60_01` ([S1]). It is the input for the firmware Safety Concept **[SC]**, the
V&V plan [D2], the software safety manual [D3] and the diagnostic-coverage input to the FMEDA [D1].

- **In scope:** the credited diagnostic firmware, its safe defaults, its fault reaction, its additive
  inhibit outputs, its self-supervision, and the non-safety status link in so far as it must not interfere.
- **Out of scope:** the hardware STO path (`SRS-HW-*`), the RZ/T2M application, EtherCAT / FSoE, HMI, the
  Wave-2 safety card, machine-level hazard analysis.

> **Safety position — the governing statement of this document.**
> Torque removal is **hardware-borne**. The certified STO safety function is the dual-channel hard-wired
> path: demand at `CN5` → opto input stage → channel enable → output-buffer primary output-enable → gate
> drive removed at `CN8`. An unpowered, halted, reset or misbehaving Safety-MCU **cannot prevent** torque
> removal on a valid demand. The firmware is credited for **diagnostic coverage** and for **blocking
> unsafe re-enable** only. It is **not** an actuation channel and contributes **nothing** to the STO
> response time.

**Abstraction rule.** Requirements are written at functional level. Pin numbers, register fields,
reference designators and part numbers are **not** requirements; they are held in [SC], in the
configuration dataset (`STO-SRS_FW-S-022`) and in the detailed design. Two names are retained because
they are genuine requirement inputs: the control-board identity `TME85332_A60_01` (interface control —
[S1] is the single authority for pin, net and polarity semantics) and the Safety-MCU memory capacity
(`STO-SRS_FW-S-013` — the budget basis of open item **S-6**).

### 1.2 Requirement ID convention

| Prefix | Meaning |
|--------|---------|
| `STO-SRS_FW-S-xxx` | Safety requirement |
| `STO-SRS_FW-DIAG-xxx` | Diagnostic requirement (contributes to the credited DC) |
| `STO-SRS_FW-FFI-xxx` | Freedom-from-interference requirement |
| `STO-SRS_FW-NS-xxx` | Non-safety / process requirement |

Each requirement carries a **SC source** (Safety Concept design element) and a **HW source** (the
hardware requirement it is allocated from).

### 1.3 Referenced standards

The edition, amendment and harmonised status of each entry is confirmed against the official EN / OJEU
or CEN/CENELEC source as a release action — open item **S-9**.

| Ref | Standard | Role in the safety argument |
|-----|----------|------------------------------|
| [N1] | EN IEC 61508 parts 1–4, 6, 7 | Supporting state of the art for the SIL and systematic-capability argument |
| [N2] | EN IEC 61508-3 | Software lifecycle and systematic capability of the diagnostic firmware |
| [N3] | EN 61800-5-2 | **Product standard — primary certification route**; definition and requirements of STO |
| [N4] | EN ISO 13849-1 / -2 | PL e / Category 3 route, SRESW measures and validation |
| [N6] | EN ISO 13855 | Machine stopping performance — consumer of the declared response time |

> **[N5] is retired and shall not be reissued.** Reference identifiers are not renumbered and not reused,
> so the gap between [N4] and [N6] is intentional.

### 1.4 Referenced project documents

| Ref | Document | Control status | Consequence |
|-----|----------|----------------|-------------|
| **[SC]** | `LXM18H_STO_SC_FW` **V3.0** — Firmware Safety Concept | **Companion submission item; not frozen** | Design-side counterpart; every `STO-SC_FW-nnn` reference resolves there |
| [H1] | `SMG-IACH-F-085_LXM18H_SRS_HW_V1.2` (2026-07-31) | Controlled | Requirement source |
| [H2] | `SMG-IACH-F-084_LXM18H_SC_HW_V1.2` (2026-08-02) | Controlled | Requirement source |
| [S1] | Control-board netlist `TME85332_A60_01` (Rev A60) | Controlled | Authority for pin, net and polarity semantics |
| [S2] | Safety-MCU device documentation | Controlled | Device capability reference |
| [A1] | External safety-assessment file accepting the SC 2 allocation | **Not identified** — no ID, issue or date | The SC 2 allocation and the PL e SRESW argument are **asserted, not evidenced** (§7 **S-8**) |
| [D1] | FMEDA — to be produced | Future evidence | Owner of every DC, SFF, PFH, PTC and architecture-metric value |
| [D2] | V&V plan incl. fault-injection matrix — to be produced | Future evidence | Owner of all fault-injection, timing and coverage evidence |
| [D3] | Software safety manual — to be produced | Future evidence | Owner of every condition of use (`STO-SRS_FW-NS-007`) |

### 1.5 Product-standard allocation — EN 61800-5-2

**[N3] is the primary certification route; [N1] / [N2] are supporting state of the art.** Clause numbers
are deliberately not quoted: the controlled edition of [N3] is not yet confirmed, and the clause-reference
column is a release action of **S-9**. The allocation itself is complete and reviewable without it.

| # | EN 61800-5-2 requirement area | Allocation | Firmware requirement |
|---|-------------------------------|------------|----------------------|
| P1 | STO definition and safe state | **Hardware** | `S-002` states the safe state and that hardware produces it |
| P2 | Response to the demand | **Hardware only** | `S-005` — firmware contributes **zero** |
| P3 | Behaviour on detected fault; no unintended restart | Shared | `S-024`, `S-007`, `S-029` |
| P4 | Single-fault behaviour / fault tolerance (1oo2, HFT = 1) | **Hardware** | `S-003` — firmware must not degrade it |
| P5 | Fault detection and diagnostics | **Firmware** | `DIAG-001` … `DIAG-014` |
| P6 | Behaviour on loss of supply | Hardware; firmware annunciates | `DIAG-010`, `S-002` |
| P7 | Systematic integrity | Shared | `S-010`, `NS-001` … `NS-006` |
| P8 | Periodic proof test | Shared | `S-009`, `DIAG-001` group G10 |
| P9 | Environmental and EMC withstand | Hardware; firmware must not be the weak point | `NS-005`, [SC] |
| P10 | Information for use / safety manual | Shared | `NS-007`, delivered through [D3] |
| P11 | Marking and declared safety data | Product level | Consumes `S-005` and `DIAG-001`; **no achieved value asserted here** |

> **P2 and P4 are hardware-only by binding architectural decision.** They are the two places where a
> firmware claim would silently convert this design into a software-implemented safety function and void
> the SC 2 allocation of `S-010`.

---

## 2. Safety Requirements

### 2.1 Boundary, safe state and non-interference

#### STO-SRS_FW-S-001 — Firmware Safety Boundary

| Req. No. | STO-SRS_FW-S-001 | Name | Firmware Safety Boundary |
|----------|------------------|------|--------------------------|
| SC source | STO-SC_FW-002 | HW source | SRS-HW-S-004, SRS-HW-DIAG-001, SYS-SC-007 |

The firmware safety boundary shall contain, and shall be limited to: (1) the diagnostic core — two
independent opto test loops, channel A/B consistency, supply monitoring, output-buffer diagnosis;
(2) program-flow and watchdog supervision including stuck-pass defence; (3) safe-default and
fault-reaction logic including the additive inhibit outputs; (4) the credited configuration dataset and
its integrity checks.

Explicitly **outside**: the RZ/T2M application, EtherCAT / HMI reporting, status payloads, and any
firmware-driven **enable** function.

**Evidence owner:** design review against [S1]; boundary re-confirmed by the output-fault injection
matrix of `STO-SRS_FW-S-003` ([D2]).

---

#### STO-SRS_FW-S-002 — Safe State and Safe Defaults

| Req. No. | STO-SRS_FW-S-002 | Name | Safe State and Safe Defaults |
|----------|------------------|------|------------------------------|
| SC source | STO-SC_FW-014, STO-SC_FW-019 | HW source | SRS-HW-S-002, SRS-HW-S-019 |

The safe state of the drive is **no torque**: all PWM lanes blocked at the output-buffer stage.
**This state is produced by hardware.**

On **every** power-up, reset and watchdog restart the firmware shall drive its internal PWM permission to
`DISABLED` and both additive-inhibit outputs to the inhibit level **before** any communication with the
RZ/T2M, any diagnostic stimulus and any state-machine execution. While the CPU is not yet executing, the
same direction shall be held by hardware pull-ups **external to the Safety-MCU**.

> **Validity domain of the pull-up argument — binding.** The pull-ups are referenced to the Safety-MCU's
> own 3.3 V rail. They may be credited **only** for «the MCU is not driving **and** its rail is present».
> They shall **not** be credited for loss of that rail: the pull-up reference collapses with the MCU and
> the OR gates lose their defined output. Loss of the rail is covered **solely** by the independent
> hardware demand path (`SRS-HW-S-019`). Carried as common-cause cut-set §7 **H-10**.

**Evidence owner:** power-up and reset capture of the inhibit outputs; startup-order inspection; a
rail-collapse test demonstrating torque removal **without** relying on the firmware outputs ([D2]).

---

#### STO-SRS_FW-S-003 — Non-Interference and the Single-Failure Rule

| Req. No. | STO-SRS_FW-S-003 | Name | Non-Interference and the Single-Failure Rule |
|----------|------------------|------|----------------------------------------------|
| SC source | STO-SC_FW-002 | HW source | SRS-HW-S-002, SRS-HW-S-008, SRS-HW-S-012, SRS-HW-S-020, SYS-SC-009 |

**No firmware-controlled output — for any commanded state and for any credible MCU output failure —
shall override, mask or delay a valid hardware STO demand.** The credible failure set shall include at
minimum: stuck-high, stuck-low, high impedance, reverse configuration, wrong pull, mode overwrite,
alternate-function misconfiguration, MCU unpowered with peripherals powered, power-sequencing skew.

The invariant is **non-override of a demand**, not «the output never leaves the safe level»: normal
running legitimately drives the permission outputs out of the inhibit state.

**Single-failure rule.** A single firmware fault or a single Safety-MCU hardware fault shall not prevent
**either** hardware channel from reaching its safe state, and shall not by itself produce an operation
permission.

**Polarity basis.** Per `SYS-SC-006` the buffers forward PWM **only while both channel enables are in the
permit state**; the buffer output-enables are **active-low**. This convention is authoritative for every
diagnostic and every test case.

**Evidence owner:** output-fault injection matrix ([D2]). **No FMEDA credit shall be taken for any
firmware diagnostic before this verification has passed.**

---

### 2.2 Timing requirements

#### STO-SRS_FW-S-005 — STO Response Time — Firmware Exclusion

| Req. No. | STO-SRS_FW-S-005 | Name | STO Response Time — Firmware Exclusion |
|----------|------------------|------|----------------------------------------|
| SC source | STO-SC_FW-024 (Class A) | HW source | SRS-HW-S-003, SRS-HW-S-004, SYS-SC-006, SYS-SC-016 |

`T_STO_resp` — from the demand at `CN5` crossing the guaranteed-off threshold to removal of the last
active gate-drive edge at `CN8` — is a **hardware** quantity:

| Quantity | Value | Status |
|----------|-------|--------|
| `T_STO_resp,max` (system requirement) | **≤ 100 ms** over full tolerance, supply −10 %…+10 %, 0…+55 °C | Requirement (`SRS-HW-S-003`) |
| **Declared** `T_STO_resp` | **100 ms** | **Declared to the machine integrator**, who sizes stopping performance against 100 ms |
| `T_STO_resp,typ` | **30 ms** | Reference only — **never** the declared figure and **never** margin |
| Worst-case measured maximum | Not yet measured | **Verification obligation** against the declared 100 ms ([D2]) |

The firmware shall contribute **nothing** to this budget. No firmware timing figure shall be quoted,
allocated or optimised as part of `T_STO_resp`, and the term «response time» shall not be used for any
firmware quantity.

**Zero declared margin.** Declaring at the requirement limit leaves no margin. The worst-case measurement
shall demonstrate **≤ 100 ms across the full tolerance corner** (§7 **S-2**).

---

#### STO-SRS_FW-S-006 — Diagnostic Fault Reaction Time

| Req. No. | STO-SRS_FW-S-006 | Name | Diagnostic Fault Reaction Time |
|----------|------------------|------|--------------------------------|
| SC source | STO-SC_FW-024 (Class B) | HW source | SRS-HW-S-004, SRS-HW-DIAG-001(d), SRS-HW-DIAG-002 |

From **confirmed** detection of a safety-related diagnostic fault the firmware shall assert the additive
torque inhibit and latch the fault within **`Treact,fw` ≤ 10 ms**. `Treact,fw` is a **Class B** quantity
and is **not** part of `T_STO_resp`.

**Boundary — binding.** `Treact,fw` ends at assertion of the additive inhibit and setting of the fault
latch, both **internal** to the Safety-MCU boundary. It is **not** a torque-removal time. The credited
outcome is **bounded fault revelation and blocked re-enable**. What carries detection → torque-off, and
with what credit, is `STO-SRS_FW-S-029` and open item **H-9**.

Total detection-and-reaction time is **not a single number**; it is stated per diagnostic group in
`STO-SRS_FW-DIAG-001`. `Treact,fw` is the reaction component common to every group.

**The two clocks:**

| Aspect | `T_STO_resp` (`S-005`) | `DTI + Treact,fw` (this requirement) |
|--------|------------------------|---------------------------------------|
| Triggered by | A **valid demand** on a healthy system | A **dangerous fault**, no demand present |
| Ends at | Torque removed at `CN8` | Fault confirmed, inhibit asserted, latch set — inside the MCU |
| Delivered by | Hardware only; firmware share **zero** | Firmware only |
| Declared value | **100 ms** | **Per group**; longest online group ≈ **1.01 s** |
| Consumed by | Stopping performance per **[N6]** | Fault-exposure window in [D1]; the `≤ PST` comparison |
| Consequence if exceeded | A demand answered too slowly — **immediate** hazard | A fault hidden too long — **accumulated** hazard (PFH) |

A fault already present when a demand arrives does **not** extend the demand response: with HFT = 1 the
**surviving channel alone** removes torque within `T_STO_resp`.

> **Trace caveat.** `SRS-HW-S-004` is cited with more than one meaning in the hardware set (§7 **H-11**).
> Until disambiguated, the 10 ms figure shall be read as the **diagnostic** limit only and this trace
> shall not be treated as verified.

**Evidence owner:** fault injection from injected fault to inhibit-output edge, worst-case corner and
worst-case code path ([D2]).

---

#### STO-SRS_FW-S-011 — Timing Class Separation

| Req. No. | STO-SRS_FW-S-011 | Name | Timing Class Separation |
|----------|------------------|------|-------------------------|
| SC source | STO-SC_FW-024 | HW source | SRS-HW-S-003, SRS-HW-S-004 |

Three classes of time shall be kept apart and shall never be merged:

| Class | Meaning | Credited to |
|-------|---------|-------------|
| **A** | Safety-function timing — `T_STO_resp` | Hardware only |
| **B** | Diagnostic timing — detection interval, `Treact,fw`, `Tmismatch_max` | Firmware, for DC only |
| **C** | Non-interference constraints — test-pulse width, test windows, channel skew, event rates | Firmware, no credit |

**No analysis, tuning, optimisation or measurement result may transfer timing credit from Class A to
Class B.** Any such transfer re-classifies the firmware as an actuation channel, voids the SC 2
allocation of `S-010` and makes the full EN IEC 61508-2 processing-element self-test set mandatory.

**Budget-shortfall rule.** If the Class B budget cannot be met, the **DC credit shall be reduced in
[D1]** — the requirement shall not be relaxed. If the Class A budget cannot be met, a **hardware change
request** shall be raised.

**The single permitted dependency.** Exactly one Class-B quantity may be sized from a Class-A quantity:

`T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`

This runs in the direction that makes Class B **more permissive** and therefore transfers **no credit**.
Any further Class-A → Class-B dependency, and any Class-B → Class-A dependency, is a defect and shall be
raised as a change request.

**Evidence owner:** review of every timing artifact against this rule; boundary test showing that a
healthy drive answering a demand at 100 ms produces **no** buffer fault ([D2]).

---

### 2.3 Integrity allocation

#### STO-SRS_FW-S-009 — Operation Mode, Integrity Targets and Proof Test

| Req. No. | STO-SRS_FW-S-009 | Name | Operation Mode, Integrity Targets and Proof Test |
|----------|------------------|------|---------------------------------------------------|
| SC source | STO-SC_FW-004, STO-SC_FW-045 | HW source | SRS-HW-S-006/007/008/009/024, SYS-SC-009 |

**Operation mode.** **High-demand mode** per EN IEC 61508-4 — the demand rate exceeds one per year — and
**PFH** is the quantitative metric. **Continuous mode is not claimed.** Independently of the demand mode,
the diagnostics execute **continuously** in the power-on, running and fault phases; «continuously»
describes the execution schedule, not the mode of operation.

**Targets. None of them is asserted as achieved by this document.**

| Parameter | Target | Evidence owner |
|-----------|--------|----------------|
| Safety integrity level | SIL 3 (high demand) | [D1] |
| Performance level / category | PL e, Category 3 | [D1] + CCF scoring (§7 **S-7**) |
| Architecture | 1oo2, HFT = 1, Type B. A diagnostic suffix (`1oo2D`) is **not** used unless [D1] / [H2] establishes that the diagnostic path independently achieves the claimed safe effect | [H2], [D1] |
| SFF | ≥ 90 % | [D1] |
| DC (overall) | ≥ 90 % | [D1] |
| PFH | < 1 × 10⁻⁷ /h | [D1] |
| MTTF_D per channel | ≥ 30 years | [D1] |
| Mission time / ambient | 20 years, 8760 h/a / 0 °C … +55 °C | SRS-HW-S-001 |
| PTI | 5 years | SRS-HW-S-007 |
| PTC | ≥ 99 % — **target inherited from `SRS-HW-S-007`; not an achieved coverage claim** | [D1], [D3] |

**Firmware allocation.** The firmware is credited **only** with diagnostic coverage and with blocking
unsafe re-enable. Where a diagnostic in §3 is credited, the DC actually claimed shall be substantiated by
the fault-injection evidence of [D2].

**Proof test.** Dangerous failure modes not covered online shall be listed, with proof-test steps and
coverage rationale, in [D3] and in the proof-test analysis of [D1]. The online coverage of §3 shall be
used to **minimise** the proof-test scope. During the proof test the firmware shall not obstruct the
sequence of `SRS-HW-S-024`; where a step simulates a supply fault the firmware shall raise a diagnostic
fault for notification while the hardware safe state is maintained by hardware means.

> **No dedicated proof-test or maintenance mode shall exist — binding.** The firmware shall provide **no**
> authorized, privileged or service-only operating mode and **no** on-request stimulus interface. The
> proof test shall use the **normal** power-on self-test (`DIAG-003`) and the hardware steps of
> `SRS-HW-S-024`, both of which already run where torque is impossible. A privileged mode would be a
> second path into the credited layer, a second stimulus path requiring its own non-interference and
> coverage arguments, and a rarely exercised code path that the SC 2 lifecycle is least able to qualify.

What the firmware shall provide instead is **passive record-keeping only**: a persistent, published
record of the last successful power-on self-test — result, timestamp, and the version and CRC of the
configuration dataset in force — restored across resets.

**Evidence owner:** FMEDA [D1]; proof-test procedure review; a **negative test** demonstrating that no
command or command sequence over any interface places the firmware in a privileged or service mode ([D2]).

---

#### STO-SRS_FW-S-010 — Systematic Capability

| Req. No. | STO-SRS_FW-S-010 | Name | Systematic Capability |
|----------|------------------|------|------------------------|
| SC source | STO-SC_FW-030 | HW source | [H2] SYS-SC-015 |

The diagnostic firmware shall be developed at **systematic capability SC 2** (EN IEC 61508-3). The
one-level reduction relative to the SIL 3 hardware safety function applies to this **diagnostic,
non-actuation** firmware; the supporting rationale is held in **[A1]**. The RZ/T2M application code is
**QM** and is credited with nothing.

**SC 2 does not by itself discharge EN ISO 13849-1.** PL e requires the SRESW measures of
EN ISO 13849-1 §4.6.2 / Table 7, for which there is **no published equivalence** to an IEC 61508
systematic-capability level. The measure-by-measure mapping is held in **[SC]**. Until [A1] carries a
document ID, issue and date (§7 **S-8**), both the SC 2 claim and the PL e SRESW argument are **asserted,
not evidenced**.

---

### 2.4 Fault handling and restart

#### STO-SRS_FW-S-007 — Fault Latching, Anti-Restart, Reset-Cause Qualification

| Req. No. | STO-SRS_FW-S-007 | Name | Fault Latching, Anti-Restart, Reset-Cause Qualification |
|----------|------------------|------|---------------------------------------------------------|
| SC source | STO-SC_FW-019, STO-SC_FW-037 | HW source | SRS-HW-S-005, SRS-HW-S-010, SRS-HW-S-020, SRS-HW-DIAG-002 |

On any confirmed diagnostic failure, watchdog event or program-flow error the firmware shall:
(1) reach the safe output state **first**, then record; (2) **latch** the fault permanently — not
self-clearing, not clearable by software alone; (3) persist it so that it is **restored, not cleared**, by
any subsequent reset; (4) block motor re-enable until an authorized external reset procedure is executed.

Clearing the latch shall **never by itself** produce an operation permission. Re-enable shall require, in
sequence: removal of the fault and STO condition, an explicit external authorization request, and a full
pass of the startup self-tests. A **held (level)** reset request shall be rejected; only a fresh reset
**edge** is accepted. *Fault reset* and *STO restart* are separate actions.

**Reset-cause qualification.** At every startup the firmware shall read and then clear the reset-cause
information.

| Reset cause | Path |
|-------------|------|
| Power-on / brown-out, external reset pin, authorized commanded reset | Normal startup path |
| **Uncontrolled reset** — watchdog, hard-fault escalation, unexpected software reset | Direct to the fault state after safe defaults |

The firmware shall maintain a **consecutive-uncontrolled-reset counter**; above a configured threshold the
fault becomes **permanent**, clearable only by an authorized external procedure defined in [D3].

**The authorization request arrives over a non-safety channel** (`FFI-002`), whose master is the **QM**
RZ/T2M. **No integrity, no residual-error rate and no safety-communication credit is claimed for it.** Its
use is admissible only because all five of the following hold:

| # | Required property |
|---|-------------------|
| 1 | An authorization can only **release** an interlock, never assert one; a spurious command cannot create a hazard the hardware path would otherwise prevent |
| 2 | It is **necessary but not sufficient**: readiness additionally requires no latched fault, all self-test steps executed and passed, no deferred step outstanding, and the demand released |
| 3 | Only a fresh **edge** is accepted; a stuck, held or replayed request is rejected |
| 4 | The request carries a key, is accepted only in defined safe preconditions, and is protected by the sequence and CRC checks of `FFI-002`; rejected requests are counted and reported |
| 5 | Torque still requires the **hardware** permit — the RZ/T2M cannot produce torque by communicating with the Safety-MCU |

**Evidence owner:** fault injection and power-cycle tests; negative tests for level-held reset, for
«clear latch ⇒ enable», and for spurious, replayed and out-of-context authorization ([D2]).

---

#### STO-SRS_FW-S-024 — Fault Reaction Sequence and Persistence

| Req. No. | STO-SRS_FW-S-024 | Name | Fault Reaction Sequence and Persistence |
|----------|------------------|------|------------------------------------------|
| SC source | STO-SC_FW-019 | HW source | SRS-HW-S-005, SRS-HW-S-010, SRS-HW-NS-001, SRS-HW-DIAG-002 |

On a confirmed diagnostic fault, supply fault or program-flow / watchdog event the firmware shall execute,
in this fixed order:

1. **Reach the safe state** — assert the additive inhibit and set the fault latch, within `Treact,fw ≤ 10 ms`;
2. **Record** — persist the minimal fault record;
3. **Publish** — make the event and context available in the report register image for polling;
4. **Block** re-enable until the authorized reset procedure of `S-007`.

**Persistence.** The persistent carrier shall hold a **minimal fault record only**: fault code, reset
cause, uncontrolled-reset counter, CRC. The sequence is fixed as **safe state first, persistence second**.
Any persistence failure shall not weaken the fault latch or the safe output state.

**Two fault classes — they shall not be merged.** The reaction sequence is identical; the classification,
code range, record entry and reset path are not:

| Class | Meaning | Reset path |
|-------|---------|------------|
| **Ordinary diagnostic fault** | A credited diagnostic of §3 detected a failure; the credited hardware path is not itself the suspect element | The authorized reset procedure of `S-007` |
| **SIL-relevant fault — «STO demanded, torque removal not confirmed»** | Context 2 of `S-029`: a demand was present and the high-impedance evidence was **not** observed within `T_verify,demand`. The credited path itself is the suspect element | **Authorized reset only.** Not clearable by a power cycle, an ordinary fault reset or any non-safety command |

**Post-detection policy:** **stop and torque off, latched**. There shall be **no continued operation in a
degraded state** and no annunciate-and-continue mode. Consequently no MTTR-based fault-accumulation term
applies to **detected** faults; **undetected** faults remain covered by the proof test. This policy
presumes the drive actually stops — see `S-029`.

**Interrupt discipline:** a fault interrupt handler shall be minimal and non-blocking — latch and force
outputs safe only; no non-volatile-memory operation in it.

---

#### STO-SRS_FW-S-029 — Detection-to-Torque-Off Carrier and Its Credit Status

| Req. No. | STO-SRS_FW-S-029 | Name | Detection-to-Torque-Off Carrier and Its Credit Status |
|----------|------------------|------|--------------------------------------------------------|
| SC source | STO-SC_FW-040 | HW source | SRS-HW-S-004 (subject to §7 **H-11**) |

`S-006` obliges the firmware to assert the additive inhibit within `Treact,fw`, while `S-015` states that
the additive inhibit is **not a guaranteed-available mechanism** and takes **no credit** for it. **A
requirement whose only named carrier is uncredited has, in effect, no credited carrier.** This requirement
states what removes torque after a firmware detection and how much credit that carrier has.

| Carrier | Mechanism | Availability | Credit today |
|---------|-----------|--------------|--------------|
| A | Additive inhibit to the secondary buffer output-enable (`S-015`) | Build-variant dependent (§7 **H-4**) | **None claimed** |
| B | Drive stop requested over the non-safety link (`FFI-002`) | RZ/T2M is QM; link is non-safety | **None — and none is claimable** |
| C | Watchdog reset of the Safety-MCU (`DIAG-012`) | Only for fault classes that stop the token set | CPU halt / runaway only |
| D | Hardware demand path | Always | Credited — but it answers a **demand**, not a **detection** |

**Two detection contexts exist and are not equivalent.** They shall be specified, verified and booked into
[D1] separately.

**Context 1 — no demand present.** A dangerous fault with the safety function not currently called;
carriers A, B, C are uncredited or class-limited, D is intact but not triggered.

| # | Requirement |
|---|-------------|
| 1 | The firmware shall claim **only** what `S-001` credits it with: **revealing** the fault, **latching** it and **blocking re-enable**. It shall **not** be specified, described or verified as removing torque |
| 2 | `Treact,fw` shall be understood and measured as a **latency to the internal reaction**, never as a torque-off time |
| 3 | [D1] shall **either** retain a fault-accumulation term for firmware-detected faults **or** credit them for annunciation and blocked re-enable only, until a credited carrier exists |
| 4 | [D3] shall **not** tell the machine integrator that a firmware-detected fault removes torque (`NS-007` condition 5) |
| 5 | Nomination of a credited carrier is a **hardware** decision, carried as §7 **H-9**; it is an entry condition of Gate 1 |

**Context 2 — demand present and torque removal not confirmed** (`DIAG-011` mechanism 2). This is the most
safety-significant detection in the concept, because the failed element is the **credited** one. It shall
**not** be treated as covered by requirements 1–5.

| # | Requirement |
|---|-------------|
| 6 | **Interpret conservatively.** The mechanism observes the **package high-impedance evidence** through the substitution argument; it does **not** measure torque and does **not** resolve which channel failed. Exceeding `T_verify,demand` shall be specified as **«removal not confirmed»**, never as «torque still present» and never as «channel X failed» |
| 7 | **The firmware reaction is unchanged** — that of `S-024`. **No additional torque-off credit shall be claimed for this context**, because A, B and C do not gain credit merely because D is suspect |
| 8 | **Classify as an independent, SIL-relevant fault class** with its own fault code, its own record entry and **authorized-reset-only** handling. Maintenance, annunciation and [D1] treatment shall never be merged with Context 1 |
| 9 | **[D1] shall book this against the residual double-failure population, not the single-failure population.** With HFT = 1 a single-channel failure is answered by the surviving channel, so a non-confirmation implies either a **double-channel** failure or a **failure of the shared observation path**. [D1] shall state which it assumes, conservatively, until fault injection demonstrates the discrimination |
| 10 | **[D3] shall state the residual as a condition of use:** the drive can **reveal** a non-confirmed torque removal and block re-enable, but has **no credited means of its own** to remove torque once the credited path has failed. Where the application cannot tolerate that residual, the machine builder shall provide an external means |
| 11 | **The discrimination question is a hardware/architecture question**, carried as an explicit extension of §7 **H-9** |

**Evidence owner:** documentary review of [D1] against 3 and 9 and of [D3] against 4 and 10; fault
injection forcing a demand with the buffer output-enable held active, on **one** and on **both** channels
([D2]). **This requirement cannot be closed by the firmware side alone.**

---

### 2.5 Platform, interface and configuration

#### STO-SRS_FW-S-013 — Safety-MCU Platform, Clock and Timebase

| Req. No. | STO-SRS_FW-S-013 | Name | Safety-MCU Platform, Clock and Timebase |
|----------|------------------|------|------------------------------------------|
| SC source | STO-SC_FW-005, STO-SC_FW-023 | HW source | SRS-HW-DIAG-002, SYS-SC-015 |

The firmware shall execute on the **dedicated Safety-MCU** of control board `TME85332_A60_01` — a 32-bit
microcontroller with **16 KB program memory and 12 KB RAM with parity**, supplied from the board 3.3 V
rail. Device type, reference designator and pin assignment are **configuration items** governed by [S1].
The memory figures are stated because they are the **budget basis** of §7 **S-6** and of `NS-005`.

The Safety-MCU is a **general-purpose microcontroller**. No safety manual, FMEDA or safety-analysis report
is published for the device family, therefore **no MCU-internal hardware mechanism shall be credited as a
safe-state actuator** and no diagnostic coverage shall be claimed for one. Device features may be
configured as supplementary measures, but the design shall be correct and the coverage claim complete
without them. The Safety-MCU shall host **no application other than this safety-diagnostic function**.

**Loss of the MCU supply rail** shall leave the hardware STO path fully operative (`SRS-HW-S-019`); the
firmware shall latch a fault on recovery.

**Clock and timebase.** The system clock shall be the **48 MHz external crystal** with the **clock
security system enabled**; a clock-security trip shall latch a fault and trigger the reaction of `S-024`,
with **no credit** taken for any automatic hardware routing of that trip to the output pins. An
**independent low-speed oscillator** shall clock the windowed watchdog; the internal high-speed oscillator
serves as clock-security fallback and as the diverse reference for the timebase cross-measurement. All
worst-case execution time results shall be established **by measurement on target**, never by estimate.

**Reset domain.** The Safety-MCU reset net is **shared** with the RZ/T2M domain through the board
supervisor and is reachable from an external connector — see `FFI-006` (§7 **H-10**). The platform
independence claimed above covers memory, CPU, clock and supply; it does **not** cover reset.

---

#### STO-SRS_FW-S-015 — Credited Outputs and Diagnostic Interface Signals

| Req. No. | STO-SRS_FW-S-015 | Name | Credited Outputs and Diagnostic Interface Signals |
|----------|------------------|------|----------------------------------------------------|
| SC source | STO-SC_FW-009/013/015/016 | HW source | SRS-HW-S-004, SRS-HW-DIAG-004/005/006, SYS-SC-015, [S1] |

The **only** physical credited outputs are the two **additive inhibit** signals, one per channel, reaching
the **secondary** output-enable of the corresponding output buffer through an OR gate. «Additive inhibit»
means the output can command **only toward** the no-torque state and is **not required** for the hardware
to reach the safe state. They are held at the inhibit level by external pull-ups whenever the MCU is not
driving and its rail is present; the electrical definition is owned by [S1] and recorded in the
configuration dataset.

> **Availability limitation.** The OR gate's second input is driven by the external Safety-PCBA in the
> Wave-2 build variant, and that card can additionally clamp the firmware outputs. The additive inhibit is
> therefore **not a guaranteed-available mechanism** and shall not be credited as one (§7 **H-4**).
> **Consequence:** no requirement may be allocated to this mechanism as its credited carrier — see `S-029`
> and open item **H-9**.

**Diagnostic interface signals.** Pin numbers and MCU resource assignments are configuration items held in
the dataset (`S-022`) and governed by [S1].

| Signal class | Function | Direction | Requirement |
|--------------|----------|-----------|-------------|
| Channel test stimulus (A, B) | Dark-pulse stimulus into the opto path of each channel | Output | The two stimuli shall be **independent**; pulse width per `DIAG-009` |
| Channel observation (A, B) | Carries **both** the test response **and** the real demand state of its channel | Input | Tapped **upstream** of the channel-enable filter; routed through a shared feedback buffer — a common-cause cut-set (`DIAG-008`) |
| Buffer test stimulus / return (A, B) | Output-buffer high-impedance evidence | Output / input | Pulse narrower than the bridge minimum dead time; applied only to unused buffer channels |
| Supply digital detectors | Fast out-of-range flags for the two 5 V rails | Input, interrupt-capable | Per `DIAG-010` |
| Supply analog range monitors | Independent range measurement of the two 5 V rails and the MCU rail | Input, analog | Per `DIAG-010`; the MCU-rail input is ratiometric and shall be used **only** together with the internal reference |
| **Arbitration inputs** | Observability of the external Safety-PCBA arbitration state | **Input only** | Nets are shared with the Safety-PCBA connector and with devices that can clamp the additive-inhibit outputs. The firmware shall configure both as **high-impedance inputs**, shall **never** drive them, and shall verify the configuration at startup and periodically. A «configured as output» condition is a **confirmed fault** |
| Status link | Non-safety reporting to the RZ/T2M | Slave interface | Per `FFI-002` |

Each input class shall have its **own** filtering or debouncing rule — window, minimum pulse, edge versus
level. A single uniform debounce shall **not** be applied to all inputs.

---

#### STO-SRS_FW-S-019 — Observability Constraint — No Enable Readback

| Req. No. | STO-SRS_FW-S-019 | Name | Observability Constraint — No Enable Readback |
|----------|------------------|------|------------------------------------------------|
| SC source | STO-SC_FW-007 | HW source | [S1] |

The Safety-MCU has **no input** on the channel enables or on the buffer output-enable nets, and the
channel observations are tapped **upstream** of the channel-enable filter network. The firmware therefore
has **no direct observation of the actual buffer output-enable level**.

**No requirement, design element, diagnostic or verification case shall be written or credited as if the
buffer output-enable were read back.** The only indirect observation is the buffer-test return, through
the substitution argument of `DIAG-011`.

---

#### STO-SRS_FW-S-022 — Configuration Dataset, Device Options and Update Protection

| Req. No. | STO-SRS_FW-S-022 | Name | Configuration Dataset, Device Options and Update Protection |
|----------|------------------|------|--------------------------------------------------------------|
| SC source | STO-SC_FW-029, STO-SC_FW-034 | HW source | SRS-HW-S-021, [S2] |

The credited board and diagnostic configuration shall be a **single, centrally managed, compile-time
generated, read-only** dataset, versioned and CRC-protected, verified at startup. It shall **not** be
runtime-changeable and shall **not** exist as scattered hard-coded constants.

| Content | Rule |
|---------|------|
| Signal map, polarities, buffer output-enable active levels | Single authority for every credited signal semantic |
| **Observation polarity** | The electrical level corresponding to **active** for each channel observation — read back and compared at startup; open item **H-12** |
| Thresholds | Window limits for the analog rail monitors and the internal reference |
| Timing parameters | DTI, `Tmismatch_max`, test-pulse width, the **dark-pulse settling time, sampling validity window, return-to-baseline window and diverse-phase offset of the two test loops** (values open — §7 **S-10e**), confirmation counts, `T_verify,demand`, `Tdefer,max`, per-diagnostic execution-assurance bounds. **`Treact,fw` is not among them** — it is a fixed requirement, not a dataset entry (`FFI-003`) |
| Self-test step classification | Each step marked demand-independent or permit-baseline-dependent |
| Expected device option image | Watchdog hardware-start, fixed main-memory boot, readout protection level, brown-out level, RAM parity enabled, reset mode |
| Expected pin-configuration image | Mode, pull, speed, output type and alternate function of **every credited pin** |

**Single authority.** The **numeric values** of the device options, including the brown-out level, are
defined in this dataset and **nowhere else**. Where [D3] states such a value it does so **by reference**;
a restated number that diverges from the dataset is a **document defect** and the dataset governs.

**Pin-function constraint.** The device offers an alternate-pin-mapping function that could route the test
stimulus onto the observation inputs. That mapping shall remain **disabled**, its expected value shall be
part of the dataset, and it shall be read back at startup and periodically. *An unintended remap would
couple the stimulus directly into the feedback path, so the test loop would observe its own stimulus and
report **PASS with the opto path completely broken** — a false-PASS failure that defeats the primary
diagnostic.*

**Periodic readback.** The pin-configuration registers of the credited signals shall be **re-read on the
diagnostic schedule** and compared against the image. A mismatch is a **confirmed fault**: latch and enter
the safe state. This check is counted in the diagnostic test interval and its execution time is part of
the Class B budget. **No hardware configuration-lock register is used and no hardware-lock credit may be
taken** — coverage is derived from the software readback alone.

**Device options.** Production firmware shall enforce and verify at startup: watchdog in **hardware-start**
mode; boot fixed to **main program memory**; readout protection and debug lock at the configured level;
brown-out level as configured; **RAM parity enabled**; reset mode as configured. Any mismatch or CRC
failure → **safe state, refuse readiness**.

**Update protection.** The safety firmware binary shall be CRC-protected and signed. Any integrity failure
during update shall abort the update and retain the previous valid image. Consistent with `SRS-HW-S-021`:
**no software parameter, configuration command or firmware-upgrade operation may shield, bypass or modify
the STO hardware safety logic.**

---

## 3. Diagnostic Requirements

> Each requirement states **purpose, trigger, interval, confirmation, reaction and evidence owner**. Where
> a field is not meaningful it is stated as «not applicable» with the reason. Waveform detail, stimulus
> sequences and register-level realisation are [SC] and detailed-design content.

### 3.1 Diagnostic interval and the declared timing policy

#### STO-SRS_FW-DIAG-001 — Diagnostic Test Interval and Per-Group Declaration

| Req. No. | STO-SRS_FW-DIAG-001 | Name | Diagnostic Test Interval and Per-Group Declaration |
|----------|---------------------|------|-----------------------------------------------------|
| SC source | STO-SC_FW-024 | HW source | SRS-HW-DIAG-001 |

**Purpose:** bound the fault-exposure window that turns λ<sub>DU</sub> into λ<sub>DD</sub> in [D1].

| Item | Requirement |
|------|-------------|
| Power-on self-test | Complete within **≤ 500 ms** of power application, before motor enable is permitted |
| Runtime monitoring cycle | Channel observations and supply monitors sampled with **`T_mon` ≤ 20 ms** |
| Buffer test | At every motor enable/disable cycle, minimum once per day for continuously running drives, plus online periodic execution |
| Configurable DTI range | **2 ms … 100 ms**; the lower bound is 2 ms so the confirmation window is not the whole budget |
| Confirmation | The worst-case confirmation time is **part of** the DTI, not additional to it |
| PFH consistency | The interval used here shall be the **same interval** used in [D1] |

The 100 ms DTI upper bound is a **Class B** parameter and is **unrelated** to the ≤ 100 ms Class A
requirement despite the identical figure.

**Detection and reaction time shall be stated per group, never as one figure** — the credited diagnostics
span more than seven orders of magnitude in interval.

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
| G10 | **Not covered online — DU residue** | **PTI = 5 years** | **PTI**; **PTC target ≥ 99 %**, coverage evidence in [D1] / [D3] |

Each group shall carry **its own** interval into [D1]. Averaging groups, or applying one group's interval
to another group's failure population, is **prohibited**. G10 is not a detection time: it is the admission
that this population is not diagnosed online.

**Demand-rate adequacy.** The operating mode is fixed as high demand, but a mode classification is **not a
rate**: the numerical maximum demand rate remains a system input (§7 **S-1**).

| Group class | Rule |
|-------------|------|
| **Demand-rate-scaled — G1, G2, G3, G4, G7, G8, G9** | The diagnostic rate shall exceed the assumed maximum demand rate with an **order-of-magnitude margin**; these groups bound the exposure window of failure modes that must be revealed **between** demands |
| **Demand-triggered — G5** | Executes on **every** demand by construction; the margin rule is **inapplicable and unnecessary** |
| **Non-scaled — G6, G10** | The margin rule **shall not** be applied. Their populations are booked into [D1] through their **own** intervals and, for G10, the proof test. Applying the margin rule would make it unsatisfiable for any realistic demand rate |

**Process safety time:** this document does **not** fix PST. The firmware **declares** the **longest online
group** — currently G4 at ≈ **1.01 s**. Confirming **longest online group ≤ PST** is a **condition of use**
in [D3], owned by the machine integrator (§7 **S-4**). Where a shorter declared figure is needed,
`Tmismatch_max` shall be reduced — which requires `Tskew,hw,max` first (§7 **S-5**) — and **not** obtained
by re-labelling.

**Evidence owner:** per-group timing measurement ([D2]); trace of each group's interval into [D1].

---

### 3.2 Channel and input-path diagnostics

#### STO-SRS_FW-DIAG-002 — Channel Discrepancy Monitoring

| Req. No. | STO-SRS_FW-DIAG-002 | Name | Channel Discrepancy Monitoring |
|----------|---------------------|------|--------------------------------|
| SC source | STO-SC_FW-011 | HW source | SRS-HW-DIAG-002 |

**Purpose:** reveal the `stuck-allow` failure mode of a channel enable, which is not directly observable.
**Trigger / interval:** continuous, every acquisition tick; `Tmismatch_max` = **1 s** (`SRS-HW-DIAG-002`).
**Confirmation:** the two channel observations are compared against the polarity truth table; the mismatch
timer runs while they disagree.
**Reaction:** latch a channel-discrepancy fault; additive inhibit within `Treact,fw`; block re-enable.

**Discrimination rule — stated in the demand direction, never in electrical levels.** «active» = the
observation is in the **STO-demanded** direction; «inactive» = the **permit** direction.

| Channel A | Channel B | Interpretation |
|---|---|---|
| inactive | inactive | Normal operation, **no demand** |
| **active** | **active** | **Valid STO demand** — both channels agree; **not** a fault |
| active | inactive | **Discrepancy** — start the `Tmismatch_max` timer |
| inactive | active | **Discrepancy** — start the `Tmismatch_max` timer |

**No document in this set shall paraphrase this table in electrical terms.** The electrical level at the
MCU pin corresponding to «active» is a distinct fact, set by the feedback buffer and the tap point; it is
a dataset item read back at startup and carried as open item **H-12**.

**Skew constraint:** `Tskew,hw,max` is **not established** (§7 **S-5**). `Tskew,hw,max < Tmismatch_max`
shall be discharged **by test** — no spurious discrepancy latch across the tolerance corner. **No analysis
may reduce `Tmismatch_max` below 1 s** unless the skew is first established.

**Observability constraint:** there is **no channel-enable readback** and **no EDM**. The check is
therefore **channel-A-against-channel-B**, never enable-against-feedback.

**Evidence owner:** per-channel fault injection and boundary tests at `Tmismatch_max` ± tolerance ([D2]).

---

#### STO-SRS_FW-DIAG-008 — Online Opto Test Loops

| Req. No. | STO-SRS_FW-DIAG-008 | Name | Online Opto Test Loops |
|----------|---------------------|------|-------------------------|
| SC source | STO-SC_FW-009 | HW source | SRS-HW-DIAG-001, SRS-HW-DIAG-004 |

**Purpose:** reveal a stuck or degraded opto input path in each channel.
**Trigger:** power-on self-test **and online** in the ready and running states — not only at startup.
**Interval:** within the DTI of `DIAG-001`; the two loops are scheduled with **diverse phase** so a
common-mode disturbance cannot align with both.
**Confirmation:** the response is valid **only** inside the settling and sampling window, and the
observation must **return to baseline**; per-channel results remain separate until the combined decision.
**Reaction:** latch the per-channel opto fault; outputs safe within `Treact,fw`.

> **Independence and its limit.** The loops are independent in stimulus and in opto/node path. Their
> feedback legs **share** an external buffer and its supply rail — a hardware common-cause point. That
> shared element is a **HW-FMEDA / DFA cut-set item**; the firmware detects it only as both-channel
> feedback loss or as a supply fault, and shall **not** be credited with detecting it as an independent
> per-channel fault.

**Evidence owner:** fault injection per channel ([D2]); cut-set treatment in [D1].

---

#### STO-SRS_FW-DIAG-009 — Test-Pulse / Real-Demand Discrimination

| Req. No. | STO-SRS_FW-DIAG-009 | Name | Test-Pulse / Real-Demand Discrimination |
|----------|---------------------|------|------------------------------------------|
| SC source | STO-SC_FW-009, STO-SC_FW-024 | HW source | SRS-HW-DIAG-001(b), SYS-SC-006 |

**Purpose:** guarantee that a diagnostic stimulus can never be interpreted as, or interfere with, a real
STO demand.

| Parameter | Requirement |
|-----------|-------------|
| Test-pulse width | **Design candidate ≈ 200 µs.** Hard limit **≤ 1 ms**, set by **two constraints that apply simultaneously — the stricter governs**: (a) ≤ **one tenth** of the real-demand qualification filter below, so the pulse cannot be qualified as a demand **at the limit**, not merely at the candidate; (b) ≤ **10 %** of the channel-enable filter time constant. **The limit shall not be raised toward the qualification filter.** Buffer-test pulses shall additionally be narrower than the bridge minimum dead time |
| Real-demand qualification filter | A demand-direction level lasting **≥ 10 ms** is a real STO demand, **unconditionally** |
| Independence | The real-demand detection path shall be **independent of the test-window logic** |
| Collision handling | A qualified demand arriving inside a test window shall be processed as a demand; the running test shall be **aborted and marked invalid — not FAIL** |
| Bounding of aborts | «Invalid» is not «executed». Aborted executions shall be **counted and bounded** per `DIAG-014` |

**Two independent non-interference arguments** shall both be recorded, and the firmware limit shall **not**
be relaxed on the strength of the hardware one:

1. **Firmware:** the pulse is bounded at **≤ 1 ms** against a **≥ 10 ms** qualification filter, so **at
   least one order of magnitude** separates them **at the hard limit** — two orders at the 200 µs
   candidate. **This argument shall be made against the limit, not against the candidate**, so a later
   change of the candidate cannot invalidate it.
2. **Hardware (structural):** the channel-enable network is a low-pass whose time constant is orders of
   magnitude longer than the pulse, so the excursion the pulse can produce at the buffer output-enable
   stays far below its effective threshold. The numeric attenuation lives in the hardware analysis. The
   pulse width shall stay below 10 % of the channel-enable filter time constant.

**Evidence owner:** timing-boundary and torque-disturbance tests ([D2]); hardware analysis for argument 2.

---

### 3.3 Supply and buffer diagnostics

#### STO-SRS_FW-DIAG-010 — Supply Monitoring

| Req. No. | STO-SRS_FW-DIAG-010 | Name | Supply Monitoring |
|----------|---------------------|------|-------------------|
| SC source | STO-SC_FW-015 | HW source | SRS-HW-DIAG-005, SRS-HW-S-019 |

**Purpose:** reveal an out-of-range STO supply rail.
**Trigger / interval:** power-on self-test and continuous online monitoring; `T_mon ≤ 20 ms`.

| Rail | Mechanism | Confirmation |
|------|-----------|--------------|
| Channel A / B 5 V rails | Digital detector (interrupt-driven) **+** independent analog range monitor | The digital and analog observations are cross-checked for plausibility; an implausible combination is itself a confirmed fault |
| Safety-MCU 3.3 V rail | **Two-part check, both parts must pass:** (a) an **absolute** measurement against the internal voltage reference, window-checked with confirmation; (b) a **signal-path plausibility** check of the divided input | Failure of **either** part latches a supply fault |

*Rationale for the two-part rail check: the MCU's analog reference **is** the monitored rail, so a divided
input of that rail is ratiometric and reads a constant value regardless of the rail voltage. Part (b)
detects divider, track and analog-input faults that would otherwise leave part (a) unverifiable.*

**Reaction:** latch a supply fault; additive inhibit within `Treact,fw`; report for display.

**Boundary note:** the external supervisor remains the **hardware** undervoltage backstop and shall not be
claimed as a firmware diagnostic. If the reference calibration accuracy proves insufficient, a **hardware
change request** shall be raised rather than the requirement relaxed.

**Evidence owner:** rail injection tests ([D2]).

---

#### STO-SRS_FW-DIAG-011 — Output-Buffer Diagnosis

| Req. No. | STO-SRS_FW-DIAG-011 | Name | Output-Buffer Diagnosis |
|----------|---------------------|------|--------------------------|
| SC source | STO-SC_FW-007, STO-SC_FW-014 | HW source | SRS-HW-DIAG-001(b), SYS-SC-015, SYS-SC-016 |

**Purpose:** reveal a buffer output-enable stuck in the enabled state.
**Trigger — two mechanisms, both required:**

1. **Periodic buffer test** — stimulus and return inside a validated non-interrupting window, at every
   motor enable/disable cycle, at least once per day for continuously running drives, plus online periodic
   execution inside the DTI. Availability of a suitable window is **not guaranteed**; unavailable windows
   shall be counted and bounded per `DIAG-014`.
2. **Demand-time verification** — whenever STO is active, verify the **absence of PWM activity at the
   buffer output side**, so a stuck-enabled fault is detected **at every demand**.

**Interval:** DTI for mechanism 1; **every demand** for mechanism 2.

**Confirmation — the verification window is bounded from below, not from above:**

`T_verify,demand ≥ T_STO_resp,max + T_skew,obs + T_sample`

with `T_STO_resp,max` = the declared **100 ms**. Design value **150 ms**, held as a configuration item.
Setting it shorter would report a buffer fault on **every** legitimate demand on a healthy drive. This is
the **single permitted** Class-A → Class-B dependency of `S-011`.

**Reaction:** latch the **independent SIL-relevant fault class** of `S-029` — not the ordinary buffer-fault
class — and assert the additive inhibit within `Treact,fw`. Exceeding `T_verify,demand` means the
observation did not confirm torque removal; it does **not** mean torque is still present and does **not**
identify which channel failed. **This is Context 2 of `S-029`**, and mechanism 2 shall not be specified or
verified independently of it.

> **Observation limit — substitution argument.** No Safety-MCU input reads the buffer output-enable level
> or the buffer output nets directly. The observation is made through the buffer-test return: the test bit
> shares the **same output-enable** as the PWM bits of the same package, so driving the test input active
> while reading the return **inactive** proves the package is in high impedance, and the pull-downs on the
> buffer outputs guarantee a defined level while it is. **Per-bit stuck-active failures are not covered by
> this observation** — they are covered by the second series buffer in the hardware architecture. This
> argument shall **not** be paraphrased as «the firmware reads the buffer output».

**Evidence owner:** fault injection forcing the output-enable active under an STO demand ([D2]).

---

### 3.4 Startup, supervision and execution assurance

#### STO-SRS_FW-DIAG-003 — Power-On Self-Test, Startup Integrity Gate and Deferral Rule

| Req. No. | STO-SRS_FW-DIAG-003 | Name | Power-On Self-Test, Startup Integrity Gate and Deferral Rule |
|----------|---------------------|------|---------------------------------------------------------------|
| SC source | STO-SC_FW-023 | HW source | SRS-HW-DIAG-006, SRS-HW-DIAG-001(a) |

**Purpose:** establish that the firmware is running the intended configuration on the intended device, and
that the diagnostic layer and the diagnosed hardware are healthy, before motor enable is permitted.
**Trigger / interval:** every power-up and reset; complete within **≤ 500 ms** of power application.
**Reaction:** any failure or mismatch is a safety-related fault — latch, block motor enable, assert the
additive inhibit, refuse readiness. Outputs shall remain safe for the **whole** startup window.

**Startup integrity gate, executed in this order before any stimulus is applied to the hardware:** safe
defaults; reset-cause read and clear; MCU startup self-diagnostics; configuration-dataset CRC;
option-image readback; pin-configuration readback including the remap and arbitration-input checks. *The
periodic re-execution of the same checks during operation belongs to `S-022` and is counted in the Class B
budget there.*

**Self-test coverage steps.** Readiness shall not be entered unless **all executed steps pass**.

| Step | Fault model | Confirmation |
|------|-------------|--------------|
| Dual independent test loops | Stuck or degraded opto input path in either channel | Both loops executed with results stored **separately before any combined decision**; failure of either refuses readiness. Both are permit-baseline-dependent |
| Supply check | Out-of-range or implausibly reported rail | Both 5 V rails verified through **both** digital detectors and analog range monitors, cross-checked; MCU rail per `DIAG-010` |
| Output-buffer test | Package unable to reach or evidence high impedance | Stimulus and return verified; mismatch → latch, refuse readiness |
| Channel feedback mismatch | Channel A/B disagreement present at startup | Per `DIAG-002` truth table |

> **Power-up with an STO demand already present is a normal case, not a self-test failure.** A machine is
> routinely energised with the guard open, so both channels may already be in the demand state when the
> Safety-MCU starts, and the dark-pulse loops then have **no permit baseline to depart from**.

| # | Requirement |
|---|-------------|
| 1 | Classify every self-test step in the dataset as **demand-independent** or **permit-baseline-dependent** |
| 2 | Execute all demand-independent steps unconditionally; failure of any is a self-test failure |
| 3 | Mark permit-baseline-dependent steps **DEFERRED — not executed and not failed** — while a qualified demand is present |
| 4 | **Refuse readiness** while any step is deferred |
| 5 | Execute the deferred steps as soon as the demand is released, **before** granting readiness |
| 6 | Treat a step still outstanding after **`Tdefer,max`** of **accumulated permit time** as a confirmed fault (`DIAG-014`), so a demand pattern cannot hide an untested channel indefinitely |
| 7 | Publish the deferred condition in the report register image, so the state is never silent |

The ≤ 500 ms budget applies to the steps actually executed.

**Evidence owner:** self-test executed with an STO demand asserted before power-up; deferral and
`Tdefer,max` expiry tests; negative test per integrity-gate item ([D2]).

---

#### STO-SRS_FW-DIAG-012 — Windowed Watchdog, Stuck-Pass Defence and Loss of CPU Control

| Req. No. | STO-SRS_FW-DIAG-012 | Name | Windowed Watchdog, Stuck-Pass Defence and Loss of CPU Control |
|----------|---------------------|------|----------------------------------------------------------------|
| SC source | STO-SC_FW-027 | HW source | — |

**Purpose:** reveal a frozen or runaway scheduler and a silent CPU halt, and define the credited chain when
the CPU can no longer execute correctly.
**Trigger:** continuous.
**Interval:** a **stated maximum detection time**, derived from the configured window at the **worst-case
oscillator tolerance in both directions** (value and derivation owned by §7 **S-10d**). It shall **not** be
stated against PST and shall not be described as immediate.
**Confirmation:** the watchdog window itself; a second confirmation stage would only delay the reset and is
therefore deliberately **not applicable**.

| Property | Requirement |
|----------|-------------|
| Clock | An **independent low-speed oscillator**, separate from the system clock, so the watchdog keeps counting if the main clock stops |
| Arming | **Hardware-started by configuration**; not stoppable by software |
| Window | Refresh valid **only** inside the configured window; refreshing too early (runaway) or too late (stall) forces a reset |
| Refresh rule | **Token-fed:** refresh only on a **fresh, complete completion-token set** from independent diagnostic modules. A plain boolean «PASS» shall **not** be an accepted interface, and the state machine shall **not** feed the watchdog |
| Timebase cross-check | The watchdog oscillator period shall be measured against the system clock each cycle; an implausible result shall **withhold its completion token**, stopping the refresh |
| Reset path | The watchdog reset shall re-enter through safe defaults and reset-cause qualification; it shall never silently clear a latched fault or grant readiness |
| Independence | Liveness supervision shall not rely on the RZ/T2M in any way |

**Credited chain on loss of CPU control.** Because the Safety-MCU is a general-purpose device with no
published safety manual or FMEDA (`S-013`), **no MCU-internal hardware mechanism shall be credited** with
bringing the credited outputs to the inhibit level. The credited chain is: (1) the watchdog detects the
loss of liveness and resets the MCU; (2) after reset the credited outputs are inputs and drive nothing;
(3) the **external** pull-ups hold the inhibit level while the MCU is not driving **and its rail is
present** — **not** credited for loss of that rail (`S-002`, §7 **H-10**); (4) on restart the safe defaults
of `S-002` are applied before anything else and the fault is latched.

A timer-based idle-state configuration of the credited outputs may be applied **in addition**, as a
**supplementary measure only**: **no diagnostic coverage and no reaction time shall be claimed for it**,
and its verification is limited to **non-interference**.

> **Coverage claim limitation.** **No diagnostic-coverage figure shall be attached to this mechanism** until
> the fault-injection matrix of [D2] — stuck refresh, token starvation, frozen scheduler, runaway loop,
> oscillator drift in **both** directions, refresh attempted outside the window — has been executed.

**Evidence owner:** watchdog fault-injection matrix; watchdog-reset path test; negative test of the
supplementary measure ([D2]).

---

#### STO-SRS_FW-DIAG-014 — Diagnostic Execution Assurance

| Req. No. | STO-SRS_FW-DIAG-014 | Name | Diagnostic Execution Assurance |
|----------|---------------------|------|---------------------------------|
| SC source | STO-SC_FW-042 | HW source | SRS-HW-DIAG-001 |

**Purpose:** make the **absence** of a diagnostic detectable and bounded.

Every DC figure in [D1] presumes that the diagnostic **actually executed** within its stated interval.
Several mechanisms legitimately allow a diagnostic **not** to run — an aborted-and-invalid test
(`DIAG-009`), an unavailable buffer-test window (`DIAG-011`), a deferred self-test step (`DIAG-003`), and
non-interference deferral. Each is individually correct and collectively **unbounded**, because «not
executed» is not «failed».

For **every** credited diagnostic the firmware shall:

| # | Requirement |
|---|-------------|
| 1 | Maintain `t_since_last_success` — time since the last **successful completion**, not since the last attempt |
| 2 | Compare it against a per-diagnostic bound held in the dataset, derived from and **≤** that diagnostic's interval in the `DIAG-001` group table, with a stated margin |
| 3 | Maintain counters for attempts, successful completions, aborted-invalid, deferred and skipped executions, persisted across resets where the diagnostic spans resets |
| 4 | Latch a **confirmed fault** when a bound is exceeded, with the reaction of `S-024` within `Treact,fw`. **Not** a warning and **not** a retry |
| 5 | Latch a confirmed fault when the abort or skip ratio exceeds a configured threshold — a diagnostic that is usually aborted is a diagnostic that is not there |
| 6 | Apply `Tdefer,max`, measured in **accumulated permit time**, to deferred self-test steps |
| 7 | Publish the counters and the stale or deferred condition, so the condition is **visible before** it becomes a fault |

**Scope limit.** **No diagnostic coverage shall be claimed for this requirement** — it is the precondition
that makes the other DC claims admissible.

**Evidence owner:** diagnostic-starvation injection ([D2]).

---

## 4. Freedom From Interference

> FFI is achieved **structurally** — separate silicon, separate supply rail, separate clock, a single
> application on the Safety-MCU — not by privilege separation on a shared core. The requirements below are
> therefore about **boundary discipline**.

#### STO-SRS_FW-FFI-001 — Single-Application Safety-MCU and Interrupt Discipline

| Req. No. | STO-SRS_FW-FFI-001 | Name | Single-Application Safety-MCU and Interrupt Discipline |
|----------|--------------------|------|--------------------------------------------------------|
| SC source | STO-SC_FW-027, STO-SC_FW-031 | HW source | SRS-HW-S-012 |

The Safety-MCU shall host **only** the safety-diagnostic function. No motion-control, communication-stack
or user application shall be linked into the same binary. The non-credited status-reporting code shall not
interfere with the credited task and shall be constrained by bounded worst-case execution time inside the
per-tick budget, **static allocation only** — no dynamic memory, no recursion — and **explicit memory
ownership**: the credited core and the reporting layer shall share no mutable state except through a
single, defined, one-directional publication buffer.

**Interrupt discipline.** Supply-fault and observation-edge interrupt handlers shall only **record an event**
and set a flag. Confirmation, latching and the output decision shall be taken in the periodic task, so that
confirmation stays on **one** code path and an interrupt storm cannot starve the credited cyclic task. Each
interrupt source shall have a **bounded event rate**; exceeding it is itself a confirmed fault — an
oscillating or chattering input — and shall be latched.

> **This is a design constraint, not an observation.** If any additional application is ever linked into
> this binary, the FFI argument collapses and shall be rebuilt.

---

#### STO-SRS_FW-FFI-002 — RZ/T2M Link is Non-Safety; Build-Variant Exclusivity

| Req. No. | STO-SRS_FW-FFI-002 | Name | RZ/T2M Link is Non-Safety; Build-Variant Exclusivity |
|----------|--------------------|------|-------------------------------------------------------|
| SC source | STO-SC_FW-032 | HW source | SRS-HW-S-012, SRS-HW-NS-001, SRS-HW-DIAG-004, [H2] SYS-SC-008 |

The link to the RZ/T2M is a **serial slave interface with the RZ/T2M as master**. The Safety-MCU **cannot
initiate a transfer**; all reporting is **master-polled**.

| Rule | Requirement |
|------|-------------|
| Purpose | Status and fault display, history logging **only** |
| Credit | **None** — no liveness credit, no DC credit, no safe-state path |
| Safety timing | No safety timing shall depend on this link |
| Decision locality | **All** runtime safety decisions — demand qualification, fault confirmation, latching, additive inhibit — shall be taken **locally inside the Safety-MCU boundary** |
| Robustness | Register image with version, type, sequence, length, payload and CRC — this protects the *report*, not a safety claim |
| Ordering | Local outputs shall already be safe **before** the event is published; an unpolled event is a reporting loss, never a safety loss |
| Reset and authorization requests | Accepted **only** with an explicit key **and** safe preconditions, subject to the five properties of `S-007` |
| Failure handling | CRC, sequence and timeout errors counted for maintenance; **loss or corruption of the link shall have no STO safety consequence** |

**Build-variant exclusivity.** The Safety-MCU and the external Safety PCBA share a reporting net and are
therefore **mutually exclusive build variants**. The firmware shall **not** be written to tolerate both
being present. The variant in force shall be stated explicitly in [D3] and exercised as a **testable** case
in the V&V configuration matrix — never as an implicit assumption.

> **Boundary guard:** if a credited safety function is ever placed on this link, it re-enters the safety
> boundary and a full safety-communication concept becomes mandatory. That is **explicitly excluded**.

---

#### STO-SRS_FW-FFI-003 — Fixed Firmware Reaction Bound

| Req. No. | STO-SRS_FW-FFI-003 | Name | Fixed Firmware Reaction Bound |
|----------|--------------------|------|-------------------------------|
| SC source | STO-SC_FW-024, STO-SC_FW-036 | HW source | SRS-HW-S-021 |

The firmware reaction bound shall be **fixed at `Treact,fw` ≤ 10 ms** and shall **not be configurable by
any means** — not at commissioning, not over the non-safety link, not through the configuration dataset,
not through any service or diagnostic interface.

| # | Requirement |
|---|-------------|
| 1 | `Treact,fw` shall be a **compile-time constant of the credited core**, not a dataset entry — so there is no load-time value to validate, no range to enforce and no stale or CRC-failed value to handle |
| 2 | `DIAG-014` shall use **`Treact,fw`** as the bound whose breach is itself a confirmed fault |
| 3 | `Treact,fw` is a **Class B** quantity; it shall **never** be added to, subtracted from or traded against `T_STO_resp` |
| 4 | [D3] shall declare `Treact,fw` as a **fixed product characteristic**, explicitly not settable |
| 5 | **No configuration data shall flow from the non-safety domain into the credited layer** — the RZ/T2M interface carries **no** value on which any credited decision depends |

*A settable reaction bound would have been a value originating outside the safety boundary on which a
credited timing decision depends, requiring load-time range checking, CRC protection, staleness handling
and its own negative tests — all to permit a value that can only ever be equal to or tighter than the fixed
bound the firmware already guarantees.*

**Evidence owner:** design review confirming the constant is not reachable from any dataset or interface;
reaction-latency measurement at the worst-case corner; a negative test demonstrating that no command or
dataset entry can alter the bound ([D2]).

---

#### STO-SRS_FW-FFI-006 — Reset-Domain Independence and Diagnostic-Layer Presence

| Req. No. | STO-SRS_FW-FFI-006 | Name | Reset-Domain Independence and Diagnostic-Layer Presence |
|----------|--------------------|------|----------------------------------------------------------|
| SC source | STO-SC_FW-041 | HW source | [S1], SRS-HW-S-012 |

`FFI-001` establishes independence of **memory, CPU, clock and supply**. It does **not** establish
independence of the **reset domain**: the Safety-MCU reset net is shared with the RZ/T2M domain through the
board supervisor and is reachable from an external connector.

**Failure mode.** A QM-side agent — RZ/T2M firmware, a supervisor fault, a service tool or a connector
fault — may hold the Safety-MCU in reset or reset it repeatedly. While that persists:

| Effect | Firmware-detectable? |
|--------|----------------------|
| Every credited diagnostic stops executing | **No** — there is no CPU to notice |
| The additive-inhibit outputs are held safe by the external pull-ups | — (outputs remain safe) |
| The persisted uncontrolled-reset counter never increments | **No** — it requires code execution |
| The report register image stops updating | Only by the **QM** RZ/T2M, which carries no credit |
| The diagnostic coverage claimed in [D1] is **entirely absent** | **No** |

The outputs remain safe; what is lost, silently, is the **whole diagnostic layer**. Under EN ISO 13849-1
Category 3 the single-fault detection required at or before the next demand is not generated at all, and
nothing inside the boundary can report the loss.

| # | Requirement | Owner |
|---|-------------|-------|
| 1 | Establish against [S1] whether any QM-side or externally accessible agent can assert the Safety-MCU reset | Hardware (§7 **H-10**) |
| 2 | If it can, either make the reset **independent** of the QM domain, or provide an **out-of-boundary liveness check** — an aliveness signal observed by a credited element, **not** by the RZ/T2M | Hardware |
| 3 | Until 1 and 2 are resolved, [D1] shall **not** claim the firmware DC unconditionally: «Safety-MCU present, powered and out of reset» shall be a **stated precondition** | [D1] |
| 4 | The condition shall appear as an explicit **not-covered** entry in the DU → DD mapping and as a condition of use in [D3] | [D1], [D3] |
| 5 | The firmware shall publish a **reset counter** and an **uptime** value so an external observer *can* notice the condition, while claiming **no credit** for that observation | Firmware |

> **What the firmware cannot promise.** No firmware measure can close this: a diagnostic layer cannot
> diagnose its own absence, and the observation must come from outside the boundary.

**Evidence owner:** requirements 1–2 are an entry condition of **Gate 2**; requirement 5 is verified by
external reset assertion test ([D2]).

---

## 5. Non-Functional Requirements

| Req. No. | Name | Requirement | Evidence owner |
|----------|------|-------------|----------------|
| `NS-001` | Standards compliance | The diagnostic firmware shall be developed, verified and validated according to the EN IEC 61508-3 software lifecycle expectations of [N1] / [N2] at the systematic capability of `S-010`, and according to the software and validation measures of [N4] proportionate to PL e | Lifecycle audit; [A1] |
| `NS-002` | Coding standard and static analysis | **MISRA C:2023** subset with **no dynamic memory, no recursion, no exceptions, no variadic functions**. Static analysis shall resolve **100 %** of Mandatory and Required findings; Advisory deviations individually justified | Static-analysis report |
| `NS-003` | Structural coverage | **Statement and branch/decision coverage** on the credited core. MC/DC is **not mandated at SC 2** but is recommended for demand qualification, fault confirmation, the latch and the output driver. Coverage instrumentation shall never be used as evidence that the timing budget is met | Coverage report |
| `NS-004` | Tool qualification | Compiler, linker and static analyser covered by confidence-from-use evidence or tool qualification per EN IEC 61508-3 §7.4.4. Tool versions recorded and frozen. **If no certified library is used, no certified-library claim is made** | Tool-confidence evidence |
| `NS-005` | Resource and timing budget | Base period **62.5 µs**; per-tick budget **3000 CPU cycles**; credited cyclic task including interrupt preemption **≤ 60 %** of the tick; fault confirmation by n-out-of-m over consecutive samples within a **1 ms** window. **All budgets shall be verified by measurement on target, never by estimate** | On-target measurement (§7 **S-6**) |
| `NS-006` | Configuration management and traceability | Version control with branching and tagging; semantic versioning; ticket-linked commits; **bi-directional traceability** SRS ↔ SC ↔ code ↔ test; signed and CRC-protected release artifacts | Traceability audit |

> **The resource budget is an allocation, not a demonstration.** The per-tick cycle budget and the total
> footprint are **asserted and not yet demonstrated**. A per-module worst-case execution time and footprint
> estimate shall be produced and compared against these budgets (§7 **S-6**). If a budget cannot be met the
> response shall be, in this order: reduce the claimed DC in [D1]; raise the base period with a
> corresponding change to the affected group intervals; raise a hardware change request. **A credited
> diagnostic shall never be dropped, thinned or lengthened silently to fit the budget.**

#### STO-SRS_FW-NS-007 — Safety Manual, Conditions of Use, Commissioning and Field Service

| Req. No. | STO-SRS_FW-NS-007 | Name | Safety Manual, Conditions of Use, Commissioning and Field Service |
|----------|-------------------|------|--------------------------------------------------------------------|
| SC source | STO-SC_FW-034 | HW source | SRS-HW-S-021, SRS-HW-S-023, SRS-HW-S-024 |

[D3] shall document at minimum: diagnostic limitations and what is **not** covered online; timing
assumptions and the stated watchdog maximum detection time; re-enable and fault-reset rules; debug and boot
protection and the field-service unlock/re-lock procedure; the permanent-fault clear procedure; the
fault-record wear budget; the build variant in force; and the proof-test steps allocated to firmware.

**Commissioning** shall include a full STO function verification of both channels individually and
simultaneously, the anti-restart check and the diagnostic display check. **Field service** requiring debug
unlock shall follow the authorized procedure of [D3] and shall re-lock before returning the drive to
service; the action shall be recorded.

**Conditions and limits of use to be stated in [D3]:**

| # | Condition / limit of use | Origin |
|---|--------------------------|--------|
| 1 | The **declared** STO response time is **100 ms**. The integrator shall size stopping performance and safety distances against 100 ms, not against the 30 ms typical | `S-005`, §7 **S-2** |
| 2 | The drive declares its detection-and-reaction time **per group**; the value the integrator shall use is the **longest online group**, currently ≈ **1.01 s**, and shall confirm **longest online group ≤ PST**. The drive does not fix PST | `DIAG-001`, §7 **S-4** |
| 3 | The **assumed maximum STO demand rate** shall be stated as a numerical limit of use; operation above it invalidates the DC argument | `DIAG-001`, §7 **S-1** |
| 4 | Detected faults lead to **stop and torque off, latched**. There is no degraded-operation mode; the drive shall be repaired before re-enable | `S-024`, §7 **S-3** |
| 5 | A firmware-detected fault is **revealed and re-enable is blocked**; [D3] shall **not** state that it removes torque, because the carrier is currently **uncredited** | `S-029`, §7 **H-9** |
| 6 | **Unintended STO activation.** A diagnostic fault causes an **immediate, unannounced** torque-off. For suspended or gravity-loaded axes, or where an uncontrolled stop is itself hazardous, the machine builder shall provide external means — the drive provides **no controlled-stop-before-STO** and gives no advance warning | `S-024` |
| 7 | Firmware DC is claimed **only while the Safety-MCU is present, powered and out of reset**. That condition is **not firmware-detectable**; where the installation can assert the reset from outside the boundary, the integrator shall prevent it | `FFI-006`, §7 **H-10** |
| 8 | Diagnostics may be **deferred** while STO is continuously demanded; a drive left in permanent demand will refuse readiness rather than run untested | `DIAG-003`, `DIAG-014` |

---

## 6. Traceability Overview

> Bi-directional traceability is required by `NS-006`. This is the concept-level trace;
> requirement-to-test trace closure is a [D2] activity.

| SRS requirement | SC design element | HW source | Verification method |
|-----------------|-------------------|-----------|---------------------|
| S-001 | STO-SC_FW-002 | SRS-HW-S-004, SYS-SC-007 | Design review |
| S-002 | STO-SC_FW-014/019 | SRS-HW-S-002, S-019 | Capture + inspection + rail-collapse test |
| S-003 | STO-SC_FW-002 | SRS-HW-S-002, S-008, S-012, S-020 | Output-fault injection matrix |
| S-005 | STO-SC_FW-024 | SRS-HW-S-003 | Documentary + hardware measurement |
| S-006 | STO-SC_FW-024 | SRS-HW-S-004 (see **H-11**) | Fault injection + timing |
| S-007 | STO-SC_FW-019/037 | SRS-HW-S-005, S-010, S-020 | Fault injection, power cycle, reset-cause injection |
| S-009 | STO-SC_FW-004/045 | SRS-HW-S-006/007/008/009/024 | FMEDA [D1]; proof-test review; negative test that no privileged mode exists |
| S-010 | STO-SC_FW-030 | SYS-SC-015 | Lifecycle audit + [A1] |
| S-011 | STO-SC_FW-024 | SRS-HW-S-003, S-004 | Review + boundary test |
| S-013 | STO-SC_FW-005/023 | SYS-SC-015 | Review + measurement + clock-security injection |
| S-015 | STO-SC_FW-007/009/015 | SRS-HW-DIAG-004/005/006, SYS-SC-015 | Netlist review + fault injection + negative test on the arbitration inputs |
| S-019 | STO-SC_FW-007 | [S1] | Design review |
| S-022 | STO-SC_FW-029/034 | SRS-HW-S-021, [S2] | CRC, option mismatch, startup readback, update abort tests |
| S-024 | STO-SC_FW-019 | SRS-HW-S-005, S-010, NS-001 | Fault injection + power cycle |
| S-029 | STO-SC_FW-040 | SRS-HW-S-004 (see **H-11**) | Documentary review of [D1] and [D3] |
| DIAG-001 | STO-SC_FW-024 | SRS-HW-DIAG-001 | Timing-boundary test + FMEDA trace |
| DIAG-002 | STO-SC_FW-011 | SRS-HW-DIAG-002 | Fault injection + boundary test |
| DIAG-003 | STO-SC_FW-023/042 | SRS-HW-DIAG-006 | Startup timing + negative tests + deferral tests |
| DIAG-008 / DIAG-009 | STO-SC_FW-009/024 | SRS-HW-DIAG-001/004 | Fault injection + timing boundary |
| DIAG-010 | STO-SC_FW-015 | SRS-HW-DIAG-005 | Rail injection test |
| DIAG-011 | STO-SC_FW-007/014 | SRS-HW-DIAG-001(b) | Fault injection with output-enable forced |
| DIAG-012 | STO-SC_FW-027 | — | Watchdog fault-injection matrix |
| DIAG-014 | STO-SC_FW-042 | SRS-HW-DIAG-001 | Diagnostic-starvation injection |
| FFI-001 | STO-SC_FW-027/031 | SRS-HW-S-012 | Architecture review + timing + interrupt-storm test |
| FFI-002 | STO-SC_FW-032 | SRS-HW-S-012, NS-001, SYS-SC-008 | Link-loss, authorization negative and configuration-matrix tests |
| FFI-003 | STO-SC_FW-024/036 | SRS-HW-S-021 | Design review + negative test that the bound is not settable |
| FFI-006 | STO-SC_FW-041 | [S1], SRS-HW-S-012 | External reset assertion test |
| NS-001…NS-007 | STO-SC_FW-030/034 | [H1] §2.1, SRS-HW-S-021/023/024 | Lifecycle audit, static analysis, coverage, tool confidence, on-target measurement, traceability audit, safety-manual review |

**Reverse trace — SC elements without a one-to-one requirement:** `STO-SC_FW-023` (clock, self-test and
runtime schedule) → DIAG-001/003/008/010/011/012/014, NS-005; `STO-SC_FW-035` (DU → DD mapping) → S-009,
DIAG-001…014; `STO-SC_FW-036` (software architecture) → S-001, FFI-001/003; `STO-SC_FW-037` (state
machine) → S-002, S-007, DIAG-003; `STO-SC_FW-043` (CCF structure) → S-009, DIAG-008, §7 **S-7**.

> **Trace validity caveat.** Every trace to `SRS-HW-S-004` is subject to open item **H-11** and shall not be
> treated as verified until that clause ambiguity is resolved.

---

## 7. Open Items and Closure Gates

> **No DC, PFH, SFF, PTC, SIL or PL value may be asserted from this document before the items below are
> closed.** Each item has a **single authority**; design documents quote it and do not re-derive it.

### 7.1 Single authority per subject

| Subject | Single authority |
|---------|------------------|
| SC 2 allocation and the PL e SRESW argument | **[A1]** external assessment file |
| STO reaction requirement and `T_STO_resp` | `SRS-HW-S-003` + hardware analysis work product |
| Per-group diagnostic intervals, DC, PFH and PTC inputs | FMEDA [D1] |
| Credited configuration values, including device option and brown-out numbers | The `S-022` dataset — [D3] states them by reference only |
| Pin, net and polarity semantics | Netlist [S1] |
| Reset-domain authority over the Safety-MCU | [S1] + hardware architecture (`FFI-006`) |
| The carrier that removes torque after a firmware detection | Hardware architecture (`S-029`, item **H-9**) |

### 7.2 System inputs

| # | Required input | Status | Residual |
|---|----------------|--------|----------|
| **S-1** | Assumed **maximum STO demand rate** | Mode fixed as high demand; the rate itself is not supplied | **Open.** A mode classification is not a rate. No DC credit can close until a **numerical** rate is supplied; until then it is a limit of use in [D3] |
| **S-2** | **Worst-case measured `T_STO_resp`** and its tolerance corner | Declared against **100 ms** | **Open.** A **verification obligation**; declaring at the limit leaves **zero declared margin** |
| **S-3** | Post-detection handling policy and MTTR | Policy = **stop, torque off, latched** | Closed on that condition; **reopens** if annunciate-and-continue is ever permitted. Subject to `S-029` / **H-9** |
| **S-4** | **PST** consistent with the machine stopping-performance allocation | The drive declares the **longest online** group ≈ **1.01 s**; it does not fix PST | **longest online group ≤ PST** is a **condition of use** in [D3], owned by the integrator. PST shall never be derived from our own diagnostic budget |
| **S-5** | Hardware maximum channel skew `Tskew,hw,max` | `Tmismatch_max` = **1 s** fixed; skew **not established** | **Open.** `Tskew,hw,max < Tmismatch_max` is a **V&V acceptance criterion**. No analysis may reduce `Tmismatch_max` below 1 s without first establishing the skew |
| **S-6** | **Resource feasibility of the credited core** | **None taken.** The `NS-005` budget is an allocation, not a demonstration | **Open.** Per-module WCET and footprint estimate required. Shortfall response order: reduce claimed DC; raise the base period with a corresponding interval change; raise a hardware change request. **No credited diagnostic shall be dropped or thinned silently.** Entry condition of **Gate 3** |
| **S-7** | **Common-cause failure analysis** — β for IEC 61508 and the EN ISO 13849-1 Annex F checklist score | **None taken** | **Open.** Firmware-visible contributors are identified in [SC]; scoring is a hardware-side obligation. **PL e cannot be claimed until the checklist is scored.** Entry condition of **Gate 2** |
| **S-8** | **Identity and control status of [A1]** | **None taken** — no document ID, issue or date | **Open.** Both the SC 2 allocation and the PL e SRESW argument rest on [A1]; a reference without an identity is not evidence. Entry condition of **Gate 3** |
| **S-9** | **Controlled EN standards table** | Standards named in §1.3; edition and harmonised status **not confirmed** | **Open.** Before any TÜV resubmission each standard shall be confirmed by ID, title, edition/year, amendment status and official harmonised-status check. **The clause-reference column of §1.5 is part of this item.** Entry condition of **Gate 3** |
| **S-10** | **Values, owners and derivations of five safety-relevant timing parameters** used but not yet quantified | **None taken** | **Open.** Listed individually below. Entry condition of **Gate 2** |

**Breakdown of S-10.** Each is an input to a stated requirement and is currently unresolvable from this
document alone.

| Item | Parameter | Used normatively in | What is missing | Owner |
|------|-----------|---------------------|-----------------|-------|
| **S-10a** | `T_skew,obs` — observation-path skew between the demand edge and its observable evidence | The `S-011` / `DIAG-011` inequality | A value and a derivation. **This is not S-5**: S-5 covers `Tskew,hw,max`, the skew **between the two channels** — a different quantity with a different failure meaning | Hardware analysis + [D2] |
| **S-10b** | `T_sample` — observation sampling granularity | Same inequality | A value derived from the credited task period of `NS-005`, and confirmation that the **worst case**, not the nominal, is used | Firmware, on-target measurement ([D2]) |
| **S-10c** | `Tdefer,max` — maximum accumulated permit time a deferred self-test step may remain deferred | `S-022`, `DIAG-003`, `DIAG-014` req. 6 | A value. **The derivation rule of `DIAG-014` req. 2 cannot reach it**, because POST steps have no entry in the `DIAG-001` group table; a separate derivation basis is required | Firmware, with the [D1] exposure argument |
| **S-10d** | Windowed-watchdog **stated maximum detection time** | `DIAG-001` **G8**, `DIAG-012` | A value derived from the watchdog window settings and the low-speed oscillator tolerance of `S-013` | Firmware, watchdog fault-injection measurement ([D2]) |
| **S-10e** | **Dark-pulse observation windows** — settling time, sampling validity window, return-to-baseline window, diverse-phase offset between the two loops | `DIAG-008`: the validity window and the return to baseline together **are** the PASS criterion | Values and a derivation basis; only the **rules** are stated today. They are dataset entries (`S-022`) with **no value and no owner**. The test-pulse width itself is **not** part of this item — it is bounded at **≤ 1 ms** by `DIAG-009` | Firmware, worst-case-corner measurement ([D2]) |

> **Consequence while S-10 is open.** `T_verify,demand` = 150 ms and the G5 bound of 160 ms are
> **provisional**: they were chosen to satisfy the inequality under assumed values of S-10a and S-10b.
> **They shall be re-derived, not merely re-checked, once those values exist**, and the G5 row of
> `DIAG-001` updated. No DC credit for G5 may be booked before then, and **no G2 coverage may be booked
> before S-10e is quantified** — a PASS criterion whose windows have no values cannot be verified by fault
> injection.

### 7.3 Hardware semantics

| # | Item | Status / what it blocks |
|---|------|--------------------------|
| **H-1** | Channel-enable / output-enable polarity | **Closed by decision.** `SYS-SC-006` is authoritative. **Residual:** the contradicting `SRS-HW-S-019` sentence shall be corrected |
| **H-2** | MCU-internal break sources | **Closed by decision** — no MCU-internal mechanism is credited; retained as an uncredited supplementary measure verified for non-interference only |
| **H-3** | Typical response figure | **Closed by decision:** `T_STO_resp,typ` = 30 ms; declared 100 ms. **Residual:** superseded 10 ms figures remain in the hardware proof-test steps and shall be corrected |
| **H-4** | The **build variant** in force and the authority the external Safety PCBA holds over the firmware outputs | **Open.** Blocks the availability argument of the additive inhibit |
| **H-5** | Confirmation that no shared element can mask **both** channel diagnostics beyond the shared feedback buffer and its rail | **Open.** Blocks the independence argument behind the two test loops |
| **H-6** | **Pin-assignment conflict** between [H2] and [S1] for the additive-inhibit outputs | **Firmware position confirmed: this document follows [S1].** **Residual:** [H2] shall be corrected or the netlist re-confirmed before the baselines are frozen together |
| **H-7** | Output-buffer part number | **Closed by decision.** The substitution argument shall be evaluated against the confirmed part's thresholds and tristate behaviour |
| **H-8** | Availability of a hardware configuration-lock register | **Closed by decision:** not used. Configuration integrity is a **software readback**, counted in the diagnostic interval |
| **H-9** | **Which element carries torque-off after a firmware detection**, and whether it can be credited — **both contexts of `S-029`** | **Open. None is credited today, in either context.** For Context 2 it shall additionally answer whether the observation can **distinguish a single-channel from a double-channel failure** and which assumption [D1] shall carry. Blocks the DU → DD booking **including G5**, the no-MTTR policy of S-3, the Cat 3 «single fault detected at or before the next demand» argument, and any [D3] statement that a detected fault removes torque. Entry condition of **Gate 1** |
| **H-10** | **Reset-domain authority over the Safety-MCU**, and the supply-rail dependency of the pull-ups and OR gates | **Open.** If a QM-side agent can hold the MCU in reset, the whole diagnostic layer can be removed silently and undetectably. Blocks the unconditional DC claim. Entry condition of **Gate 2** |
| **H-11** | **`SRS-HW-S-004` is cited with more than one meaning** — two independent shutoff measures, the 10 ms diagnostic reaction limit, and a legacy hardware path figure | **Open.** Every requirement tracing to it inherits the ambiguity, so **no such trace may be treated as verified**. Entry condition of **Gate 1** |
| **H-12** | **Electrical level corresponding to «active»** for the two channel observations | **Open.** Not covered by H-1. Carried as a dataset item with startup readback. Blocks the channel-consistency test cases of [D2] |

### 7.4 Closure gates

| Gate | Entry condition | Releases |
|------|-----------------|----------|
| **Gate 1 — allocation freeze** | **S-1** numerical demand rate supplied; **S-2** worst-case `T_STO_resp` reported and ≤ 100 ms; **H-6** corrected; **H-9** answered **for both contexts** and [D1] / [D3] reviewed against `S-029`; **H-11** resolved so every `SRS-HW-S-004` trace has one meaning | Freezing the Class A / Class B budgets and the FMEDA diagnostic input |
| **Gate 2 — diagnostic-architecture freeze** | **H-4**, **H-5** closed; the **H-3** residual figures corrected; **H-10** answered and the `FFI-006` mitigation agreed; **H-12** confirmed against [S1]; **S-7** CCF checklist scored and β established; **S-10a–S-10e** quantified with named owners, and `T_verify,demand` and the G5 bound **re-derived** from them | Assigning any DC value; fixing the per-group intervals of `DIAG-001` |
| **Gate 3 — implementation baseline / external-resubmission package** | Gates 1 and 2 closed; **[D2]** issued with the fault-injection matrix, timing-boundary tests and requirement-trace closure; **S-6** resource-feasibility evidence within budget; **S-8** [A1] identified as a controlled document; **S-9** controlled EN standards table issued | SC 2 implementation and the structural-coverage evidence of §5; a resubmission package that no longer depends on unidentified evidence |

---

*— End of Concept Design Submission —*