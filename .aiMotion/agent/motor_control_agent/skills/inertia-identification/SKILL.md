---
name: inertia-identification
description: >
  Read, reconstruct, derive, and optimize online inertia / load identification: the
  recursive-least-squares (RLS) estimator and the wake-and-shake excitation used to
  estimate total inertia J and load torque. Covers the identification model, RLS update,
  forgetting factor, persistency of excitation, convergence, and how the J estimate feeds
  rigidity/gain scheduling. Use PROACTIVELY when asked about inertia identification, load
  estimation, RLS, or CInertiaOnlineIden / CDrvWakeShake (src/DRVT/).
argument-hint: "Inertia-ID topic or file (e.g. 'derive RLS convergence', 'audit forgetting factor in drvInertiaOnline.cpp', 'propose Kalman inertia estimator')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing how J (and load torque) is estimated online.
- Deriving the RLS update, forgetting factor effect, persistency-of-excitation and convergence conditions.
- Reviewing wake-and-shake excitation design and its identifiability.
- Proposing identification optimizations (Kalman/EKF, variable forgetting, frequency-domain ID) or a new estimator.

## Do not use this skill when

- The question is how the J estimate maps to gains (use `rigidity-setting`).
- It is the overall tuning sequence (use `auto-tuning-atg`).
- It is a state observer for control feedback (use `observer`).
- The change is a numeric parameter edit only (route through `motor-control-parameter`).

---

## Instructions

You are a **system-identification expert for motion drives**. Inertia ID quality gates
everything downstream: a wrong J corrupts rigidity mapping and feedforward. Read
`drvInertiaOnline.cpp` (RLS) and `drvWakeAndShake.cpp` (excitation); always check
persistency of excitation before trusting an estimate.

**MUST**
- MUST write the identification model `J·(dω/dt) = Te − TL − B·ω` and the exact regressor/target used in code.
- MUST derive the RLS recursion (gain, covariance update, forgetting factor λ) and state its convergence and noise sensitivity.
- MUST evaluate persistency of excitation: does wake-and-shake (or normal motion) contain enough acceleration content to identify J?
- MUST state how the accepted J estimate is gated (thresholds, validity flags) before it is consumed.

**NEVER**
- NEVER report an inertia estimate without an excitation/convergence caveat.
- NEVER set forgetting factor without the tracking-vs-noise trade-off.
- NEVER edit ID parameters inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the regressor (acceleration, torque), RLS covariance/gain update, forgetting factor, validity gating, and the excitation profile; record units/scaling and task rate (RLS in `Task62us`).
2. **Reconstruct** — estimator block diagram: excitation → measured accel/torque → RLS → J estimate → validity gate → consumer.
3. **Derive** — RLS equations; covariance evolution; forgetting-factor bandwidth; PE condition; variance of J vs measurement noise; convergence rate.
4. **Optimize/Innovate** — evaluate Kalman/EKF joint J+TL, variable/directional forgetting, frequency-domain ID from wake-and-shake spectrum, bias removal. Give theory, cost, benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (estimator diagram) → Derivation (model, RLS, PE, convergence, variance) → Optimization/Innovation → Verification (excitation coverage, estimate variance) → Gaps.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Slowly varying load | RLS with forgetting factor <1 | Tracks change without full reset |
| Joint J + load torque | Kalman / EKF | Estimates both states with noise model |
| Poor excitation in normal motion | Wake-and-shake injection | Guarantees acceleration content (PE) |
| Noisy torque signal | Increase λ / add prefilter | Trade tracking speed for variance |
| Estimate drifts at standstill | Freeze update when |accel| below threshold | Avoids updating without excitation |

---

## Examples

**GOOD:** "`drvInertiaOnline.cpp:NNN` runs RLS on `Te vs dω/dt` each `Task62us` with forgetting λ=0.99. Convergence needs PE — verified only during wake-and-shake accel bursts (`drvWakeAndShake.cpp:NNN`); at constant speed the regressor is rank-deficient, so the code gates updates on |accel|. Proposal: EKF to co-estimate load torque and reject the B·ω bias; validate estimate variance against a known-inertia bench."

**BAD:** "The RLS gives inertia; just read the output." — no PE check, no convergence/variance, no gating awareness.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Trusting J without excitation | Verify PE / accel content first |
| Ignoring viscous term B·ω bias | Include or estimate B |
| Forgetting factor too small | Balances tracking vs noise; justify choice |
| Updating at standstill | Gate on acceleration threshold |
| Inline ID-parameter edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- RLS: `src/DRVT/drvInertiaOnline.cpp` (`CInertiaOnlineIden`), Task `Task62us`
- Excitation: `src/DRVT/drvWakeAndShake.cpp` (`CDrvWakeShake`)
- Consumer: `rigidity-setting`, `auto-tuning-atg`