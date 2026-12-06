# IEC 61508 Applied to Servo STO

Use this map when interpreting IEC 61508 for a servo drive STO SIL target.

## STO Claim Decomposition

Start by decomposing the claim before applying the standard:

1. What is the safety function?
   - Example: remove torque-generating drive output by inhibiting PWM/gate-driver actuation after STO demand.
2. What is the safe state?
   - Example: no torque-producing command reaches the final power stage; residual mechanical motion is outside STO unless additional safety functions are claimed.
3. What is the demand source?
   - Example: hard-wired STO_A/STO_B inputs from external safety controller.
4. What is inside the certified boundary?
   - Inputs, optocouplers, logic, buffer path, final shutoff interface, supplies, diagnostics if credited.
5. What is outside the boundary?
   - HMI, EtherCAT status, non-safety MCU monitoring, maintenance tests, application firmware, Wave 2 functions if not certified in Wave 1.

## Hardware Integrity Topics

| Topic | Servo STO interpretation | Evidence to request |
|---|---|---|
| Safe state | STO must prevent torque-generating actuation, not necessarily stop motion or isolate power | Safety concept, SRS, timing test, safety manual limitation |
| HFT / architecture | Dual-channel or 1oo2-style behavior must be supported by actual independent paths | Architecture diagram, FTA, FMEDA, single-fault analysis |
| SFF / DC | Dangerous failures need classification and diagnostic mapping if credited | FMEDA rows, fault-injection tests, diagnostic timing |
| PFH | High-demand/continuous mode calculation needs failure-rate data and assumptions | FMEDA calculation sheet, failure-rate source, mission profile |
| CCF / beta | Shared resources can defeat channel independence | DFA/CCF analysis, layout review, supply/ground/EMC evidence |
| Proof testing | Long PTI assumptions must match detectable latent failures and maintenance instructions | PTI rationale, safety manual, validation procedure |

## Firmware Boundary Decision

Use this decision pattern:

| If firmware does this | IEC 61508-3 implication |
|---|---|
| Only reports STO status to user or fieldbus | Usually outside safety function if not credited |
| Performs maintenance diagnostics not credited in PFH/SFF/DC | Usually non-safety, but must be clearly separated |
| Detects faults counted in DC/SFF/PFH | Safety software lifecycle evidence is expected |
| Commands safe state or controls gate inhibition | Safety software lifecycle evidence is expected |
| Prevents restart after STO or fault | Safety software lifecycle evidence may be expected depending on claim boundary |
| Configures safety behavior or safety parameters | Safety software and configuration control evidence may be expected |

## Common Assessor Questions

- Can STO reach safe state if the main MCU is crashed, held in reset, executing corrupted firmware, or powered down?
- Are STO_A and STO_B independent through the entire safety path, including supply, ground, connector, PCB region, and final interface?
- Are any MCU diagnostics included in the FMEDA safety mechanism column?
- Do SRS, safety concept, FMEDA, V&V plan, and safety manual use the same boundary definition?
- Does the safety manual prevent users from treating STO as SS1, braking, holding, or electrical isolation?

## Finding Severity Hints

- Critical: firmware is excluded in one document but credited in PFH/DC/SFF elsewhere.
- Critical: no evidence that a single fault cannot defeat both STO channels.
- Major: PFH or SFF target lacks failure-rate source, mission profile, or FMEDA traceability.
- Major: CCF claim lacks layout, supply, EMC, or shared-resource analysis.
- Minor: terminology differs but the safety boundary remains technically consistent.