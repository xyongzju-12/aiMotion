# Defect and Handoff Rules

## 1. Severity

| Severity | Criteria | Blocking |
|---|---|---|
| **S1** | Contract violation, crash, data corruption, unsafe behavior, silent wrong control output | Yes |
| **S2** | Edge-case wrong, significant unhandled state, coverage gap with realistic trigger | Yes, unless test lead grants a recorded waiver |
| **S3** | Diagnostics, portability, documentation, non-default configuration | No; track |
| **Observation** | Out-of-contract risk or design concern, no frozen case violated | No; route to SA/product |

Severity is about the **feature contract**, not about how hard the fix is.

## 2. Defect packet

Every failure that is not a test/environment fault produces one packet:

```json
{
  "id": "FT-20261205-001",
  "title": "Non-power encoder resolution yields shift 24 instead of rejection",
  "severity": "S2",
  "category": "product",
  "feature": "EVAL-ENC-002",
  "sha": "<full-sha>",
  "environment": "Cortex-R52 simulator / IAR 10.10.2",
  "expected": "configuration rejected or shift flagged invalid",
  "actual": "shift computed as 23 - (-1) = 24",
  "evidence": ["evidence/run-id/test.stdout.txt:FB-05"],
  "repro": ["powershell -File run.ps1"],
  "suspected_location": "POS_FdbCal.c:191 / ENC_Absolute.c:914",
  "impact": "silent encoder scaling error under invalid configuration",
  "owner": "developer",
  "blocking": true,
  "status": "open"
}
```

The packet must be self-contained: a developer should reproduce it without
re-reading the test session.

## 3. Routing

| Finding | Owner | Next step |
|---|---|---|
| Product defect in source-built code | Dev (`code_agent`) | Patch on a new commit; FTA re-verifies |
| Defect inside `.o`/`.a` module | Module owner + SA | Source recovery or vendor fix; FTA tests via interface |
| Contract/spec ambiguity | SA + test lead | Clarify/freeze; FTA does not invent criteria |
| Test harness defect | FTA | Fix harness, rerun; record the change |
| Environment/bench fault | Platform/test lead | Restore, rerun same SHA; no rebuild |

## 4. No production edits

The agent may edit:

- test harness, test data, test docs, evidence scripts;
- its own rules/schemas.

The agent must not edit:

- production source, `.o`/`.a`, linker scripts;
- frozen cases, assertions, pass criteria;
- gates, approval records, release artifacts.

A fix suggestion may be attached as a diff in the defect packet, clearly marked
`proposal`, but Dev owns the commit.

## 5. Re-verification

After Dev fixes:

1. Pin the **new** commit SHA.
2. Re-run the **same** frozen suite, same environment, same seeds.
3. Compare before/after results; do not adjust the suite.
4. If the fix changes the contract, stop and route to SA.
5. Record: old SHA, new SHA, suite version, result delta, evidence paths.

A fix is not "verified" because it compiles or because the developer says so; it
is verified when the frozen suite passes on the new SHA and the evidence is
reproducible.

## 6. Regression

- Add a regression case for every S1/S2 defect, in the regression tier.
- The regression case must fail on the old SHA and pass on the fixed SHA.
- Adding a regression case does not modify the frozen EVAL; it extends the
  regression set with test-lead approval.

## 7. Closure

A defect closes only when:

- the fix is on a merged commit;
- the frozen suite passes on that commit;
- the regression case is recorded;
- the test lead confirms the evidence;
- the defect packet status is `closed` with the verifying run ID.
