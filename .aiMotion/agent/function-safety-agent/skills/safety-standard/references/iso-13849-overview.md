# ISO 13849 Overview for Servo Safety Work

This reference gives a practical engineering interpretation of ISO 13849 topics commonly used for servo drive STO PL claims. It is informed by the locally available `.aiMotion/agent/function-safety-agent/reference/standard/ISO13849-1_2025.pdf`, whose PDF metadata identifies the source as ISO 13849-1:2023. It is not a replacement for the standard text and does not reproduce copyrighted clauses.

## Core Concepts

| Concept | Practical meaning |
|---|---|
| SRP/CS | Safety-related parts of a control system that implement the safety function |
| Category | Architectural structure and fault behavior concept, such as Category 3 |
| PL | Performance Level resulting from architecture, reliability, diagnostics, CCF, and validation |
| MTTFd | Mean time to dangerous failure for channels or components, within defined limits and assumptions |
| DCavg | Average diagnostic coverage for dangerous failures |
| CCF | Common cause failure resistance, typically shown by scoring or equivalent evidence |
| Validation | Confirmation that the safety function and SRP/CS meet requirements and fault assumptions |
| PLr | Required performance level for each safety function before design confirmation |
| SRESW | Safety-related embedded software supplied by the manufacturer, including firmware/system software |
| SRASW | Safety-related application software used to implement or configure safety behaviour |

## Interpretation Rules

### Follow the ISO 13849-1 Design Sequence

Use this order for expert reasoning:

1. Identify the safety function and its contribution to risk reduction.
2. Specify the safety requirements, including PLr, operating conditions, timing, reset/restart, environment, and misuse/defeat considerations.
3. Decompose the SRP/CS into subsystems using a block method or equivalent architecture model.
4. Evaluate achieved PL from Category, MTTFD, DCavg, CCF, systematic failure measures, subsystem combination, and PFH where applicable.
5. Verify achieved PL against PLr.
6. Validate SRS, architecture, calculations, safety-related software, environmental assumptions, technical documentation, and information for use.

### Category Does Not Equal PL

A Category 3 architecture can support a high PL argument, but it does not prove PL e by itself. Check:

- Architecture and channel behavior.
- MTTFd for each relevant channel.
- DCavg for detected dangerous failures.
- CCF measures and independence evidence.
- Validation of safety function and fault assumptions.
- Requirements traceability and safety manual assumptions.

### PLr Comes Before PL

PLr is the target for a specific safety function. Achieved PL is the result of the SRP/CS design and evidence. Do not accept a PL e claim if the PLr rationale, safety function specification, or SRP/CS boundary is missing.

### Category 3 Engineering Intent

For a servo STO function, Category 3 usually implies:

- A single fault should not lead to loss of the safety function where reasonably practicable.
- Some but not necessarily all faults are detected.
- Accumulation of undetected faults must be considered.
- Channel independence and CCF resistance are central to the argument.

### PL e Evidence Logic

For PL e, the argument must be especially disciplined. Expected evidence includes:

- Clear SRP/CS boundary and safety function definition.
- Category justification using actual architecture, not just channel count.
- MTTFd calculation with component data and assumptions.
- DCavg calculation with diagnostic mapping and test interval.
- CCF scoring or equivalent common-cause argument.
- Validation plan and results, including fault reaction and reset/restart behavior.

### Software and Parameterization Are Explicit ISO 13849-1 Concerns

When software or parameter transfer affects a safety function, check for:

- Software based manual parameterization scope, authorized access, parameter transfer integrity, parameterization tool verification, and documentation.
- SRESW/SRASW classification and language/variability assumptions.
- Embedded firmware and application software verification and validation.
- Protection against unintended changes, incorrect safety-related parameters, and misuse through remote or local access.

For a servo STO design, this matters if firmware configures STO behaviour, diagnostic thresholds, reset/restart behaviour, safe state logic, safety-related I/O mapping, or maintenance tests that are credited for PL.

### Validation Requires Analysis, Testing, Records, and Maintenance Consideration

ISO 13849-1:2023 contains a validation process covering validation plan, generic/specific fault lists, validation by analysis, validation by testing, safety function validation, safety integrity validation, environmental validation, validation record, and maintenance requirements. Treat validation as a structured evidence package, not as a single test report.

## ISO 13849 and IEC 61508 Alignment

| ISO 13849 topic | IEC 61508-adjacent topic | Alignment concern |
|---|---|---|
| PL / PFHd | SIL / PFH | Numerical targets must be consistent, but evidence models differ |
| Category 3 | Architecture / HFT / single-fault behavior | Do not directly equate categories to HFT without analysis |
| MTTFd | Failure-rate calculation | Source data and mission profile must be traceable |
| DCavg | Diagnostic coverage | Diagnostic credit must match tests and failure-mode mapping |
| CCF | Common cause / beta / dependent failure | Shared supplies, grounds, layout, and EMC must be addressed |
| Validation | Safety validation lifecycle | Tests must confirm function, assumptions, and fault behavior |
| SRESW/SRASW | IEC 61508-3 software lifecycle | Software credited by PL evidence can also trigger IEC 61508 software obligations when SIL is claimed |
| Technical documentation and information for use | Safety manual and lifecycle documentation | User/integrator assumptions must match the evidence and calculations |

## Source Limitation

ISO 13849-1 source material is available locally. ISO 13849-2 source material was not found during this update, so detailed validation fault-list claims should be framed as topic-level guidance unless the user provides ISO 13849-2 or an approved internal summary.