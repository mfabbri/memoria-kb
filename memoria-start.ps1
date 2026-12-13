# Development only. Research uses .\memoria.ps1, independently of Codex.
$ErrorActionPreference = 'Stop'
if ($args.Count -ne 0) { throw 'Development launcher: no custom routing options. Use Codex native controls explicitly if needed.' }
$oldPath = $env:Path
Push-Location $PSScriptRoot
try {
    $portable = Join-Path $PSScriptRoot 'memoria-engine\tools\pwsh'
    if (Test-Path (Join-Path $portable 'pwsh.exe')) { $env:Path = "$portable;$oldPath" }
    & codex 'Leggi AGENTS.md e memoria-bootstrap/docs/current-next-increment.md. Esegui solo il lavoro autorizzato; non aprire un nuovo sviluppo se il prossimo obiettivo e di ricerca. Fermati a risultato verificabile o gate umano.'
    $code = $LASTEXITCODE
} finally {
    $env:Path = $oldPath
    Pop-Location
}
exit $code
