# Execution and Evidence Rules

## 1. Environment pinning

Record before execution:

- full commit SHA and clean-tree proof;
- compiler/linker/simulator versions (e.g. IAR 10.10.2.628, CSpyBat 9.5.4);
- project defines and include paths used to compile the real source;
- board revision, bench ID, probe, load, instrument, time window for HIL;
- license/bench availability.

If any item is missing, the run is `BLOCKED`, not `PASS`.

## 2. Build the real source

- Compile the actual file(s) under test, not an extracted copy.
- Use the project's defines and include paths.
- For `.o`/`.a` modules, test through the interface and mark the module
  `source-opaque`; never claim source coverage.
- For simulator runs, link with the project's C runtime configuration and a
  minimal ICF; record the linker command.

## 3. Run discipline

- No `|| true`, no ignored exit codes, no "no output = pass".
- Delete stale outputs before the run so "exists" means "produced this run".
- Capture stdout, stderr, return code, and artifact hashes.
- Fixed random seeds; record the seed.
- One run ID per execution; all evidence under that ID.

## 4. Coverage

- Collect branch/statement coverage for the unit under test.
- Report the unit's coverage separately from the harness's coverage; a low
  harness number caused by failure-only branches is not a product gap.
- Explain every uncovered line in the unit.
- Coverage without assertions is not evidence; pair it with mutation testing.

## 5. Mutation testing

Inject at least one plausible defect into a **copy** of the source (never the
production tree), rebuild, and run the same suite:

- If the suite still passes, it is insensitive; fix the suite before trusting it.
- Record the mutant, the expected failure, and the actual failure count.
- A suite that cannot fail is a finding, not a pass.

## 6. Evidence bundle

Minimum:

```text
evidence/
  run-id/
    ci.log                 command, environment, timestamps
    test.stdout.txt        machine-readable case results
    test.stderr.txt
    coverage.txt
    mutation.stdout.txt
    artifacts/             images, maps, manifests
    hashes.txt             SHA-256 of every artifact
```

The report references these files by relative path. A claim without a file is
not evidence.

## 7. Pass criteria (default)

1. All mandatory cases pass.
2. No unexplained failure.
3. Unit coverage meets the plan's threshold (default 100% for pure logic).
4. Mutation testing fails as expected.
5. Evidence is reproducible from the recorded commands.
6. Human test lead confirms the measurement.

Any unmet item changes the verdict to `FAIL`, `BLOCKED`, or `INCONCLUSIVE`.

## 8. Environment vs product failure

Classify before attributing:

| Symptom | Class | Action |
|---|---|---|
| Tool missing, license expired, bench offline | Environment | `BLOCKED`; platform/test lead; rerun same SHA |
| Harness build error caused by test code | Test defect | Fix harness; rerun |
| Wrong output for a valid input | Product defect | Defect packet; Dev fix |
| Contract unclear or oracle missing | Spec gap | Route to SA; `INCONCLUSIVE` |

Never record an environment fault as a code bug, or a code bug as flakiness.
