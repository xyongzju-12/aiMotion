# STO SIL3 / PL e Firmware Concept (Rev A60) — Independent Safety Assessment Report

> Assessor role: Independent Servo Functional Safety Assessor, `safety-assessor` workflow.
> Date: 2026-08-05.
> Assessment target: [sto-sil3-firmware-concept-design-exrev.md](sto-sil3-firmware-concept-design-exrev.md).
> Scope: Independent read-only assessment of concept correctness and closure readiness.
> Standards frame: IEC 61508-1/-2/-3/-4, IEC 61800-5-2 (STO), EN ISO 13849-1/-2 (PL e/Cat 3), EN ISO 13855.
> Passes: main body = first pass (concept correctness and closure readiness); **Annex A** = second pass,
> a standards-based review of the timing-budget section and the corrective actions taken on it.
> Note: This report does **not** constitute certification approval and does not assert SIL/PL/DC/PFH achievement.

---

## 1. Assessment Summary

| Item | Statement |
|---|---|
| Target | STO diagnostic firmware concept for `IC24` (STM32C031K4U6) on the control board `TME85332_A60_01` (Rev A60). |
| Claim under review | Firmware is DC layer only; hardware STO path remains primary torque-removal path; firmware shall not override/mask/delay valid STO demand. |
| Overall opinion | **Positive with conditions**: suitable as concept baseline, not yet ready for integrity-allocation freeze or external closure without Gate 1/2 evidence. |
| Top risk | Historic timing argument and some implementation-level details were over-extended; concept must stay at principle level and keep quantitative claims bounded to confirmed hardware evidence. |
| New hardware confirmation used in this pass | `OE` effective threshold = **2 V**, `STO` hardware response modeled/simulated/calculated at **33 ms** typical; RC effective capacitance correction accepted by hardware (series effect -> **5 µF** in that branch context); system STO reaction requirement **< 100 ms**. |
| Second-pass addendum | **Annex A** records the standards-based review of the timing-budget section (findings T-01…T-11) and the corrective actions already implemented in the concept document. |

**Assessor position on timing:** adopt hardware-confirmed **33 ms** as the **design reference for STO typical hardware response**, and avoid extra firmware-side over-argument for this item in the concept document.

---

## 2. Critical Boundary Checks

| Check | Status | Evidence basis | Assessor comment |
|---|---|---|---|
| Hardware-borne STO path remains primary | Pass (conditional) | Concept boundary statement + owner/hardware confirmation | Boundary is coherent if truth-table assumptions remain valid. |
| Firmware remains additive/non-override | Pass (conditional) | FW-SR-02/13 style statements | Keep as requirement-level proposition; do not over-claim proof without injection evidence. |
| Reaction-time architecture consistency | Pass | Hardware confirmation: typical STO response 33 ms | Concept should present this as design reference; keep detailed derivation in hardware analysis artifact, not concept main body. Typical value shall not be published as the declared response time (Annex A, T-03). |
| Independent watchdog/liveness claims | Unclear | Concept wording + prior independent findings | Keep claims evidence-driven; no absolute “stuck-pass solved” wording. |
| Cross-document consistency | Needs tracking | System vs firmware docs | Maintain one authority for SC allocation and timing assumptions. |

---

## 3. Findings by Severity

### 3.1 Critical

No new critical finding is introduced in this pass beyond previously tracked architecture blockers, provided the concept document is simplified and bounded as recommended below.

### 3.2 Major (Gate 1/2 closure focused update)

> 本节为本次更新重点，聚焦你要求的“重要发现（Major — Gate 1/2 前闭环）”。

#### MAJ-01 Timing Claim Scope Control (Gate 1)
- Issue: Concept text previously mixed hardware-path timing, firmware diagnostic timing, and extensive derivation detail, increasing review friction and potential misread.
- Updated assessor recommendation:
  1. Fix concept-level reference to **hardware STO typical response = 33 ms** (hardware-confirmed).
  2. Keep statement that firmware timing is **diagnostic budget path**, not credited STO actuation path.
  3. Move/retain detailed RC derivation and sensitivity math in hardware evidence artifact, not concept mainline.
- Closure evidence:
  - Hardware confirmation note (threshold/effective C/simulation-calculation basis).
  - Traceability row from concept timing section to hardware analysis work product.
- **Closure status (second pass, Annex A):** the timing section has been restructured into three
  explicitly separated classes (Class A safety-function time / Class B diagnostic time /
  Class C non-interference constraints), and the superseded RC derivation has been withdrawn from
  the requirement text. MAJ-01 is therefore **substantially addressed at concept level**; residual
  closure still depends on the worst-case `T_STO_resp` measurement and the demand-rate assumption
  listed in Annex A.6.

#### MAJ-02 Major Section Consolidation for External Review (Gate 1)
- Issue: Internal-review traces and deep implementation details reduce external assessor readability.
- Updated assessor recommendation:
  1. Remove internal-review narrative traces from exrev publication version.
  2. Keep only concept-essential architecture, boundary, requirement intent, and closure gates.
  3. Preserve “to be confirmed” markers only where safety argument depends on unresolved evidence.
- Closure evidence:
  - Publication diff showing deletion of internal process traces.
  - Section map proving retained concept completeness.

#### MAJ-03 Evidence-Proportional Watchdog/Program-Flow Claims (Gate 2)
- Issue: Over-strong wording around watchdog/DC can be interpreted as evidence-complete.
- Updated assessor recommendation:
  1. Keep token-based conditional refresh principle.
  2. Remove absolute language; state explicitly that coverage credit is assigned only after fault-injection/V&V evidence.
  3. Keep this at concept principle level; defer measurement specifics to V&V plan.
- Closure evidence:
  - Concept wording check (no absolute stuck-pass elimination claim).
  - V&V plan reference for injection matrix.

#### MAJ-04 Boundary-Consistent Communication Statement (Gate 2)
- Issue: Communication section must remain clearly non-safety credited while still documenting robustness expectations.
- Updated assessor recommendation:
  1. Keep SPI slave/polled status-report model as non-safety.
  2. State that loss/corruption of reporting channel has no STO safety consequence.
  3. Keep runtime safety decisions local to Safety-MCU boundary.
- Closure evidence:
  - Communication section wording aligned with boundary table.
  - Requirement trace to FW-SR non-credit statements.

#### MAJ-05 Resource/Complexity Control for Concept Publication (Gate 2)
- Issue: Excessive low-level detail in concept can hide true unresolved safety decisions.
- Updated assessor recommendation:
  1. Keep concept to “what/why” of safety mechanism.
  2. Defer “how much/how exactly” (register-level, cycle-by-cycle, corner derivation) to implementation/V&V artifacts.
  3. Preserve only those numeric values necessary to define architecture assumptions (e.g., 33 ms typical hardware STO response).
- Closure evidence:
  - Concept chapter slim-down checklist completed.
  - No loss of requirement-to-architecture traceability.

### 3.3 Minor

- Ensure terminology consistency for “response time / reaction time / diagnostic time budget”.
- Keep one canonical definition table for timing symbols.
- Avoid introducing benchmark vendor values in a way that appears as compliance claim; use them as design reference only.

### 3.4 Observation

- Competitor STO timing typically appears in single-digit to tens-of-ms ranges depending on boundary definition; this is useful as benchmarking context, but acceptance remains governed by product safety requirement allocation and proven architecture.

---

## 4. Evidence Gap Matrix

| Safety claim | Expected evidence | Current state | Gap | Priority |
|---|---|---|---|---|
| Hardware STO timing reference | Hardware-confirmed threshold/model/sim or test basis | Confirmed at review: 33 ms typical | Publish concise traceability in concept | High |
| Firmware non-credit for STO actuation timing | Boundary statement + requirement trace | Present | Keep wording concise and unambiguous | High |
| Watchdog/DC contribution | Injection-based substantiation | Partial concept intent | Evidence remains in V&V/FMeda stage | High |
| External-review readability | Publication-grade concise structure | Needs update in concept doc | Remove internal traces/detail clutter | High |

---

## 5. Dependent Failure / CCF Focus Questions (carry-over)

1. Any shared element that could simultaneously mask both channel diagnostics should remain explicitly treated as CCF in concept.
2. Any assumption that transfers timing credit from hardware path to firmware path should be rejected unless formally re-allocated.
3. Build-variant assumptions affecting authority over inhibit signals must stay explicit and testable.

---

## 6. V&V Readiness View

- Ready for: concept-level external review after simplification and major-section update.
- Not yet ready for: quantitative closure of diagnostic coverage and watchdog-derived claims.
- Mandatory next evidence lane: fault injection matrix + timing boundary tests + requirement trace closure.

---

## 7. Recommended Next Actions

1. Update [sto-sil3-firmware-concept-design-exrev.md](sto-sil3-firmware-concept-design-exrev.md) as publication version:
   - remove internal-review traces,
   - retain concept-essential architecture,
   - update **Major** section per this report,
   - anchor STO typical hardware response to **33 ms**.
2. Keep detailed timing derivations and hardware calculation chain in hardware analysis work products.
3. Keep competitive STO timing as non-normative benchmark appendix/input, not as compliance evidence.

---

## 8. Residual Risks and Open Questions

- Residual risk remains if future changes attempt to re-credit firmware in STO actuation timing without reopening integrity allocation.
- Any future tightening of system reaction-time requirement must trigger boundary/timing re-validation.
- Quantitative DC/PFH/SFF claims remain out of scope until FMEDA + V&V evidence is complete.
- The confirmed **33 ms** typical hardware response leaves only about a **3×** margin against the
  **< 100 ms** system requirement; the worst-case corner is therefore a closure-critical unknown.

---

## Annex A — Memo: Standards Review of the Timing-Budget Section (second pass)

### A.1 Memo identification

| Item | Content |
|---|---|
| Date | 2026-08-05 |
| Reviewed item | `sto-sil3-firmware-concept-design-exrev.md` §7.2 *Timing budget rules and their separation* (and the requirement text it governs) |
| Reviewer role | Functional-safety **standards** expert (`safety-standard` workflow), distinct from the assessor role of the main body |
| Standards frame | IEC 61508-2 (DC/SFF, diagnostic test interval, PFH), IEC 61508-3 (SC 2 lifecycle), IEC 61508-4 (demand mode, diagnostic rate vs demand rate), IEC 61800-5-2 (STO response-time declaration), EN ISO 13849-1/-2 (PL e, Cat 3, DCavg, CCF), EN ISO 13855 (machine stopping performance) |
| Source limitation | Standard texts were **not** available to this review. Interpretation is given at **topic level**; clause numbers are deliberately not cited. Nothing here constitutes a certification statement. |
| Overall compliance risk | **Major** — the safety position is defensible, but the diagnostic budget used the wrong governing quantity and the STO response time was declared improperly. |

### A.2 Core judgement

The concept's safety position — *firmware is credited for diagnostic coverage only, acts additively
on the inhibit path, and is not part of the torque-removal path* — is **sound**, and the stated
intent to keep the two budgets apart is **correct in direction**.

Two defects nonetheless required correction:

1. The second budget was argued against the **wrong governing quantity**. `DTI + Treact ≤ PST` is a
   criterion for a diagnostic channel that **actuates** the safety function. Here the firmware
   neither actuates nor contributes to `T_STO_resp`, so the admissibility of a DC credit in an
   HFT ≥ 1 / Category 3 architecture is governed instead by *detection before the next demand* and
   *detection before a second independent fault can accumulate*.
2. The section **contradicted itself**: its prose allocated the process safety time across
   "sensing → confirmation → output reaction → **hardware propagation**", re-merging exactly the two
   budgets its own rule forbade.

### A.3 Findings

| ID | Finding | Severity | Status |
|---|---|---|---|
| **T-01** | Timing section allocated the process safety time across hardware propagation, contradicting its own separation rule | Major | Closed |
| **T-02** | `DTI + Treact ≤ PST` is not the governing criterion for this architecture; demand rate, MTTR/fault-accumulation and the PFH interval were missing | Major | Closed |
| **T-03** | `T_STO_resp` improperly declared — requirement and typical value in one cell, no worst-case maximum, no measurement boundary, no tolerance corner | Major | Closed |
| **T-04** | FW-SR-04 carried a superseded RC model contradicting the confirmed hardware figures — two incompatible RC models in one document | Major | Closed |
| **T-05** | "Test rate fast versus demand rate" was not evidenceable: no assumed demand rate, no quantitative criterion | Major | Closed |
| **T-06** | Watchdog reaction stated against the wrong reference quantity and without a number | Minor | Closed |
| **T-07** | Missing budget entries: MTTR, PTI vs mission time, power-on-to-READY window, firmware reaction bound, mismatch-time upper/lower relation | Minor | Closed |
| **T-08** | Numeric collision: diagnostic-interval upper bound equal to the STO response requirement in adjacent rows, inviting the forbidden merge | Minor | Closed |
| **T-09** | One table mixed three classes of quantity: safety-function time, diagnostic time, non-interference constraints | Minor | Closed |
| **T-10** | No EN ISO 13849 / EN ISO 13855 terminology mapping although both SIL 3 and PL e are claimed | Observation | Closed |
| **T-11** | No budget-shortfall rule stating what happens when a budget cannot be met | Minor | Closed |

### A.4 Corrective actions implemented in the concept document

The timing section was rewritten into **three deliberately separated classes**, with the explicit
rule that **no value from one class may be used to relax another class**:

| Class | Ownership | Governing criterion |
|---|---|---|
| **Class A** — safety-function timing | Hardware, credited | `T_STO_resp,max ≤ 100 ms`, measured from the `CN5` guaranteed-off threshold to the last active gate-drive edge at `CN8`; upstream allocation from machine stopping performance per EN ISO 13855 |
| **Class B** — diagnostic timing | Firmware, credited for DC only | A dangerous fault in one channel shall be revealed **before the next demand** and **before a second independent fault can accumulate**, using the **same interval** as the PFH/PFHd calculation |
| **Class C** — non-interference constraints | Firmware, no credit | Class B activity shall never disturb Class A: test pulse versus demand filter, test-validity window, A/B skew ordering, event-rate ceiling |

Supporting changes:

- **Budget-shortfall rule added** (T-11): if the Class B budget cannot be met, the **DC credit shall
  be reduced in the FMEDA** — the safety requirement shall not be relaxed; if the Class A budget
  cannot be met, a **hardware change request** shall be raised. Neither class may be closed by
  borrowing margin from the other.
- **Typical versus declared value separated** (T-03): the confirmed **33 ms** is retained as the
  typical design reference and is explicitly marked as **not** publishable as the declared STO
  response time; the declared value shall be the worst-case maximum over the specified tolerance,
  supply and temperature range.
- **Terminology table extended** (T-10): `T_STO_resp` and `MTTR` added as defined terms, and the
  process-safety-time entry mapped to the machine stopping-performance input.
- **Watchdog and diagnostic requirements re-anchored** (T-06, T-02): watchdog liveness is now stated
  as a **maximum detection time derived at the worst-case low-speed-oscillator tolerance in both
  directions**, and the diagnostic requirement now references the Class B criterion instead of the
  process safety time.
- **Numeric collision annotated** (T-08): the diagnostic-interval upper bound is now explicitly
  identified as a Class B parameter unrelated to the Class A requirement despite the identical figure.

### A.5 Decision on the withdrawn RC derivation (T-04)

The requirement text previously contained a numeric attenuation derivation based on hardware values
that have since been superseded. Recomputing that model with the **confirmed 5 µF** series
capacitance yields a time constant on the order of **≈ 94 ms**, which **cannot be reconciled with the
confirmed 33 ms typical response** under any simple threshold model.

**Decision:** the numeric derivation was **withdrawn**, not recomputed. The requirement now carries
only the structural argument — the enable network is a low-pass whose time constant is orders of
magnitude longer than the test pulse, so the excursion a test pulse can produce stays far below the
confirmed **2 V** effective level — and refers the quantitative attenuation and its tolerance
sensitivity to the hardware analysis evidence.

**Rationale:** publishing a recomputed figure that contradicts the hardware-confirmed response would
have recreated the very inconsistency this review flagged. This is consistent with MAJ-01 and MAJ-05
of the main body: the concept document states the principle, the hardware artifact carries the number.

> **Action for the hardware owner:** the discrepancy between the network time constant implied by the
> corrected component values and the confirmed 33 ms response shall be resolved and documented in the
> hardware analysis work product. Until then the concept document deliberately states no figure.

### A.6 System inputs still required (closure-blocking)

1. Assumed **maximum STO demand rate** and the mission profile — without these the DC credit cannot
   be closed, because the Class B criterion is defined relative to the demand rate.
2. **Worst-case measured `T_STO_resp`** and the tolerance corner at which it occurs.
3. Post-detection handling policy and **MTTR** — determines whether and how the fault-accumulation
   term enters the reliability model.
4. **PST / PTI** numeric values and their consistency with the mission time.
5. Hardware-side maximum **channel skew** contributed by optocoupler current-transfer-ratio and RC
   tolerance, needed to bound the mismatch-detection window from below.

### A.7 Effect on the findings of the main body

| Main-body finding | Effect of this pass |
|---|---|
| MAJ-01 Timing claim scope control | Substantially addressed; residual closure depends on A.6 items 1 and 2. |
| MAJ-02 Section consolidation | Addressed; the concept document has been slimmed to publication form and internal-argument traces removed. |
| MAJ-03 Watchdog/program-flow claims | Partially addressed: the watchdog claim is now stated as a bounded detection time; coverage credit still awaits fault-injection evidence. |
| MAJ-04 Communication statement | Unchanged; no timing credit is taken on the reporting channel. |
| MAJ-05 Complexity control | Reinforced by A.5 — the numeric derivation now lives only in the hardware artifact. |
| §3.3 Minor: terminology consistency | Addressed by the three-class separation and the extended terminology table. |