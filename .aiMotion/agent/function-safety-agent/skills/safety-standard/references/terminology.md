# Functional Safety Terminology

Use this terminology file to keep assessor and expert outputs consistent.

| Term | Meaning in this skill |
|---|---|
| STO | Safe Torque Off; a function intended to prevent torque-producing power from reaching the motor, subject to stated limitations |
| SIL | Safety Integrity Level under IEC 61508 or related standards |
| PL | Performance Level under ISO 13849 |
| PLr | Required performance level assigned to a specific safety function before confirming achieved PL |
| PFH / PFHd | Probability of dangerous failure per hour; terminology varies by standard context |
| SFF | Safe failure fraction, used in IEC 61508 hardware safety integrity reasoning |
| DC | Diagnostic coverage, often used in IEC 61508 context |
| DCavg | Average diagnostic coverage, used in ISO 13849 context |
| MTTFd | Mean time to dangerous failure, used in ISO 13849 performance level reasoning |
| HFT | Hardware fault tolerance |
| CCF | Common cause failure |
| DFA | Dependent failure analysis |
| FMEDA | Failure modes, effects, and diagnostic analysis |
| FTA | Fault tree analysis |
| SRS | Safety requirements specification |
| SRP/CS | Safety-related parts of a control system under ISO 13849 |
| SRESW | Safety-related embedded software supplied by the manufacturer, including firmware/system software |
| SRASW | Safety-related application software used to implement, configure, or modify safety behaviour |
| LVL | Limited variability language used in ISO 13849 software classification |
| FVL | Full variability language used in ISO 13849 software classification |
| PTI | Proof test interval |
| Mission time | Time period assumed for the intended use of the SRP/CS or component safety-related values |
| Software based manual parameterization | Authorized manual setting of safety-related parameters through software or tools; requires transfer integrity, verification, documentation, and validation when safety-related |
| Safe state | State that prevents the specified hazardous event for the claimed safety function |
| Safety boundary | Explicit set of elements included in the certified safety function or safety claim |
| Diagnostic credit | Use of a diagnostic mechanism to improve DC/SFF/PFH/PFHd/PL/SIL arguments |
| Systematic capability | Evidence that lifecycle, design, verification, tools, and processes control systematic faults |

## Wording Discipline

- Say `supports the argument` rather than `proves compliance` unless certification evidence is provided.
- Say `expected evidence` rather than `mandatory clause text` when exact clause verification is not available.
- Say `outside the certified safety boundary` only when the documents clearly state and consistently support that exclusion.
- Say `non-safety diagnostic` for HMI, fieldbus, or maintenance monitoring unless credited by the safety lifecycle.