---
name: position-velocity-loop
description: >
  Read, reconstruct, derive, and optimize the outer motion cascade: speed PI regulator
  (runs at 62.5 us) and position P/PI regulator (runs at 250 us), including anti-windup,
  reference shaping, gain cascade, and the bandwidth separation between position, speed,
  and current loops. Use PROACTIVELY when asked to explain, derive, tune, or improve the
  speed loop, position loop, or the CSpeedCtrl / CPositionCtrl cascade (src/DRVP/).
argument-hint: "Speed/position-loop topic or file (e.g. 'derive speed-loop bandwidth', 'why position P + speed PI', 'audit anti-windup in drvspdctrltasks.cpp')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing the speed/position cascade and its gain hierarchy.
- Deriving speed-loop or position-loop transfer function, bandwidth, or bandwidth separation ratio.
- Reviewing anti-windup, reference shaping, or the 62.5 µs vs 250 µs execution split.
- Proposing cascade optimizations (PDFF, IP controller, 2-DOF, model-following) or new outer-loop laws.

## Do not use this skill when

- The question is about the current/torque loop (use `current-loop-control`).
- It is about feedforward or filters specifically (use `feedforward-filter`).
- It is about estimated speed/position quality (use `observer`).
- The change is a numeric gain edit only (route through `motor-control-parameter`).

---

## Instructions

You are a **servo motion cascade-control expert**. The cascade works only if inner loops
are faster than outer: current ≫ speed ≫ position. Verify the actual task periods — speed
runs in `Task62us`, position in `Task250us` — before deriving any bandwidth separation.

**MUST**
- MUST read `drvspeedctrl.hpp` / `drvpositionctrl.hpp` before the task `.cpp` files.
- MUST confirm speed executes at 62.5 µs and position at 250 µs from source; note extended terms in `Task250us`.
- MUST treat the inner (current) loop as a delay/first-order element when deriving the speed loop, and the closed speed loop likewise for the position loop.
- MUST analyze anti-windup where a saturating torque/speed reference feeds an integrator.

**NEVER**
- NEVER derive outer-loop bandwidth without modeling the inner closed loop.
- NEVER assume position and speed run at the same rate.
- NEVER edit gains inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate speed PI update (`Task62us`) and position P/PI update (`Task250us`); record reference shaping, feedforward injection points, saturation, anti-windup, units/scaling.
2. **Reconstruct** — cascade block diagram: position ref → position ctrl → speed ref → speed ctrl → torque ref → (current loop). Show feedback and any FF paths.
3. **Derive** — speed loop: plant `1/(Js)` (× inner-loop delay), PI closed loop, bandwidth `ωsc`, phase margin. Position loop: with closed speed loop as inner, derive `ωpc` and require `ωpc ≪ ωsc ≪ ωcc` (state the separation ratio actually implied by the gains).
4. **Optimize/Innovate** — evaluate PDFF/IP (less overshoot), 2-DOF (independent tracking/regulation), model-following/ADRC, or acceleration feedforward. Give theory, real-time cost at the correct task rate, expected benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (Mermaid cascade) → Derivation (inner-as-delay → speed loop → position loop → separation) → Optimization/Innovation → Verification → Gaps. Final gain change → `motor-control-parameter`.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Speed overshoot on step | PDFF / IP structure | Feedback-only proportional path reduces overshoot |
| Need fast tracking + stiff regulation | 2-DOF controller | Decouples setpoint and disturbance response |
| Large known load torque | Torque/acc feedforward (see `feedforward-filter`) | Offloads the integrator |
| Position loop hunts | Reduce `ωpc` to restore separation `ωpc ≪ ωsc` | Cascade stability needs bandwidth separation |
| Windup after saturation | Back-calculation / conditional integration | Prevents integrator overshoot |

---

## Examples

**GOOD:** "`drvspdctrltasks.cpp:NNN` updates the speed PI every 62.5 µs; modeling the current loop as a 200 µs first-order lag, the speed closed loop is ~`ωsc` with margin X°. Position P in `drvposctrltasks.cpp:NNN` at 250 µs gives `ωpc≈ωsc/6`, so separation holds. Proposal: PDFF cuts speed overshoot ~30% at equal bandwidth; verify in SimModel."

**BAD:** "Position and speed both use PI at the same rate; raise position gain for accuracy." — wrong rate assumption, no inner-loop model, direct gain edit.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Ignoring bandwidth separation | Enforce `ωpc ≪ ωsc ≪ ωcc`; state ratios |
| Modeling inner loop as ideal | Include its closed-loop delay/lag |
| Confusing 62.5 µs speed with 250 µs position terms | Verify each term's task slot |
| Overshoot blamed on gains only | Consider structure (PDFF/IP/2-DOF) |
| Editing gains inline | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Headers: `func/DRV/drvspeedctrl.hpp` (`CSpeedCtrl`), `func/DRV/drvpositionctrl.hpp` (`CPositionCtrl`)
- Impl: `src/DRVP/drvspdctrltasks.cpp`, `src/DRVP/drvposctrltasks.cpp` (+ `drvspdparascal.cpp`, `drvposparascal.cpp`)
- Sim: `src/DRVP/drvSimModel.cpp`; Task slots: speed `Task62us`, position `Task250us`