# v0.2 Design-Side Finding Responses

Date: 2026-10-08 | Role: safety-expert | Status: PROVISIONAL; human review and evidence closure pending

Original findings are retained separately in [assessor_findings_v0.1.md](assessor_findings_v0.1.md). This is a response to the same-AI assessor-role pass, not organizationally independent review or certification. All six positions are Accepted; all six finding statuses remain Open.

## FSA-STO-001 - Incomplete STO Input Contract

- Position: Accepted. Severity retained: Major. Finding status: Open.
- Evidence and rationale: original finding snapshot; frozen v0.1 sections SC 2.1, SRS 2.2/3.2/7. Missing project evidence is not replaced by standards topic guidance.
- Corrective action: Add a controlled external STO input-contract requirement and an approval gate; do not place firmware filtering in the hardware demand-response path.
- Proposed owner: System / Hardware; human assignment confirmation pending.
- Affected requirements: STO-SRS_FW-S-001, STO-SRS_FW-S-002, STO-SRS_FW-NS-002, STO-SRS_FW-S-017.
- Affected concept sections: SC 2.1, SRS 2.2/3.2/7.
- Impact: Explicit external demand interface; safety manual and V&V boundary cases. No changed electrical behavior or invented voltage/timing values.
- Change link: CHG-001 in [change_table.md](change_table.md); exact additive requirement text is in [the SRS](LXM18H_STO_SRS_FW_v0.2.md).
- Required closure evidence: Approved interface specification, requirement links and boundary/fault test procedures.
- Remaining blockers: EVD-INPUT and associated requirement blockers.
- Verification/closure plan: owner produces controlled evidence, V&V records actual results, and an authorized reviewer accepts closure. Evidence fields and reviewer acceptance are currently empty.

## FSA-STO-002 - Diagnostic Interval Feasibility Unresolved

- Position: Accepted. Severity retained: Major. Finding status: Open.
- Evidence and rationale: original finding snapshot; frozen v0.1 sections SC 4.5/4.6, SRS 4.2. Missing project evidence is not replaced by standards topic guidance.
- Corrective action: Specify a per-fault state/test/deadline matrix and inhibited-before-expiry constraint. Keep RUN injection prohibited until approved and validated; do not substitute a longer DTI.
- Proposed owner: Firmware / FMEDA / V&V; human assignment confirmation pending.
- Affected requirements: STO-SRS_FW-DIAG-001, STO-SRS_FW-DIAG-002, STO-SRS_FW-DIAG-003, STO-SRS_FW-DIAG-004, STO-SRS_FW-DIAG-005, STO-SRS_FW-DIAG-011, STO-SRS_FW-DIAG-017.
- Affected concept sections: SC 4.5/4.6, SRS 4.2.
- Impact: READY duration and state guards, scheduler/watchdog, fault accumulation, FMEDA diagnostic credit and timing V&V. No diagnostic credit gained.
- Change link: CHG-002 in [change_table.md](change_table.md); exact additive requirement text is in [the SRS](LXM18H_STO_SRS_FW_v0.2.md).
- Required closure evidence: Approved test envelope, fault-specific interval analysis, WCET and worst-case target traces.
- Remaining blockers: EVD-DTI and associated requirement blockers.
- Verification/closure plan: owner produces controlled evidence, V&V records actual results, and an authorized reviewer accepts closure. Evidence fields and reviewer acceptance are currently empty.

## FSA-STO-003 - Final Inhibition and Variant Evidence Missing

- Position: Accepted. Severity retained: Major. Finding status: Open.
- Evidence and rationale: original finding snapshot; frozen v0.1 sections SC 4.7, SRS 4.1/4.3/4.2/5. Missing project evidence is not replaced by standards topic guidance.
- Corrective action: Link the approved assembly and final-gate evidence separately to inhibition requirements; retain unknown driver, bias, mating and card-authority states as blockers.
- Proposed owner: Hardware / System / V&V; human assignment confirmation pending.
- Affected requirements: STO-SRS_FW-S-005, STO-SRS_FW-S-006, STO-SRS_FW-DIAG-016, STO-SRS_FW-FFI-005.
- Affected concept sections: SC 4.7, SRS 4.1/4.3/4.2/5.
- Impact: Final shutoff, reset, optional-card authority, FTA/DFA and drive-level V&V. No fitted variant or safe torque result inferred.
- Change link: CHG-003 in [change_table.md](change_table.md); exact additive requirement text is in [the SRS](LXM18H_STO_SRS_FW_v0.2.md).
- Required closure evidence: Released BOM, continuity records, authority truth tables and drive-level fault results.
- Remaining blockers: EVD-VARIANT, EVD-FINAL and associated requirement blockers.
- Verification/closure plan: owner produces controlled evidence, V&V records actual results, and an authorized reviewer accepts closure. Evidence fields and reviewer acceptance are currently empty.

## FSA-STO-004 - Allocation and Standards Records Outstanding

- Position: Accepted. Severity retained: Major. Finding status: Open.
- Evidence and rationale: original finding snapshot; frozen v0.1 sections SC 1.2/2.2.2, SRS 2.1. Missing project evidence is not replaced by standards topic guidance.
- Corrective action: Retain the owner-confirmed SC 2 allocation and identify missing allocation scope/restrictions, standards editions, EN adoption and software/validation tailoring records.
- Proposed owner: FSM / System; human assignment confirmation pending.
- Affected requirements: STO-SRS_FW-S-008.
- Affected concept sections: SC 1.2/2.2.2, SRS 2.1.
- Impact: Lifecycle and safety-case applicability, not a reallocation to SC 3. SIL 3 / PL e remain targets; topic guidance is not exact-clause compliance.
- Change link: CHG-004 in [change_table.md](change_table.md); exact additive requirement text is in [the SRS](LXM18H_STO_SRS_FW_v0.2.md).
- Required closure evidence: Allocation record, scope reconciliation, standards register and reviewed software/validation tailoring.
- Remaining blockers: EVD-ALLOCATION, EVD-STANDARDS and associated requirement blockers.
- Verification/closure plan: owner produces controlled evidence, V&V records actual results, and an authorized reviewer accepts closure. Evidence fields and reviewer acceptance are currently empty.

## FSA-STO-005 - Integrity and Validation Evidence Outstanding

- Position: Accepted. Severity retained: Major. Finding status: Open.
- Evidence and rationale: original finding snapshot; frozen v0.1 sections SC 3.7/6.3, SRS 6/4.2. Missing project evidence is not replaced by standards topic guidance.
- Corrective action: Separate planned verification cases from executed evidence; keep IEC DC/SFF/PFH and PL e calculations, shared-resource/fan DFA and fault/environmental validation as release gates.
- Proposed owner: FMEDA / Hardware / V&V; human assignment confirmation pending.
- Affected requirements: STO-SRS_FW-S-016, STO-SRS_FW-DIAG-005, STO-SRS_FW-DIAG-014, STO-SRS_FW-DIAG-015.
- Affected concept sections: SC 3.7/6.3, SRS 6/4.2.
- Impact: FMEDA/PFH/DC, FTA/DFA, PL evidence and safety case. No quantitative safety value or test result introduced.
- Change link: CHG-005 in [change_table.md](change_table.md); exact additive requirement text is in [the SRS](LXM18H_STO_SRS_FW_v0.2.md).
- Required closure evidence: Reviewed calculations, mission assumptions, DFA/CCF evidence and trace-linked fault/timing/environmental results.
- Remaining blockers: EVD-INTEGRITY, EVD-VALIDATION and associated requirement blockers.
- Verification/closure plan: owner produces controlled evidence, V&V records actual results, and an authorized reviewer accepts closure. Evidence fields and reviewer acceptance are currently empty.

## FSA-STO-006 - Requirement Ownership Missing

- Position: Accepted. Severity retained: Minor. Finding status: Open.
- Evidence and rationale: original finding snapshot; frozen v0.1 sections SC 6.2, All SRS records. Missing project evidence is not replaced by standards topic guidance.
- Corrective action: Assign proposed accountable owner and approval-owner roles to every requirement; require human review of ownership rather than declaring assignment approved.
- Proposed owner: FSM; human assignment confirmation pending.
- Affected requirements: STO-SRS_FW-S-001, STO-SRS_FW-S-002, STO-SRS_FW-S-003, STO-SRS_FW-S-004, STO-SRS_FW-S-005, STO-SRS_FW-S-006, STO-SRS_FW-S-007, STO-SRS_FW-S-008, STO-SRS_FW-S-009, STO-SRS_FW-S-010, STO-SRS_FW-S-011, STO-SRS_FW-S-012, STO-SRS_FW-S-013, STO-SRS_FW-S-014, STO-SRS_FW-S-015, STO-SRS_FW-S-016, STO-SRS_FW-DIAG-001, STO-SRS_FW-DIAG-002, STO-SRS_FW-DIAG-003, STO-SRS_FW-DIAG-004, STO-SRS_FW-DIAG-005, STO-SRS_FW-DIAG-006, STO-SRS_FW-DIAG-007, STO-SRS_FW-DIAG-008, STO-SRS_FW-DIAG-009, STO-SRS_FW-DIAG-010, STO-SRS_FW-DIAG-011, STO-SRS_FW-DIAG-012, STO-SRS_FW-DIAG-013, STO-SRS_FW-DIAG-014, STO-SRS_FW-DIAG-015, STO-SRS_FW-DIAG-016, STO-SRS_FW-FFI-001, STO-SRS_FW-FFI-002, STO-SRS_FW-FFI-003, STO-SRS_FW-FFI-004, STO-SRS_FW-FFI-005, STO-SRS_FW-NS-001, STO-SRS_FW-NS-002, STO-SRS_FW-NS-003, STO-SRS_FW-NS-004, STO-SRS_FW-S-017, STO-SRS_FW-DIAG-017, STO-SRS_FW-NS-005.
- Affected concept sections: SC 6.2, All SRS records.
- Impact: Lifecycle responsibility and verification ownership. Ownership fields are completed at draft level; finding closure awaits human confirmation.
- Change link: CHG-006 in [change_table.md](change_table.md); exact additive requirement text is in [the SRS](LXM18H_STO_SRS_FW_v0.2.md).
- Required closure evidence: Reviewed ownership register reflected consistently in the SRS and registry.
- Remaining blockers: EVD-OWNERS and associated requirement blockers.
- Verification/closure plan: owner produces controlled evidence, V&V records actual results, and an authorized reviewer accepts closure. Evidence fields and reviewer acceptance are currently empty.

## Residual Risks and Gate

All original hardware gaps and parameter approvals remain open. Diagnostic safety credit, fitted hardware safe-state behavior and IEC/PL integrity remain unsubstantiated. The revision is ready only for further design/assessor challenge; safety-credit baseline, implementation release and certification remain BLOCKED.
