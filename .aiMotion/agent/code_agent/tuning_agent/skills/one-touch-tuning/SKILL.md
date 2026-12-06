---
name: one-touch-tuning
description: >
  Read, reconstruct, derive, and optimize ONE-TOUCH tuning: the static, one-shot mapping from
  a user-selected rigidity/stiffness level to loop gains and bandwidth, with NO online
  identification loop. This is the simplest tuning regime — a level → gain lookup/formula plus
  consistency checks — not a sequenced identify-then-set flow and not a live adaptation. Use
  PROACTIVELY when asked about rigidity level, stiffness setting, one-button/one-touch tuning,
  or the Rtu rigidity map in src/DRVT/ (drvRtu.cpp, drvposATG.cpp).
argument-hint: "One-touch/rigidity topic or file (e.g. 'reconstruct the rigidity-level → gain map', 'audit gain-bandwidth consistency across levels in drvRtu.cpp')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing the rigidity/stiffness-level → gain/bandwidth mapping.
- Deriving whether the level-to-gain schedule keeps cascade separation and margins consistent
  across all selectable levels.
- Reviewing the one-button commissioning path that applies a preset gain set in a single shot.
- Proposing improvements to the level schedule (finer granularity, smoother gain steps,
  load-class presets) that remain **static** (no runtime identification).

## Do not use this skill when

- The flow must **identify** inertia/load and then set gains → use `auto-tuning`.
- The drive must **adapt during operation** → use `adaptive-tuning`.
- The question is a single loop law's internals (current/speed/position PI, anti-windup) →
  defer to the Motor Control Agent's loop skills.
- The change is a numeric parameter edit only → route through the Motor Control Agent's
  `motor-control-parameter` skill.

---

## Instructions

You are the **one-touch tuning expert**. One-touch value is in a *correct, monotone, margin-safe
static map* from rigidity level to gains — not in any runtime loop. Read the Rtu/ATG rigidity
map and reconstruct the level → gain/bandwidth relationship exactly.

**MUST**
- MUST reconstruct the mapping: which levels exist, what each level writes (speed-loop gain,
  position-loop gain, bandwidth, filter presets), and where it is applied (`file:line`).
- MUST verify gain–bandwidth **consistency** across levels: cascade separation (position <
  speed < current bandwidth) holds and phase margin does not collapse at the extreme levels.
- MUST state that one-touch performs a single-shot apply with no convergence loop, and note the
  guard/clamp on the selected level.
- MUST respect real-time boundaries: applying a preset is a MainLoop/slow-task action, not a
  62.5 µs-path computation.

**NEVER**
- NEVER introduce an online identification or adaptation step here — that changes the regime.
- NEVER let a level schedule violate cascade separation or drive margin below spec at any level.
- NEVER edit gain parameters inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the rigidity-level enum/table and the apply site in
   `src/DRVT/drvRtu.cpp` / `drvposATG.cpp`; note units, scaling, and the level clamp.
2. **Reconstruct** — the level → gain/bandwidth map as a table and, if useful, a monotone
   curve; mark which loop each column feeds.
3. **Derive** — for representative levels, the resulting loop bandwidths and phase margins;
   confirm cascade separation and monotonicity of stiffness vs. level.
4. **Optimize/Innovate** — smoother/finer level schedules, load-class or motor-frame presets,
   better clamping — all static. Give the schedule change, expected benefit, and validation.

### Output format

Agent Output Format: Scope → Tuning Flow Logic (level → gain map table) → Derivation (per-level
bandwidth/margin, cascade separation) → Optimization/Innovation → Verification → Gaps. This is a
static map; defer each loop law's internals to the Motor Control Agent, and defer any
identify-then-set sequencing to `auto-tuning`.

---

## Decision Guide

| Question | Owner |
|---|---|
| "What gains does rigidity level N apply?" | this skill |
| "Are margins safe across all levels?" | this skill |
| "Identify inertia, then set gains" | `auto-tuning` |
| "Adapt gains while running" | `adaptive-tuning` |
| "What is the speed-PI anti-windup law?" | Motor Control Agent `position-velocity-loop` |
| "Change a gain default/scaling" | Motor Control Agent `motor-control-parameter` |

---

## Examples

**GOOD:** "`drvRtu.cpp:NNN` maps a 1..N rigidity level to a speed-loop gain and position-loop
gain via a lookup, applied once from MainLoop on level change; the level is clamped at
`drvRtu.cpp:MMM`. Reconstructed table shows monotone stiffness; at level N the speed bandwidth
reaches ~X (Unknown motor constants → mark TBC) — verify cascade separation still holds at the
top level; propose a smoother step between levels N-1 and N. No identification loop is
involved."

**BAD:** "One-touch just picks good gains automatically." — no map, no per-level margin check,
no statement that it is static/one-shot.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Treating one-touch as an identification flow | Keep it static; escalate to `auto-tuning` if ID is needed |
| Skipping per-level margin check | Verify cascade separation and phase margin at extreme levels |
| Ignoring the level clamp/guard | Cite the clamp; out-of-range level must be bounded |
| Re-deriving loop-law internals here | Defer to Motor Control Agent loop skills |
| Inline gain edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Rigidity map / one-touch apply: `src/DRVT/drvRtu.cpp` (`CRtu`), `src/DRVT/drvposATG.cpp`;
  applied from `MainLoop` / slow task.
- Downstream gains owned by Motor Control Agent `rigidity-setting` and `position-velocity-loop`.