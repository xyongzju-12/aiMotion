# IEC 61508 Overview for Servo Safety Work

This reference gives a practical map of IEC 61508 topics for servo drive STO safety work. It is not a replacement for the standard text.

## Part-Level Map

| Part | Practical use in servo STO work |
|---|---|
| IEC 61508-1 | Safety lifecycle, functional safety management, documentation, verification, validation, safety planning |
| IEC 61508-2 | E/E/PE hardware safety integrity, random hardware failure control, architectural constraints, PFH, SFF, HFT |
| IEC 61508-3 | Software safety lifecycle when software is part of or credited by the safety function |
| IEC 61508-4 | Terms and definitions used across SIL, E/E/PE, dangerous failure, safe failure, diagnostic coverage |
| IEC 61508-5 | Methods and examples for SIL determination |
| IEC 61508-6 | Application and calculation guidance, including hardware reliability and software guidance |
| IEC 61508-7 | Techniques and measures for avoiding and controlling systematic faults |

## Core Interpretation Rules

### SIL Is More Than a PFH Number

A SIL claim needs a coherent lifecycle argument, not only a calculated failure rate. Check for:

- Functional safety management and lifecycle planning.
- Safety requirements specification with traceability.
- Hardware architecture and random hardware failure analysis.
- Systematic capability measures for hardware and software where applicable.
- Verification, validation, modification control, and safety manual information.

### Hardware Safety Integrity

For STO hardware, IEC 61508-2 topics usually drive the assessor questions:

- Safety function and safe state definition.
- Hardware fault tolerance and architectural constraints.
- Safe failure fraction and diagnostic coverage reasoning.
- PFH for high-demand or continuous mode.
- Common cause, common mode, dependent failure, and beta-factor assumptions.
- Proof test interval, diagnostic test interval, mission profile, and useful life.

### Software Applicability

IEC 61508-3 becomes relevant when software is inside the safety function or credited for a safety claim. Typical triggers:

- Software commands or enables safe state entry.
- Software prevents restart or handles safety reset as part of the claimed safety function.
- Software diagnostics are credited in DC, SFF, PFH, or fault reaction claims.
- Software detects latent faults needed to maintain SIL.
- Software configuration or communication is part of the certified safety behavior.

If firmware is only non-safety monitoring or user messaging, it may remain outside the certified safety function, but the work products must be consistent and the calculations must not credit it.

## Evidence Expected

| Claim type | Expected evidence |
|---|---|
| SIL3 STO target | Safety plan, SRS, architecture, FMEDA, FTA/DFA, PFH, SFF/DC, CCF, validation plan, safety manual |
| Pure hardware STO | Boundary diagram, hardware-only safe state path, firmware exclusion statements, tests under firmware fault states |
| Diagnostic credit | Failure-mode mapping, diagnostic mechanism description, diagnostic timing, fault-injection evidence, calculation traceability |
| IEC 61508-3 exclusion | No software credit in safe state, PFH/SFF/DC, restart prevention, or fault reaction; consistent SRS/FMEDA/V&V wording |
| Systematic capability | Lifecycle process evidence, reviews, traceability, toolchain treatment, change control, verification records |

## Assessment Warnings

- A contradiction between pure hardware STO and firmware diagnostic credit is a standards issue.
- A preliminary PFH target is not evidence unless supported by failure-rate sources and assumptions.
- A long proof test interval needs explicit justification and maintenance assumptions.
- Non-safety alarms and communication messages do not increase safety integrity unless included in the safety lifecycle and evidence chain.