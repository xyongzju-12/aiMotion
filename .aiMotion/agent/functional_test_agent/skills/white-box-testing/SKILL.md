---
name: white-box-testing
description: >
  Build and run white-box tests against the real firmware source: compile the
  actual file with project defines, exercise every branch, measure coverage with
  C-SPY, and mutation-test the suite so a surviving mutant proves a missing case.
  Use for branch/path coverage, boundary conditions and static findings.
argument-hint: "source file, unit under test, target environment, coverage goal"
user-invocable: true
---

## Use this skill when

- The unit under test is source-built and branch coverage matters.
- A test suite exists but has never been mutation-tested.
- Static review found undefined behavior, overflow or signed-shift risks.

## Do not use this skill when

- The module is linked as `.o`/`.a` (mark `source-opaque`, use black-box).
- The feature needs hardware timing (use HIL rules).
- The goal is code review rather than execution.

---

## Instructions

1. **Compile the real source.** Use the project's defines and include paths.
   Never test an extracted copy.
2. **Separate functions.** Use function sections so unused code is dropped by the
   linker; this keeps the harness small and the coverage meaningful.
3. **Build a minimal harness.** Assertions print machine-readable lines
   (`TESTCASE <id> PASS|FAIL ...`, `SUMMARY`, `RESULT: PASS|FAIL`).
4. **Exercise every branch.** Name the case for each `if/else`, early return and
   loop guard.
5. **Measure coverage.** C-SPY `--code_coverage_file`; report the unit's coverage
   separately from the harness's.
6. **Mutation-test.** Inject a plausible defect into a copy, rebuild, run the
   same suite; if it still passes, the suite is weak.
7. **Record static findings.** Undefined behavior is a finding even when the
   current compiler emits correct code.

## C-SPY recipe (LXM18ME)

```powershell
iccarm <source.c> --cpu Cortex-R52 --fpu VFPv5 --endian little --debug `
  --dlib_config <DLib_Config_Normal.h> --function_sections `
  -I <10_TopSchedule> -I <30_DSP_Lib> -D_RENESAS_RZN_ ... -o unit.o

ilinkarm harness.o unit.o --config sim.icf --semihosting -o test.out

CSpyBat.exe armproc.dll armsim2.dll test.out `
  --plugin=armLibsupportUniversal.dll --timeout 120000 `
  --code_coverage_file coverage.txt `
  --backend --cpu=Cortex-R52 --fpu=VFPv5 --endian=little
```

## Outputs

- harness source and build script;
- `test.stdout.txt` with every case;
- `coverage.txt` with unit-level coverage;
- mutation record (mutant, expected failure, actual failures).

## Checks

- [ ] Real source compiled, not a copy.
- [ ] Every branch has a case.
- [ ] Coverage report names the unit.
- [ ] Mutation produces the expected failures.
- [ ] No test was weakened to obtain green.
