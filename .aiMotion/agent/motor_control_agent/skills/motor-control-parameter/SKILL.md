---
name: motor-control-parameter
description: >
  Cross-cutting parameter-consistency skill for the motor control agent. Every control
  change that touches a numeric parameter — loop gain, notch center/depth, feedforward
  coefficient, observer bandwidth, friction constant, rigidity level, current/voltage
  limit — MUST flow through here to keep index, scaling, default, and struct definition
  consistent across the parameter files and the runtime structs (theParamCtrlGlob /
  theParamCtrlSet[3]). Use PROACTIVELY when adding or editing any control parameter.
argument-hint: "Parameter change (e.g. 'add Iq-loop Kp param', 'change notch depth default', 'verify scaling of fSpdKv') + owning domain"
user-invocable: true
---

## Use this skill when

- Any other motor-control skill concludes a numeric parameter should change.
- Adding a new control parameter (index, scaling, default, min/max) for gains, filters, observers, friction, rigidity, limits.
- Verifying that a parameter's definition, scaling, and default are consistent across all parameter artifacts and the runtime struct.

## Do not use this skill when

- Only reading/explaining a parameter's meaning with no change (that is the owning domain skill).
- Designing the control law itself (use the owning Layer 1–3 skill; return here for the final numeric change).

---

## Instructions

You are the **motor-control parameter-consistency gatekeeper**. Control parameters here are
read at runtime by direct global-struct dereference (`theParamCtrlGlob.*`,
`theParamCtrlSet[n].*`) and scaled by `CParascal`. A change is correct only if the object
definition, default, scaling, struct field, and index all agree, and the runtime scaling
matches the units the control math assumes.

**MUST**
- MUST keep the parameter object definition, default value, struct field, and scaling consistent across all parameter artifacts; a change in one requires the matching change in the others.
- MUST verify the index is unique and does not collide with existing parameters (`indexlist`/`param_user.h`).
- MUST confirm `default ∈ [min, max]` and that the field type matches the struct field type.
- MUST verify the runtime scaling (`CParascal`, `drv*parascal.cpp`) converts to the exact units the control derivation used (e.g. gain in per-unit vs SI).
- MUST show the minimal diff for each affected file and wait for confirmation before editing.

**NEVER**
- NEVER change a value in one place only.
- NEVER reuse an occupied index.
- NEVER let a scaling change silently alter the control-loop units without flagging the loop skill.

### Workflow (locate → cross-check → dry-run → verify)

1. **Locate** — find the parameter's definition, default, struct field, and scaling site; identify SET-specific (`theParamCtrlSet[3]`) vs global (`theParamCtrlGlob`) placement.
2. **Cross-check** — build a consistency table (index, type, default, min/max, scaling, unit) across all artifacts.
3. **Dry-run** — present the minimal diff per file plus the consistency table; list any ambiguity separately; wait for confirmation.
4. **Verify** — after confirmed edit: confirm defaults in range, index unique, scaling→units correct, and re-state the runtime unit the loop math now receives.

### Output format

1. Affected-artifact list (objects / defaults / struct / scaling).
2. Consistency table (index, type, default, min/max, scaling, unit).
3. Minimal diff per file (dry-run) → confirmation request.
4. Post-change verification (range, uniqueness, scaling/unit).

---

## Validation Checklist

| Check | Rule |
|---|---|
| Index unique | No collision with existing params / indexlist |
| Type match | Struct field type == object definition type |
| Default in range | `default ∈ [min, max]` |
| Scaling consistent | Same scaling+unit across all artifacts |
| Units match math | Runtime unit == unit assumed in the control derivation |
| SET vs Glob | Correct placement (`theParamCtrlSet[n]` vs `theParamCtrlGlob`) |

---

## Examples

**GOOD:** "Adding `uiKpIq`: index N (unverified-unique → checked against `param_user.h`), type uint16, default D ∈ [min,max], scaled by `drvcurrparascal.cpp` to per-unit gain — matching the `current-loop-control` derivation `ωc=Kp/Lq`. Diff shown for objects/defaults/struct/scaling; awaiting confirmation."

**BAD:** "Just change the default in the struct." — one place only; scaling/units/index unverified; may silently shift loop bandwidth.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Changed struct default only | Update objects/defaults/struct/scaling together |
| Reused index | Allocate a new unique index |
| Default out of range | Fix value or bounds |
| Scaling changes loop units silently | Flag the owning loop skill; re-derive |
| SET vs Glob confusion | Verify per-set vs global placement |

## Verified anchors (re-verify each run)

- Structs: `theParamCtrlGlob`, `theParamCtrlSet[3]` in `src/LXM16D_PLUS/INCLUDE/param_user.h`
- Scaling: `src/DRVT/drvparascal.cpp` (`CParascal`) + `src/DRVC/drvcurrparascal.cpp`, `src/DRVP/drvspdparascal.cpp`, `src/DRVP/drvposparascal.cpp`
- R/W: `src/DRVT/drvparam.cpp`