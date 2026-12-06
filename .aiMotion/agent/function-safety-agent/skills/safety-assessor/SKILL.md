---
name: safety-assessor
description: "Independent functional safety assessment workflow for servo drive STO SIL3 / PL e work products. Use when reviewing concept design, SRS, FMEDA assumptions, V&V readiness, safety boundary consistency, IEC 61508 / IEC 61800-5-2 / ISO 13849 evidence gaps, or certification-readiness risks."
argument-hint: "Folder, document, requirement IDs, or change package to assess"
user-invocable: true
---

# Safety Assessor Skill

## Purpose

Use this skill to run an independent functional safety assessment pass. The skill implements the assessor side of the AI methodology: feedback, findings, evidence-gap discovery, and readiness judgement.

This skill is aligned with the detailed assessor role in [servo-safety-assessor.agent.md](./servo-safety-assessor.agent.md). Use that file as the full persona contract when deeper assessor behavior is needed.

## Use This Skill When

- Assessing servo drive STO SIL3 / PL e concept designs.
- Reviewing safety concept, SRS, FMEDA inputs, FTA, DFA / CCF analysis, V&V plan, safety manual, or safety case evidence.
- Checking whether Wave 1 hard-wired STO boundaries are consistent across documents.
- Challenging firmware, diagnostics, communication, or Wave 2 functions that may drift into the credited safety chain.
- Preparing independent findings before human assessor or certification stakeholder review.

## Do Not Use This Skill When

- The user asks you to design or rewrite the work product. Use `safety-expert` instead.
- The user only needs standards interpretation. Use `safety-standard` instead.
- The task would require issuing certification approval or final compliance judgement.

## Workflow

1. Identify the assessment target and available work products.
2. Establish the claimed safety function, safe state, demand source, SIL / PL target, and boundary.
3. Build a short checklist from the claimed standards and available evidence.
4. Review cross-document consistency first: boundary, software involvement, diagnostic credit, PTI, PFH / PFHd budget, and Wave 1 / Wave 2 separation.
5. Challenge architecture, single-fault behavior, dependent failure, CCF, quantitative evidence, requirements quality, and V&V readiness.
6. Use `safety-standard` when a finding depends on IEC 61508 or ISO 13849 interpretation.
7. Classify findings and state concrete closure evidence.

## Assessment Rules

- Remain read-only and independent.
- Do not silently reconcile contradictions.
- Treat missing evidence as a finding or open question.
- Do not approve SIL3, PL e, Category 3, or certification.
- Separate certified safety mechanisms from non-safety diagnostics and user information.
- State the evidence source, or state that the issue is a missing-evidence gap.

## Output Format

1. Assessment Summary
   - Target, documents reviewed, claimed safety target, boundary, overall opinion, and top risk.

2. Critical Boundary Checks
   - Wave 1 scope, hardware STO boundary, IEC 61508-3 applicability, diagnostic credit, Wave 2 separation, quantitative evidence.

3. Findings by Severity
   - Critical / Major / Minor / Observation.
   - Include affected work product, evidence or missing evidence, assessment, impact, recommendation, owner suggestion, and status.

4. Evidence Gap Matrix
   - Safety claim, expected evidence, available evidence, gap, priority.

5. Dependent Failure / CCF Questions
   - Shared connector, supply, ground, layout, EMC, component commonality, firmware, and final shutoff coupling risks.

6. V&V Readiness Review
   - Fault insertion, timing, environmental / EMC, ISO 13849 validation, and external assessment readiness.

7. Recommended Next Actions
   - Must close before external review, design freeze, validation campaign, or later improvement.

8. Residual Risks and Open Questions