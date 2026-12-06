#requires -Version 7.4
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string] $ContextPath,
    [Parameter(Mandatory)][string] $BuildPath,
    [Parameter(Mandatory)][string] $RegressionPath
)

$ErrorActionPreference = 'Stop'

function Read-Record([string] $Path) {
    Get-Content -LiteralPath $Path -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
}

function Complete-Gate([string] $Verdict, [string] $Reason, [int] $Code) {
    [ordered]@{ verdict = $Verdict; reason = $Reason } | ConvertTo-Json -Compress
    exit $Code
}

try {
    $context = Read-Record $ContextPath
    $build = Read-Record $BuildPath
    $regression = Read-Record $RegressionPath
    $schema = Join-Path $PSScriptRoot '../schemas/gate-input.schema.json'
    $json = @{ context = $context; build = $build; regression = $regression } | ConvertTo-Json -Depth 8
    if (!(Test-Json -Json $json -SchemaFile $schema -ErrorAction SilentlyContinue)) {
        Complete-Gate 'BLOCKED' 'Input does not satisfy the gate schema.' 2
    }
    if (!$context.authorized) { Complete-Gate 'BLOCKED' 'Untrusted event.' 2 }
    foreach ($record in $build, $regression) {
        foreach ($field in $context.identity.Keys) {
            if ($context.identity[$field] -cne $record.identity[$field]) {
                Complete-Gate 'BLOCKED' "Run identity mismatch: $field" 2
            }
        }
    }
    if ($regression.suite -cne $context.suite) { Complete-Gate 'BLOCKED' 'Wrong regression suite.' 2 }
    foreach ($record in $build, $regression) {
        if ($record.status -ceq 'failed') { Complete-Gate 'FAIL' 'IAR build or C-SPY regression failed.' 1 }
        if ($record.status -cne 'passed' -or $null -eq $record.exit_code) {
            Complete-Gate 'BLOCKED' 'Execution incomplete.' 2
        }
        if ($record.exit_code -ne 0) { Complete-Gate 'FAIL' 'Nonzero tool exit.' 1 }
    }
    if ($build.image_bytes -le 0 -or !$build.image_sha256) { Complete-Gate 'BLOCKED' 'No raw build image evidence.' 2 }
    if ($regression.failed -gt 0) { Complete-Gate 'FAIL' 'Mandatory assertion failed.' 1 }
    if ($regression.total -ne $context.expected_assertions -or $regression.passed -ne $regression.total) {
        Complete-Gate 'BLOCKED' 'Incomplete assertion summary.' 2
    }
    foreach ($case in $context.mandatory_cases) {
        if ($regression.passed_cases -cnotcontains $case) { Complete-Gate 'BLOCKED' "Missing mandatory case: $case" 2 }
    }
    Complete-Gate 'PASS' 'IAR build and C-SPY regression passed for the requested run.' 0
} catch {
    Complete-Gate 'BLOCKED' $_.Exception.Message 2
}
