# Internal helper. Operator never invokes Python directly.
function Resolve-AgentOpsPython {
    param([string]$RepoRoot, [string]$Explicit)
    $candidate = if ($Explicit) { $Explicit } else { Join-Path $RepoRoot 'memoria-engine\.venv\Scripts\python.exe' }
    if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) { throw "AgentOps interpreter missing: $candidate. Repair existing venv or use -PythonExe with a known installed Python 3.11+." }
    & $candidate -B -c 'import sys; import tomllib; sys.exit(0 if sys.version_info >= (3,11) else 2)'
    if ($LASTEXITCODE -ne 0) { throw "AgentOps requires Python 3.11+ with tomllib: $candidate" }
    return $candidate
}
