import json
import os
from pathlib import Path

import pytest
from git import Repo
from typer.testing import CliRunner, Result

from riff.riff import app


@pytest.fixture
def source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    repo = Repo.init(tmp_path)
    path = tmp_path / "example.py"
    path.write_text("import os\n")
    repo.index.add([path.name])
    repo.index.commit("Baseline")
    path.write_text("import os\nimport sys\n")
    return path


def run_riff(source: Path, *options: str) -> Result:
    return CliRunner().invoke(
        app, [*options, "--base-branch", "HEAD", "--isolated", os.path.relpath(source)]
    )


@pytest.mark.parametrize("options", [["--format", "json"], ["--output-format=json"]])
def test_json_output(source: Path, options: list[str]) -> None:
    result = run_riff(source, *options)
    assert result.exit_code == 1
    (diagnostic,) = json.loads(result.stdout)
    assert diagnostic["filename"] == str(source)
    assert diagnostic["code"] == "F401"
    assert diagnostic["location"] == {"row": 2, "column": 8}
    assert diagnostic["fix"]["edits"]


@pytest.mark.parametrize("contents", ["import os\n", "import os\nx = 1\n"])
def test_empty_json(source: Path, contents: str) -> None:
    source.write_text(contents)
    result = run_riff(source, "--format=json")
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []


@pytest.mark.parametrize(
    "options", [[], ["--format=text"], ["--output-format", "text"]]
)
def test_text_output(source: Path, options: list[str]) -> None:
    result = run_riff(source, *options, "--print-github-annotation")
    assert result.exit_code == 1
    assert result.stdout.startswith(
        "Found 1 ruff violations:\n::error file=example.py,line=2,"
    )


@pytest.mark.parametrize("directory", [".", "src"])
def test_json_with_annotations(
    source: Path, directory: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    cwd = source.parent / directory
    cwd.mkdir(exist_ok=True)
    monkeypatch.chdir(cwd)
    result = run_riff(source, "--format=json", "--print-github-annotation")
    assert result.exit_code == 1
    assert len(json.loads(result.stdout)) == 1
    assert "::error file=example.py,line=2," in result.stderr


def test_annotation_in_linked_worktree(
    source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout = source.parent / "linked"
    Repo(source.parent).git.worktree("add", "--detach", checkout, "HEAD")
    monkeypatch.chdir(checkout)
    target = checkout / source.name
    target.write_text("\nimport sys\n")
    result = run_riff(target, "--print-github-annotation", "--always-fail-on", "F401")
    assert result.exit_code == 1
    assert "::error file=example.py,line=2," in result.stdout


def test_json_includes_always_fail_on(source: Path) -> None:
    result = run_riff(source, "--output-format", "json", "--always-fail-on", "F401")
    assert result.exit_code == 1
    assert [item["location"]["row"] for item in json.loads(result.stdout)] == [1, 2]


@pytest.mark.parametrize(
    "options", [[], ["--output-format", "text"], ["--format=json"]]
)
def test_redirected_ruff_report_is_not_clean(source: Path, options: list[str]) -> None:
    result = run_riff(source, *options, "--output-file", "report.json")
    assert result.exit_code == 1
    assert not result.stdout
    assert "Expected JSON on Ruff's stdout" in result.stderr


def test_ruff_warning_takes_precedence_over_empty_json(source: Path) -> None:
    # Ruff warns about these conflicting docstring rules even with no findings.
    result = run_riff(source, "--format=json", "--select", "D203,D211")
    assert result.exit_code == 1
    assert not result.stdout


def test_invalid_format() -> None:
    result = CliRunner().invoke(app, ["--format", "xml"])
    usage_error = 2
    assert result.exit_code == usage_error
    assert not result.stdout
