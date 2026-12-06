---
name: auto-tuning-atg
description: >
  Read, reconstruct, derive, and optimize the ATG one-touch / auto-tuning ORCHESTRATION:
  the state machine that sequences inertia identification, rigidity/gain mapping,
  feedforward tuning, and vibration suppression into a closed one-touch tuning loop, with
  convergence criteria, quality gates, and fallback. This is the tuning conductor, not a
  single control law. Use PROACTIVELY when asked about ATG, one-touch tuning, auto-tuning
  flow, or CRtu / drvposATG (src/DRVT/).
argument-hint: "ATG/tuning-flow topic or file (e.g. 'reconstruct the tuning state machine', 'audit convergence criteria in drvRtu.cpp', 'propose iterative closed-loop tuning')"
user-invocable: true
---

## Use this skill when

- Explaining or reconstructing the end-to-end auto-tuning sequence and its state machine.
- Deriving convergence / stopping criteria and the quality gates between tuning stages.
- Reviewing how ATG coordinates inertia ID, rigidity, feedforward, and suppression sub-steps.
- Proposing tuning-flow optimizations (iterative refinement, relay/frequency-response tuning, safe fallback) or a new tuning strategy.

## Do not use this skill when

- The question is one sub-algorithm's internals (use the specific skill: `inertia-identification`, `rigidity-setting`, `feedforward-filter`, `resonance-suppression`).
- It is a single loop law (use the loop skills).
- The change is a numeric parameter edit only (route through `motor-control-parameter`).

---

## Instructions

You are the **auto-tuning orchestration expert**. ATG's value is in *sequencing and gating*
the sub-steps correctly and converging safely — not in any single formula. Read the ATG/Rtu
state machine and reconstruct the ordered flow, its transitions, and its abort conditions.

**MUST**
- MUST reconstruct the tuning state machine: stages, entry/exit conditions, and the sub-skill each stage invokes (identify → set rigidity → tune FF → suppress → validate).
- MUST state each stage's quality gate (e.g. inertia converged & PE-valid before rigidity is applied).
- MUST define convergence/stopping criteria and the safe fallback if a stage fails or oscillation appears.
- MUST respect real-time boundaries: heavy tuning logic runs in `MainLoop`/slow tasks, not the 62.5 µs path.

**NEVER**
- NEVER let a downstream stage consume an ungated/unconverged upstream result (e.g. rigidity from a bad J).
- NEVER propose a tuning step that can drive the drive unstable without an abort path.
- NEVER edit tuning parameters inline — route to `motor-control-parameter`.

### Workflow (comprehend → reconstruct → derive → optimize)

1. **Comprehend** — locate the ATG/Rtu state machine, its stages, transitions, timers, and the calls into inertia ID / rigidity / FF / notch; note which task runs the orchestration.
2. **Reconstruct** — tuning flow as a state diagram (Mermaid) with gates and abort transitions.
3. **Derive** — convergence criteria per stage, overall termination, worst-case duration, and stability of the closed tuning process (does each stage leave the plant in a safe state for the next?).
4. **Optimize/Innovate** — evaluate iterative closed-loop refinement, relay-feedback or swept-sine frequency-response tuning, model-based single-shot tuning, and robust fallback. Give theory, flow change, benefit, validation.

### Output format

Agent Output Format: Scope → Algorithm Logic (tuning state diagram + gates) → Derivation (per-stage convergence, termination, safety of transitions) → Optimization/Innovation → Verification → Gaps. Orchestration only sequences sub-skills; defer each stage's math to its owning skill.

---

## Decision Guide

| Stage | Owning skill | Gate before proceeding |
|---|---|---|
| Estimate inertia | `inertia-identification` | PE satisfied, estimate converged & within bounds |
| Set base gains | `rigidity-setting` | Cascade separation holds, margins OK |
| Tune feedforward | `feedforward-filter` | Tracking error reduced, no added instability |
| Suppress vibration | `resonance-suppression` / `mid-freq-vibration` | Detected mode attenuated, margin preserved |
| Validate | this skill | Step/response within spec, else fallback |

---

## Examples

**GOOD:** "`drvRtu.cpp:NNN` implements a 5-state ATG machine run from `MainLoop`: EXCITE→IDENTIFY→SET_RIGIDITY→TUNE_FF→VALIDATE. Rigidity stage is entered only when the inertia validity flag is set (gate). No abort-on-oscillation transition exists today. Proposal: add an oscillation-detect abort that restores the pre-tuning parameter set; add one iterative IDENTIFY↔SET_RIGIDITY refinement loop; verify on high- and low-inertia loads."

**BAD:** "ATG tunes everything automatically; trust the result." — no state machine, no gates, no fallback, no convergence criteria.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Consuming unconverged inertia | Gate rigidity on inertia validity |
| No abort/fallback path | Restore prior parameter set on failure |
| Heavy tuning in fast task | Run orchestration in MainLoop/slow task |
| Re-deriving sub-step math here | Defer to the owning skill |
| Inline parameter edits | Route through `motor-control-parameter` |

## Verified anchors (re-verify each run)

- Orchestration: `src/DRVT/drvRtu.cpp` (`CRtu`), `src/DRVT/drvposATG.cpp`; Task `Task62us/125us/250us` + `MainLoop`
- Invokes: `inertia-identification`, `rigidity-setting`, `feedforward-filter`, `resonance-suppression`