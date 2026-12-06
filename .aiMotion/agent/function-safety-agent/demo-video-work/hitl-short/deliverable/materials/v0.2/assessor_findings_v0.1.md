# Assessor Findings Snapshot: Frozen v0.1

Source: the 06 safety-assessor-role review in this conversation, 2026-10-08. This is a snapshot of that review, not a new assessment or external approval. All findings were Open. Items 002-005 are inherited evidence blockers, not newly demonstrated hardware failures. The same AI performed the earlier design and separate assessor-role pass; organizationally independent human assessment remains required.

## Major - FSA-STO-001: Incomplete STO Input Contract

- Affected: SRS 3.2, S-001/S-002 and NS-002.
- Evidence: Pin assignments are specified, but no controlled external-input specification defines demand polarity, valid electrical levels or permitted external test pulses. HW-G03 remains open.
- Corrective action: Reference an owned system-level STO input contract and derive explicit interface acceptance criteria without making hardware demand response depend on firmware.
- Closure evidence: Approved interface specification, requirement links and boundary/fault test procedures.
- Owner: System/Hardware.
- Status: Open.

## Major - FSA-STO-002: Diagnostic Interval Feasibility Unresolved

- Affected: SC 4.5-4.6, DIAG-001-005/011.
- Evidence: Active injection is restricted to inhibited operation, while fault-specific diagnostic intervals remain open. No demonstrated strategy maintains those intervals during prolonged READY operation.
- Corrective action: Define the permitted-state/test schedule and safe response when a required test cannot complete. Keep diagnostic credit pending.
- Closure evidence: Approved test envelope, fault-specific interval analysis, WCET and worst-case target traces.
- Owner: Firmware/FMEDA/V&V.
- Status: Open.

## Major - FSA-STO-003: Final Inhibition and Variant Evidence Missing

- Affected: SC 4.7, S-005/S-006, DIAG-016 and FFI-005.
- Evidence: Connector mating, fitted gate-driver choice, output bias and optional-card authority remain unresolved. GPIO commands or buffer high impedance do not establish final gate inhibition.
- Corrective action: Resolve the assembled variant and validate inhibition priority, reset defaults and powered/unpowered fault behavior.
- Closure evidence: Released BOM, continuity records, authority truth tables and drive-level fault results.
- Owner: Hardware/System/V&V.
- Status: Open.

## Major - FSA-STO-004: Allocation and Standards Records Outstanding

- Affected: S-008, SC 1.2/2.2.2.
- Evidence: The owner-confirmed SC 2 allocation is retained, but its decision record and restrictions were not supplied. Applicable IEC 61800-5-2 edition and EN adoption remain unverified.
- Corrective action: Attach controlled allocation/applicability records and complete the software evidence matrix. Do not silently substitute SC 3.
- Closure evidence: Allocation record, scope reconciliation, standards register and reviewed software/validation tailoring.
- Owner: FSM/System.
- Status: Open.

## Major - FSA-STO-005: Integrity and Validation Evidence Outstanding

- Affected: S-016, DIAG-005/014/015.
- Evidence: No completed FMEDA, quantitative SIL/PL argument, dependent-failure analysis or executed validation package was supplied. Verification-case IDs currently identify planned work only.
- Corrective action: Establish fault-specific diagnostic mappings and separate IEC hardware-integrity and PL e arguments, including shared-resource and fan-supply coupling.
- Closure evidence: Reviewed calculations, mission assumptions, DFA/CCF evidence and trace-linked fault/timing/environmental results.
- Owner: FMEDA/Hardware/V&V.
- Status: Open.

## Minor - FSA-STO-006: Requirement Ownership Missing

- Affected: Requirements registry, all 41 records.
- Evidence: Records contain sources, acceptance and verification methods, but no requirement-owner field. Parameter owners do not assign responsibility for every requirement.
- Corrective action: Assign accountable owner roles and approval responsibility.
- Closure evidence: Reviewed ownership register reflected consistently in the SRS and registry.
- Owner: FSM.
- Status: Open.

## Assessment Opinion Retained

Not ready for safety-credit baseline or release. All 13 hardware gaps and 12 parameter groups remain open. Correct the document gaps first; preserve the evidence blockers through revision. No certification conclusion or exact-clause compliance finding is made.