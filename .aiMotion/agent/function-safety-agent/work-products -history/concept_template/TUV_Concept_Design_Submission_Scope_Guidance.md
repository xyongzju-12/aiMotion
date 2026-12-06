# TÜV Concept Design Submission Scope Guidance

## Purpose

This guidance defines the submission scope for the next external TÜV review of the LXM18H STO firmware SRS and SC at the **concept design stage**.

The submission shall focus on whether the safety function boundary, architecture, diagnostic concept, assumptions, timing policy, safety allocation, and evidence plan are coherent and reviewable. It shall not be presented as a detailed-design, implementation, FMEDA-complete, or V&V-complete package.

---

## 1. Submission Phase Definition

The current submission phase is **concept design review**.

At this phase, TÜV should be asked to review:

- whether the independent STO Safety-MCU concept is clearly described;
- whether torque removal remains hardware-borne and firmware is not treated as an actuation channel;
- whether the firmware diagnostic role is bounded to diagnostic coverage, fault latching, reporting, and blocking unsafe re-enable;
- whether the SRS and SC are internally consistent and traceable at concept level;
- whether assumptions, open items, and evidence gates are explicit enough for the next lifecycle phase.

At this phase, TÜV should **not** be asked to approve final SIL 3 / PL e achievement, final PFH/PFHd, final DC/SFF/PTC, final CCF score, or completed validation results.

---

## 2. Documents In Scope for This Submission

The concept submission package should contain the following controlled or draft-controlled documents:

| Item | Submit? | Purpose in concept review |
|------|---------|---------------------------|
| Firmware SRS `LXM18H_STO_SRS_FW_V2.0_Draft.md` | Yes | Defines firmware safety requirements, boundary, diagnostic requirements, timing classes, and open evidence gates |
| Firmware SC `LXM18H_STO_SC_FW_V2.0_Draft.md` | Yes | Explains implementation concept, architecture, diagnostic mechanisms, timing diagrams, failure-response concept, and traceability |
| Round-1 response / guidance summary | Optional, if requested | Shows how previous TÜV comments were considered |
| Controlled standards table | Yes, if available; otherwise submit as an open concept action | Shows EN standard route, editions, amendment status, and role in the safety argument |
| Hardware SRS / SC references | Reference only | Provide context for hardware-borne STO path and allocated firmware diagnostics |
| External assessment basis for SC 2 `[A1]` | Yes, if available; otherwise keep as explicit open item | Supports the diagnostic firmware systematic-capability allocation |

The submitted package should clearly mark the SRS and SC as **concept design draft / not frozen** unless all concept-stage gates below are closed.

---

## 3. Concept Design Content That Must Be Clear

### 3.1 Safety Function Boundary

The SRS and SC shall clearly state:

- STO demand source and safe state;
- hardware torque-removal path;
- Safety-MCU diagnostic boundary;
- RZ/T2M as QM / non-safety for STO credit;
- Wave-2 / external Safety-PCBA interfaces as out of the credited Wave-1 STO boundary unless separately justified;
- no firmware contribution to `T_STO_resp`.

The core boundary statement should remain:

> Torque removal is hardware-borne. Firmware is credited only for diagnostic coverage and blocking unsafe re-enable, to the extent later supported by FMEDA and V&V evidence.

### 3.2 Architecture and Allocation

The concept design shall describe:

- dual-channel hardware STO architecture;
- `1oo2, HFT = 1, Type B` architecture notation;
- no active `1oo2D` claim unless later evidence justifies it;
- Safety-MCU role as diagnostic observer, not series actuation element;
- systematic capability allocation for diagnostic firmware as SC 2, with `[A1]` evidence pending or attached;
- PL e / Cat 3 route and ISO 13849 SRESW / CCF evidence still pending.

### 3.3 Diagnostic Concept

The concept submission shall explain, at concept level:

- which hardware fault models each diagnostic targets;
- diagnostic trigger: POST, runtime, demand-time, or proof test;
- diagnostic interval or group interval;
- confirmation / timeout / mismatch rule;
- reaction: latch, report, block re-enable, and only where credited, safe-state request;
- evidence owner: FMEDA, fault-injection test, timing measurement, or safety manual.

The SC should provide the implementation explanation and timing diagrams. The SRS should remain functional and should not become a detailed pin-sequence or register-level design.

### 3.4 Timing Policy

The concept package shall explicitly separate:

| Timing class | Meaning | Concept-stage statement |
|--------------|---------|-------------------------|
| Class A | STO safety-function response time `T_STO_resp` | Hardware-only, declared 100 ms, worst-case measurement pending |
| Class B | Diagnostic detection and internal reaction | Per diagnostic group, longest online group currently about 1.01 s |
| Class C | Non-interference timing | Test pulse width, unavailable windows, deferred diagnostics, skew constraints |

The package shall not use one global `DTI + Treact,fw` figure as the declared diagnostic time. It shall state that the machine integrator receives the **longest online detection-and-reaction group** as the relevant condition of use, and that PST is not derived from the drive's own diagnostic budget.

### 3.5 Concept-Level Open Items and Gates

The concept submission shall include open items and closure gates. These are not a weakness if they are clearly scoped; they are the correct way to avoid unsupported certification claims.

The following items are concept-review relevant and should be visible in the submitted SRS/SC:

| Item | Concept-stage expectation |
|------|---------------------------|
| H-9 detection-to-torque-off carrier | Must be explicitly open or resolved before any claim that a firmware-detected fault removes torque |
| H-10 reset-domain authority | Must be explicitly open or resolved before unconditional firmware DC is claimed |
| H-11 `SRS-HW-S-004` ambiguity | Must be resolved before trace closure / allocation freeze |
| S-7 CCF / beta / ISO 13849 Annex F | May remain open at concept stage, but must block PL e claim closure |
| S-8 `[A1]` identity | May remain open at concept stage, but must block SC 2 evidence closure |
| S-9 EN standards table | Should be completed before external resubmission if TÜV expects the package to cite EN route formally |

---

## 4. Content That Is Out of Scope for Concept Submission

The following items are **not required to be completed** for a concept design submission, but their ownership and expected future evidence shall be identified.

| Item | Concept-stage handling |
|------|------------------------|
| Detailed firmware design | Do not submit full module design, register configuration, scheduler implementation, source code, or compiler/linker outputs unless TÜV explicitly requests them |
| Detailed hardware design changes | Reference schematic/netlist facts needed for concept decisions; do not attempt to close full layout, derating, or manufacturing evidence in the firmware concept package |
| FMEDA calculation `[D1]` | Not required as completed evidence at concept stage; expected as next-phase evidence for PFH, DC, SFF, PTC, beta assumptions and group intervals |
| Firmware V&V plan `[D2]` | Not required as a complete plan at concept stage; expected later for fault injection, timing, reset-domain, diagnostic starvation, and trace-closure tests |
| Software safety manual `[D3]` | Not required as complete manual at concept stage; concept shall define conditions of use and statements that must appear there |
| Final tool qualification package | Not required unless the concept claims a certified tool/library; otherwise state no certified-library claim is made |
| Final proof-test procedure and PTC result | Not required as completed evidence; state PTC as target and assign proof-test coverage evidence to [D1]/[D3] |
| Final SIL 3 / PL e claim | Must not be claimed at concept stage; only targets and evidence route may be stated |

---

## 5. How to Phrase Evidence Gaps in the Submitted Documents

Use explicit lifecycle wording:

- **Target:** a value required by the safety allocation but not yet proven.
- **Assumption / condition of use:** a value or condition that must be carried into the safety manual or integrator responsibility.
- **Evidence owner:** the document or activity that will later substantiate the claim.
- **Gate:** the lifecycle point before which the claim may not be used as achieved evidence.

Recommended wording examples:

- "This document asserts no achieved DC, SFF, PFH, PTC, SIL or PL value. These values are outputs of [D1] and [D2]."
- "PTC ≥ 99 % is a target inherited from the hardware SRS, not an achieved proof-test-coverage claim in this SRS/SC."
- "The firmware-detected-fault reaction is credited for revelation, latching and blocking re-enable only, unless H-9 nominates and substantiates a credited torque-off carrier."
- "The reset-domain independence argument remains open until H-10 is closed by schematic/netlist analysis and fault injection."

Avoid wording such as:

- "SIL 3 achieved";
- "PL e achieved";
- "DC ≥ 90 % achieved";
- "PTC ≥ 99 % achieved";
- "firmware removes torque after detection";
- "Treact,fw is torque-off time";
- "FMEDA will confirm" without identifying the current assumption and possible fallback.

---

## 6. Concept Submission Acceptance Criteria

Before sending the concept package to TÜV, the team should verify that:

- the SRS and SC state the same safety boundary;
- the SC S-4 front-matter row and §9 S-4 both use longest online detection-and-reaction group wording;
- all PTC text says target / evidence pending, not achieved coverage;
- H-9, H-10 and H-11 are visible as concept blockers, not hidden details;
- [D1], [D2] and [D3] are referenced as future evidence, not as completed evidence;
- no final SIL / PL / PFH / DC / SFF / PTC value is asserted as achieved;
- the EN standards route is either verified in S-9 or explicitly submitted as an open item;
- the SRS remains requirement-level and the SC contains the implementation concept explanation;
- the package has internal review approval for concept submission, even if not design-freeze approval.

---

## 7. Recommended Cover Note to TÜV

The external submission should include a short cover note similar to the following:

> This submission is limited to the firmware SRS and SC concept design for the independent STO Safety-MCU diagnostic concept. It is intended for TÜV review of the safety boundary, architecture, diagnostic concept, timing classification, assumptions and evidence plan. Detailed firmware design, final FMEDA, final V&V plan, safety manual, proof-test procedure and final quantitative SIL / PL evidence are not part of this submission phase and are identified as subsequent lifecycle outputs. The submitted documents therefore state targets, conditions of use, evidence owners and closure gates rather than achieved certification claims.

---

## 8. Practical Package Structure

Use the following structure for the concept submission package:

1. Cover note defining concept-review scope.
2. Firmware SRS V2.0 draft.
3. Firmware SC V2.0 draft.
4. Summary of responses to previous TÜV comments, if requested.
5. Controlled reference list / EN standards table, if available.
6. List of open items and next-phase evidence deliverables.

Do not include large detailed-design or test artifacts unless they are needed to answer a specific concept question. If such artifacts are included, label them as **supporting reference only** and do not let them change the declared submission phase.

---

## 9. Key Message for This Submission

The concept package should communicate one disciplined message:

> The concept is ready for review of the safety architecture and requirement allocation, but not for final safety integrity closure. Missing FMEDA, detailed design and V&V evidence are intentionally identified as next-phase deliverables and are gated so that no unsupported SIL 3 / PL e claim is made at concept stage.

*-- End of Guidance --*