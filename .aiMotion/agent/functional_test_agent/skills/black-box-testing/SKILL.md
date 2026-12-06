---
name: black-box-testing
description: >
  Verify a firmware feature from its external contract: independent oracle,
  equivalence classes, boundaries, state transitions, invalid inputs and HIL
  measurement discipline. Use when behavior must be judged without trusting the
  implementation, or when the module is binary-only.
argument-hint: "feature contract, interface, observable signal, environment"
user-invocable: true
---

## Use this skill when

- The oracle must be independent of the implementation.
- The module is `.o`/`.a` or otherwise source-opaque.
- The feature is stateful, configurable, or measured on hardware.

## Do not use this skill when

- Branch/path coverage is the goal (use `white-box-testing`).
- The contract itself is missing (route to SA).

---

## Instructions

1. **Define the oracle first.** Reference model, spec formula, golden data, or
   independent implementation. State why it is independent.
2. **Partition inputs.** Valid, invalid, boundary, non-representable, saturated.
3. **Cover boundaries.** 0, 1, max, max-1, all-ones, sign bit, empty/missing.
4. **Cover state.** Legal transitions, illegal transitions, reset, re-entry.
5. **Cover errors.** Invalid config, timeout, missing dependency, saturation.
6. **Record observables.** Exact signal, unit, sampling window, instrument.
7. **Compare, don't explain.** A mismatch is a failure until classified as
   environment/test/spec, with evidence.

## HIL discipline

- Record board revision, bench ID, probe, load, firmware image hash.
- Fix the measurement window and sampling rate.
- Separate measurement noise from product behavior with repeated runs.
- Never "pass" a case because the waveform "looks right"; state the threshold.

## Outputs

- case table with oracle and expected values;
- raw measurements / logs;
- mismatch list with classification;
- pass/fail per case, not per impression.

## Checks

- [ ] Oracle independent and named.
- [ ] Valid, invalid, boundary and state cases present.
- [ ] Observables and units explicit.
- [ ] HIL environment recorded.
- [ ] No case judged by "looks reasonable".
