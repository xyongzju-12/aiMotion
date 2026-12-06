---
name: mid-freq-vibration
description: >
  Read, reconstruct, derive, and optimize mid-frequency vibration / anti-resonance
  suppression: the damping applied in the band between the loop bandwidth and the
  high-frequency notch region, where a two-mass anti-resonance or a lightly-damped mode
  causes sustained oscillation. Covers the model, the damping/compensator transfer
  function, and its interaction with loop margin. Use PROACTIVELY when asked about
  mid-frequency vibration, anti-resonance, low-damping oscillation, or CAntiResSup
  (src/DRVT/drvAntiResSup.cpp).
argument-hint: "Mid-freq topic or file (e.g. 'derive anti-resonance compensator', 'audit damping in drvAntiResSup.cpp', 'propose active-damping via load-acc feedback')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing mid-frequency vibration / anti-resonance damping.
- Deriving the compensator/damping transfer function and its stability contribution in the mid band.
- Distinguishing a mid-band lightly-damped mode from a high-frequency resonance peak.
- Proposing mid-frequency optimizations (active damping, resonance-ratio control, load-side feedback) or a new scheme.

## Do not use this skill when

- The mode is a high-frequency sharp resonance peak (use `resonance-suppression`).
- It is low-speed/reversal friction behavior (use `friction-compensation`).
- It is generic feedforward/filtering (use `feedforward-filter`).
- The change is a numeric parameter edit only (route through `motor-control-parameter`).

---

## Instructions

You are a **mid-frequency vibration / anti-resonance expert**. Mid-band oscillation sits
between loop bandwidth and the notch region — too low for a notch (would wreck margin), too
high for the loop to damp directly. The fix is added damping, not a deep notch. Read
`drvAntiResSup.cpp` and locate the compensator and where it injects.

**MUST**
- MUST classify the mode: mid-band lightly-damped / anti-resonance vs high-frequency peak — and justify the band boundary from the identified frequency.
- MUST give the compensator transfer function (e.g. band-pass damping injection, resonance-ratio term) and its phase in the mid band.
- MUST show it adds damping to the target mode without destabilizing the loop or eroding crossover margin.
- MUST relate the mode to the two-mass resonance ratio (resonance/anti-resonance frequency pair).

**NEVER**
- NEVER use a deep narrow notch for a mid-band mode near crossover (kills margin).
- NEVER add damping injection without checking loop stability.
- NEVER edit compensator parameters inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the anti-resonance compensator, its input (torque/speed/estimated load), injection point, and band; record structure, gain, task rate.
2. **Reconstruct** — block diagram: signal → band-pass/damping compensator → injected into loop.
3. **Derive** — two-mass resonance/anti-resonance pair; damping added at the target mode; net effect on loop poles and crossover margin.
4. **Optimize/Innovate** — evaluate active damping via load-side acceleration feedback, resonance-ratio control, disturbance-observer-based damping, tuned band-pass. Give theory, cost, benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (compensator path) → Derivation (two-mass pair, damping added, margin effect) → Optimization/Innovation → Verification (mode damping, margin) → Gaps.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Lightly-damped mid mode near crossover | Active damping (band-pass injection) | Adds damping without deep notch phase loss |
| Two-mass anti-resonance | Resonance-ratio control | Reshapes the resonant pair |
| Load-side sensor available | Load-acceleration feedback | Directly damps load oscillation |
| Mode above crossover, sharp | Hand off to `resonance-suppression` | Notch is appropriate there |
| Mode driven by low-speed reversal | Hand off to `friction-compensation` | Different root cause |

---

## Examples

**GOOD:** "`drvAntiResSup.cpp:NNN` injects a band-pass-filtered torque term at ~120 Hz — between `ωsc` (~40 Hz) and the notch band (>500 Hz). Modeled as the two-mass anti-resonance, it adds damping to that mode while shifting the loop poles left, keeping >35° margin. Proposal: replace fixed band-pass with a load-acceleration-feedback damping term (needs load estimate from `observer`); verify mode decay and margin."

**BAD:** "Put a notch at 120 Hz to stop the shaking." — 120 Hz near crossover; a notch there destroys margin. Wrong tool.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Notching a near-crossover mode | Use active damping, not a deep notch |
| No margin check on injection | Verify loop poles/margin after damping |
| Confusing mid mode with HF peak | Classify by band; route accordingly |
| Ignoring the resonance/anti-resonance pair | Model the full two-mass system |
| Inline parameter edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Impl: `src/DRVT/drvAntiResSup.cpp` (`CAntiResSup`); injects within control tasks
- Related: `resonance-suppression` (HF), `observer` (load estimate), `feedforward-filter`