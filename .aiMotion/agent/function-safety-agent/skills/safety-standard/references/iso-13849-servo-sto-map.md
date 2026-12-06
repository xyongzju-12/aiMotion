# ISO 13849 Applied to Servo STO

Use this map when interpreting PL e / Category 3 claims for hard-wired STO in a servo drive.

For source navigation and clause-topic mapping, also read `iso-13849-1-2025-knowledge-map.md`.

## ISO 13849-1 Servo STO Workflow

1. Define the STO safety function, hazardous event, safe state, response time, reset/restart behaviour, and use limitations.
2. Determine or confirm the required PLr for the STO safety function.
3. Define the SRP/CS boundary inside the servo drive and the external machine-builder assumptions.
4. Decompose the SRP/CS into subsystems: input, logic, output/final inhibit, diagnostics, reset/restart, and parameterization if relevant.
5. Establish achieved PL using Category, MTTFD, DCavg, CCF, systematic failure measures, subsystem combination, and PFH/PFHd evidence where used.
6. Verify achieved PL against PLr and validate the safety function, software, environment, documentation, and information for use.

## SRP/CS Boundary Questions

Before judging PL e, define the safety-related parts of the control system:

- Where do STO_A and STO_B enter the drive?
- Which input conditioning, optocouplers, logic, buffers, supplies, and final shutoff elements are part of the safety chain?
- Which diagnostics are credited, and which are only user information or maintenance functions?
- Is firmware part of SRP/CS logic, diagnostics, reset, or restart prevention?
- What external safety controller, wiring, proof test, and machine-builder assumptions are outside the drive boundary?

## Category 3 Evidence Pattern

| Evidence area | What to confirm for servo STO |
|---|---|
| Dual-channel structure | Two channels are not only present at the connector but remain sufficiently independent through the safety chain |
| Single-fault behavior | A relevant single fault should not cause loss of STO safety function without detection or safe behavior |
| Fault detection | Diagnostics used in DCavg are mapped to failure modes and validated by test or analysis |
| Fault accumulation | Undetected latent faults and demand timing are considered |
| CCF resistance | Shared connector, supply, COM, PCB contamination, EMC, component commonality, and layout coupling are addressed |
| Validation | Fault assumptions are confirmed by tests, inspections, analysis, and safety manual constraints |

## Category Selection Nuance for STO

- Category B and 1 are generally insufficient for a PL e STO claim because they lack the redundancy and diagnostic expectations typically needed for high PL.
- Category 2 relies on test principles and diagnostic action; for STO, scrutinize test interval, demand interval, fault reaction, and whether a failed test can create an unsafe interval.
- Category 3 is a common target for dual-channel STO, but it still requires evidence that a single fault does not lead to loss of STO and that faults are detected whenever reasonably practicable.
- Category 4 raises expectations for fault detection and resistance to accumulation of faults; do not relabel Category 3 architecture as Category 4 without stronger evidence.

## PL e Evidence Pattern

For a PL e claim, request a complete chain:

1. Safety function definition and SRP/CS boundary.
2. Category selection and architecture rationale.
3. MTTFd calculation with component data and channel assumptions.
4. DCavg calculation with diagnostics, detection timing, and fault-mode mapping.
5. CCF scoring or equivalent independence argument.
6. PFHd result and consistency with any IEC 61508 PFH target.
7. Validation evidence according to the safety function and fault assumptions.
8. Safety manual assumptions for installation, wiring, proof testing, reset, restart, and STO limitations.

## Firmware and Diagnostics

If firmware is outside the safety function:

- Do not credit firmware diagnostics in DCavg or PFHd.
- Keep HMI/EtherCAT status outside the safety evidence chain.
- Validate STO behavior under MCU reset, crash, power loss, and communication loss.

If firmware is inside the safety function or credited:

- Treat software lifecycle, systematic capability, configuration control, and verification as part of the evidence package.
- Align ISO 13849 validation with IEC 61508-3 expectations if both standards are claimed.

## Software Based Manual Parameterization

For servo drives, ISO 13849-1 software based manual parameterization can become relevant when authorized users or tools set parameters that influence STO or other safety functions. Ask whether parameters affect:

- STO input polarity, channel mapping, debounce/filtering, diagnostic thresholds, or reaction timing.
- Reset/restart behaviour, fault latching, masking, muting, or bypass conditions.
- Safety-related I/O assignment, safe state selection, or sub-function combination.
- Maintenance tests that are credited for DCavg or PL.

Expected evidence includes authorized access control, parameter range restrictions, independent confirmation or readback, parameter transfer integrity, parameterization tool verification, configuration records, and validation that incorrect parameters cannot silently degrade the safety function.

## Validation Package for Servo STO

An ISO 13849-1 validation package for STO should cover:

- SRS validation: PLr, demand source, safe state, timing, reset/restart, environment, and safety manual assumptions.
- Architecture validation: SRP/CS decomposition, Category rationale, single-fault behaviour, and subsystem combination.
- Calculation validation: MTTFD, DCavg, CCF, PFHd/PL, mission time, and component data.
- Software validation: SRESW/SRASW, parameterization, tool verification, and software fault assumptions when software is credited.
- Test validation: normal STO demand, channel faults, diagnostic faults, fault accumulation, environmental/EMI stress, and measurement accuracy.
- Documentation validation: technical documentation, information for integration, information for user, maintainability, and residual-risk communication.

## Typical Findings

| Finding pattern | Standards concern | Expected corrective action |
|---|---|---|
| PL e claimed from dual inputs only | Category does not prove PL | Add MTTFd, DCavg, CCF, PFHd, and validation evidence |
| Category 3 claimed without CCF analysis | Channel independence not demonstrated | Add CCF score/evidence and layout/supply/EMC review |
| PL e claimed without PLr rationale | Target not linked to risk reduction | Add PLr determination or type-C/product-standard allocation rationale |
| Firmware excluded but credited in diagnostics | Boundary inconsistency | Remove credit or include software lifecycle evidence |
| Safety parameters can alter STO but are not controlled | Parameterization can invalidate achieved PL | Add parameter authorization, transfer integrity, tool verification, and validation evidence |
| STO described as braking or holding | Safety function limitation unclear | Update safety manual and SRS residual-risk wording |
| Fault-injection plan misses shared supply faults | CCF and dependent failures under-tested | Add shared-resource and common-cause fault cases |