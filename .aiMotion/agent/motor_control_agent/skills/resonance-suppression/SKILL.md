---
name: resonance-suppression
description: >
  Read, reconstruct, derive, and optimize high-frequency mechanical resonance suppression:
  the adaptive notch filter and the FFT-based peak detection/tracking that finds the
  resonant mode and places/updates the notch. Covers the two-mass resonance model, notch
  transfer function (center freq, depth, width), phase cost, and adaptation stability.
  Use PROACTIVELY when asked about resonance, adaptive notch, FFT peak tracking, or
  CAdaptiveNotchFilt / rfft_portable (src/DRVT/).
argument-hint: "Resonance topic or file (e.g. 'derive notch phase cost', 'audit FFT peak tracking in drvAdaptiveNotchFilt.cpp', 'propose dual-notch adaptation')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing how a high-frequency resonance is detected and notched.
- Deriving the notch transfer function, its phase penalty at loop crossover, and adaptation dynamics.
- Reviewing FFT peak detection, mode tracking, and notch update stability.
- Proposing suppression optimizations (multi-mode notch, biquad adaptive notch, peak-filter) or a new scheme.

## Do not use this skill when

- The oscillation is mid-frequency anti-resonance (use `mid-freq-vibration`).
- It is low-speed/reversal (friction) behavior (use `friction-compensation`).
- It is a general command/feedforward filter (use `feedforward-filter`).
- The change is a numeric notch-parameter edit only (route through `motor-control-parameter`).

---

## Instructions

You are a **mechanical-resonance suppression expert**. High-frequency resonance comes from
the two-mass (motor–load–coupling) system; a notch removes the peak but spends phase margin
near crossover. Read `drvAdaptiveNotchFilt.cpp` and the RFFT peak logic; always report the
notch's phase cost and the adaptation's stability.

**MUST**
- MUST state the two-mass resonance/anti-resonance model and where the detected mode sits relative to loop crossover.
- MUST give the notch discrete transfer function (center ω0, depth, Q/width) and its phase at crossover.
- MUST describe how the FFT (`rfft_portable.cpp`) detects the peak and how the notch center adapts (update law, rate limits, hysteresis).
- MUST verify adaptation stability: no notch chasing noise, no limit cycle between detection and suppression.

**NEVER**
- NEVER place a notch near crossover without reporting the margin lost.
- NEVER let the adaptive center update without rate limiting / validity gating.
- NEVER edit notch center/depth/width inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate FFT sampling (`Task125us`), peak detection, notch coefficient computation, and the adaptation/gating logic; record notch structure, update rate, and where the notch sits in the loop.
2. **Reconstruct** — signal path: feedback/torque signal → FFT → peak → notch coeff update → notch in loop.
3. **Derive** — two-mass plant peak; notch `H(z)` magnitude/phase; net phase margin after notch; adaptation convergence and stability (settling of center estimate, robustness to noise).
4. **Optimize/Innovate** — evaluate multi-mode/parallel notches, biquad adaptive notch with LMS center tracking, peak-filter (inverse notch) vs notch, resonance-ratio-aware placement. Give theory, cost, benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (FFT→notch path) → Derivation (two-mass mode, notch H(z), phase cost, adaptation stability) → Optimization/Innovation → Verification (FFT before/after, margin) → Gaps.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Single sharp HF mode | Narrow (high-Q) notch at ω0 | Removes peak, minimal phase cost |
| Two+ modes | Parallel multi-notch | Each mode targeted independently |
| Mode drifts with load | Adaptive center via FFT/LMS + rate limit | Tracks without chasing noise |
| Notch near crossover | Widen band / lower loop BW | Recover phase margin |
| Anti-resonance dip (not peak) | Peak filter / see `mid-freq-vibration` | Notch is wrong tool for a dip |

---

## Examples

**GOOD:** "`rfft_portable.cpp` (via Rtu `Task125us`) samples torque; `drvAdaptiveNotchFilt.cpp:NNN` places a notch at the detected peak (~800 Hz) with Q≈N. At `ωcc` it costs ~8° margin — acceptable since 800 Hz ≫ crossover. Adaptation is rate-limited and gated on peak SNR. Proposal: add a second parallel notch for the 1.4 kHz mode; verify the FFT residual and current-loop margin."

**BAD:** "Add a notch to stop the vibration." — no mode identification, no phase cost, no adaptation stability, unspecified frequency.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Notch near crossover kills margin | Report/limit phase cost; widen or lower BW |
| Adaptive center chases noise | Rate-limit + SNR gate the update |
| Single notch for multiple modes | Use parallel notches |
| Using a notch for an anti-resonance dip | Use peak filter / `mid-freq-vibration` |
| Inline notch-parameter edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Notch: `src/DRVT/drvAdaptiveNotchFilt.cpp` (`CAdaptiveNotchFilt`)
- FFT: `src/DRVT/rfft_portable.cpp` via `CRtu` (`src/DRVT/drvRtu.cpp`), Task `Task125us`