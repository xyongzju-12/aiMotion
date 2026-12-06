---
name: auto-tuning
description: >
  Read, reconstruct, derive, and optimize AUTO-TUNING: the sequenced, run-once state machine
  that excites the plant, identifies inertia, sets rigidity/gains, tunes feedforward, suppresses
  vibration, and validates — with a quality gate between every stage, convergence/stopping
  criteria, and an oscillation-abort fallback. This is the tuning conductor for a single
  commissioning pass, not a static level map and not a live online law. Use PROACTIVELY when
  asked about auto-tuning flow, the ATG/Rtu tuning state machine, or CRtu / drvposATG in
  src/DRVT/ (drvRtu.cpp, drvposATG.cpp).
argument-hint: "Auto-tuning-flow topic or file (e.g. 'reconstruct the auto-tuning state machine', 'audit stage gates and convergence in drvRtu.cpp', 'add an oscillation-abort fallback')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing the end-to-end auto-tuning sequence and its state machine.
- Deriving convergence/stopping criteria and the quality gate between tuning stages.
- Reviewing how the flow coordinates excitation, inertia ID, rigidity/gains, feedforward, and
  suppression as a single run-once pass.
- Proposing sequence optimizations (iterative refinement, relay-feedback or swept-sine
  identification, safe fallback) or a new run-once tuning strategy.

## Do not use this skill when

- The user only picks a rigidity level with no identification → use `one-touch-tuning`.
- The drive must adapt continuously during operation → use `adaptive-tuning`.
- The question is one stage's internal math (inertia RLS, notch adaptation, loop law) → defer
  to the Motor Control Agent's owning skill (`inertia-identification`, `rigidity-setting`,
  `feedforward-filter`, `resonance-suppression`).
- The change is a numeric parameter edit only → route through the Motor Control Agent's
  `motor-control-parameter` skill.

---

## Instructions

You are the **auto-tuning orchestration expert**. Auto-tuning's value is in *sequencing and
gating* the stages correctly and converging safely — not in any single stage's formula. Read
the ATG/Rtu state machine and reconstruct the ordered flow, its transitions, and its abort
conditions.

**MUST**
- MUST reconstruct the tuning state machine: stages, entry/exit conditions, timers, and the
  Motor Control Agent sub-algorithm each stage invokes (excite → identify → set rigidity → tune
  FF → suppress → validate).
- MUST state each stage's quality gate (e.g. inertia converged & persistency-of-excitation
  valid before rigidity is applied).
- MUST define convergence/stopping criteria per stage, overall termination, and worst-case
  tuning duration.
- MUST define the safe fallback if a stage fails or oscillation appears: restore the
  pre-tuning parameter set.
- MUST respect real-time boundaries: the orchestration runs in `MainLoop`/slow tasks, not the
  62.5 µs path.

**NEVER**
- NEVER let a downstream stage consume an ungated/unconverged upstream result (e.g. rigidity
  from a bad inertia estimate).
- NEVER propose a tuning step that can drive the drive unstable without an abort path.
- NEVER re-derive a stage's internal math here — defer to the owning Motor Control Agent skill.
- NEVER edit tuning parameters inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the ATG/Rtu state machine in `src/DRVT/drvRtu.cpp` /
   `drvposATG.cpp`, its stages, transitions, timers, and the calls into inertia ID / rigidity /
   FF / notch; note which task runs the orchestration.
2. **Reconstruct** — the tuning flow as a state diagram (Mermaid) with gates and abort
   transitions; label the sub-algorithm each stage invokes.
3. **Derive** — per-stage convergence criteria, overall termination, worst-case duration, and
   stability of the closed tuning process (does each stage leave the plant in a safe state for
   the next?).
4. **Optimize/Innovate** — iterative closed-loop refinement (e.g. IDENTIFY↔SET_RIGIDITY loop),
   relay-feedback or swept-sine frequency-response identification, model-based single-shot
   tuning, and robust fallback. Give theory, flow change, benefit, and validation.

### Output format

Agent Output Format: Scope → Tuning Flow Logic (state diagram + gates + abort transitions) →
Derivation (per-stage convergence, termination, transition safety) → Optimization/Innovation →
Verification → Gaps. Orchestration only sequences stages; defer each stage's math to its owning
Motor Control Agent skill.

---

## Decision Guide

| Stage | Owning Motor Control Agent skill | Gate before proceeding |
|---|---|---|
| Excite plant | (excitation preset) | Excitation amplitude safe, motion within limits |
| Estimate inertia | `inertia-identification` | PE satisfied, estimate converged & within bounds |
| Set base gains | `rigidity-setting` | Cascade separation holds, margins OK |
| Tune feedforward | `feedforward-filter` | Tracking error reduced, no added instability |
| Suppress vibration | `resonance-suppression` / `mid-freq-vibration` | Detected mode attenuated, margin preserved |
| Validate | this skill | Step/response within spec, else fallback |

---

## Examples

**GOOD:** "`drvRtu.cpp:NNN` implements a 5-state auto-tuning machine run from `MainLoop`:
EXCITE→IDENTIFY→SET_RIGIDITY→TUNE_FF→VALIDATE. The SET_RIGIDITY stage is entered only when the
inertia validity flag is set (`drvRtu.cpp:MMM`, gate). No abort-on-oscillation transition
exists today. Proposal: add an oscillation-detect abort that restores the pre-tuning parameter
set; add one iterative IDENTIFY↔SET_RIGIDITY refinement; verify on high- and low-inertia loads.
Inertia-RLS internals deferred to `inertia-identification`."

**BAD:** "Auto-tuning tunes everything automatically; trust the result." — no state machine, no
gates, no fallback, no convergence criteria.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Consuming unconverged inertia | Gate rigidity on inertia validity + PE |
| No abort/fallback path | Restore prior parameter set on failure/oscillation |
| Heavy tuning in fast task | Run orchestration in MainLoop/slow task |
| Re-deriving a stage's math here | Defer to the owning Motor Control Agent skill |
| Confusing with a static level map | If no identification, it is `one-touch-tuning` |
| Inline parameter edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Orchestration: `src/DRVT/drvRtu.cpp` (`CRtu`), `src/DRVT/drvposATG.cpp`; Task
  `Task62us/125us/250us` + `MainLoop`.
- Invokes Motor Control Agent skills: `inertia-identification` (`src/DRVT/drvInertiaOnline.cpp`,
  `drvWakeAndShake.cpp`), `rigidity-setting`, `feedforward-filter`, `resonance-suppression`
  (`src/DRVT/drvAdaptiveNotchFilt.cpp`).