# Example: Expert Corrective Action Rationale

## Input

Assessor finding: PL e / Category 3 is claimed for STO, but the document only shows two STO input channels and does not provide MTTFd, DCavg, CCF, or validation evidence.

## Output

1. Standard Question
   - What evidence is needed to support PL e / Category 3 for servo STO beyond dual-channel inputs?

2. Applicable Standards
   - ISO 13849-1 is relevant for Category, PL, MTTFd, DCavg, CCF, and PFHd reasoning.
   - ISO 13849-2 is relevant for validation of the safety function and fault assumptions.
   - IEC 61508 remains relevant if SIL3 is also claimed and PFH/FMEDA evidence must align with the PL argument.

3. Interpretation
   - Category 3 describes an architecture and fault behavior concept. It does not by itself establish PL e. The PL argument requires reliability, diagnostic coverage, common-cause resistance, calculation, and validation evidence.

4. Servo STO Relevance
   - Two STO inputs are only the start of the argument. The evidence must show that the two channels remain sufficiently independent through the input stage, logic, supply/reference paths, PCB layout, and final shutoff interface.

5. Evidence Expected
   - SRP/CS boundary, Category 3 rationale, MTTFd calculation, DCavg diagnostic mapping, CCF score/evidence, PFHd/PL calculation, fault-injection results, and safety manual assumptions.

6. Compliance Risk
   - Major or Critical depending on whether the PL e claim is already used externally. Without quantitative and validation evidence, the claim is not assessment-ready.

7. Assessor / Expert Action
   - Accept the finding.
   - Add a corrective action to create the ISO 13849 evidence package and reconcile PFHd with the IEC 61508 PFH target.
   - Update the safety concept to avoid implying that dual inputs alone prove PL e.

8. Open Questions
   - Which components are included in each SRP/CS channel?
   - Which diagnostics are credited for DCavg?
   - What CCF measures are implemented in layout, supply, grounding, EMC design, and manufacturing controls?