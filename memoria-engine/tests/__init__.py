"""Test package: always exercise the code of the checkout that holds these tests."""
import os
import sys
from pathlib import Path

_CODE = str(Path(__file__).resolve().parents[1] / "code")
sys.path.insert(0, _CODE)
# Inherited by the launcher and Python subprocesses started by the tests.
os.environ["PYTHONPATH"] = os.pathsep.join(filter(None, [_CODE, os.environ.get("PYTHONPATH")]))
