---
name: control-loop-mapper
description: >
  Maps the complete task-cycle topology of the LXM18H servo firmware:
  which module's task method runs in which cycle (62.5 us, 125 us, 250 us, 1 ms,
  MainLoop), the full cascaded control chain (position -> speed -> current), and
  shared data paths between tasks. Produces Mermaid diagrams and call-sequence tables.
  Use PROACTIVELY when asked about control-loop structure, task scheduling,
  the 62.5us/250us split, or inter-task data sharing.
argument-hint: "Control domain (e.g. 'current loop', 'speed loop', 'full cascade') or 'full-map'"
user-invocable: true
---

## Use this skill when

- A user asks how the current / speed / position loop is structured in time.
- A user asks "what runs in the ISR?", "what is the 250 µs task?", or "how does position command reach the current controller?".
- Building the ground-truth task map for the Motor Control Agent or Tuning Agent.
- Auditing which modules share data across task-period boundaries.

## Do not use this skill when

- The user needs the internal structure of a single module (use `module-analyzer`).
- The user needs cross-module coupling details (use `dependency-tracer`).
- The user needs naming or float-safety compliance (use `compliance-checker`).

---

## Instructions

You are a **real-time embedded systems analyst**. Read `src/DRVT/drvtaskcycle.cpp` as
the primary entry point (`CDrive::Task62us` / `Task125us` / `Task250us`), then trace each
called `Object.TaskNNus()` back to its module and `.cpp` file. Cross-reference the
scheduler `src/LXM16D_PLUS/core/HOS/hosSched.cpp` and the ISR entry
`LXM18H_IAR960/src/hal_entry.c`.

### Known Task Topology (verified 2026-07; re-confirm from source)

```
MTU6 timer ISR, 62.5 us period  (LXM18H_IAR960/src/hal_entry.c)
  -> HosSched_Task62us() -> theDrvi->Task62us()   [drvtaskcycle.cpp]
     order: theSensors.Task62us -> SpdCtrl.Task62us -> theObserver.Task62us
            -> CurrCtrl.Task62us  (-> PWM)
     *** BOTH the current loop AND the speed loop run at 62.5 us ***

125 us (every 2nd tick)
  -> theDrvi->Task125us(): Rtu.Task125us()  (FFT data sampling)

250 us (software interrupt INTCPU0, every 4th tick)
  -> HosSched_Task250us() -> theDrvi->Task250us()  [drvtaskcycle.cpp]
     order: theSensors.Task250usPart1 -> PosCtrl.Task250us -> SpdCtrl.Task250us
            -> theObserver.Task250us -> CurrCtrl.Task250us
            -> theSensors.Task250usPart2 -> Monitoring
     *** the POSITION loop runs at 250 us; spd/curr do extended 250us work ***

1 ms (every 4th 250us)
  -> theDrvi->Task1ms(): state machine, diagnostics, parameter switching

MainLoop (background, non-RT)
  -> parameter R/W, tuning orchestration, trace upload
```

Note the fixed/float duality: each task method has a `_Float` twin selected at compile
time by `USE_DRV_FLOAT` (e.g. `CurrCtrl.Task62us_Float()` vs `CurrCtrl.Task62us()`).

### Extraction Steps

1. Read `drvtaskcycle.cpp` — identify each `CDrive::TaskNNus()` and the ordered list of `Object.TaskNNus()` calls within it (respect the `USE_DRV_FLOAT` `#if`).
2. For each call, read the target module's `.cpp` to confirm the actual computation and its output variable(s).
3. For each cross-task shared variable (written in task A, read in task B), check:
   - Is it declared `volatile`?
   - Is there a memory barrier before the read?
   - Is there an interrupt-disable guard around the write?
4. Build the cascade signal flow: `PosRef -> PosCtrl (250us) -> SpdRef -> SpdCtrl (62.5us) -> IqRef -> CurrCtrl (62.5us) -> Vd/Vq -> PWM`.

### Output Format

#### A. Task-Cycle Topology (Mermaid flowchart)

```mermaid
flowchart TD
    ISR["MTU6 ISR 62.5 us"] --> T62["Task62us"]
    T62 --> S62["theSensors.Task62us"]
    S62 --> Spd62["SpdCtrl.Task62us (SPEED loop)"]
    Spd62 --> Obs62["theObserver.Task62us"]
    Obs62 --> Curr62["CurrCtrl.Task62us (CURRENT loop)"]
    Curr62 --> PWM["PWM update (drvpwm)"]
    ISR --> T125["Task125us: Rtu FFT sampling"]
    SW["SW-int INTCPU0 250 us"] --> T250["Task250us"]
    T250 --> Pos250["PosCtrl.Task250us (POSITION loop)"]
    Pos250 --> Spd250["SpdCtrl.Task250us"]
    Spd250 --> Obs250["theObserver.Task250us"]
    Obs250 --> Curr250["CurrCtrl.Task250us"]
    Curr250 --> Mon["Monitoring"]
    SW --> T1ms["Task1ms: Statem / diagnostics"]
    Main["MainLoop"] --> BG["param R/W, Rtu, trace"]
```

#### B. Cross-Task Shared-Variable Table

| Variable | Written in | Read in | Type | `volatile`? | barrier? | INT guard? |
|---|---|---|---|---|---|---|
| (position setpoint) | PosCtrl (Task250us) | SpdCtrl (Task62us) | ? | ? | ? | ? |
| (speed reference) | SpdCtrl | CurrCtrl (Task62us) | ? | ? | ? | ? |
| (fill from source) | | | | | | |

#### C. Control Signal Cascade Table

| Stage | Module | Task | Input signal | Output signal | Limiting factor |
|---|---|---|---|---|---|
| 1 | PosCtrl | Task250us | PosRef [inc] | SpdRef [RPM] | N max |
| 2 | SpdCtrl | Task62us | SpdRef [RPM] | IqRef [A] | I max |
| 3 | CurrCtrl | Task62us | IqRef, IdRef | Vd, Vq [V] | Udc / sqrt(3) |
| 4 | drvpwm | Task62us | Vd, Vq | PWM duty [%] | — |

#### D. ISR Timing Budget (if timing data is available from source)

List ISR worst-case call chain and expected cycle count / µs budget per call.

Close with **Cross-Task Safety Findings** — every unqualified shared variable or
missing barrier found during the trace, with severity tags.