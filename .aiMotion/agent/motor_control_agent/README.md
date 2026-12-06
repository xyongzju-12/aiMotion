# Motor Control Agent Package

Control-algorithm agent for the LXM18H servo drive firmware. It **reads** the control
source, **organizes** the algorithm logic, **derives** the control theory (transfer
functions, discretization, bandwidth, stability), and **optimizes / innovates** control
algorithms — across the full cascade from current loop to auto-tuning and vibration
suppression.

It follows the team's `one horizontal workflow + one vertical toolchain` model:

- **Horizontal workflow:** intake → code comprehension → algorithm reconstruction &
  derivation → optimization & innovation → verification → baseline and learning.
- **Vertical toolchain:** instructions → prompts → skills → agents → knowledge →
  memories → deterministic sim/tests → source evidence.

## Design Goal

Unlike the read-only `code_architecture_agent` (which maps *structure*), this agent works
on algorithm *content*. Its target capability is to:

1. Read the relevant control-algorithm program and state exactly what it computes.
2. Organize the algorithm logic into a reviewable block diagram / signal-flow model.
3. Perform control-theory derivation (transfer function, discretization, poles/zeros,
   bandwidth, phase margin, stability & robustness).
4. Propose optimized and **new** algorithms, each with theory, real-time cost, and a
   validation path.

## Position in the Agent Fleet

```
code_architecture_agent   → ground truth: module graph, task-cycle topology, param flow
        │  (consumed as verified structure)
        ▼
motor_control_agent       → algorithm logic, derivation, optimization, innovation   ← THIS
        │  (defers safety-relevant changes)
        ▼
function-safety-agent     → STO / safe-state / FMEDA / certification authority
```

## Package Layout

```text
motor_control_agent/
├── motor-control-agent.agent.md     Orchestration agent (entry point, routing, quality gates)
├── README.md                        This guide
├── architecture.mmd                 Package + control-layer structure diagram
├── skills/                          Twelve control-algorithm skills in four layers
│   ├── current-loop-control/        Layer 1 — FOC current PI, decoupling, EMF FF, limiting
│   ├── position-velocity-loop/      Layer 1 — speed PI (62.5µs) + position P/PI (250µs) cascade
│   ├── observer/                    Layer 1 — speed/position/disturbance/back-EMF observers
│   ├── field-weakening/             Layer 1 — voltage-limit ellipse, Id demag, MTPA/MTPV
│   ├── feedforward-filter/          Layer 1 — vel/acc/torque FF, PT1/PT2/lead-lag/notch filters
│   ├── inertia-identification/      Layer 2 — online RLS inertia ID, wake-and-shake excitation
│   ├── rigidity-setting/            Layer 2 — rigidity level → gain/bandwidth mapping
│   ├── auto-tuning-atg/             Layer 2 — ATG one-touch tuning orchestrator
│   ├── resonance-suppression/       Layer 3 — high-freq adaptive notch + FFT peak tracking
│   ├── mid-freq-vibration/          Layer 3 — mid-frequency anti-resonance damping
│   ├── friction-compensation/       Layer 3 — Coulomb/viscous/Stribeck, low-speed, reversal
│   └── motor-control-parameter/     Layer 4 — cross-cutting parameter consistency
├── reference/                       Read-only source evidence (motor/encoder/board/param docs)
└── work-products/                   Generated derivations, Bode/step analyses, proposals
```

## Skills

### Layer 1 — Loop Control (inner → outer)

| Skill | Purpose | Anchor |
|---|---|---|
| [current-loop-control](skills/current-loop-control/SKILL.md) | FOC current PI, d/q decoupling, back-EMF FF, voltage/PWM limit | `CCurrentCtrl` (`src/DRVC/`) |
| [position-velocity-loop](skills/position-velocity-loop/SKILL.md) | Speed + position cascade, anti-windup, reference shaping | `CSpeedCtrl`, `CPositionCtrl` (`src/DRVP/`) |
| [observer](skills/observer/SKILL.md) | Speed/position/disturbance/back-EMF observer design | `CObserver` (`src/DRVT/`) |
| [field-weakening](skills/field-weakening/SKILL.md) | Voltage-limit ellipse, Id demag, MTPA/MTPV transition | `CObserver_Fluxweaken` (`src/DRVT/`) |
| [feedforward-filter](skills/feedforward-filter/SKILL.md) | Feedforward + PT1/PT2/lead-lag/notch/command filters | `drvfilter`, ATG FF |

### Layer 2 — Identification & Tuning

| Skill | Purpose | Anchor |
|---|---|---|
| [inertia-identification](skills/inertia-identification/SKILL.md) | Online RLS inertia/load estimation, wake-and-shake | `CInertiaOnlineIden`, `CDrvWakeShake` |
| [rigidity-setting](skills/rigidity-setting/SKILL.md) | Rigidity level → loop-gain/bandwidth mapping | Rtu/ATG gain map |
| [auto-tuning-atg](skills/auto-tuning-atg/SKILL.md) | One-touch/auto-tuning **orchestrator** | `CRtu`, ATG |

### Layer 3 — Vibration Suppression & Compensation (by band / regime)

| Skill | Purpose | Anchor |
|---|---|---|
| [resonance-suppression](skills/resonance-suppression/SKILL.md) | High-freq adaptive notch + FFT peak tracking | `CAdaptiveNotchFilt`, RFFT |
| [mid-freq-vibration](skills/mid-freq-vibration/SKILL.md) | Mid-frequency anti-resonance damping | `CAntiResSup` |
| [friction-compensation](skills/friction-compensation/SKILL.md) | Coulomb/viscous/Stribeck, low-speed, reversal | friction terms |

### Layer 4 — Parameter Support (cross-cutting)

| Skill | Purpose | Anchor |
|---|---|---|
| [motor-control-parameter](skills/motor-control-parameter/SKILL.md) | Enforce index/scaling/default consistency for every control-parameter change | `theParamCtrl*`, `CParascal` |

## Role Separation

| Role | Responsibility | Boundary |
|---|---|---|
| Motor Control Agent | Reads, derives, optimizes, and innovates control algorithms | Does not certify; defers safety-critical changes |
| Layer-1 skills | Own the loop algorithms and their derivation | Do not change parameters directly — route to Layer 4 |
| Layer-2 skills | Identification and tuning; ATG orchestrates | Do not bypass identification quality gates |
| Layer-3 skills | Suppress oscillation by frequency band / regime | Stay within their band; do not overlap silently |
| motor-control-parameter | Guarantees parameter consistency | Does not design control laws |

## Typical Workflow

1. Start with [motor-control-agent.agent.md](motor-control-agent.agent.md) for scope, skill
   routing, and quality gates.
2. Consume `code_architecture_agent` ground truth for the module's structure and task slot.
3. Use the owning Layer-1 skill to read and reconstruct the algorithm.
4. Add `observer` / `feedforward-filter` where the loop uses estimated states or shaped refs.
5. For tuning: `inertia-identification` → `rigidity-setting` → `auto-tuning-atg`.
6. For oscillation: classify by band → `resonance-suppression` / `mid-freq-vibration` /
   `friction-compensation`.
7. Route any numeric parameter change through `motor-control-parameter`.
8. Verify in SimModel / frequency response, then promote stable lessons to prompt/skill/knowledge.

## Quality Rule

Every claim about the code has a `file:line` source; every transfer function has its
assumptions and derivation; every optimization has a real-time cost and a validation path;
every gap has a closure route.

## Boundaries

- **Not safety certification.** STO / safe-state / certified-diagnostic algorithms → Function Safety Agent.
- **Not structural mapping.** Module graph / task topology / param flow → Code Architecture Agent.
- **Not build system.** IAR project, linker, toolchain config are out of scope.