# Tuning Agent Package

Auto-tuning **orchestration** agent for the LXM18H servo drive firmware. It **reads** the
tuning source (Rtu / ATG state machines and online adaptation laws), **organizes** the tuning
flow into a reviewable state model, **derives** the flow theory (per-stage convergence,
tuning-process stability, online boundedness), and **optimizes / innovates** tuning strategies —
across three automation regimes: one-touch, auto, and adaptive.

It follows the team's `one horizontal workflow + one vertical toolchain` model:

- **Horizontal workflow:** intake → code comprehension → flow reconstruction & derivation →
  optimization & innovation → verification → baseline and learning.
- **Vertical toolchain:** instructions → prompts → skills → agents → knowledge → memories →
  deterministic sim/tests → source evidence.

## Design Goal

This agent owns the tuning *process*, not the control laws it invokes. Its target capability:

1. Read the tuning source (state machines, adaptation laws) and state exactly what the flow
   does — stages, gates, transitions, timers, and the sub-algorithm each stage calls.
2. Organize the tuning logic into a reviewable state diagram with gates and abort transitions.
3. Derive the flow theory: per-stage convergence/stopping criteria, worst-case duration,
   tuning-process stability, and — for adaptive laws — online convergence/boundedness with
   divergence protection.
4. Propose optimized and **new** tuning strategies, each with theory, real-time cost, mandatory
   fallback, and a validation path.

The control laws and sub-algorithms the flow invokes (loops, observer, inertia ID, rigidity
map, feedforward, notch, friction) are owned by the **Motor Control Agent** and are referenced,
never re-derived here.

## Position in the Agent Fleet

```
code_architecture_agent   → structural ground truth: module graph, task-cycle topology, param flow
        │  (consumed as verified structure)
        ▼
motor_control_agent       → control laws & sub-algorithms (loops, observer, inertia ID,
        │                    rigidity, feedforward, notch, friction) — invoked per stage
        ▼
tuning_agent              → tuning-flow orchestration: regime routing, gates, convergence,
        │                    fallback (one-touch / auto / adaptive)                ← THIS
        │  (defers safety-relevant tuning)
        ▼
function-safety-agent     → STO / safe-state / FMEDA / certification authority
```

## Boundary vs. `motor_control_agent/auto-tuning-atg`

The Motor Control Agent's `auto-tuning-atg` skill reconstructs the ATG state machine *as one
algorithm within the control cascade*. This package is the **dedicated tuning agent**: it
splits tuning into three **automation regimes** (one-touch / auto / adaptive), each with its own
skill and boundary, and owns cross-regime routing, quality gates, and fallback policy. It does
not duplicate the loop-law or sub-algorithm derivations `motor_control_agent` owns — it
references them.

## Package Layout

```text
tuning_agent/
├── tuning-agent.agent.md               Orchestration agent (entry point, regime routing, gates)
├── README.md                           This guide
├── architecture.mmd                    Package + regime structure + sibling-agent relationships
└── skills/                             Three tuning skills, one per automation regime
    ├── one-touch-tuning/
    │   └── SKILL.md                     Static, one-shot — rigidity level → gains/bandwidth
    ├── auto-tuning/
    │   └── SKILL.md                     Sequenced, one-shot — excite→ID→rigidity→FF→suppress→validate
    └── adaptive-tuning/
        ├── SKILL.md                     Continuous, online — lightweight entry
        └── servo-adaptive-tuning-expert.agent.md   Embedded full persona (deep online-adaptation contract)
```

## Skills

| Skill | Regime | Purpose | Anchor |
|---|---|---|---|
| [one-touch-tuning](skills/one-touch-tuning/SKILL.md) | Static, one-shot | Rigidity/stiffness level → gain/bandwidth map, no identification loop | Rtu rigidity map, `drvposATG` (`src/DRVT/`) |
| [auto-tuning](skills/auto-tuning/SKILL.md) | Sequenced, one-shot | Excite → inertia ID → rigidity → feedforward → suppression → validate state machine, with gates + fallback | `CRtu`, ATG (`src/DRVT/drvRtu.cpp`, `drvposATG.cpp`) |
| [adaptive-tuning](skills/adaptive-tuning/SKILL.md) | Continuous, online | Online notch/inertia/gain adaptation during operation, with boundedness + divergence protection | `CAdaptiveNotchFilt`, `CInertiaOnlineIden`, `CAntiResSup` (`src/DRVT/`) |

The most complex skill, `adaptive-tuning`, carries an embedded full persona —
[servo-adaptive-tuning-expert.agent.md](skills/adaptive-tuning/servo-adaptive-tuning-expert.agent.md) —
used when deep online-adaptation behavior (stability proof, projection/leakage design,
real-time budgeting, mode-switch/fallback) is required. This mirrors the Function Safety
Agent's `safety-expert → servo-safety-expert.agent.md` pattern.

## Role Separation

| Role | Responsibility | Boundary |
|---|---|---|
| Tuning Agent | Routes regime, sequences/gates the flow, defines convergence and fallback | Does not derive control laws; defers safety-relevant tuning |
| one-touch-tuning | Static level → gain/bandwidth map + per-level margin check | No identification; no live adaptation |
| auto-tuning | Run-once identify-then-set state machine with per-stage gates | Does not re-derive stage math; escalates to adaptive for live tuning |
| adaptive-tuning (+ persona) | Online adaptation with boundedness proof + divergence guard | Does not certify safety; does not own the base sub-algorithm |
| Motor Control Agent (sibling) | Owns every control law & sub-algorithm the flow invokes | Not the tuning-process owner |

## Typical Workflow

1. Start with [tuning-agent.agent.md](tuning-agent.agent.md) for regime routing and quality
   gates.
2. Classify the request into a regime: static level → `one-touch-tuning`; run-once sequence →
   `auto-tuning`; live adaptation → `adaptive-tuning`.
3. Consume `code_architecture_agent` structure (task slot, parameter flow) and reference
   `motor_control_agent` for the control law each stage invokes.
4. Reconstruct the flow/adaptation as a state/signal-flow diagram with gates and abort paths.
5. Derive convergence/stopping criteria (and, for adaptive, boundedness + divergence guard).
6. Propose ranked optimizations, each with a mandatory fallback and a validation path.
7. Route every numeric parameter change through the Motor Control Agent's
   `motor-control-parameter` skill (diff preview + confirmation).
8. Verify in SimModel / frequency response, then promote stable lessons to prompt/skill/knowledge.

## Quality Rule

Every claim about the code has a `file:line` source; every convergence/stability claim states
its assumptions; every adaptive law carries a boundedness argument and a divergence guard;
every optimization has a real-time cost, a mandatory fallback, and a validation path; every gap
has a closure route.

## Boundaries

- **Not control-law theory.** Loop laws, observer, inertia RLS, notch/anti-resonance math →
  Motor Control Agent.
- **Not safety certification.** STO / safe-state / drive-enable inhibit / certified diagnostics
  → Function Safety Agent.
- **Not structural mapping.** Module graph / task topology / param flow → Code Architecture
  Agent.
- **Not parameter editing.** Numeric parameter changes → Motor Control Agent
  `motor-control-parameter`.
- **Not build system.** IAR project, linker, toolchain config are out of scope.