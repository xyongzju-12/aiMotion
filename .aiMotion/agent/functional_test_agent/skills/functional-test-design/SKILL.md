---
name: functional-test-design
description: >
  Turn a frozen L2/L3/EVAL contract into a traceable, risk-based functional test
  plan: feature points, white-box and black-box cases, boundary/equivalence/state
  coverage, mandatory flags, traceability matrix and pass criteria. Use before any
  harness is written; the plan must be frozen by the test lead/SA.
argument-hint: "feature or EVAL id, target SHA, in/out of scope, known risks"
user-invocable: true
---

## Use this skill when

- Starting functional verification of a feature and no frozen test plan exists.
- A contract changed and the test set must be re-derived.
- A defect suggests a missing risk class or boundary case.

## Do not use this skill when

- The plan is already frozen and execution is requested (use the execution rules).
- The task is code review or unit-test style review (use `code-review-agent`).
- The contract is missing; route to SA first.

---

## Instructions

1. **Restate the contract.** Inputs, outputs, units, ranges, error behavior, call
   sites. Mark anything ambiguous as `SPEC-GAP`.
2. **List risks.** Boundary, overflow, signed/unsigned, bit width, state,
   re-entrancy, configuration combinations, timing, fault injection.
3. **Derive feature points.** One row per observable behavior, not per function.
4. **Design cases.** For every feature point, at least one white-box and one
   black-box case; add boundary, equivalence, state and error-path cases.
5. **Assign IDs and trace.** `feature point → case → code path → expected → evidence`.
6. **Mark mandatory.** Mandatory = required for PASS; optional = regression or
   exploratory.
7. **Define pass criteria.** Default: all mandatory pass, no unexplained failure,
   unit coverage threshold, mutation sensitivity, reproducible evidence.
8. **Request freeze.** Submit to SA/test lead; do not self-freeze.

## Output template

```json
{
  "feature": "encoder-resolution power-of-two",
  "eval_id": "EVAL-ENC-002",
  "sha": "<full-sha>",
  "environment": {"level": "sil", "toolchain": "IAR 10.10.2 / CSpyBat"},
  "contract": {
    "inputs": ["Uint32 x"],
    "outputs": ["k for x=2^k", "-1 otherwise"],
    "error_behavior": ["0 -> -1", "invalid config -> caller must reject"],
    "call_sites": ["POS_FdbCal.c:191", "ENC_Absolute.c:914"]
  },
  "risks": ["bit 31", "non-power config", "mixed bits"],
  "cases": [
    {"id": "BB-01-zero", "type": "black-box", "level": "sil", "input": "0",
     "expected": "-1", "trace": "FP-01", "mandatory": true}
  ],
  "pass_criteria": ["all mandatory pass", "unit coverage 100%", "mutation fails"]
}
```

## Quality checks

- Every branch has a named case.
- Every risk has a detecting case.
- No case depends on implementation details for its oracle (black-box).
- No "expected: works" or "input: valid value" — make it exact.
- The plan fits the fast tier (< 2 min) or is explicitly tagged slower.
