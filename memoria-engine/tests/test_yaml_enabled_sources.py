import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("registry", "expected"),
    [
        ("enabled_sources:\n- beta\n- alpha\nsources:\n- id: disabled\n- id: alpha\n", ["beta", "alpha"]),
        ("enabled_sources: []\nsources:\n- id: disabled\n", []),
        ("enabled_sources:\n- beta\n- beta\n- alpha\n- gamma\nsources:\n- id: disabled\n", ["beta", "alpha"]),
    ],
)
def test_enabled_sources_are_used_before_definitions(tmp_path, registry, expected):
    shell = shutil.which("powershell") or shutil.which("pwsh")
    if not shell:
        pytest.skip("PowerShell non disponibile")
    fixture = tmp_path / "registry.yaml"
    fixture.write_text(registry, encoding="utf-8")
    script = Path(__file__).resolve().parents[1] / "scripts" / "memoria.ps1"
    command = """
$ErrorActionPreference = 'Stop'
$tokens = $null
$errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($env:TEST_SCRIPT, [ref]$tokens, [ref]$errors)
$function = $ast.Find({ param($node)
    $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Get-YamlSourceIds'
}, $true)
if ($null -eq $function) { throw 'Function missing' }
. ([scriptblock]::Create($function.Extent.Text))
$ids = @(Get-YamlSourceIds -Path $env:TEST_REGISTRY -MaxItems 2)
ConvertTo-Json -InputObject $ids -Compress
"""
    result = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-Command", command],
        env={**os.environ, "TEST_SCRIPT": str(script), "TEST_REGISTRY": str(fixture)},
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == expected
