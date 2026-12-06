---
name: field-weakening
description: >
  Read, reconstruct, derive, and optimize flux-weakening (field-weakening) control:
  extending speed beyond base speed under the voltage-limit ellipse and current-limit
  circle, generating the demagnetizing Id command, and the MTPA-to-MTPV transition.
  Covers the operating-region geometry, voltage/current constraints, and stability of
  the Id-command loop. Use PROACTIVELY when asked about field weakening, high-speed
  operation, voltage saturation, Id reference, or CObserver_Fluxweaken (src/DRVT/).
argument-hint: "Field-weakening topic or file (e.g. 'derive voltage-limit ellipse', 'audit Id command in Observer_FluxWeaken.cpp', 'propose voltage-feedback FW')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing how the demagnetizing Id command is generated above base speed.
- Deriving the voltage-limit ellipse / current-limit circle geometry and MTPA/MTPV curves.
- Analyzing stability and anti-windup of the field-weakening (voltage-feedback) loop.
- Proposing FW optimizations (voltage-feedback FW, feedforward Id map, robust MTPV) or a new scheme.

## Do not use this skill when

- The question is the inner current PI itself (use `current-loop-control`).
- It is speed/position outer loop (use `position-velocity-loop`).
- It is generic back-EMF estimation (use `observer`).
- The change is a numeric limit/gain edit only (route through `motor-control-parameter`).

---

## Instructions

You are a **PMSM field-weakening / operating-region expert**. Field weakening lives at the
intersection of the current-limit circle and the (speed-dependent) voltage-limit ellipse.
Read `Observer_FluxWeaken.cpp` and the current-loop coupling, and always express limits in
d/q space.

**MUST**
- MUST derive the voltage-limit ellipse `(Ld·Id+λ)² + (Lq·Iq)² ≤ (Vmax/ω)²` and the current circle `Id²+Iq² ≤ Imax²`; mark unknown motor constants as To-be-confirmed.
- MUST identify how Id command is produced (feedforward map vs voltage-feedback regulator) and its interaction with current-loop anti-windup.
- MUST address the MTPA → FW → MTPV transition and torque available in each region.
- MUST check DC-bus/voltage sensing dependence and behavior at the voltage limit.

**NEVER**
- NEVER analyze FW ignoring the current-loop voltage saturation coupling.
- NEVER assume a surface-PM (Ld=Lq) reluctance-free machine without evidence.
- NEVER edit Id-limit or FW gains inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate Id-command generation, voltage error / saturation detection, limit clamps, and the region-transition logic; record units/scaling and task rate.
2. **Reconstruct** — operating-region diagram (current circle ∩ voltage ellipse), and the Id-command loop block diagram.
3. **Derive** — region geometry vs speed; base speed; Id required for a given ω; stability of the voltage-feedback FW loop and its anti-windup coupling to the current loop.
4. **Optimize/Innovate** — evaluate voltage-feedback FW (robust to parameter error), feedforward Id LUT (fast), combined FF+FB, robust MTPV. Give theory, cost, benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (region + Id-loop diagram) → Derivation (ellipse/circle, base speed, transition, stability) → Optimization/Innovation → Verification → Gaps.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Parameter uncertainty at high speed | Voltage-feedback FW | Uses measured voltage margin, robust to L/λ error |
| Fast dynamic FW needed | Feedforward Id map (LUT) | No regulator lag |
| Best of both | FF map + FB trim | Fast + robust |
| IPM deep FW | MTPV limiting | Prevents loss of controllability |
| FW oscillation at limit | Add anti-windup + reduce FW gain | Saturation coupling causes limit cycles |

---

## Examples

**GOOD:** "In `Observer_FluxWeaken.cpp:NNN` the Id command comes from a voltage-margin regulator active when the modulation index nears its limit. Base speed from `Vmax/λ`. The FW loop shares the voltage limit with the current PI, so its integrator needs back-calculation. Proposal: add a feedforward Id LUT to remove FW-loop lag; keep FB for robustness; verify with a high-speed torque sweep."

**BAD:** "Field weakening just reduces flux at high speed; lower the flux gain." — no region geometry, ignores voltage/current limits and current-loop coupling.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Ignoring current-loop saturation coupling | Analyze FW + current anti-windup jointly |
| Assuming Ld=Lq (SPM) | Verify machine type; else Unknown |
| No MTPV limit on IPM | Add MTPV to keep controllability |
| DC-bus dependence unmodeled | Use measured Vdc in ellipse |
| Inline FW gain edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Impl: `src/DRVT/Observer_FluxWeaken.cpp` (`CObserver_Fluxweaken`)
- Coupled with: `CCurrentCtrl` (`src/DRVC/drvcurrctrltasks.cpp`) voltage limiting; consumes Vdc sensing