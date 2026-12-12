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
    result = subprocess.CompletedProcess(["ruff"], 0, "[]", "warning")
    monkeypatch.setattr("riff.ruff.parse_ruff_output", pytest.fail)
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


@pytest.mark.parametrize(
    ("status", "output"),
    [(-9, ""), (1, ""), (2, ""), (0, "{}"), (0, "[null]"), (0, "[1]")],
)
def test_invalid_check_result(
    monkeypatch: pytest.MonkeyPatch, status: int, output: str
) -> None:
    result = subprocess.CompletedProcess(["ruff"], status, output, "")
    monkeypatch.setattr(subprocess, "run", lambda *_args, **_kwargs: result)
    with pytest.raises(RuffError):
        run_ruff([])


@pytest.mark.parametrize("option", ["--show-files", "--statistics"])
def test_non_findings_output(tmp_path: Path, option: str) -> None:
    source = tmp_path / "example.py"
    source.write_text("import os\n")
    with pytest.raises(RuffError):
        run_ruff(["--isolated", option, str(source)])


def test_failed_version_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args: object, **_kwargs: object) -> None:
        raise subprocess.CalledProcessError(2, ["ruff", "--version"])

    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.raises(RuffError):
        validate_ruff_installation()


def test_utf8_finding(tmp_path: Path) -> None:
    source = tmp_path / "example.py"
    source.write_text("import café\n", encoding="utf-8")
    (finding,) = run_ruff(["--isolated", "--select", "F401", str(source)])
    assert "café" in finding.message


@pytest.mark.parametrize("flag", ["--fix", "--fix-only"])
def test_explicit_fix_mode_is_forwarded(
    monkeypatch: pytest.MonkeyPatch, flag: str
) -> None:
    def capture(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess:
        assert flag in command
        assert "--no-fix" not in command
        assert "--no-fix-only" not in command
        return subprocess.CompletedProcess(command, 0, "[]")

    monkeypatch.setattr(subprocess, "run", capture)
    run_ruff([flag, "example.py"])
