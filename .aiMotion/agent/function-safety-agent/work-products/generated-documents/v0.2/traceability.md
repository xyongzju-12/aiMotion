# v0.2 Bidirectional Traceability

Status: draft trace links; implementation, testing and independent assessment pending.

## SC to SRS

| Concept ID | Derived requirements |
|---|---|
| STO-SC_FW-001 | STO-SRS_FW-S-001, STO-SRS_FW-S-002, STO-SRS_FW-FFI-005, STO-SRS_FW-NS-003, STO-SRS_FW-NS-004, STO-SRS_FW-S-017 |
| STO-SC_FW-002 | STO-SRS_FW-S-008, STO-SRS_FW-S-015, STO-SRS_FW-NS-001 |
| STO-SC_FW-003 | STO-SRS_FW-S-016, STO-SRS_FW-DIAG-014, STO-SRS_FW-DIAG-015, STO-SRS_FW-NS-003 |
| STO-SC_FW-004 | STO-SRS_FW-S-009, STO-SRS_FW-S-010, STO-SRS_FW-DIAG-008, STO-SRS_FW-FFI-004 |
| STO-SC_FW-005 | STO-SRS_FW-DIAG-006, STO-SRS_FW-DIAG-007, STO-SRS_FW-DIAG-008, STO-SRS_FW-DIAG-013, STO-SRS_FW-DIAG-015 |
| STO-SC_FW-006 | STO-SRS_FW-DIAG-009 |
| STO-SC_FW-007 | STO-SRS_FW-S-002, STO-SRS_FW-S-010, STO-SRS_FW-DIAG-001, STO-SRS_FW-DIAG-002, STO-SRS_FW-DIAG-003, STO-SRS_FW-DIAG-004, STO-SRS_FW-DIAG-005, STO-SRS_FW-DIAG-016 |
| STO-SC_FW-008 | STO-SRS_FW-DIAG-010 |
| STO-SC_FW-009 | STO-SRS_FW-FFI-005, STO-SRS_FW-NS-004 |
| STO-SC_FW-010 | STO-SRS_FW-S-016, STO-SRS_FW-DIAG-005, STO-SRS_FW-DIAG-014 |
| STO-SC_FW-011 | STO-SRS_FW-S-005, STO-SRS_FW-S-006, STO-SRS_FW-S-007, STO-SRS_FW-DIAG-017 |
| STO-SC_FW-012 | STO-SRS_FW-S-011, STO-SRS_FW-DIAG-013, STO-SRS_FW-FFI-001, STO-SRS_FW-FFI-002 |
| STO-SC_FW-013 | STO-SRS_FW-DIAG-009, STO-SRS_FW-DIAG-010, STO-SRS_FW-DIAG-011, STO-SRS_FW-FFI-003 |
| STO-SC_FW-014 | STO-SRS_FW-S-005, STO-SRS_FW-S-013, STO-SRS_FW-S-014, STO-SRS_FW-DIAG-012 |
| STO-SC_FW-015 | STO-SRS_FW-DIAG-001, STO-SRS_FW-DIAG-002, STO-SRS_FW-DIAG-003, STO-SRS_FW-DIAG-004, STO-SRS_FW-DIAG-005, STO-SRS_FW-DIAG-013, STO-SRS_FW-DIAG-014, STO-SRS_FW-DIAG-017 |
| STO-SC_FW-016 | STO-SRS_FW-S-003, STO-SRS_FW-S-004, STO-SRS_FW-S-011, STO-SRS_FW-DIAG-011, STO-SRS_FW-FFI-003, STO-SRS_FW-DIAG-017 |
| STO-SC_FW-017 | STO-SRS_FW-S-004, STO-SRS_FW-S-005, STO-SRS_FW-S-006, STO-SRS_FW-DIAG-010, STO-SRS_FW-DIAG-016 |
| STO-SC_FW-018 | STO-SRS_FW-S-012, STO-SRS_FW-DIAG-012 |
| STO-SC_FW-019 | STO-SRS_FW-S-009, STO-SRS_FW-S-014, STO-SRS_FW-DIAG-012 |
| STO-SC_FW-020 | STO-SRS_FW-S-009, STO-SRS_FW-S-013, STO-SRS_FW-DIAG-012, STO-SRS_FW-FFI-004 |
| STO-SC_FW-021 | STO-SRS_FW-S-010, STO-SRS_FW-DIAG-011, STO-SRS_FW-FFI-001, STO-SRS_FW-FFI-002, STO-SRS_FW-FFI-003, STO-SRS_FW-FFI-004, STO-SRS_FW-FFI-005 |
| STO-SC_FW-022 | STO-SRS_FW-S-008, STO-SRS_FW-S-012, STO-SRS_FW-S-015, STO-SRS_FW-NS-001, STO-SRS_FW-NS-004, STO-SRS_FW-NS-005 |
| STO-SC_FW-023 | STO-SRS_FW-S-003, STO-SRS_FW-S-004, STO-SRS_FW-S-016, STO-SRS_FW-DIAG-001, STO-SRS_FW-DIAG-002, STO-SRS_FW-DIAG-005, STO-SRS_FW-DIAG-006, STO-SRS_FW-DIAG-007, STO-SRS_FW-DIAG-008, STO-SRS_FW-DIAG-015, STO-SRS_FW-DIAG-016, STO-SRS_FW-NS-002, STO-SRS_FW-NS-005 |
| STO-SC_FW-024 | STO-SRS_FW-S-001, STO-SRS_FW-S-007, STO-SRS_FW-S-011, STO-SRS_FW-NS-001, STO-SRS_FW-NS-002, STO-SRS_FW-NS-003, STO-SRS_FW-NS-004, STO-SRS_FW-S-017 |

## SRS to SC, Sources and Verification

| Requirement | Concept elements | Sources | Verification case / method | Acceptance blockers |
|---|---|---|---|---|
| STO-SRS_FW-S-001 | STO-SC_FW-001, STO-SC_FW-024 | OWN-03, STD-STO, SCH-STO-A-001, SCH-STO-B-001, SCH-DRV-001 | VV-S-001: Specification inspection, fitted-driver analysis and drive-level bench fault/demand tests. | HW-G03, HW-G04, T_STO_MAX, VARIANT, FSA-STO-001, EVD-INPUT, STO_INPUT_CONTRACT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-002 | STO-SC_FW-001, STO-SC_FW-007 | SCH-STO-A-001, SCH-STO-B-001, SCH-PWM-001, STD-STO | VV-S-002: Schematic/implementation review and drive-level channel-demand/fault injection. | HW-G01, HW-G03, HW-G04, T_STO_MAX, VARIANT, FSA-STO-001, EVD-INPUT, STO_INPUT_CONTRACT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-003 | STO-SC_FW-016, STO-SC_FW-023 | STD-STO, SCH-STO-A-001, SCH-STO-B-001 | VV-S-003: Allocation inspection, propagation analysis and instrumented worst-case timing tests. | HW-G03, HW-G04, T_STO_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-004 | STO-SC_FW-016, STO-SC_FW-017, STO-SC_FW-023 | STD-IEC2, STD-IEC3, SCH-MCU-001 | VV-S-004: Fault/timing matrix review, WCET analysis and instrumented worst-case injection. | HW-G05, HW-G13, T_FAULT_MAX, DTI_i, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-005 | STO-SC_FW-011, STO-SC_FW-014, STO-SC_FW-017 | SCH-MCU-001, SCH-CARD-001, DEV-GPIO, DEV-WDG | VV-S-005: Default-state/variant analysis, code review and target/drive startup fault tests. | HW-G02, HW-G04, HW-G10, VARIANT, T_POST_MAX, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-006 | STO-SC_FW-011, STO-SC_FW-017 | SCH-MCU-001, SCH-CARD-001, STD-IEC3 | VV-S-006: State/authority code review, unit tests and target/drive fault-injection tests. | HW-G02, HW-G04, HW-G10, T_FAULT_MAX, VARIANT, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-007 | STO-SC_FW-011, STO-SC_FW-024 | STD-STO, STD-ISO, SCH-CARD-001 | VV-S-007: State-machine review, unit/property tests and integration recovery tests. | HW-G02, HW-G10, RESET_AUTHORITY, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-008 | STO-SC_FW-002, STO-SC_FW-022 | OWN-03, OWN-04, OWN-05, STD-IEC3, STD-ISO | VV-S-008: Allocation and lifecycle-matrix inspection; human safety-owner review. | HW-G02, HW-G13, FSA-STO-004, EVD-ALLOCATION, EVD-STANDARDS, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-009 | STO-SC_FW-004, STO-SC_FW-019, STO-SC_FW-020 | OWN-02, DEV-CORE, DEV-MEM, DEV-ORDER | VV-S-009: BOM inspection, target configuration review, linker-map/static analysis and target stack/clock measurements. | HW-G01, HW-G08, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-010 | STO-SC_FW-004, STO-SC_FW-007, STO-SC_FW-021 | DEV-GPIO, DEV-ADC, SCH-MCU-001, SCH-CARD-001, SCH-SUP-A01 | VV-S-010: Datasheet/reference-manual mapping inspection, register readback tests and pin-level target injection. | HW-G08, HW-G10, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-011 | STO-SC_FW-012, STO-SC_FW-016, STO-SC_FW-024 | STD-IEC3, STD-ISO, OWN-06 | VV-S-011: Parameter-baseline inspection, static/code review and configuration fault tests. | T_STO_MAX, T_FAULT_MAX, DTI_i, T_POST_MAX, T_WDG_MAX, T_SAMPLE_MAX, T_COMM_MAX, SUPPLY_LIMITS, TEST_ENVELOPE, VARIANT, RESET_AUTHORITY, MISSION_PTI, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-012 | STO-SC_FW-018, STO-SC_FW-022 | STD-IEC3, DEV-CORE, DEV-MEM | VV-S-012: Qualification-evidence inspection, design/code review and prescribed target fault tests. | HW-G02, HW-G05, HW-G13, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-013 | STO-SC_FW-020, STO-SC_FW-014 | DEV-MEM, STD-IEC3 | VV-S-013: Image/CRC coverage inspection, code/unit tests and target corruption injection. | HW-G05, DTI_i, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-014 | STO-SC_FW-019, STO-SC_FW-014 | DEV-MEM, STD-IEC3 | VV-S-014: Memory-map/test design inspection, static analysis and target memory/stack fault tests. | HW-G05, DTI_i, T_FAULT_MAX, T_POST_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-015 | STO-SC_FW-022, STO-SC_FW-002 | OWN-04, STD-IEC3, STD-ISO | VV-S-015: Lifecycle/configuration audit and build/tool evidence inspection. | HW-G02, HW-G13, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-016 | STO-SC_FW-003, STO-SC_FW-010, STO-SC_FW-023 | OWN-03, OWN-05, STD-IEC2, STD-ISO, SCH-CCF-001, SCH-CCF-002, SCH-CCF-003 | VV-S-016: FMEDA/FTA/DFA and quantitative review; independent design review and drive fault/environmental validation. | HW-G05, HW-G06, HW-G07, HW-G13, MISSION_PTI, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-001 | STO-SC_FW-007, STO-SC_FW-015, STO-SC_FW-023 | SCH-DIAG-A-001, DEV-GPIO | VV-DIAG-001: Circuit/pin-map review, unit vectors and instrumented target loop fault tests. | HW-G03, HW-G05, HW-G08, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-002 | STO-SC_FW-007, STO-SC_FW-015, STO-SC_FW-023 | SCH-DIAG-B-001, DEV-GPIO | VV-DIAG-002: Circuit/pin-map review, unit vectors and target Channel B/shared-feedback injection. | HW-G03, HW-G05, HW-G06, HW-G08, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-003 | STO-SC_FW-007, STO-SC_FW-015 | SCH-BUF-A-001, DEV-GPIO | VV-DIAG-003: Pin/code review and target buffer-test/OE injection. | HW-G04, HW-G05, HW-G11, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-004 | STO-SC_FW-007, STO-SC_FW-015 | SCH-BUF-B-001, DEV-GPIO | VV-DIAG-004: Pin/export-warning review and target second-buffer injection. | HW-G04, HW-G05, HW-G11, DTI_i, T_FAULT_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-005 | STO-SC_FW-007, STO-SC_FW-010, STO-SC_FW-015, STO-SC_FW-023 | STD-IEC2, STD-ISO, SCH-PWM-001, SCH-DIAG-A-001, SCH-DIAG-B-001 | VV-DIAG-005: FMEDA/test coverage review and fault-injection record inspection. | HW-G05, HW-G13, DTI_i, TEST_ENVELOPE, FSA-STO-002, EVD-DTI, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-006 | STO-SC_FW-005, STO-SC_FW-023 | SCH-SUP-D01, DEV-GPIO | VV-DIAG-006: Fitted-datasheet/configuration review and swept-rail/monitor fault tests. | HW-G08, HW-G09, SUPPLY_LIMITS, T_SAMPLE_MAX, T_FAULT_MAX, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-007 | STO-SC_FW-005, STO-SC_FW-023 | SCH-SUP-D02, DEV-GPIO | VV-DIAG-007: Fitted-circuit/configuration review and opposite-rail/window injection. | HW-G08, HW-G09, SUPPLY_LIMITS, T_SAMPLE_MAX, T_FAULT_MAX, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-008 | STO-SC_FW-005, STO-SC_FW-004, STO-SC_FW-023 | SCH-SUP-A01, DEV-ADC | VV-DIAG-008: Pin/ADC/reference and tolerance analysis; calibrated rail/reference fault tests. | HW-G08, HW-G09, SUPPLY_LIMITS, T_SAMPLE_MAX, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-009 | STO-SC_FW-006, STO-SC_FW-013 | DEV-CORE, DEV-WDG, STD-IEC3 | VV-DIAG-009: Reference-manual/domain analysis, configuration readback and target clock-fault injection. | HW-G05, HW-G06, T_FAULT_MAX, T_WDG_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-010 | STO-SC_FW-008, STO-SC_FW-013, STO-SC_FW-017 | DEV-WDG, SCH-MCU-001 | VV-DIAG-010: Watchdog configuration/code review and hang/late-cycle/reset injection. | HW-G02, HW-G04, HW-G10, T_WDG_MAX, T_FAULT_MAX, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-011 | STO-SC_FW-013, STO-SC_FW-016, STO-SC_FW-021 | DEV-CORE, STD-IEC3, STD-IEC2 | VV-DIAG-011: Scheduler/code review, WCET/schedulability analysis and target overload measurements. | HW-G05, DTI_i, T_SAMPLE_MAX, T_COMM_MAX, T_FAULT_MAX, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-012 | STO-SC_FW-014, STO-SC_FW-018, STO-SC_FW-019, STO-SC_FW-020 | DEV-MEM, DEV-GPIO, SCH-MCU-001, STD-IEC3 | VV-DIAG-012: POST design/code review, unit vectors and target startup/POST injection. | HW-G04, HW-G05, T_POST_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-013 | STO-SC_FW-012, STO-SC_FW-015, STO-SC_FW-005 | SCH-DIAG-A-001, SCH-DIAG-B-001, SCH-SUP-A01 | VV-DIAG-013: Dataflow/code review, unit/state tests and target stale/implausible-signal injection. | HW-G05, T_SAMPLE_MAX, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-014 | STO-SC_FW-003, STO-SC_FW-010, STO-SC_FW-015 | SCH-CCF-001, SCH-CCF-002, STD-IEC2, STD-ISO | VV-DIAG-014: DFA/FMEDA review and shared-resource fault tests. | HW-G05, HW-G06, HW-G13, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-015 | STO-SC_FW-003, STO-SC_FW-005, STO-SC_FW-023 | SCH-CCF-003, STD-IEC2, STD-ISO | VV-DIAG-015: Branch/protection/DFA analysis and instrumented fan/supply fault tests. | HW-G06, HW-G07, T_STO_MAX, T_FAULT_MAX, VARIANT, FSA-STO-005, EVD-INTEGRITY, EVD-VALIDATION, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-016 | STO-SC_FW-007, STO-SC_FW-017, STO-SC_FW-023 | SCH-DRV-001, SCH-PWM-001, SCH-CCF-002 | VV-DIAG-016: Fitted-driver truth-table/bias analysis and drive-level gate/supply fault injection. | HW-G04, HW-G06, HW-G10, T_STO_MAX, T_FAULT_MAX, VARIANT, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-FFI-001 | STO-SC_FW-012, STO-SC_FW-021 | DEV-MPU, STD-IEC3, STD-ISO, SCH-MCU-001 | VV-FFI-001: Reference-manual/access-policy/code review and target unauthorized-write fault tests. | HW-G02, HW-G08, HW-G10, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-FFI-002 | STO-SC_FW-012, STO-SC_FW-021 | SCH-CARD-001, STD-IEC3, STD-ISO | VV-FFI-002: Interface/access review, parser/unit tests and integration adversarial-traffic tests. | HW-G02, HW-G10, RESET_AUTHORITY, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-FFI-003 | STO-SC_FW-013, STO-SC_FW-016, STO-SC_FW-021 | STD-IEC3, STD-ISO, DEV-CORE | VV-FFI-003: Interference/WCET analysis and target maximum-load/overrun tests. | T_COMM_MAX, DTI_i, T_FAULT_MAX, HW-G05, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-FFI-004 | STO-SC_FW-004, STO-SC_FW-021, STO-SC_FW-020 | DEV-GPIO, DEV-WDG, SCH-CARD-001 | VV-FFI-004: Authority/option-byte/pin review and target reset/debug/configuration injection. | HW-G08, HW-G10, VARIANT, T_FAULT_MAX, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-FFI-005 | STO-SC_FW-009, STO-SC_FW-021, STO-SC_FW-001 | SCH-CARD-001, SCH-MCU-001, SCH-CCF-002, STD-IEC3 | VV-FFI-005: Variant BOM/truth-table/DFA review and target priority/selector fault tests. | HW-G02, HW-G06, HW-G10, VARIANT, FSA-STO-003, EVD-VARIANT, EVD-FINAL, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-NS-001 | STO-SC_FW-002, STO-SC_FW-022, STO-SC_FW-024 | OWN-01, OWN-03, OWN-04, OWN-06 | VV-NS-001: Document and evidence-status inspection. | FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-NS-002 | STO-SC_FW-024, STO-SC_FW-023 | STD-STO, STD-ISO, STD-IEC2 | VV-NS-002: Safety/integration manual inspection and procedure validation. | HW-G03, HW-G13, MISSION_PTI, RESET_AUTHORITY, FSA-STO-001, EVD-INPUT, STO_INPUT_CONTRACT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-NS-003 | STO-SC_FW-003, STO-SC_FW-024, STO-SC_FW-001 | OWN-01, SCH-LINK-001, SCH-CARD-001 | VV-NS-003: Source/BOM/revision inspection, log reconciliation and board continuity tests. | HW-G01, HW-G10, HW-G11, HW-G12, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-NS-004 | STO-SC_FW-001, STO-SC_FW-009, STO-SC_FW-024, STO-SC_FW-022 | OWN-01, STD-IEC3, SCH-CARD-001, SCH-CCF-003 | VV-NS-004: Boundary/change/update procedure review and integration update/interference tests. | HW-G02, HW-G10, VARIANT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-S-017 | STO-SC_FW-001, STO-SC_FW-024 | FSA-STO-001, SCH-STO-A-001, SCH-STO-B-001, STD-STO | VV-S-017: System/interface specification and circuit review; calibrated input/pulse and wiring-fault drive tests. | HW-G03, HW-G04, T_STO_MAX, STO_INPUT_CONTRACT, VARIANT, FSA-STO-001, EVD-INPUT, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-DIAG-017 | STO-SC_FW-011, STO-SC_FW-015, STO-SC_FW-016 | FSA-STO-002, STD-IEC2, STD-IEC3, STD-ISO | VV-DIAG-017: Mode/fault and schedulability analysis, state/unit tests, worst-case prolonged-READY and deadline fault-injection traces. | HW-G04, HW-G05, HW-G06, DTI_i, T_FAULT_MAX, T_SAMPLE_MAX, T_COMM_MAX, TEST_ENVELOPE, VARIANT, FSA-STO-002, EVD-DTI, FSA-STO-006, EVD-OWNERS |
| STO-SRS_FW-NS-005 | STO-SC_FW-022, STO-SC_FW-023 | FSA-STO-006, STD-IEC3, STD-ISO | VV-NS-005: FSM ownership-register review and SRS/registry/trace consistency inspection. | FSA-STO-006, EVD-OWNERS |

## Open Parameters

| Parameter | Value | Owner | Meaning |
|---|---|---|---|
| T_STO_MAX | OPEN - not an acceptance default | System safety owner | External demand to validated torque inhibition, endpoints and uncertainty included. |
| T_FAULT_MAX | OPEN - not an acceptance default | System safety owner | Credited internal fault occurrence to validated safe inhibition. |
| DTI_i | OPEN - not an acceptance default | FMEDA and firmware owners | Approved maximum diagnostic interval for each credited fault mode. |
| T_POST_MAX | OPEN - not an acceptance default | Firmware safety owner | Maximum inhibited initialization and POST duration. |
| T_WDG_MAX | OPEN - not an acceptance default | Firmware and hardware owners | Worst-case watchdog reaction budget with tolerance and reset-to-safe propagation. |
| T_SAMPLE_MAX | OPEN - not an acceptance default | Firmware safety owner | Maximum permitted age of each safety observation. |
| T_COMM_MAX | OPEN - not an acceptance default | Firmware safety owner | Maximum non-safety interface execution/interference budget. |
| SUPPLY_LIMITS | OPEN - not an acceptance default | Hardware safety owner | Per-rail window and ADC thresholds, reference model, hysteresis and reaction policy. |
| TEST_ENVELOPE | OPEN - not an acceptance default | System and firmware safety owners | Permitted states, stimulus patterns, pulse durations and diagnostic interval feasibility. |
| VARIANT | OPEN - not an acceptance default | Hardware safety owner | Fitted parts, NC/DNP links, Safety-PCBA selection and connector mating/orientation. |
| RESET_AUTHORITY | OPEN - not an acceptance default | System safety owner | Authorized reset/start sources, transition guards and interference controls. |
| MISSION_PTI | OPEN - not an acceptance default | System safety owner | Mission profile, environmental limits and proof/maintenance intervals. |
| STO_INPUT_CONTRACT | OPEN - not an acceptance default | System / Hardware | Demand polarity, levels/tolerances, invalid-input and test-pulse policy, endpoints, wiring/discrepancy assumptions. |

All HW-G01 through HW-G13 remain open. Missing approved parameters or closure evidence block the affected acceptance and safety baseline.

## Source Registry

- OWN-01: Generate fresh Safety Concept and SRS; reuse template format, not legacy claims.
- OWN-02: Use IC24 STM32C031K4U6 as Safety-MCU and verify specifications.
- OWN-03: Treat SIL 3 and PL e as targets, not achieved claims.
- OWN-04: IEC 61508-3 software systematic capability SC 2 is owner-provided and external-assessor-confirmed; decision record not inspected in this run.
- OWN-05: Apply IEC 61508-2 DC/SFF, IEC 61800-5-2 STO, and EN ISO 13849-1 software/validation.
- OWN-06: Establish concept architecture first; cross-check bidirectional source/concept/requirement/acceptance/verification traceability.
- DEV-CORE: Cortex-M0+ with maximum 48 MHz clock; local DS13867 Rev 1. Datasheet pages: 1, 9, 11.
- DEV-MEM: K4 selects 16 KB Flash; 12 KB SRAM with parity; CRC unit available. Datasheet pages: 1, 11, 12, 104.
- DEV-MPU: Supplied datasheet describes an MPU; configuration and coverage not demonstrated. Datasheet pages: 11.
- DEV-ADC: ADC and internal reference documented; PB0/PB1/PB2 map to ADC_IN17/18/19. Datasheet pages: 19, 20, 32.
- DEV-GPIO: 32-pin map supports identified GPIO roles; default PA11/PA12 may be remapped to PA9/PA10 via SYSCFG_CFGR1; peripheral configuration remains pending. Datasheet pages: 19, 28, 32, 33, 34, 35.
- DEV-WDG: IWDG uses independent LSI; WWDG also documented; reset safe-state behavior not proven. Datasheet pages: 17, 22.
- DEV-ORDER: K=32 pins, 4=16 KB Flash, U=UFQFPN, suffix 6=-40 to +85 C ambient and 105 C junction. Datasheet pages: 104.
- STD-IEC3: safety-standard topic interpretation: IEC 61508-3 software lifecycle and systematic capability; no exact-clause compliance claim.
- STD-IEC2: safety-standard topic interpretation: IEC 61508-2 diagnostic credit and hardware integrity; quantitative analysis pending.
- STD-STO: IEC 61800-5-2 STO topic interpretation; applicable edition and authoritative source unverified in this run.
- STD-ISO: EN ISO 13849-1 software/PL validation topic interpretation; local ISO copy identified as 2023, EN adoption/applicable edition pending.

SCH source IDs refer to the current hardware report and its pin-level evidence. Source hashes are retained in source_manifest.json.

## Ownership, Finding and Evidence Links

| Requirement | Proposed owner | Finding IDs | Required evidence IDs |
|---|---|---|---|
| STO-SRS_FW-S-001 | System / V&V | FSA-STO-001, FSA-STO-006 | EVD-INPUT, EVD-OWNERS |
| STO-SRS_FW-S-002 | Hardware / V&V | FSA-STO-001, FSA-STO-006 | EVD-INPUT, EVD-OWNERS |
| STO-SRS_FW-S-003 | System / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-004 | FMEDA / Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-005 | Firmware | FSA-STO-003, FSA-STO-006 | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| STO-SRS_FW-S-006 | Firmware | FSA-STO-003, FSA-STO-006 | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| STO-SRS_FW-S-007 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-008 | FSM / System | FSA-STO-004, FSA-STO-006 | EVD-ALLOCATION, EVD-STANDARDS, EVD-OWNERS |
| STO-SRS_FW-S-009 | Firmware / Hardware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-010 | Firmware / Hardware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-011 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-012 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-013 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-014 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-015 | FSM / Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-016 | FMEDA / V&V | FSA-STO-005, FSA-STO-006 | EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| STO-SRS_FW-DIAG-001 | Firmware / V&V | FSA-STO-002, FSA-STO-006 | EVD-DTI, EVD-OWNERS |
| STO-SRS_FW-DIAG-002 | Firmware / V&V | FSA-STO-002, FSA-STO-006 | EVD-DTI, EVD-OWNERS |
| STO-SRS_FW-DIAG-003 | Firmware / V&V | FSA-STO-002, FSA-STO-006 | EVD-DTI, EVD-OWNERS |
| STO-SRS_FW-DIAG-004 | Firmware / V&V | FSA-STO-002, FSA-STO-006 | EVD-DTI, EVD-OWNERS |
| STO-SRS_FW-DIAG-005 | Firmware / V&V | FSA-STO-002, FSA-STO-005, FSA-STO-006 | EVD-DTI, EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| STO-SRS_FW-DIAG-006 | Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-DIAG-007 | Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-DIAG-008 | Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-DIAG-009 | Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-DIAG-010 | Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-DIAG-011 | Firmware / V&V | FSA-STO-002, FSA-STO-006 | EVD-DTI, EVD-OWNERS |
| STO-SRS_FW-DIAG-012 | Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-DIAG-013 | Firmware / V&V | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-DIAG-014 | Hardware / V&V | FSA-STO-005, FSA-STO-006 | EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| STO-SRS_FW-DIAG-015 | Hardware / V&V | FSA-STO-005, FSA-STO-006 | EVD-INTEGRITY, EVD-VALIDATION, EVD-OWNERS |
| STO-SRS_FW-DIAG-016 | Hardware / V&V | FSA-STO-003, FSA-STO-006 | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| STO-SRS_FW-FFI-001 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-FFI-002 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-FFI-003 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-FFI-004 | Firmware | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-FFI-005 | Hardware / Firmware | FSA-STO-003, FSA-STO-006 | EVD-VARIANT, EVD-FINAL, EVD-OWNERS |
| STO-SRS_FW-NS-001 | FSM | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-NS-002 | FSM / Safety Manual | FSA-STO-001, FSA-STO-006 | EVD-INPUT, EVD-OWNERS |
| STO-SRS_FW-NS-003 | FSM | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-NS-004 | FSM | FSA-STO-006 | EVD-OWNERS |
| STO-SRS_FW-S-017 | System / Hardware | FSA-STO-001, FSA-STO-006 | EVD-INPUT, EVD-OWNERS |
| STO-SRS_FW-DIAG-017 | Firmware / V&V | FSA-STO-002, FSA-STO-006 | EVD-DTI, EVD-OWNERS |
| STO-SRS_FW-NS-005 | FSM | FSA-STO-006 | EVD-OWNERS |

Owner approval role for all records: FSM / System safety owner; human confirmation pending. All finding and evidence links are OPEN. Assessment-source IDs are defined in [assessor_findings_v0.1.md](assessor_findings_v0.1.md).
