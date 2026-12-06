# Function Safety Agent Package

> **Author / Maintainer:** Tony Xu

This package implements the functional safety part of the Motion FW AI methodology
for servo drive STO SIL3 / PL e concept design.

It follows the team's `one horizontal workflow + one vertical toolchain` model:

- **Horizontal workflow:** intake, planning, execution, feedback, iteration, baseline and learning.
- **Vertical toolchain:** instructions, prompts, skills, agents, knowledge, memories, deterministic scripts, and source evidence.

## Package Layout

```text
function-safety-agent/
├── function-safety-agent.agent.md   Orchestration agent (entry point, routing, quality gates)
├── architecture.mmd / .png          Package structure diagram
├── README.md                        This guide
├── skills/                          The four functional safety execution skills
│   ├── safety-standard/             Standards interpretation (IEC 61508 / IEC 61800-5-2 / ISO 13849)
│   ├── safety-sch-analyzer/         Schematic / netlist safety-evidence extraction
│   ├── safety-expert/               Design-side engineering work products
│   └── safety-assessor/             Independent assessment and findings
├── reference/                       Agent-specific source evidence (read-only inputs)
└── work-products/                   Generated end-to-end outputs (examples of real deliverables)
```

## Skills

| Skill | Purpose | Posture | Persona contract |
|---|---|---|---|
| [skills/safety-standard/](skills/safety-standard/SKILL.md) | Interpret IEC 61508 / IEC 61800-5-2 / ISO 13849 evidence expectations | Standards support, no approval claim | self-contained |
| [skills/safety-sch-analyzer/](skills/safety-sch-analyzer/SKILL.md) | Extract safety logic, boundaries, and FMEDA/FTA/V&V seeds from OrCAD/PST netlist + schematic PDF | Evidence extraction and visualization | self-contained + deterministic scripts |
| [skills/safety-expert/](skills/safety-expert/SKILL.md) | Create or improve design-side work products and finding responses | Constructive engineering, reviewable changes | [servo-safety-expert.agent.md](skills/safety-expert/servo-safety-expert.agent.md) |
| [skills/safety-assessor/](skills/safety-assessor/SKILL.md) | Independent review, evidence-gap discovery, certification-readiness opinion | Read-only challenge and findings | [servo-safety-assessor.agent.md](skills/safety-assessor/servo-safety-assessor.agent.md) |

Two skills ship a short `SKILL.md` workflow **plus** a full `.agent.md` persona contract
(`safety-expert`, `safety-assessor`); use the persona file when deeper role behavior is needed.
The other two skills (`safety-standard`, `safety-sch-analyzer`) are self-contained in their `SKILL.md`.

## Knowledge and Evidence

| Path | Role |
|---|---|
| [../../reference_base/Control_board/](../../reference_base/Control_board/) | Shared control-board schematic PDF and OrCAD/PST netlist (primary schematic evidence) |
| [../../reference_base/MCU/](../../reference_base/MCU/) | Shared RZ/T2M MCU technical manual |
| [reference/RZT2M_Safety_reference/](reference/RZT2M_Safety_reference/) | RZ/T2M safety certification documents and reference safety software |
| [reference/review/](reference/review/) | LXM18H STO review inputs (SRS, safety concept, LOP) |
| [skills/safety-standard/references/](skills/safety-standard/references/) | Distilled IEC / ISO interpretation references loaded progressively |
| [work-products/](work-products/) | Worked end-to-end outputs: block design, netlist logic, PDF confirmation, diagnostic concept, SIL3 assessment, expert response, firmware |

## Role Separation

| Role | Responsibility | Boundary |
|---|---|---|
| Function Safety Agent | Plans and routes work through the methodology | Does not certify or replace human decisions |
| Safety Standard | Interprets standards and expected evidence | Does not approve compliance |
| Safety Sch Analyzer | Extracts safety evidence from schematic/netlist sources | Does not design, assess, or certify |
| Safety Expert | Creates or improves design-side work products | Does not act as independent assessor |
| Safety Assessor | Challenges work products and reports evidence gaps | Read-only, does not rewrite design artifacts |

## Typical Workflow

1. Start with [function-safety-agent.agent.md](function-safety-agent.agent.md) for WBS, toolchain selection, and quality gates.
2. Use `safety-sch-analyzer` to extract safety logic, boundaries, and FMEDA/FTA/V&V seeds from schematic/netlist evidence.
3. Use `safety-standard` for standards applicability and evidence expectations.
4. Use `safety-expert` to draft or improve a bounded work product.
5. Use `safety-assessor` to review independently and produce findings.
6. Use `safety-expert` to respond to findings and define closure evidence.
7. Promote stable lessons into prompts, skills, knowledge, or memory.

## Quality Rule

Every conclusion should have a source, and every gap should have a closure path.

## Source Ownership

The packaged [skills/safety-standard/](skills/safety-standard/SKILL.md) directory is the single
source of truth for functional safety standards guidance in this agent package. The workspace-level
`skills/safety-standard/SKILL.md` file is only a compatibility pointer for older references.