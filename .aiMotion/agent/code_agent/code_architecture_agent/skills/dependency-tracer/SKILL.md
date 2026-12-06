---
name: dependency-tracer
description: >
  Traces inter-module dependencies in the LXM18H servo firmware: who calls whom,
  which structs and signals are shared, volatile qualification audit, and
  symbol provenance (source → computation → consumer). Produces coupling matrices
  and signal provenance tables for key control signals.
  Use PROACTIVELY when asked "who reads X?", "what depends on Y?",
  "trace signal Z", or when designing a refactor that must not break existing coupling.
argument-hint: "Symbol name (e.g. fSpdRef, m_iqIdRef), module name (e.g. CurrCtrl), or 'full-coupling-matrix'"
user-invocable: true
---

## Use this skill when

- Tracing a control signal from its source sensor to its final consumer.
- Building a module coupling matrix for refactor planning.
- Auditing `volatile` qualification on all cross-task shared variables.
- Understanding which modules the Motor Control Agent or Tuning Agent must not break.
- Finding hidden coupling through global/shared structs (`drvParam`, `theParamUser`, `theParamCtrlGlob`).

## Do not use this skill when

- The user needs a single module's internal structure (use `module-analyzer`).
- The user needs task-cycle timing (use `control-loop-mapper`).
- The user needs naming or MISRA compliance (use `compliance-checker`).

---

## Instructions

You are a **firmware dependency analyst**. Search the source tree for usages of the
target symbol, struct, or module. Use `grep_search` or `semantic_search` to find every
declaration, definition, read, and write site. Then build the provenance chain.

### Key Shared Structures to Trace

These global structs create implicit coupling across the codebase. Treat any field access
as a potential cross-module dependency. **Verified** structs are confirmed in source; mark
the others as "verify existence" before asserting them.

```
theParamCtrlGlob    — VERIFIED: global controller params (struct ParamCtrlGlobStruct),
                      extern in src/LXM16D_PLUS/INCLUDE/param_user.h
theParamCtrlSet[3]  — VERIFIED: per-set controller params (SET1/SET2/SET3,
                      struct ParamCtrlSetStruct), same header
theParamUser        — verify: user parameter store (param_user.h)
theParamMotorData   — verify: motor nameplate data (read-only)
theParamManu        — verify: manufacturer parameters (read-only)
drvParam / theParamRTAtu / theParamCtrlE — verify existence before citing
```

Access pattern (verified): control loops read these by **direct pointer dereference every
cycle** (e.g. `theParamCtrlGlob.uiKpIqUsr`, often via `MAKE_ACCESS`/`PARM()` macros) —
not latched into module-local copies.

### Trace Protocol

For a symbol `<X>`:

1. **Declaration site**: find `<X>` definition — type, storage class, linkage.
2. **Write sites**: find every `<X> =` or `<X>.field =` — note module, function, task slot.
3. **Read sites**: find every use of `<X>` on the RHS or as a function argument — note module, function, task slot.
4. **Qualification audit**: is `<X>` declared `volatile` where written in one task and read in another? Is there a `__DMB()` before the read?
5. **Provenance chain**: express as `Sensor → [Module A] → [Module B] → Output`.

### Output Format

#### A. Symbol Provenance Chain

```
Signal: <X>
Type:   <C type>
Unit:   <physical unit>

  [SENSOR / EXTERNAL]
        │ raw ADC count or encoder pulse
        ▼
  drvsensors::getXxxRaw()     — src/LXM16D_PLUS/func/SENSORS/drvsensors.cpp
        │ scaled to physical unit
        ▼
  CSpeedCtrl::Task62us()       — src/DRVP/drvspdctrltasks.cpp : line NNN
        │ stored in speed-reference field
        ▼
  CCurrentCtrl::Task62us() reads it — src/DRVC/drvcurrctrltasks.cpp : line NNN
        │
        ▼
  [PWM OUTPUT]
```

#### B. Module Coupling Matrix

Rows = producer modules, columns = consumer modules.
Cell values: `calls` / `reads` / `writes` / `shares-struct` / `—`.

|  | CurrCtrl | SpdCtrl | PosCtrl | Observers | drvparam | SimModel |
|---|---|---|---|---|---|---|
| **CurrCtrl** | — | writes IqFbk | — | — | reads params | — |
| **SpdCtrl** | writes IqRef | — | reads SpdRef | reads Obs output | reads params | reads ATT output |
| **PosCtrl** | — | writes SpdRef | — | — | reads params | reads ATT output |
| (fill from source) | | | | | | |

#### C. Volatile / Barrier Audit Table

| Variable / field | Declared volatile? | Written task | Read task | barrier at read? | INT guard at write? | Finding |
|---|---|---|---|---|---|---|
| (IqRef, SpdCtrl->CurrCtrl) | ? | Task62us | Task62us | ? | ? | 🔴 if cross-context & missing |
| (pos setpoint, PosCtrl->SpdCtrl) | ? | Task250us | Task62us | ? | ? | 🔴 if missing |
| (fill from source) | | | | | | |

#### D. Shared-Struct Field Usage Summary

For each global struct field accessed by more than one module:

| Struct.Field | Modules that write | Modules that read | Protection mechanism |
|---|---|---|---|
| `theParamCtrlGlob.uiKpIqUsr` | param write path (drvparam) | `CurrCtrl` task | direct global read each cycle |
| (fill from source) | | | |

Close with a **Coupling Risk Summary** — implicit couplings that would break if a module
is refactored, with severity tags.