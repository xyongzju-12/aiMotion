#requires -Version 7.4
# Offline contract examples. All identities and hashes below are synthetic.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$gate = Join-Path $PSScriptRoot '../scripts/test-fw-ci-gate.ps1'
$pwsh = (Get-Process -Id $PID).Path
$dir = Join-Path ([IO.Path]::GetTempPath()) ("fw-ci-" + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $dir
$contextPath = Join-Path $dir 'context.json'
$buildPath = Join-Path $dir 'build.json'
$regressionPath = Join-Path $dir 'regression.json'

function Check-Example([string] $Label, [scriptblock] $Change, [string] $Verdict, [int] $Code) {
    $identity = @{ repository='sample/firmware'; event='pull_request'; sha=('a' * 40); run_id='1'; attempt=1; configuration='demo' }
    $context = @{ identity=$identity.Clone(); authorized=$true; suite='arithmetic'; expected_assertions=2; mandatory_cases=@('zero','one') }
    $build = @{ identity=$identity.Clone(); status='passed'; exit_code=0; image_bytes=8; image_sha256=('b' * 64) }
    $regression = @{ identity=$identity.Clone(); status='passed'; exit_code=0; suite='arithmetic'; passed_cases=@('zero','one'); total=2; passed=2; failed=0 }
    & $Change
    $context | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $contextPath
    $build | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $buildPath
    $regression | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $regressionPath
    $output = & $pwsh -NoProfile -File $gate -ContextPath $contextPath -BuildPath $buildPath -RegressionPath $regressionPath
    $actual = $LASTEXITCODE
    $report = $output | ConvertFrom-Json
    if ($actual -ne $Code -or $report.verdict -cne $Verdict) {
        throw "$Label expected $Verdict/$Code, received $output (exit $actual)"
    }
    Write-Output "$Label -> $Verdict ($Code)"
}

try {
    Check-Example 'complete run' {} 'PASS' 0
    Check-Example 'untrusted source' { $context.authorized=$false } 'BLOCKED' 2
    Check-Example 'compiler failure' { $build.status='failed'; $build.exit_code=1 } 'FAIL' 1
    Check-Example 'failed assertion' { $regression.failed=1; $regression.passed=1 } 'FAIL' 1
    Check-Example 'skipped simulator' { $regression.status='skipped'; $regression.exit_code=$null } 'BLOCKED' 2
    Check-Example 'wrong commit' { $build.identity.sha=('c' * 40) } 'BLOCKED' 2
    Check-Example 'old attempt' { $regression.identity.attempt=2 } 'BLOCKED' 2
    Check-Example 'missing case' { $regression.passed_cases=@('zero') } 'BLOCKED' 2
    Check-Example 'truncated summary' { $regression.total=1; $regression.passed=1 } 'BLOCKED' 2
    Check-Example 'missing status' { $build.Remove('status') } 'BLOCKED' 2
} finally {
    foreach ($file in $contextPath, $buildPath, $regressionPath) {
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    }
    [IO.Directory]::Delete($dir)
}
