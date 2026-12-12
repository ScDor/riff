import subprocess
from pathlib import Path

import pytest

from riff.ruff import RuffError, run_ruff, validate_ruff_installation


def test_run_ruff_returns_findings(tmp_path: Path) -> None:
    source = tmp_path / "example file.py"
    source.write_text("import os\n")
    (finding,) = run_ruff(["check", "--isolated", "--select", "F401", str(source)])
    assert finding.error_code == "F401"
    assert finding.path == source
    assert finding.line_start == 1


def test_stderr_takes_precedence_over_findings(monkeypatch: pytest.MonkeyPatch) -> None:
    result = subprocess.CompletedProcess(["ruff"], 0, "not JSON", "warning")
    monkeypatch.setattr(subprocess, "run", lambda *_args, **_kwargs: result)
    with pytest.raises(RuffError):
        run_ruff([])


def test_rejects_output_format() -> None:
    with pytest.raises(RuffError):
        run_ruff(["--output-format", "text"])


def test_missing_ruff(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(RuffError):
        validate_ruff_installation()
