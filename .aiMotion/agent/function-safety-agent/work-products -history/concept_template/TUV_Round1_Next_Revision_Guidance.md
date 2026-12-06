# TÜV Review Comments — Round 1 (LOP 2026-06-24)

## General Guidance for the Next Firmware SRS / SC Revision

**Scope:** next revision of the LXM18H STO firmware SRS and SC after the Round-1 TÜV review.
**Input basis:** LOP items B1-B15 for the firmware SRS and D1 for the firmware SC.
**Purpose:** capture general drafting and design rules for the next concept update, not a detailed history of the previous architecture.

---

## 1. Architecture Baseline

The implementation approach is confirmed as an **independent STO Safety MCU**. The SC shall be updated accordingly and internally reviewed before resubmission.

The documents shall state the architecture in positive terms:

- The independent STO Safety MCU implements the firmware diagnostics.
- Torque removal is performed by the hardware STO path.
- Firmware is credited for diagnostics, fault reaction, latching, reporting and blocking unsafe re-enable only to the extent supported by the safety analysis.
- The QM controller interface shall be described as non-safety unless a separate safety communication argument is provided.
- Architecture-specific claims from a superseded concept shall not be carried forward as active requirements.

---

## 2. Software Description

The software description shall be updated to focus on **diagnostic functions, fault reaction and diagnostic coverage**, without over-emphasizing the certification level.

Use this style:

- Describe what each software diagnostic detects.
- State when and how often the diagnostic runs.
- State the confirmed fault reaction.
- State what is latched, reported and blocked.
- State where the diagnostic coverage evidence comes from.

Avoid this style:

- Presenting the software as a certification label first.
- Using SIL / PL wording as a substitute for explaining the function.
- Claiming diagnostic coverage without FMEDA, standard-table or verification evidence.

---

## 3. SRS Abstraction Level

The new concept design shall avoid unnecessary circuit-level signal detail in the SRS. Where signal names are unavoidable, they shall be clearly defined in a signal dictionary or referenced detailed-design document.

SRS rules:

- Write requirements at the functional level first.
- Use physical signal names only when they are required for testability, safety allocation or interface control.
- Do not put waveform details, pin maps or detailed diagnostic sequences in the SRS unless they are true requirements or limits of use.
- Keep implementation details in the SC, detailed design or verification plan, with trace links from the SRS.
- Define every unavoidable signal name by function, direction, polarity or active state, owner and source document.

---

## 4. SC Content Expected by TÜV

The SC shall provide the implementation explanation that the SRS should not overload.

The SC update shall include:

- A functional block diagram for the independent STO Safety MCU concept.
- A clear boundary between the hardware STO path, Safety MCU diagnostics and non-safety controller interface.
- Diagnostic timing diagrams for optocoupler diagnostics, buffer diagnostics and dual-channel consistency diagnostics.
- Operating scenarios when STO is inactive, active, transitioning, and held active for a long time.
- Explanation of unavailable diagnostic windows, deferred tests and the corresponding fault reaction.
- Reliability block diagram and common-cause-failure discussion.
- References to toolchain, library, FMEDA, timing and verification evidence where claims depend on them.

Each diagnostic timing diagram shall show, as applicable:

- diagnostic period;
- high and low pulse width;
- feedback observation window;
- input filtering or qualification time;
- expected response in each operating scenario;
- timeout or mismatch criterion;
- confirmed fault reaction and reaction latency.

---

## 5. Standards and Certification Route

Use EN standards in the new concept design where the EC-Type Examination route requires EN standards.

Rules:

- Verify the latest applicable EN versions against official sources before release.
- Use the product and machinery standards as the primary certification route.
- Use EN IEC 61508 as supporting state-of-the-art where needed for systematic capability and software lifecycle arguments.
- Do not cite an edition, amendment or harmonised status that has not been checked.
- Maintain a controlled reference table with document ID, title, edition/year and role in the safety argument.

---

## 6. Timing Rules

Timing values shall be reviewed consistently across the SRS, SC, FMEDA and verification plan.

Rules:

- Separate STO safety-function response time from diagnostic fault-reaction time.
- Do not use a chip-internal or firmware-internal latency as a torque-off time.
- State diagnostic timing per diagnostic group where one global value would hide the worst case.
- Show the relation between diagnostic interval, confirmation time, reaction time and process safety time.
- Align PTI consistently to the value required by the system/hardware SRS.
- Treat all numerical timing values as unconfirmed until supported by calculation, measurement or controlled source data.

---

## 7. Safety Metrics Rules

Safety metrics shall be evidence-driven and shall not be asserted directly by the SRS.

Rules:

- SFF shall be derived from the applicable architecture table and FMEDA, not asserted without evidence.
- PFH allocation shall be suitable for integrators and shall remain a target until FMEDA confirms it.
- Beta / CCF shall not be defined in the SRS; it belongs in the SC and safety analysis after implementation measures are selected.
- Diagnostic coverage shall be quoted from FMEDA, standard tables or verified fault-injection evidence.
- The architecture term shall match the credited behavior; do not add a diagnostic suffix unless the diagnostic path can independently achieve the claimed safety effect.

---

## 8. Evidence Rules

No certificate-based or coverage-based claim shall be made without the corresponding evidence.

Required evidence categories:

| Topic | Evidence expectation |
|-------|----------------------|
| Toolchain | Certificate, safety manual, version record, conditions-of-use compliance or tool qualification report |
| Library | Certificate, safety manual and integration constraints if a certified library is claimed |
| Diagnostic coverage | FMEDA, standard-table rationale or fault-injection evidence |
| Timing values | On-target measurement, calculation or controlled hardware analysis |
| Standards | Official EN/OJEU or CEN/CENELEC source check |
| Software lifecycle | Process evidence, coding standard, static analysis, tests and traceability |

If no certified library is used, state that no certified-library claim is made.

---

## 9. Requirement Pattern for Diagnostics

Each diagnostic requirement should contain enough information to be testable without becoming a detailed-design chapter.

| Field | Required content |
|-------|------------------|
| Purpose | Fault model addressed |
| Trigger | POST, runtime, demand-time or proof-test |
| Interval | Diagnostic period or group interval |
| Confirmation | Sample count, mismatch rule, timeout or qualification window |
| Reaction | Latch, report, block re-enable, safe-state request if credited |
| Evidence | FMEDA, test case, timing measurement or analysis artifact |

---

## 10. Pre-Submission Checklist

Before resubmission, check that:

- The independent STO Safety MCU architecture is stated consistently.
- The software is described by diagnostics, fault reaction and diagnostic coverage, not by certification headline.
- The SRS avoids unnecessary circuit-level detail and defines unavoidable signal names.
- The SC contains diagnostic timing diagrams for optocoupler, buffer and dual-channel consistency diagnostics.
- EN standards and editions have been verified.
- PTI is consistent across all documents.
- SFF, PFH, DC, PL and SIL claims trace to controlled analysis artifacts.
- Beta / CCF is handled outside the SRS.
- Tool and library claims have evidence or are removed.
- All time-related metrics are consistent across SRS, SC, FMEDA and verification plan.
- The SC has passed internal review before being sent back to TÜV.

---

## 11. Drafting Rules

- Keep guidance general; do not restate obsolete architecture details unless needed to explain non-applicability.
- Do not weaken a safety requirement just to close a review comment.
- Do not claim a finding is closed; the assessor decides closure.
- If evidence is missing, record the gap and gate it.
- Keep SRS requirements testable and SC explanations traceable.

*-- End of Guidance --*