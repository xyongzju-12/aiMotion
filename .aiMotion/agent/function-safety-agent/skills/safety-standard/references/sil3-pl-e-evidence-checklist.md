# SIL3 / PL e Evidence Checklist for Servo STO

Use this checklist to support assessor findings, expert corrective actions, and certification-readiness gap analysis.

## Boundary and Safety Function

| Evidence | Why it matters |
|---|---|
| Safety function statement | Defines demand, response, safe state, and exclusions |
| Safety boundary diagram | Prevents drift between hardware, firmware, diagnostics, and communication claims |
| Interface assumptions | Clarifies external safety controller, wiring, machine-builder, and proof-test obligations |
| STO limitation statement | Prevents users from treating STO as braking, holding, SS1, SBC, or isolation |

## IEC 61508 Evidence

| Evidence | Typical assessor question |
|---|---|
| Safety lifecycle plan | Is the SIL claim managed through a controlled lifecycle? |
| SRS with traceability | Are safety requirements complete, unique, verifiable, and traced? |
| Hardware architecture analysis | Does the actual design support the claimed fault behavior? |
| FMEDA | Are dangerous failures, safe failures, diagnostics, PFH, SFF, and assumptions traceable? |
| FTA | Do top events and minimal fault combinations support the architecture claim? |
| DFA / CCF analysis | Can shared resources defeat independent channels? |
| IEC 61508-3 applicability decision | Is software excluded consistently or included with lifecycle evidence? |
| V&V plan and results | Are safety requirements and fault assumptions verified and validated? |
| Safety manual | Are residual risks, installation assumptions, and limitations communicated? |

## ISO 13849 Evidence

| Evidence | Typical assessor question |
|---|---|
| PLr determination | What required performance level is assigned to STO, and is it based on risk assessment or an applicable product/type-C allocation? |
| Safety requirements specification | Does the SRS define the safety function, PLr, demand source, timing, reset/restart, environment, defeat prevention, and remote/local access assumptions? |
| SRP/CS definition | What parts of the drive implement the safety function? |
| Subsystem decomposition | Are input, logic, output/final inhibit, diagnostics, reset/restart, and parameterization represented as assessable blocks? |
| Category rationale | Why is Category 3 appropriate for the actual architecture? |
| MTTFd calculation | Are component data and channel assumptions justified? |
| DCavg calculation | Are diagnostics mapped to dangerous failure modes and validated? |
| CCF score or equivalent evidence | Are channel independence measures sufficient? |
| Systematic failure measures | Are design, installation, operation, environment, manufacturing, and software systematic faults addressed? |
| Software evidence | If SRESW/SRASW is involved, are software requirements, architecture, verification, validation, and configuration controls available? |
| Parameterization evidence | If safety-related parameters are manually software-set, are authorization, transfer integrity, tool verification, documentation, and validation available? |
| PFHd / PL calculation | Does the result support PL e under stated assumptions? |
| ISO 13849 validation evidence | Are SRS, calculations, fault assumptions, diagnostics, reset/restart, environment, software, technical documentation, and information for use confirmed? |

## Servo STO Fault-Injection Coverage

Consider these fault groups when reviewing V&V readiness:

- STO_A / STO_B open, short to 0 V, short to 24 V, cross-short, stuck high, stuck low.
- Optocoupler input/output stuck, CTR degradation, leakage, supply loss.
- Logic gate stuck-at, buffer OE failure, final gate-driver interface stuck active.
- Shared P24S/COM loss, brownout, ground shift, connector fault, cable fault.
- MCU reset, crash, firmware hang, communication loss, diagnostic task failure when firmware is claimed or disputed.
- EMC, EFT, surge, ESD, thermal, humidity, contamination, and aging stress relevant to safety performance.

## ISO 13849-1 Documentation and Information for Use

For a servo STO PL claim, request evidence that technical documentation and information for use include:

- SRP/CS boundary, subsystem architecture, Category, MTTFD, DCavg, CCF, PFHd/PL, and validation summary.
- Installation assumptions for wiring, supply, grounding, shielding, EMC, environmental limits, and cabinet assumptions.
- Integration obligations for external safety controller, STO input wiring, reset/restart prevention, and machine-level risk reduction.
- Maintenance and proof-test assumptions that preserve the PL claim during mission time.
- Safety-related parameterization instructions, access control, verification/readback, and configuration records when relevant.
- Clear limitation that STO is not electrical isolation, controlled stop, braking, or holding torque.

## Readiness Classification

| Level | Meaning |
|---|---|
| Ready for assessor review | Boundary, calculations, CCF, diagnostics, V&V, and safety manual evidence are coherent and traceable |
| Conditionally ready | Main argument is plausible but specific evidence gaps must be closed before external review |
| Not ready | Boundary contradiction, missing FMEDA/CCF/V&V, or unsupported SIL/PL claim could invalidate assessment |
| Inconclusive | Key documents or source evidence are unavailable |