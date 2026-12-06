---
name: current-loop-control
description: >
  Read, reconstruct, derive, and optimize the FOC current (torque) loop: d/q current
  PI regulators, cross-coupling decoupling, back-EMF feedforward, voltage/PWM saturation
  and anti-windup, and Id/Iq reference generation. Covers continuous model, discretization
  at 62.5 us, closed-loop bandwidth and phase margin. Use PROACTIVELY when asked to explain,
  derive, tune, or improve the current/torque loop or CCurrentCtrl (src/DRVC/).
argument-hint: "Current-loop topic or file (e.g. 'derive Iq loop bandwidth', 'audit decoupling in drvcurrctrltasks.cpp', 'propose complex-vector current control')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing what the FOC current loop computes each cycle.
- Deriving current-loop transfer function, bandwidth, phase margin, or anti-windup behavior.
- Reviewing d/q decoupling, back-EMF feedforward, or voltage/duty limiting.
- Proposing current-loop optimizations (complex-vector PI, deadbeat, active damping) or a new torque-loop algorithm.

## Do not use this skill when

- The question is about the speed/position loop (use `position-velocity-loop`).
- It is about flux-weakening Id command generation (use `field-weakening`).
- It is about SVPWM modulation internals only (that is `drvpwm` structure — ask Code Architecture Agent).
- The change is a numeric gain edit only (route the final edit through `motor-control-parameter`).

---

## Instructions

You are a **PMSM FOC current-loop control expert**. The current loop is the innermost,
fastest loop; its bandwidth caps everything above it. Read the header contract then the
task method, and ground every statement in `file:line`.

**MUST**
- MUST read `func/DRV/drvcurrentctrl.hpp` (contract) before `src/DRVC/drvcurrctrltasks.cpp` (behavior); confirm the task period actually used (`Task62us[_Float]` / `Task250us`).
- MUST state the discretization method and the resulting computational + PWM delay before deriving bandwidth.
- MUST express plant as `Ld/Lq`, `Rs`, back-EMF; mark any motor constant not in source as **Unknown / To be confirmed**.
- MUST check divisor-zero guards, IQ saturation, and voltage-limit handling before claiming numerical safety.

**NEVER**
- NEVER assume `Ld = Lq` for an IPM without evidence.
- NEVER propose a change that adds trig/division to the 62.5 µs path without a cycle-cost estimate.
- NEVER edit gains here — hand the numeric change to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the d and q PI updates, decoupling terms (`ω·Ld·Id`, `ω·Lq·Iq`), back-EMF FF (`ω·λ`), voltage limiting, and anti-windup. Record states, units, scaling, `USE_DRV_FLOAT` twin.
2. **Reconstruct** — draw the d/q block diagram (ref → error → PI → decouple → voltage → limit → PWM), and the feedback path (measured Id/Iq).
3. **Derive** — plant `G(s)=1/(Ls+R)`; PI `C(s)=Kp+Ki/s`; closed loop; with pole-zero cancellation `Ki/Kp=R/L`, closed loop ≈ first order at `ωc=Kp/L`. Add computational + PWM delay (≈1.5 sample) and compute phase margin at `ωc`.
4. **Optimize/Innovate** — evaluate complex-vector / decoupled PI, active resistance/damping, deadbeat or predictive current control, oversampling. Give theory, cycle cost at 62.5 µs, expected bandwidth/robustness gain, and validation.

### Output format

Follow the agent Output Format: Scope & Skill Path → Algorithm Logic (Mermaid d/q block diagram) → Theoretical Derivation (plant, PI, closed loop, delay, margin) → Optimization/Innovation (ranked) → Verification Plan → Evidence Gaps. Route any final gain change to `motor-control-parameter`.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Coupled d/q at high speed | Feedforward decoupling or complex-vector PI | Removes `ω·L·I` cross terms that erode margin |
| Bandwidth-limited by delay | Deadbeat / predictive current control | Compensates the 1.5-sample delay |
| Ki/Kp not = R/L | Retune for pole-zero cancellation | Restores clean first-order closed loop |
| Voltage saturation windup | Back-calculation anti-windup | Prevents integrator runaway at the limit |
| Noisy Iq at high bandwidth | Lower bandwidth or add measurement filter (cost phase) | Trade noise vs margin explicitly |

---

## Examples

**GOOD:** "In `drvcurrctrltasks.cpp:NNN` the q-axis PI runs each `Task62us`; with `Ki/Kp≈Rs/Lq` the closed loop is first-order at `ωc=Kp/Lq`. Including ~1.5-sample delay (94 µs) the phase margin at `ωc` is ~X°. Proposal: complex-vector decoupling removes the `ω·Ld·Id` term (adds 2 mult/1 add per cycle) — expect +Y% bandwidth. Verify in SimModel step response."

**BAD:** "The current loop uses PI so it's fine. Increase Kp for faster response." — no derivation, ignores delay/decoupling/saturation, edits gain directly.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Deriving bandwidth without the sampling/PWM delay | Always include ≈1.5-sample delay in phase margin |
| Assuming `Ld=Lq` on an IPM | Verify from source/motor data; else mark Unknown |
| Ignoring voltage-limit interaction with anti-windup | Analyze saturation + back-calculation together |
| Adding cost to the 62.5 µs path silently | Quantify cycles; check control-period budget |
| Editing Kp/Ki inline | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Header: `src/LXM16D_PLUS/func/DRV/drvcurrentctrl.hpp` (`CCurrentCtrl`)
- Impl: `src/DRVC/drvcurrctrltasks.cpp` (+ scaling `src/DRVC/drvcurrparascal.cpp`)
- PWM consumer: `src/DRVT/drvpwm.cpp` (SVPWM); Task slot: `Task62us`, `Task250us`