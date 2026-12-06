# STO SIL3 / PL e Firmware Concept — Independent Safety Assessment (Consolidated)

> Assessor role: Independent Servo Functional Safety Assessor, `safety-assessor` skill.
> Date: 2026-07-28.
> Assessment target: `sto-sil3-firmware-concept-design.md` (STM32C031 `IC24` STO diagnostic firmware, DC layer).
> Reference baseline (not assessed): `sto-sil3-system-concept-design.html` / `.md`.
> Standards frame: IEC 61508-1/-2/-3, IEC 61800-5-2 (STO), EN ISO 13849-1 (PL e / Cat 3).
> Nature: **Read-only independent assessment.** This document does **not** approve or certify
> SIL 3, PL e, Category 3, any DC/SFF/PFH value, tool qualification, or design freeze. It records
> findings, evidence gaps, and closure obligations.
> Provenance: Consolidates this assessor's independent findings with a second reviewer's opinion;
> where the second reviewer is adopted, the wording is conditioned to keep assessment independence.

---

## 1. Assessment Summary

| Item | Statement |
|---|---|
| **Target** | Firmware concept design for `IC24` (`STM32C031K4U6`) as the STO diagnostic-coverage (DC) layer of a hardware 1oo2 / HFT = 1 STO. |
| **Documents reviewed** | `sto-sil3-firmware-concept-design.md` (assessed); `sto-sil3-system-concept-design.md`/`.html` (baseline reference only). |
| **Claimed target** | Firmware = DC only, **SC 2**; hardware-borne actuation; peer MCU/UART non-safety. Parent STO target SIL 3 / PL e, Cat 3. |
| **Safety boundary as understood** | Torque removal is pure-hardware (`STO*_EN` → `IC10/IC11` OE1). Firmware provides DC + restart interlock + additive inhibit only; it must never override/bypass/delay a valid hardware STO demand. |
| **Overall opinion** | **Positive with conditions** — acceptable as a *preliminary concept / review baseline*, **not** ready for safety-integrity allocation freeze, external assessment, or detailed implementation baseline. |
| **Top risk (one sentence)** | Until the OR/OE fail-safe truth table, the SC-2 integrity allocation, the internal-watchdog stuck-pass coverage, and the quantitative PST/timing budget are closed, the core claim "firmware is DC-only and cannot affect the STO safe state" is **stated but not yet demonstrably proven**. |

**Convergence of the two reviews.** Both this assessor and the second reviewer independently converge
on the same four architecture-level blockers: (1) SC-2 allocation is asserted, not substantiated;
(2) "additive-inhibit only" is unproven while OR/OE polarity is open; (3) dual-watchdog stuck-pass
coverage is over-stated; (4) no numeric timing/DC budget exists. This convergence raises confidence
that these four are genuine release blockers rather than stylistic preferences.

---

## 2. Critical Boundary Checks

| Check | Status | Evidence | Assessor comment |
|---|---|---|---|
| Wave 1 scope is explicit | **Pass** | §0 H1, §1 | Firmware realization of parent SBD block is clearly scoped. |
| Pure-hardware STO boundary is consistent | **Unclear** | §1, §5.1 (`STM_EN_*`), OQ-F2/OQ-F6 | Boundary claim depends on unconfirmed OR/OE fail-safe direction and polarity. |
| IEC 61508-3 applicability is justified | **Pass (conditional)** | §1, §12 | SC-2 *route* is stated; the *quantitative/independence justification* for one-level reduction is missing. |
| Firmware diagnostics are not improperly credited | **Unclear** | §1 honesty clause, §15 | Correct in intent; depends on OR/OE confirmation + FMEDA. |
| Wave 2 / peer MCU cannot influence Wave 1 STO | **Unclear** | §2, §11 | Logically isolated (display/log only); hardware isolation/DFA evidence not yet supplied. |
| SIL3 / PL e quantitative claims are evidence-backed | **Unclear** | §7, §12 | No numeric PST/DTI/DC asserted (correct for concept stage), but this blocks any effectiveness claim. |
| Cross-document consistency with baseline | **Fail** | Firmware SC 2 / no-heartbeat vs baseline SC 3 / heartbeat-credited | Interface-level contradiction must be reconciled to a single authority. |

---

## 3. Findings by Severity

### Critical

```text
[Critical] FSA-FW-001 - "Additive-inhibit only" is unproven while OR/OE fail-safe direction is open
Affected work product: firmware concept §1 (additive-safe outputs), §5.1 (STM_EN_*), FW-SR-02, FW-SR-10, OQ-F2, OQ-F6
Evidence: 74LVC1G32 OR fail-safe direction, OE active level, and polarity are marked TBC / configuration items; OQ-F2 and OQ-F6 remain open.
Assessment: If any OE/OR direction is opposite to the assumption, STM_EN_* / PWM_PERMISSION can drift from "additive inhibit" toward "operation release/override", which directly attacks the DC-only boundary.
Reframing adopted from second reviewer: FW-SR-02 should not be phrased as "firmware shall never command a state that could enable torque" (normal running legitimately requires permission outputs to leave the safe state). The verifiable proposition is: no firmware-controlled output, for any commanded state or credible MCU output failure, shall override, mask, or delay a valid hardware STO demand.
Impact: Undermines the central safety argument (firmware not in torque-removal path); blocks IEC 61508 / ISO 13849 architecture claim.
Recommendation: (a) Complete a full OR/OE truth table over demand/no-demand × MCU power/reset/uninitialized × GPIO high/low/Hi-Z/analog × OR input open/short-hi/short-lo × OR output stuck × OE1/OE2 states × power-sequencing skew; (b) confirm by fault injection; (c) rewrite FW-SR-02 to the override/mask/delay proposition and add "a single firmware or MCU failure shall not prevent either hardware STO channel from reaching its safe state"; (d) freeze FW-SR-02/05/10 only after closure.
Owner suggestion: Control HW / Firmware / FMEDA
Status: Open (Release blocker)
```

```text
[Critical] FSA-FW-002 - No quantitative PST / diagnostic-interval / reaction-time / DC allocation exists
Affected work product: firmware concept §7, FW-SR-08, OQ-F7; baseline §8
Evidence: DTI + Treact <= PST is stated but PST/PTI and all Tdiag_*/Tsettle_*/Treact are undefined (system inputs, blocked by OQ-F7). A 1 ms scheduler, debounce, and watchdog windows are already fixed while PST is not.
Assessment: Without a numeric budget, no diagnostic can be shown to converge within process safety time, and no DC value can be assigned. The design order is inverted (implementation parameters fixed before PST allocation).
Impact: Blocks all SIL3 / PL e quantitative closure and V&V pass criteria.
Recommendation: (1) System hazard analysis fixes PST; (2) allocate PST across sensing / SW diagnostic / output reaction / HW propagation / power-stage turn-off; (3) derive task period, IRQ priority, debounce, watchdog window from the budget (not before it); (4) measure worst case; (5) add margins for LSI/PCLK deviation, temperature, voltage, ISR preemption, device spread. Treat "1 ms tick" as a candidate until OQ-F7 closes.
Owner suggestion: System / FSM / Firmware / V&V
Status: Open (Release blocker)
```

```text
[Critical] FSA-FW-003 - SC-2 integrity allocation is asserted, not substantiated
Affected work product: firmware concept §1 (Firmware SC = SC 2), §12
Evidence: The rationale is "diagnostic function => one level below the SIL of the hardware safety function => SC 2". No integrity-allocation/independence analysis is provided; IC24 diagnoses both channels with shared CPU/Flash/RAM/clock/supply.
Assessment: "Diagnostic" is not automatically "non-safety" and does not automatically permit a one-level reduction. If FMEDA shows the credited DC is necessary to meet SIL 3 PFH/SFF/DCavg/Category constraints, the firmware is safety-related software and its required capability must come from a formal allocation, not from a generic "one level below" statement. A one-level reduction typically requires demonstrated independence of diagnostic from diagnosed function, diagnostic failure not causing loss of the safety function, timely detection of diagnostic failure by an independent means, and an explicit standard-clause basis.
Impact: Could invalidate the software-lifecycle rigour baseline; late escalation SC 2 -> SC 3 would cause rework.
Recommendation: Restate as "Provisional target: SC 2, subject to confirmation by system safety-integrity allocation, independence analysis, FMEDA and assessor agreement; if the reduction conditions cannot be demonstrated, develop to SIL 3 systematic-capability expectations." Add mandatory deliverable SA-01 (Firmware integrity allocation report) answering: (1) does hardware STO meet target PFH/SFF/architecture without firmware DC credit? (2) how much does firmware DC contribute to the SIL 3 numbers? (3) residual integrity if firmware fails wholesale? (4) why is SC 2 sufficient? (5) which standard clause and applicability conditions? (6) assessor acceptance? Reserve software-lifecycle activities at the stricter level until closed.
Owner suggestion: FSM / System / Firmware safety / FMEDA
Status: Open (Release blocker)
```

### Major

```text
[Major] FSA-FW-004 - Dual-watchdog stuck-pass coverage is over-stated (internal, not independent)
Affected work product: firmware concept §10, §15, FV-6; baseline §5.3/§6
Evidence: The concept states the internal dual watchdog is the sole liveness mechanism and that "a dynamic time-correlated test cannot be reproduced by a corrupted CPU/RAM/ROM/clock, so a stuck MCU fails its own pass criteria."
Assessment: IWDG + WWDG share one die, parts of the reset/supply domain, the same CPU software configuration, the same refresh logic, the same startup code, and the same safe-output path — internal diversity, not an independent diagnostic channel. WWDG on a peripheral/system clock may stop when that clock stops (only IWDG/LSI is then clock-independent), so the two cannot be simply summed under a main-clock-stop fault. Multiple stuck-pass modes can keep refreshing correctly while diagnostics have failed (PASS flag stuck; branch skipped; wrong read address; GPIO configured as output and reading back its own drive; corrupted compare mask; stimulus and check corrupted the same way; wrong task refreshing; state machine stuck in a "healthy" loop). If the same CPU generates stimulus, samples response, judges pass, and refreshes the watchdog, it is a self-checking loop whose DC over CPU control-flow/registers/decoding/systematic errors cannot be assumed from a block diagram.
Impact: Over-crediting internal watchdog coverage would overstate MCU-fault DC and reaction-time confidence.
Recommendation: (a) Delete the absolute claim "dynamic test cannot be reproduced by corrupted software"; (b) adopt evidence-driven conditional refresh: each diagnostic module emits an independent, time-bounded completion token (sequence + inverted copy + time info); refresh only if all required tokens are fresh this cycle; the refresh function must not accept a plain boolean; A/B loops use independent state/counters/result storage; late/early/duplicate/out-of-order must not refresh; the WWDG early-warning ISR must not "rescue-refresh"; refresh is inhibited/controlled in fault and init states; (c) prove each skip/repeat/freeze/wrong-branch class stops refresh by fault injection; (d) claim only a fault-injection-substantiated coverage, not "stuck-pass solved". If substantiated internal coverage is insufficient, add an internal diverse measure (OQ-F5).
Owner suggestion: Firmware safety / FMEDA
Status: Open (Release blocker for the stuck-pass argument)
```

```text
[Major] FSA-FW-005 - Cross-document inconsistency with system baseline (SC level and heartbeat credit)
Affected work product: firmware concept §1/§11 vs baseline §5.1/§5.3/§8
Evidence: Firmware concept sets SC 2 and "peer heartbeat not credited"; baseline still states IEC 61508-3 SC 3 and credits peer-MCU heartbeat in the reaction chain.
Assessment: The contradiction forks FMEDA inputs, coverage targets, and safety-manual integration obligations. Contradictions must be resolved, not silently reconciled.
Impact: Would be flagged at external review as inconsistent boundary/credit definition.
Recommendation: Raise a single "boundary & credit unification" change note; publish one authoritative position (SC level; heartbeat status) and propagate to system / firmware / V&V work products.
Owner suggestion: FSM / System / Firmware / Safety case owner
Status: Open
```

```text
[Major] FSA-FW-006 - Local-actuator (TIM1_BKIN) credit decision unresolved; self-diagnostic scope depends on it
Affected work product: firmware concept §9 (deferred OQ-F1), §17 OQ-F1
Evidence: OQ-F1 leaves "credit BKIN timer-break as local actuator vs monitor-only" open; if credited, the full IEC 61508-2 self-test set and RM0490 polarity apply.
Assessment: This is an architecture fork that should not remain open past concept freeze. Also, "parity/hard-fault -> timer break is a deterministic safe path" should not be stated as established until register configuration, the electrical output path, and fault-injection evidence exist.
Impact: Affects the SW-SRS set, verification matrix, and tool/coverage targets.
Recommendation: Decide the BKIN credit before FMEDA; downgrade the "deterministic safe path" wording to "candidate deterministic path, pending RM0490 config + fault-injection evidence".
Owner suggestion: Firmware safety / FMEDA / FSM
Status: Open
```

```text
[Major] FSA-FW-007 - 16 KB Flash constraint threatens realizability of the credited diagnostic set
Affected work product: firmware concept §14, OQ-F4
Evidence: Flash is flagged "Tight" (16 KB vs previously assumed 32 KB) and kept as OQ-F4.
Assessment: If diagnostics are later trimmed to fit, DC availability may be weakened after requirements are committed.
Impact: Risk of "requirements committed, implementation shrunk".
Recommendation: Establish a minimum-viable image budget and linker-map baseline now; bind each FW-SR to its code-space cost; keep the MCU STO-diagnostic only; include a full release-build map, unused-region and out-of-bounds checks in V&V.
Owner suggestion: Firmware / Architecture
Status: Open
```

```text
[Major] FSA-FW-008 - "Internal dual watchdog alone meets liveness/DC" lacks quantitative substantiation
Affected work product: firmware concept §10, OQ-F5
Evidence: The concept concedes this needs FMEDA substantiation, else an internal diverse measure must be added.
Assessment: A reasonable strategy, but the evidence does not yet exist.
Impact: Affects MCU-fault DC and reaction-time credibility.
Recommendation: Provide a traceable fault-mode coverage table and residual-failure-rate estimate; define the trigger point for adding the internal diverse measure.
Owner suggestion: FMEDA / Firmware
Status: Open
```

### Minor

```text
[Minor] FSA-FW-009 - "FFI not applicable" is stated too absolutely
Affected work product: firmware concept §4
Evidence: The design still contains credited diagnostic core, non-safety UART reporting, application-policy, and HAL/LL layers.
Assessment: Even without an MPU / hosted application, non-credited reporting/logging/NVM/error handling must be shown not to block the safety task, extend WCET, corrupt shared RAM, seize safety timers/DMA, disturb the watchdog strategy under load, alter the state machine via unvalidated commands, or cause stack/resource exhaustion.
Recommendation: Reword to "hardware-enforced mixed-criticality partitioning is not required (no unrelated application hosted); nevertheless, interference from non-credited reporting/logging/maintenance with credited diagnostic execution shall be controlled and verified through static allocation, bounded execution time, memory ownership, interrupt-priority rules, and resource analysis."
Owner suggestion: Firmware / Architecture
Status: Open
```

```text
[Minor] FSA-FW-010 - NVM fault logging must not be a synchronous action in the fault path
Affected work product: firmware concept §8 (log code+timestamp+context to NVM)
Evidence: Fault reaction logs to NVM per repo constitution §4.
Assessment: Must avoid Flash writes during supply collapse, erase in the fault ISR, blocking the safe reaction, endurance exhaustion under repeated faults, and mid-write brown-out corruption; NVM driver growth also pressures the 16 KB budget.
Recommendation: Reach the safe state first (HW/register output); stage fault context in retention/fixed RAM; persist only after supply is stable and the latched-safe state is entered; use pre-erased log slots + CRC + sequence + wear budget; an NVM write failure must not affect fault latch or safe state.
Owner suggestion: Firmware
Status: Open
```

```text
[Minor] FSA-FW-011 - CRC / configuration-integrity design is incomplete
Affected work product: firmware concept §9 (CRC), FW-SR-10/FW-SR-12
Evidence: "Runtime Flash-signature integrity" and "pin/polarity/OE as configuration items" are stated without a full integrity design.
Assessment: A runtime Flash signature alone is insufficient: golden-CRC storage/protection against common-mode tampering, coverage (boot/config/vector table/const tables vs application only), startup-vs-sliced checking, the self-modification window, and manufacturing signature generation are undefined. CRC does not cover systematic software error. Also, "not hard-coded" should mean "centrally managed and traceable", not "runtime-changeable": prefer a single controlled static board configuration, compile-time generated, read-only const, versioned + CRC, bound to the PCB assembly variant, with a startup board-ID/config consistency check and an auto-generated pin/polarity truth-table test.
Recommendation: Add a configuration-integrity requirement (version, CRC, legal-domain check, startup board-ID match, downgrade-to-safe on mismatch) and a CRC scope/placement/period design.
Owner suggestion: Firmware / Configuration management
Status: Open
```

```text
[Minor] FSA-FW-012 - Uniform 1 ms debounce is not appropriate for all input classes
Affected work product: firmware concept §5.1 (STO enable readback "1 ms sample + debounce")
Evidence: STO enable readback is described as 1 ms sample + debounce.
Assessment: Safety-demand inputs, diagnostic feedback, test pulses, supply-fault edges, mechanical-contact inputs, and logic-device outputs need different time-qualification. Generic debounce on pure-logic signals may delay detection, miss narrow pulses, mask oscillating faults, or collide with the test-pulse window.
Recommendation: Define a per-input time-qualification policy instead of a shared debounce.
Owner suggestion: Firmware
Status: Open
```

### Observations

```text
[Observation] FSA-FW-013 - State-machine responsibilities need sharpening
Affected work product: firmware concept §6 (READY vs DRIVE_RUNNING; STO_ACTIVE -> READY; DIAGNOSTIC_FAULT exit)
Evidence: READY PWM permission is "Drive-state gated"; DRIVE_RUNNING is "Enabled"; STO_ACTIVE -> READY is "controlled re-enable + diagnostics pass".
Assessment: Ambiguous: who requests READY -> DRIVE_RUNNING, from where (peer MCU / RZ-T2M / independent hardwire), and how loss/stuck/duplicate requests are handled; whether the safety MCU actively authorizes running or only provides safe_ok. STO_ACTIVE -> READY needs the two-channel recovery timing, whether manual reset is required, reset-edge-after-recovery, held-high invalidity, and separation of fault-reset from STO-restart.
Recommendation: Give the safety-MCU output an explicit semantic (SAFETY_INHIBIT default-active, or STO_DIAG_OK meaning diagnostic status only, not drive enable). Add the principle: "clearing the diagnostic latch shall not itself produce an operation permission; after reset, safe init and startup tests must re-run."
Owner suggestion: Firmware / System
Status: Open
```

```text
[Observation] FSA-FW-014 - V&V plan should front-load combined-fault, control-flow, timing-boundary, and resource tests
Affected work product: firmware concept §13 (FV-1..FV-12)
Evidence: FV-1..FV-12 are mostly single-point / single-dimension functional cases.
Assessment: For Category 3 / SIL 3, external review typically expects: (A) output fault matrix (stuck-high/low/Hi-Z/reverse-config/wrong-pull/mode-overwrite/AF-misconfig/MCU-off-with-periph-powered/power-sequencing), with pass criterion "hardware STO demand still drives both channels to safe within PST"; (B) control-flow fault injection (skip module, replay old PASS, reorder, run A not B, stuck pass flag, frozen timestamp, counter rollback, abnormal watchdog-refresh call, stuck WWDG ISR, long global-IRQ-off, main loop running but ADC/GPIO data stale); (C) timing-boundary tests (response just before/after window, correct-then-stuck, baseline not restored, cross-channel crosstalk, test-pulse observed by the other channel, ADC dither near threshold, LSI min/max, high/low temp and low voltage); (D) resource/robustness (worst stack, nested IRQ, UART flood, STO during NVM write, supply fault during Flash check, log-full, release-build map analysis, linker unused/out-of-bounds, reset-cause register test). Also verify test pulses cannot momentarily release STO or produce torque in DRIVE_RUNNING.
Recommendation: Add test groups A-D and the test-pulse-safety case.
Owner suggestion: V&V / Firmware / Hardware
Status: Open
```

---

## 4. Traceability and Evidence-Gap Matrix

| Safety claim | Expected evidence | Available evidence | Gap | Priority |
|---|---|---|---|---|
| Firmware is additive-inhibit only; cannot override STO | OR/OE truth table, MCU output-state enumeration, power/fail-mode tests, single-fault analysis, fault injection | Concept statement + OQ | OQ-F2 / OQ-F6 open | Critical |
| DTI + Treact <= PST | PST/PTI, parameter budget, worst-case path measurement | Formula + ownership only | No numbers, no margin | Critical |
| Firmware SC = SC 2 | Integrity-allocation report, independence analysis, standard-clause basis, assessor acceptance | Generic "one level below" statement | Formal allocation missing | Critical |
| Internal dual watchdog meets liveness/DC; stuck-pass covered | Fault-mode coverage, residual-failure-rate, conditional-refresh + fault-injection evidence | Principle-level description; over-strong claim | Quantitative + injection evidence missing | Major |
| SC-2 lifecycle executable | Toolchain evidence, coverage strategy, requirement-to-test trace | Obligation list | Not unified with baseline | Major |
| 16 KB carries all credited functions | Map file, module budget, optimization baseline | "Tight" note | No engineering closure | Major |
| Timer-break is a deterministic safe path | RM0490 register config, output-path verification, fault injection | Datasheet feature only | Config + injection evidence missing | Major |
| parity/hard-fault -> safe | Same as above | Datasheet Table 4 feature | Not yet demonstrated | Major |

---

## 5. Dependent-Failure / CCF Questions

1. Can a single OR-gate or OE2-path fault make both channels simultaneously "releasable"? (OQ-F2)
2. Are the two diagnostic loops sufficiently independent in timing, scheduling, and resources to avoid synchronized undetected common-mode failure?
3. Do the digital (`_DET`) and range (`_DET2`) supply monitors share a single fragile element that makes the diversity illusory?
4. Under simultaneous main-clock fault + RAM disturbance + task overload, does the watchdog strategy still meet PST?
5. Do IWDG and WWDG share reset/supply-domain or refresh-logic elements that defeat their claimed diversity under a common-cause event?
6. Can configuration update or version mismatch deterministically downgrade to the safe state?
7. Can a firmware output failure combined with a power-sequencing skew (MCU powered, STO supply absent, or reverse) hold a channel releasable?

---

## 6. V&V Readiness Review

- **Ready** for detailed V&V *planning*: the state machine, fault reaction, and FV-1..FV-12 seed set are coherent.
- **Not ready** for external assessment or design-integrity freeze.
- **Primary blockers**: OR/OE polarity confirmation (Gate 0); quantitative PST/timing budget (Gate 1); SC-2 allocation basis (Gate 1); stuck-pass / watchdog coverage substantiation (Gate 2).
- **Test-plan strengthening required**: add output-fault matrix, control-flow fault injection, timing-boundary tests, resource/robustness tests, and an explicit test-pulse-safety case in DRIVE_RUNNING (§3 FSA-FW-014).

---

## 7. Gated Closure Plan for Open Questions

The open questions should be closed in gate order, not in parallel.

| Gate | Purpose | Items | Rationale |
|---|---|---|---|
| **Gate 0** | Freeze hardware semantics | OQ-F2 (OR/OE full truth table); OQ-F6 (polarity, pin, reset default); OQ-F3 (buffer feedback real circuit); confirm test pulse cannot momentarily release STO or produce torque | Firmware requirements cannot stabilize until hardware semantics are fixed |
| **Gate 1** | System safety allocation | OQ-F7 (PST, PTI, mission profile); PL e route for Category/MTTFd/DCavg/CCF; residual PFH if firmware fails; decide whether SC 2 is acceptable (SA-01) | Sets the quantitative and integrity basis |
| **Gate 2** | MCU & diagnostic architecture | OQ-F5 (stuck-pass quantitative coverage); OQ-F1 (timer-break safety credit); CPU/Flash/RAM/clock/I/O diagnostic allocation; conditional-refresh + fault-injection strategy | Substantiates DC and reaction time |
| **Gate 3** | Implementation feasibility | OQ-F4 (16 KB budget); WCET/stack/RAM; toolchain & library strategy; structural-coverage capability | Confirms the credited set is realizable |

---

## 8. Recommended Core Safety Argument (Claim–Argument–Evidence)

The future safety case should be built on these claims, not on "we used two watchdogs, CRC, and parity".

- **Claim 1 — A firmware fault cannot prevent hardware STO.** Evidence: schematic truth table; MCU output-state enumeration; power/fail-mode tests; single-fault analysis; OE1/OE2 logic verification; fault injection.
- **Claim 2 — Credited diagnostics detect target DU faults within the required time.** Evidence: FMEDA fault-to-diagnostic mapping; diagnostic interval; worst-case reaction time; fault-injection coverage; test window; residual undetected-failure rate.
- **Claim 3 — A diagnostic-firmware fault does not produce an unacceptable false PASS.** Evidence: program-flow monitoring design; conditional watchdog refresh; RAM/Flash/clock diagnostics; control-flow fault injection; software design verification; systematic-capability and tool evidence.
- **Claim 4 — No reset, communication fault, or configuration error causes unintended restart.** Evidence: reset-state measurement; boot timing; reset/restart state machine; configuration CRC and board-ID; UART malformed-command tests; STO-recovery and manual-reset tests.

---

## 9. Recommended Next Actions

1. **Must close before external assessment (Release Blockers):** SC allocation basis (SA-01); OR/OE/additive-inhibit truth table (OQ-F2/OQ-F6); quantitative PST timing budget (OQ-F7); stuck-pass / watchdog coverage argument (OQ-F5); test-pulse safety in DRIVE_RUNNING; hardware polarity and power-up default states.
2. **Must close before design/FMEDA freeze:** BKIN credit decision (OQ-F1); 16 KB resource baseline and function lock (OQ-F4); unify system/firmware SC and heartbeat position (FSA-FW-005).
3. **Should close before validation campaign:** configuration-integrity requirement; NVM-write staging; CRC scope design; per-input time-qualification; combined-fault / control-flow / timing-boundary / resource test groups.
4. **Track as improvement:** state-machine semantic sharpening; convert every OQ into an acceptance clause with owner and milestone.

---

## 10. Wording Changes Recommended in the Concept (not yet safe as "frozen" statements)

The following statements should not enter a frozen version as-is; condition them until evidence closes:

1. "Firmware is determined to be SC 2" → **Provisional target SC 2**, pending SA-01.
2. "Firmware output can never enable torque" → **No firmware output/failure shall override, mask, or delay a valid hardware STO demand.**
3. "IWDG + WWDG are sufficient to solve stuck-pass" → **Internal diverse monitoring; coverage to be substantiated by fault injection.**
4. "Dynamic tests cannot be reproduced by corrupted CPU/RAM/ROM" → **Delete the absolute claim; keep only a fault-injection-substantiated coverage.**
5. "FFI entirely not applicable" → **Hardware partitioning not required; interference control still required and verified.**
6. "parity/hard-fault → timer break is a deterministic safe path" → **candidate deterministic path**, pending RM0490 config + electrical-path + fault-injection evidence.
7. Any definitive SIL 3 / PL e feasibility judgement before PST, DC allocation, and OR/OE truth table close.

---

## 11. Assessment Status

> **Status: Conditionally accepted as a preliminary firmware concept, with major architecture findings open.
> Not approved for safety-integrity allocation freeze or detailed implementation baseline.**
>
> **Release blockers:** SC allocation basis · OR/OE/additive-inhibit truth table · PST & quantitative
> timing budget · stuck-pass / watchdog coverage argument · test-pulse safety in DRIVE_RUNNING ·
> hardware polarity and power-up default states.

---

## 12. What Was Adopted From the Second Reviewer

| Second-reviewer point | Assessor disposition |
|---|---|
| "First affirm, then challenge" structure; four core blockers | **Adopted** — same four blockers independently confirmed (§1). |
| Diagnostic credit must be evidence-backed, not mechanism-named | **Adopted** (§3, §8). |
| Full OR/OE state enumeration | **Adopted as Gate-0 blocker** (FSA-FW-001). |
| Gate 0–3 sequencing of open questions | **Adopted** (§7). |
| Watchdog circular-diagnosis / token-based conditional refresh | **Adopted** (FSA-FW-004). |
| NVM staged-write strategy | **Adopted** (FSA-FW-010). |
| CRC integrity-design incompleteness | **Adopted** (FSA-FW-011). |
| Per-input time-qualification vs uniform 1 ms debounce | **Adopted** (FSA-FW-012). |
| SA-01 firmware integrity allocation report | **Adopted** (FSA-FW-003). |
| Rewrite of FW-SR-02 to "override/mask/delay" proposition | **Adopted** (FSA-FW-001). |
| Calling some claims "clearly over-strong / self-contradictory" | **Adopted with softened wording** — reframed as "stated but not yet demonstrably proven / condition the wording", to keep assessment independence and avoid over-definitive verdicts at concept stage. |
| Forcing an SC 2 vs SC 3 either/or now | **Not adopted as a verdict** — kept as a provisional target with an upgrade path (SA-01), rather than a final ruling at concept stage. |
```