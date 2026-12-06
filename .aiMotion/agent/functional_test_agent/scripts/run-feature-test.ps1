# -*- coding: utf-8 -*-
<#
.SYNOPSIS
    Generic functional-test runner: compile the real unit + harness, link, run on
    the IAR Cortex-R52 simulator, collect coverage, and gate on RESULT: PASS.

.DESCRIPTION
    This is the reference implementation used by the Functional Test Agent.
    Defaults point at the encoder power-of-two example in .feature_test.

    It never writes to the production source tree: objects, images, logs and
    coverage go to -OutDir.

.PARAMETER Project
    Firmware project root (read-only input).

.PARAMETER Unit
    Real source file under test.

.PARAMETER Harness
    Test harness C file (prints TESTCASE/SUMMARY/RESULT lines).

.PARAMETER Icf
    Linker configuration for the simulator.

.PARAMETER OutDir
    Build/evidence directory.

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\run-feature-test.ps1
#>
param(
    [string]$Project = "D:\WorkSpace\WorkAi_Local\LXM18ME_FULL",
    [string]$Unit = "D:\WorkSpace\WorkAi_Local\LXM18ME_FULL\30_DSP_Lib\DSP_MathFunction.c",
    [string]$Harness = "D:\WorkSpace\WorkAi_Local\.feature_test\src\test_power_of_two.c",
    [string]$Icf = "D:\WorkSpace\WorkAi_Local\.feature_test\simtest\sim.icf",
    [string]$OutDir = "D:\WorkSpace\WorkAi_Local\.feature_test\build",
    [string]$Iar = "C:\iar\ewarm-10.10.2"
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$cc = Join-Path $Iar "arm\bin\iccarm.exe"
$ld = Join-Path $Iar "arm\bin\ilinkarm.exe"
$cspy = Join-Path $Iar "common\bin\CSpyBat.exe"
$dlib = Join-Path $Iar "arm\inc\c\DLib_Config_Normal.h"

foreach ($p in @($cc, $ld, $cspy, $dlib, $Unit, $Harness, $Icf)) {
    if (-not (Test-Path $p)) { throw "missing: $p" }
}

$defs = @('-D_RENESAS_RZN_', '-DETHERCAT_ENABLE', '-DSND_LXM18ME_EN', '-DTYPE_AS770', '-DCORE_RS_RZN2', '-DSYN_APP_BOOT_ENABLE')
$incs = @('-I', (Join-Path $Project '10_TopSchedule'), '-I', (Join-Path $Project '30_DSP_Lib'))
$common = @('--cpu', 'Cortex-R52', '--fpu', 'VFPv5', '--endian', 'little', '--debug',
    '--dlib_config', $dlib, '--function_sections') + $incs + $defs

function Invoke-Tool {
    param([string]$Exe, [string[]]$Arguments, [string]$Label)
    & $Exe @Arguments 2>&1 | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) { throw "$Label failed (exit $LASTEXITCODE)" }
}

$unitObj = Join-Path $OutDir 'unit.o'
$harnessObj = Join-Path $OutDir 'harness.o'
$image = Join-Path $OutDir 'feature-test.out'
$stdout = Join-Path $OutDir 'test.stdout.txt'
$stderr = Join-Path $OutDir 'test.stderr.txt'
$coverage = Join-Path $OutDir 'coverage.txt'

Invoke-Tool $cc ($common + @($Unit, '-o', $unitObj)) "compile unit"
Invoke-Tool $cc ($common + @($Harness, '-o', $harnessObj)) "compile harness"
Invoke-Tool $ld @($harnessObj, $unitObj, '--config', $Icf, '--semihosting', '-o', $image) "link"

$args = @(
    (Join-Path $Iar 'arm\bin\armproc.dll'),
    (Join-Path $Iar 'arm\bin\armsim2.dll'),
    $image,
    ('--plugin=' + (Join-Path $Iar 'arm\bin\armLibsupportUniversal.dll')),
    '--timeout', '120000',
    '--code_coverage_file', $coverage,
    '--backend', '--cpu=Cortex-R52', '--fpu=VFPv5', '--endian=little'
)
$p = Start-Process -FilePath $cspy -ArgumentList $args -NoNewWindow -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
if (-not $p.WaitForExit(180000)) { $p.Kill(); throw "CSpyBat timed out" }

$text = Get-Content $stdout -Raw -Encoding Default
$text | Select-String -Pattern 'SUMMARY|RESULT|RISK' | ForEach-Object { Write-Host $_.Line }

if (Test-Path $coverage) {
    Get-Content $coverage -Encoding UTF8 | Select-String -Pattern 'Function|Module' | ForEach-Object { Write-Host $_.Line }
}

if ($text -notmatch 'RESULT: PASS') {
    Write-Host "[functional-test] FAIL"
    exit 1
}
Write-Host "[functional-test] PASS"
exit 0
