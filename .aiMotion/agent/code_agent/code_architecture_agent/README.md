# Code Architecture Agent

Structural analysis agent for the LXM18H servo drive firmware. Reads the source tree,
maps module hierarchy, task-cycle topology, parameter-class flow, inter-module
dependencies, and coding-standard compliance — without modifying any source file.

## Purpose

This agent lays the **ground truth** that the Motor Control Agent and Tuning Agent
consume for domain-specific tasks.

## Verified architecture at a glance

- **Layered stack**: Fieldbus -> AXF (CiA402 modes) -> DRV (control loops) -> HWL -> motor.
- **Top object**: `theDrive` / `theDrvi`, class `CDrive : public CBasDrive`
  (`src/LXM16D_PLUS/func/DRV/drv.hpp`).
- **Scheduler**: MTU6 62.5 us ISR -> `HosSched_Task62us` -> `theDrvi->TaskNNus()`.
  Task ladder: `Task62us` (current + speed loop), `Task125us` (Rtu/FFT),
  `Task250us` (position loop + extended), `Task1ms` (state/diag), `MainLoop` (background).
- **Control classes**: `CCurrentCtrl` (DRVC), `CSpeedCtrl` + `CPositionCtrl` (DRVP),
  all members of `CDrive`.
- **Parameters**: `theParamCtrlGlob` + `theParamCtrlSet[3]`, read by direct global
  dereference each cycle (not latched).

## Two baselines

The codebase has a **legacy baseline** (inherited LXM16D platform + most DRV code:
`init()/start()` + `TaskNNus()`, direct global params, `virtual`, `new`) and a
**ModuleName target style** (the aspirational `Init/Start/Calculate/Stop` template). The
agent classifies each file and never audits legacy code against the target rules.

## Structure

```
code_architecture_agent/
├── code-architecture-agent.agent.md   ← Main agent definition (load this in Copilot)
├── README.md                          ← This file
└── skills/
    ├── module-analyzer/
    │   └── SKILL.md    ← Single-module structural profile extraction
    ├── control-loop-mapper/
    │   └── SKILL.md    ← Task-cycle topology and control cascade mapping
    ├── dependency-tracer/
    │   └── SKILL.md    ← Cross-module coupling and signal provenance
    └── compliance-checker/
        └── SKILL.md    ← Coding standard and MISRA watch-list audit
```

## Skill Routing Quick Reference

| Ask | Skill |
|---|---|
| "What does `CSpeedCtrl` do?" | `module-analyzer` |
| "Show the full cascade loop diagram" | `control-loop-mapper` |
| "Who reads `theParamCtrlGlob.uiKpIq`?" | `dependency-tracer` |
| "Check naming in `drvfilter.cpp`" | `compliance-checker` |

## Reference

- Top drive class: `src/LXM16D_PLUS/func/DRV/drv.hpp` (`CDrive`)
- Control headers: `drvcurrentctrl.hpp` / `drvspeedctrl.hpp` / `drvpositionctrl.hpp`
- Task cycle: `src/DRVT/drvtaskcycle.cpp`
- Scheduler: `src/LXM16D_PLUS/core/HOS/hosSched.cpp`; ISR entry: `LXM18H_IAR960/src/hal_entry.c`
- Startup: `src/LXM16D_PLUS/core/BAS/basMain.cpp`
- Parameter structs: `src/LXM16D_PLUS/INCLUDE/param_user.h`
- Target template (aspirational): `.aiMotion/reference_base/Coding_Standard/ModuleName.hpp` + `ModuleName.cpp`
- Modular Design Guidance v2.2 (binary .docx — extract text before citing): `.aiMotion/reference_base/Coding_Standard/Servo_Drive_FW_modular_Design_Guidance_v2.2.docx`
- C/C++ style rules: `.github/instructions/servo-cpp-naming.instructions.md`
- Team safety constitution: `.github/copilot-instructions.md`
- Related agent: `.aiMotion/agent/function-safety-agent/function-safety-agent.agent.md`