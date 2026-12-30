param(
    [Parameter(Mandatory = $true)]
    [string]$RuntimeVenv,
    [Parameter(Mandatory = $true)]
    [string]$TempRoot
)

$ErrorActionPreference = 'Stop'
$engineRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$worktreeRoot = Split-Path $engineRoot -Parent
$runtimeRoot = (Resolve-Path -LiteralPath $RuntimeVenv).Path
$resolvedTempRoot = [System.IO.Path]::GetFullPath($TempRoot)
$python = Join-Path $runtimeRoot 'Scripts\python.exe'
$launcher = Join-Path $runtimeRoot 'Scripts\memoria.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or
    -not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw 'RuntimeVenv must contain Scripts\python.exe and Scripts\memoria.exe.'
}
if ($runtimeRoot.StartsWith($engineRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'RuntimeVenv must be outside the target worktree engine directory.'
}
if ($resolvedTempRoot.StartsWith($worktreeRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'TempRoot must be outside the target worktree.'
}
New-Item -ItemType Directory -Force -Path $resolvedTempRoot | Out-Null

$venvLink = Join-Path $engineRoot '.venv'
if (Test-Path -LiteralPath $venvLink) {
    $linkItem = Get-Item -LiteralPath $venvLink
    $linkTarget = if ($linkItem.Target -is [array]) { $linkItem.Target[0] } else { $linkItem.Target }
    if ($linkItem.LinkType -ne 'Junction' -or
        -not [string]::Equals($linkTarget, $runtimeRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to replace existing worktree runtime path: $venvLink"
    }
} else {
    New-Item -ItemType Junction -Path $venvLink -Target $runtimeRoot | Out-Null
}

$codePath = Join-Path $engineRoot 'code'
$testsPath = Join-Path $engineRoot 'tests'
$existingPythonPath = $env:PYTHONPATH
$pythonPaths = @($codePath, $testsPath)
if (-not [string]::IsNullOrWhiteSpace($existingPythonPath)) {
    $pythonPaths += $existingPythonPath -split [System.IO.Path]::PathSeparator
}
$env:PYTHONPATH = $pythonPaths -join [System.IO.Path]::PathSeparator
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHON = $python
$env:MEMORIA_WORKTREE_ROOT = $worktreeRoot
$env:TEMP = $resolvedTempRoot
$env:TMP = $resolvedTempRoot

$probe = @'
import importlib
import json
import os
import sys
from pathlib import Path

root = Path(os.environ["MEMORIA_WORKTREE_ROOT"]).resolve()
modules = [
    importlib.import_module("caduti_fonti_report.memoria_cli"),
    importlib.import_module("caduti_fonti_report.memoria_ops_session"),
]
paths = [Path(module.__file__).resolve() for module in modules]
engine = (root / "memoria-engine").resolve()
if any(not path.is_relative_to(engine) for path in paths):
    raise SystemExit("Imported Me.Mo.Ri.A. module is outside the target worktree")
print(json.dumps({"python": str(Path(sys.executable).resolve()),
                  "modules": [str(path) for path in paths],
                  "temp": os.environ.get("TEMP")}, ensure_ascii=True))
'@
& $python -c $probe
if ($LASTEXITCODE -ne 0) {
    throw 'Worktree runtime provenance check failed.'
}
& $launcher --help *> $null
if ($LASTEXITCODE -ne 0) {
    throw 'Shared memoria launcher could not start.'
}
