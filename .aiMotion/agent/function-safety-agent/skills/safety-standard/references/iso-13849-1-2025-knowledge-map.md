# ISO 13849-1:2023 / 2025 Knowledge Map

This reference distills the locally available `.aiMotion/agent/function-safety-agent/reference/standard/ISO13849-1_2025.pdf` into a source-backed navigation and interpretation map. It does not reproduce the standard text. Use it to decide which ISO 13849-1 topic should support a servo STO assessment or corrective action.

## Source Identity

| Item | Value |
|---|---|
| Local file | `.aiMotion/agent/function-safety-agent/reference/standard/ISO13849-1_2025.pdf` |
| PDF metadata title | `ISO 13849-1:2023` |
| Page count observed | 166 pages |
| Local interpretation | Treat as the local 2025-provided copy of ISO 13849-1:2023 unless superseded by project documentation |

## Core Clause Navigation

| Topic | ISO 13849-1 area | Use in servo STO work |
|---|---|---|
| Scope and references | Clauses 1-2 | Confirm that the question concerns machinery SRP/CS safety functions and not final product certification alone |
| Terms and abbreviated terms | Clause 3 | Align SRP/CS, safety function, SRS, PL, PLr, MTTFD, DC, CCF, SRESW, SRASW, STO, and mission time wording |
| Risk reduction overview | Clause 4 | Connect machine risk assessment, safety function contribution, and SRP/CS design process |
| Safety function specification | Clause 5 | Build or review the SRS, PLr determination, safety function description, specific safety function requirements, defeat prevention, remote access, SRS review, and subsystem decomposition |
| Design considerations | Clause 6 | Evaluate achieved PL, PL/SIL relationship, Category architecture, MTTFD, DC, CCF, systematic failures, fault consideration, subsystem combination, and PFH options |
| Software based manual parameterization | Clause 6.3 | Review safety-related parameter transfer, authorized parameterization, parameter tool verification, and parameterization documentation |
| Software safety requirements | Clause 7 | Review LVL/FVL choice, SRESW, SRASW, embedded firmware, application software, verification, and documentation expectations |
| Verification of achieved PL | Clause 8 | Confirm that achieved PL is verified against the required PLr and design evidence |
| Ergonomic design | Clause 9 | Check whether interface and use conditions reduce motivation to defeat safety functions |
| Validation | Clause 10 | Build validation plan, analysis, test, fault list, environmental validation, validation record, maintenance validation, and software validation evidence |
| Maintainability | Clause 11 | Check maintenance assumptions and whether they preserve SRP/CS safety performance |
| Technical documentation | Clause 12 | Confirm that SRS, architecture, calculations, validation, and limitations are documented for assessment |
| Information for use | Clause 13 | Ensure integrator/user instructions communicate assumptions, restrictions, maintenance, and SRP/CS integration requirements |

## Annex Navigation

| Annex | Purpose for this skill |
|---|---|
| Annex A | Use as guidance for determining required PLr when not specified by a type-C standard |
| Annex B | Use the block method and safety-related block diagram to decompose STO SRP/CS into subsystems |
| Annex C | Use for component-level MTTFD calculation or evaluation topics |
| Annex D | Use for simplified MTTFD estimation per channel |
| Annex E | Use for estimating diagnostic coverage for functions and subsystems |
| Annex F | Use for quantifying measures against common cause failures |
| Annex G | Use for systematic failure measures |
| Annex H | Use as an example for combining several subsystems |
| Annex I | Use as examples for simplified PL estimation |
| Annex J | Use as an example of safety-related embedded software realization |
| Annex K | Use as numerical representation support for the PL figure method |
| Annex L | Use for EMI immunity considerations |
| Annex M | Use for additional SRS information |
| Annex N | Use for avoiding systematic failure in software design |
| Annex O | Use for safety-related values of components or control-system parts |

## Expert Interpretation Rules

### 1. Start From PLr and Safety Function Specification

An ISO 13849-1 argument starts with the safety function and required PLr, not with a preferred architecture. For servo STO, first identify the hazard contribution, demand source, safe state, timing, reset/restart behavior, environmental assumptions, and what the SRP/CS must do to reduce risk.

### 2. Treat Achieved PL as an Evidence Chain

The achieved PL depends on architecture category, MTTFD, DC, CCF, systematic failure measures, fault consideration, subsystem combination, and validation. A dual-channel design or a Category 3 label is only one part of the chain.

### 3. Use Category as Fault-Behaviour Architecture, Not a Certificate

Category B/1/2/3/4 describes architecture and expected fault behaviour. For Category 3, the central expert question is whether a relevant single fault can lead to loss of the sub-function and whether detection is implemented whenever reasonably practicable. For Category 4, accumulation of faults becomes a stronger resistance expectation.

### 4. Keep DC and Diagnostics Tied to Failure Modes

Diagnostic coverage must be mapped to dangerous failure modes and the elements or subsystems being claimed. Do not credit user messages, fieldbus status, maintenance tests, or firmware checks unless they are part of the SRP/CS evidence and validated for the claimed diagnostic effect.

### 5. Treat Software and Parameterization as First-Class Safety Evidence

ISO 13849-1 includes software based manual parameterization and software safety requirements. If servo STO configuration, reset logic, restart prevention, diagnostics, or safety parameters are software-controlled or software-transferred, require evidence for authorized parameterization, correct parameter transfer, tool verification, SRESW/SRASW classification, software verification, validation, and documentation.

### 6. Validation Is Both Analysis and Testing

Validation is not only a calculation review. For servo STO, validation should include SRS validation, architecture and PL validation, fault analysis, fault testing where appropriate, measurement accuracy, environmental validation, safety-related software validation, validation records, and maintenance-related validation.

## Servo STO Questions To Ask From ISO 13849-1

- What is the required PLr for STO, and how was it determined or inherited from a type-C/product standard?
- What is the SRP/CS boundary for hard-wired STO inside the drive?
- Which subsystems implement input, logic, output, final torque-inhibit, diagnostics, reset, and restart prevention?
- Is the achieved PL calculated from Category, MTTFD, DCavg, CCF, systematic failure measures, and subsystem combination evidence?
- Is any firmware SRESW/SRASW or only non-safety monitoring?
- Does software based manual parameterization affect STO behaviour, diagnostic thresholds, restart/reset, or safety-related limits?
- Are CCF measures supported by evidence for power, grounding, connector, layout, EMI, environment, component diversity, manufacturing, and maintenance?
- Does validation cover normal demand, relevant single faults, fault accumulation, environmental conditions, information for use, and maintenance assumptions?