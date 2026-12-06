---
name: rigidity-setting
description: >
  Read, reconstruct, derive, and optimize the rigidity (stiffness) level to loop-gain
  mapping: how a single rigidity/stiffness index expands into consistent current, speed,
  and position loop gains at a target bandwidth, keeping the cascade bandwidth-separation
  invariant. Covers the gain-scheduling table, its dependence on the identified inertia,
  and stability across levels. Use PROACTIVELY when asked about rigidity levels, stiffness
  setting, one-touch rigidity, or gain-bandwidth mapping.
argument-hint: "Rigidity topic or file (e.g. 'derive rigidity-to-bandwidth map', 'audit gain table monotonicity', 'propose inertia-scaled rigidity')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing how a rigidity level sets all loop gains together.
- Deriving the rigidity → bandwidth → gain relationship and checking cascade separation is preserved per level.
- Reviewing the gain-scheduling table for monotonicity, stability, and inertia scaling.
- Proposing rigidity-mapping optimizations (inertia-normalized gains, continuous rigidity, adaptive limits) or a new scheme.

## Do not use this skill when

- The question is estimating J itself (use `inertia-identification`).
- It is the full tuning sequence/orchestration (use `auto-tuning-atg`).
- It is a single loop's internal law (use the loop skills).
- The change is a numeric table edit only (route through `motor-control-parameter`).

---

## Instructions

You are a **gain-scheduling / rigidity-mapping expert**. Rigidity is a user-facing single
knob that MUST expand into a *consistent, stable* set of loop gains — raising rigidity must
raise all loop bandwidths together while preserving `ωpc ≪ ωsc ≪ ωcc`. Read the Rtu/ATG
gain-map and always verify the identified inertia is applied.

**MUST**
- MUST express each loop gain as a function of rigidity level and identified inertia J (e.g. `Kv ∝ ωsc·J`).
- MUST verify each rigidity level preserves cascade bandwidth separation and stays stable.
- MUST check monotonicity: higher rigidity ⇒ higher bandwidth, no gaps or reversals in the table.
- MUST state what happens at the stiffness limit (resonance excitation, saturation).

**NEVER**
- NEVER raise one loop's gain in isolation and call it "more rigid."
- NEVER map rigidity to gains without applying the identified inertia.
- NEVER edit the gain table inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the rigidity index, the gain-scheduling table/formula, and where J enters; record which loop gains are derived and their scaling.
2. **Reconstruct** — mapping diagram: rigidity level (+ J) → target bandwidths → per-loop gains.
3. **Derive** — bandwidth per level; gain = f(bandwidth, J); verify separation and stability margin at min/mid/max rigidity; sensitivity to J error.
4. **Optimize/Innovate** — evaluate inertia-normalized gain law, continuous (interpolated) rigidity, rigidity capped by detected resonance, per-axis adaptation. Give theory, benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (rigidity→gain map) → Derivation (bandwidth/gain law, separation & stability per level, J sensitivity) → Optimization/Innovation → Verification → Gaps.

---

## Decision Guide

| Situation | Recommended technique | Why |
|---|---|---|
| Different loads, same feel wanted | Inertia-normalized gains (`Kv ∝ ωsc·J`) | Keeps bandwidth constant vs load |
| Coarse rigidity steps | Continuous/interpolated rigidity | Smooth tuning, no gaps |
| High rigidity excites resonance | Cap rigidity by detected notch freq | Prevents instability at top levels |
| Table reversal / non-monotonic | Re-derive from bandwidth targets | Guarantee monotonic response |

---

## Examples

**GOOD:** "The rigidity table maps level→`ωsc`; speed gain `Kv=ωsc·Ĵ` uses the identified inertia (`inertia-identification`). At each level `ωpc:ωsc:ωcc ≈ 1:6:36` holds, so the cascade stays stable. Proposal: cap the top two rigidity levels when `resonance-suppression` reports a mode below `2·ωsc`; verify margin at max rigidity in SimModel."

**BAD:** "Higher rigidity = higher position gain; bump the position P term." — single-loop, breaks separation, ignores inertia.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Raising one loop only | Scale all loops together |
| Ignoring identified J | Apply J to keep bandwidth vs load |
| Non-monotonic table | Derive from bandwidth targets |
| No resonance cap at high rigidity | Limit by detected mode |
| Inline table edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Gain map: `src/DRVT/drvRtu.cpp` (`CRtu`), `src/DRVT/drvposATG.cpp`
- Inputs: `inertia-identification` (Ĵ); outputs: gains for current/speed/position loops