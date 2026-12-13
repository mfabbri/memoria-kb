[CmdletBinding()]
param(
    [ValidateSet('Research','Development')][string]$Mode = 'Research',
    [ValidateSet('Economy','Standard','Expert')][string]$Tier = 'Economy',
    [string]$Task,
    [string]$Reason,
    [string]$DataRoot = 'P:\Comune\Me.Mo.Ri.a',
    [string[]]$RequireFile = @(),
    [switch]$Check,
    [switch]$Continue,
    [string]$PythonExe
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'memoria-bootstrap\tools\agentops\shell.ps1')
$python = Resolve-AgentOpsPython -RepoRoot $PSScriptRoot -Explicit $PythonExe
$action = if ($Check) { 'check' } else { 'start' }
$invoke = @('-B', (Join-Path $PSScriptRoot 'memoria-bootstrap\tools\agentops\session.py'), $action,
    '--repo-root', $PSScriptRoot, '--data-root', $DataRoot, '--mode', $Mode.ToLowerInvariant(), '--tier', $Tier.ToLowerInvariant())
if ($Continue) { $invoke += '--continue-delivery' }
if ($Task) { $invoke += @('--task-b64', [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Task))) }
if ($Reason) { $invoke += @('--reason-b64', [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Reason))) }
foreach ($file in $RequireFile) { $invoke += @('--require-file', $file) }
# AgentOps portable pwsh
$previousPath = $env:Path
$portable = Join-Path $PSScriptRoot 'memoria-engine\tools\pwsh'
try {
    if (Test-Path (Join-Path $portable 'pwsh.exe')) {
        $env:Path = "$portable;$previousPath"
        Write-Host "PowerShell: $portable"
    }
    & $python @invoke
} finally {
    $env:Path = $previousPath
}
if ($LASTEXITCODE -ne 0) { throw "AgentOps exited with code $LASTEXITCODE. See output above; no automatic retry." }
