# LXM18ME Project Reference for the Functional Test Agent

## Build and toolchain

| Item | Value |
|---|---|
| Project root | `D:\WorkSpace\WorkAi_Local\LXM18ME_FULL` |
| Build entry | `00_Project_LXM18ME/build.ps1` (Debug only) |
| Compiler | IAR EW ARM 10.10.2 (`iccarm` 10.10.2.628) |
| Linker | `ilinkarm` (IAR) |
| Simulator | `CSpyBat.exe` + `arm\bin\armsim2.dll` + `arm\bin\armproc.dll` |
| Packaging | `D:\convert\ConvertE.exe` v3.0522 (after build, not needed for tests) |
| Version | 25002, derived from `00_SysConfigs/DRV_VerDefine.h` |

## Real-source rules

- Compile `30_DSP_Lib/DSP_MathFunction.c` and other source-built modules with
  the project defines: `_RENESAS_RZN_`, `ETHERCAT_ENABLE`, `SND_LXM18ME_EN`,
  `TYPE_AS770`, `CORE_RS_RZN2`, `SYN_APP_BOOT_ENABLE`.
- Include paths: `10_TopSchedule`, `30_DSP_Lib` (add more as needed).
- Do **not** test the 9 untracked `.c` under `31_FocCurLoop`, `33_EncodeDecode`,
  `35_PrmIdentify`; the firmware links their `.o` from `03_CtrlLib`. Mark them
  `source-opaque`.
- `FPGA/` is excluded from the build and from functional tests.

## Simulator recipe

```powershell
iccarm <unit.c> --cpu Cortex-R52 --fpu VFPv5 --endian little --debug `
  --dlib_config C:\iar\ewarm-10.10.2\arm\inc\c\DLib_Config_Normal.h `
  --function_sections -I <10_TopSchedule> -I <30_DSP_Lib> -D_RENESAS_RZN_ ... -o unit.o

ilinkarm harness.o unit.o --config sim.icf --semihosting -o test.out

CSpyBat.exe armproc.dll armsim2.dll test.out `
  --plugin=armLibsupportUniversal.dll --timeout 120000 `
  --code_coverage_file coverage.txt `
  --backend --cpu=Cortex-R52 --fpu=VFPv5 --endian=little
```

Minimal `sim.icf` used by the example:

```
define memory mem with size = 4G;
define region RAM = mem:[from 0x00000000 to 0x000FFFFF];
define block CSTACK with size = 0x4000 { };
define block HEAP with size = 0x4000 { };
initialize by copy { readwrite };
do not initialize { section .noinit };
place in RAM { readonly, readwrite, block CSTACK, block HEAP };
```

## Firmware artifacts

| Artifact | Property |
|---|---|
| `AS770N_RZN2.bin` | deterministic for the same source/toolchain |
| `LXM18M_V025002_<date>.bin` | copy of the raw image |
| `..._as.bin` | AES128, deterministic for the same input |
| `..._a.bin` | custom encryption, random salt, **not** byte-reproducible |

Use the raw bin or `_as` hash as the candidate identity; never use `_a` for
cross-build comparison.

## Feature example

`examples/power-of-two/` verifies `Mlib_CheckPowerOf2` / `Mlib_Srhbiton`:

- 2631 cases, 100% unit coverage, mutation test fails with 1528 cases;
- hardening fix `((Uint32)1u << BitNo)` is binary-neutral;
- out-of-contract risk: non-power resolution yields shift 24.

## Constraints

- No production source edits; defects go to Dev.
- No hardware motion without bench authorization and limits/STO.
- HIL tests must record board revision, load, probe, instrument and window.
- Safety (STO, safe state, SIL/PL) is out of scope; route to `function-safety-agent`.
