# Stable product CLI entry point. No Codex, no Python module fallback.
# Intentionally not an advanced script: preserve native flags such as --manifest.
$ErrorActionPreference = 'Stop'
$launcher = Join-Path $PSScriptRoot 'memoria-engine\.venv\Scripts\memoria.exe'
if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw "CLI memoria.exe missing at $launcher. Repair the existing product installation; no fallback."
}
& $launcher @args
# Propagate exit code to the invoking shell without changing global PATH or cwd.
exit $LASTEXITCODE
