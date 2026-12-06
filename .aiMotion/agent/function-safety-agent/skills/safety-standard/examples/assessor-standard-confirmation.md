# Example: Assessor Standard Confirmation

## Input

The concept document claims Wave 1 STO is pure hardware and excludes RZ/T2M firmware from the certified safety chain. A separate diagnostic section says MCU diagnostics detect STO path faults and contribute to DC >= 90%. Is IEC 61508-3 excluded?

## Output

1. Standard Question
   - Whether IEC 61508-3 can be excluded while MCU diagnostics are credited for STO diagnostic coverage.

2. Applicable Standards
   - IEC 61508-2 hardware safety integrity is relevant for STO PFH, SFF, diagnostic coverage, and architecture.
   - IEC 61508-3 becomes relevant if firmware is credited for diagnostic coverage, safe state, fault reaction, reset prevention, or safety integrity claims.
   - ISO 13849 is relevant if the same diagnostic credit supports DCavg or PL e.

3. Interpretation
   - A pure hardware STO boundary can exclude safety software only if software is not credited in the safety function or safety integrity calculations. Crediting MCU diagnostics for DC creates a software safety evidence obligation unless the credit is removed or reclassified as non-safety information.

4. Servo STO Relevance
   - The current wording is a boundary contradiction: firmware is excluded from the certified chain but appears to improve diagnostic coverage.

5. Evidence Expected
   - Boundary diagram, FMEDA diagnostic mechanism mapping, SRS statements, V&V diagnostic tests, and an explicit IEC 61508-3 applicability decision.

6. Compliance Risk
   - Critical, because the contradiction can invalidate the claimed safety boundary and SIL3 evidence strategy.

7. Assessor / Expert Action
   - Assessor: raise a finding requesting either removal of MCU diagnostic credit or inclusion of firmware lifecycle evidence.
   - Expert: revise FMEDA/SRS wording and define closure evidence.

8. Open Questions
   - Are MCU diagnostics included in PFH, SFF, DC, or fault reaction time calculations?