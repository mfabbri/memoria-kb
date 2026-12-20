# Local operations use the existing product CLI. No implicit Codex launch.
param(
    [ValidateSet('status','start','resume','check')]
    [string] $Mode = 'status',
    [ValidateSet('economy','standard','expert')]
    [string] $Tier = 'economy',
    [string] $Task,
    [string] $Reason,
    [string] $SessionId,
    [switch] $Check,
    [string[]] $RequireFile = @()
)
$ErrorActionPreference = 'Stop'
foreach ($file in $RequireFile) {
    $resolved = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot $file))
    $root = [System.IO.Path]::GetFullPath($PSScriptRoot) + [System.IO.Path]::DirectorySeparatorChar
    if (-not $resolved.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase) -or
        -not (Test-Path -LiteralPath $resolved -PathType Leaf)) {
        throw "Required repository file unavailable: $file"
    }
}
$cliArgs = @('ops', '--root', $PSScriptRoot)
if ($Check -or $Mode -eq 'check') {
    $cliArgs += 'doctor'
} elseif ($Mode -eq 'start') {
    $cliArgs += @('session', 'start', '--tier', $Tier)
    if ($Task) { $cliArgs += @('--task', $Task) }
    if ($Reason) { $cliArgs += @('--reason', $Reason) }
} elseif ($Mode -eq 'resume') {
    if (-not $SessionId) { throw 'SessionId is required for resume.' }
    $cliArgs += @('session', 'resume', $SessionId)
} else {
    $cliArgs += 'status'
}
& (Join-Path $PSScriptRoot 'memoria.ps1') @cliArgs
exit $LASTEXITCODE
