[CmdletBinding()]
param([string]$RunId, [switch]$Json, [switch]$Diagnosis, [string]$PythonExe)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'memoria-bootstrap\tools\agentops\shell.ps1')
$python = Resolve-AgentOpsPython -RepoRoot $PSScriptRoot -Explicit $PythonExe
$action = if ($Diagnosis) { 'audit' } else { 'status' }
$invoke = @('-B', (Join-Path $PSScriptRoot 'memoria-bootstrap\tools\agentops\session.py'), $action, '--repo-root', $PSScriptRoot)
if ($RunId) { $invoke += @('--run-id', $RunId) }
if ($Json) { $invoke += '--json' }
& $python @invoke
if ($LASTEXITCODE -ne 0) { throw "AgentOps status unavailable (exit $LASTEXITCODE)." }
