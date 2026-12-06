---
name: friction-compensation
description: >
  Read, reconstruct, derive, and optimize friction compensation: Coulomb + viscous +
  Stribeck friction feedforward, low-speed crawl and stiction handling, velocity-reversal
  torque spikes, and optional dither. Covers the friction model, the compensation torque
  injection, and stability/chattering at zero-speed crossing. Use PROACTIVELY when asked
  about friction compensation, low-speed tracking, reversal spikes, stiction, Coulomb/
  viscous/Stribeck, or the friction term on the speed/current path.
argument-hint: "Friction topic or file (e.g. 'derive Stribeck compensation', 'audit reversal handling in drvspdctrltasks.cpp', 'propose LuGre observer-based friction comp')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing how friction torque is estimated and compensated.
- Deriving the friction model (Coulomb/viscous/Stribeck/LuGre) and the feedforward torque.
- Reviewing low-speed tracking, stiction, and velocity-reversal spike behavior.
- Proposing friction-comp optimizations (LuGre dynamic model, adaptive friction, observer-based) or a new scheme.

## Do not use this skill when

- The oscillation is a mechanical resonance (use `resonance-suppression` / `mid-freq-vibration`).
- It is the speed-loop regulator law itself (use `position-velocity-loop`).
- It is inertia/load identification (use `inertia-identification`).
- The change is a numeric coefficient edit only (route through `motor-control-parameter`).

---

## Instructions

You are a **friction-modeling and compensation expert**. Friction is a velocity-dependent
disturbance; compensation is feedforward torque that cancels it. The hard part is the
zero-speed crossing (sign discontinuity → chattering) and stiction at standstill. Read the
friction term on the speed/current path and check the reversal logic.

**MUST**
- MUST write the friction model used: Coulomb `Fc·sign(ω)`, viscous `B·ω`, Stribeck term, and any dynamic (LuGre) state.
- MUST analyze the zero-speed crossing: how sign(ω) is handled, deadband/smoothing to avoid chattering.
- MUST state where compensation torque is injected (speed-loop output / current reference) and its scaling/units.
- MUST verify the compensation cannot itself drive a limit cycle at standstill.

**NEVER**
- NEVER apply `Fc·sign(ω)` with a hard discontinuity at ω=0 without a smoothing/deadband analysis.
- NEVER over-compensate (compensation > actual friction) — it causes self-motion/hunting.
- NEVER edit friction coefficients inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the friction terms (Coulomb/viscous/Stribeck), the sign/velocity logic near zero, injection point, and any adaptation; record units/scaling and task rate.
2. **Reconstruct** — block diagram: velocity (measured/estimated) → friction model → comp torque → injected into loop.
3. **Derive** — friction torque vs velocity curve; residual tracking error with/without comp; zero-crossing behavior; stability at standstill (no limit cycle); sensitivity to coefficient error.
4. **Optimize/Innovate** — evaluate LuGre dynamic model (captures presliding/stiction), adaptive friction estimation, disturbance-observer-based comp, dither for stiction. Give theory, cost, benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (friction model + injection) → Derivation (friction curve, error reduction, zero-crossing stability) → Optimization/Innovation → Verification (low-speed tracking, reversal spike) → Gaps.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Static Coulomb+viscous dominant | Static feedforward `Fc·sign(ω)+B·ω` (smoothed) | Simple, effective for most cases |
| Presliding / stiction at standstill | LuGre dynamic model | Captures microdisplacement + stiction |
| Friction varies (temp/wear) | Adaptive friction estimation | Tracks slow parameter change |
| Reversal torque spike | Smoothed sign + feedforward alignment | Removes discontinuity kick |
| Stiction breakaway | Small dither | Linearizes around zero |

---

## Examples

**GOOD:** "`drvspdctrltasks.cpp:NNN` adds `Fc·sign(ω̂)+B·ω̂` to the torque reference each `Task62us`, using a ±ω deadband so the sign term is smoothed through zero (avoids chattering). At 1 rpm, comp cuts following error ~X. Proposal: replace static Coulomb with a LuGre model to handle stiction breakaway; verify low-speed reversal spike and standstill limit-cycle-free behavior in SimModel."

**BAD:** "Add sign(speed)*constant to cancel friction." — hard discontinuity at zero → chattering; no stiction, no over-compensation check.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Hard sign() at ω=0 | Deadband / smooth transition |
| Over-compensation | Keep comp ≤ estimated friction; check hunting |
| Ignoring stiction | LuGre/presliding model or dither |
| Using raw noisy velocity sign | Use estimated velocity (`observer`) |
| Inline coefficient edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Friction terms on: `src/DRVP/drvspdctrltasks.cpp` (`CSpeedCtrl`) / `src/DRVC/drvcurrctrltasks.cpp`
- Velocity source: `observer` (`src/DRVT/drvobserver.cpp`); Task `Task62us`