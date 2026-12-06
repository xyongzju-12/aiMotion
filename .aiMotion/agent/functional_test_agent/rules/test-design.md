# Test Design Rules

## 1. Source of truth

Design from the **contract**, not from the implementation:

1. L2: what the feature must do for the user/system.
2. L3: interfaces, ranges, units, states, timing, error behavior.
3. EVAL: frozen acceptance cases and thresholds.
4. Call sites: how the feature is actually consumed (e.g. `POS_FdbCal.c`,
   `ENC_Absolute.c` for encoder scaling).

Implementation reading is used to find *additional* risks (branches, casts,
overflow), not to redefine the contract.

## 2. Required case fields

Every case must carry:

| Field | Meaning |
|---|---|
| `id` | Stable ID, e.g. `BB-04-power-plus-1` |
| `type` | `white-box` / `black-box` / `regression` / `fault-injection` |
| `level` | `host` / `sil` / `hil` |
| `precondition` | State, config, board revision, seed |
| `input` | Exact values, not "some value" |
| `steps` | Reproducible actions |
| `expected` | Observable, checkable result |
| `trace` | Feature point / requirement / code path |
| `mandatory` | true/false |
| `evidence` | Log line, file, hash, coverage ref |

## 3. Coverage strategy

- **Boundary**: 0, 1, max, max-1, all-ones, sign bit, overflow.
- **Equivalence classes**: valid powers, non-powers, zero, invalid configuration.
- **Branch**: every `if/else`, early return, loop guard in the unit under test.
- **State**: legal and illegal transitions for stateful features.
- **Error paths**: invalid input, missing config, timeout, saturation.
- **Integration**: the caller's arithmetic on top of the unit's return value
  (e.g. `log2(a) - log2(b)`), not only the unit's isolated output.

For each branch, name the case that covers it. For each risk, name the case that
would detect it. Uncovered lines require an explicit reason.

## 4. White-box vs black-box

| | White-box | Black-box |
|---|---|---|
| Basis | Source paths, branches, data flow | Contract, interface, observable behavior |
| Oracle | Expected path/result per branch | Independent reference model or spec |
| Strength | Finds dead/untested paths | Finds wrong behavior independent of implementation |
| Risk | Over-fitting to current code | Missing internal boundary conditions |

Both are mandatory for a feature verdict; neither alone is sufficient.

## 5. Traceability matrix

Maintain a table:

`feature point → case IDs → code path → expected → result → evidence`

The report must let a reviewer go from any verdict back to the case and the raw
evidence. A case without a trace is not counted as coverage.

## 6. Freeze and change control

- The test lead/SA freezes the plan before execution.
- After freeze, adding/removing mandatory cases requires a plan change, not a
  runtime decision.
- If the implementation cannot satisfy a frozen case, that is a defect or a
  contract change — never a reason to edit the case.
- The agent may propose cases; it may not approve its own proposal as frozen.

## 7. Sizing

- **Fast tier**: pure logic, host/simulator, every commit (< 2 min).
- **Full tier**: coverage, mutation, integration, nightly.
- **Bench tier**: HIL, timing, noise, safety-adjacent, per candidate.

Mark each case with its tier so CI can select without dropping mandatory items.
