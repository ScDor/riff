from pathlib import Path

import pytest
from git import Repo
from typer.testing import CliRunner

from riff.riff import app, filter_violations
from riff.violation import Violation


@pytest.mark.parametrize(
    ("modified_lines", "expected_violation_count", "always_fail_on"),
    [
        pytest.param({}, 0, None, id="nothing changed"),
        pytest.param({3}, 0, None, id="unrelated lines changed"),
        pytest.param({1}, 1, None, id="violation 1 line changed"),
        pytest.param({1, 3}, 1, None, id="violation 1 line changed, and unrelated"),
        pytest.param({1, 2}, 2, None, id="violation 1+2 lines changed"),
        pytest.param(
            {1, 2, 3}, 2, None, id="violation 1+2 lines changed, and unrelated"
        ),
        pytest.param({}, 1, {"E1"}, id="nothing changed, always fail on E1"),
        pytest.param({2}, 2, {"E1"}, id="line 1 changed, always fail on E2"),
        pytest.param({}, 2, {"E1", "E2"}, id="nothing changed, always fail on E1,E2"),
        pytest.param(
            {3}, 2, {"E1", "E2"}, id="unrelated line changed, always fail on E1,E2"
        ),
        pytest.param(
            {1, 2}, 2, {"E1", "E2"}, id="1+2 lines changed, always fail on E1,E2"
        ),
    ],
)
def test_filter_violations(
    modified_lines: set[int],
    expected_violation_count: int,
    always_fail_on: set[str] | None,
) -> None:
    violations = [
        Violation(
            error_code="E1",
            path=Path("file1.py"),
            line_start=1,
            message="Violation 1",
            linter_name="Linter 1",
        ),
        Violation(
            error_code="E2",
            path=Path("file1.py"),
            line_start=2,
            message="Violation 2",
            linter_name="Linter 2",
        ),
    ]
    git_modified_lines = {
        Path("file1.py"): modified_lines,
    }

    result = filter_violations(violations, git_modified_lines, always_fail_on)
    modified_lines_result = {violation.line_start for violation in result}

    assert len(result) == expected_violation_count
    assert len(modified_lines_result) == expected_violation_count


@pytest.mark.parametrize(
    ("options", "status"),
    [
        ([], 0),
        (["--always-fail-on", "F401"], 1),
        (["--always-fail-on", "F841"], 0),
        (["--always-fail-on", "F401", "--always-fail-on", "F841"], 1),
        (["--always-fail-on", "F841", "--always-fail-on", "F401"], 1),
    ],
)
def test_cli_filters_existing_violation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, options: list[str], status: int
) -> None:
    monkeypatch.chdir(tmp_path)
    repo = Repo.init(tmp_path)
    source = tmp_path / "example.py"
    source.write_text("import os\n", encoding="utf-8")
    repo.index.add([source.name])
    repo.index.commit("Initial import")
    source.write_text("import os\nvalue = 1\n", encoding="utf-8")

    result = CliRunner().invoke(
        app,
        [
            "--base-branch",
            "HEAD",
            *options,
            "--isolated",
            "--select",
            "F401",
            source.name,
        ],
    )
    assert result.exit_code == status, result.output
    if status:
        assert "Found 1 ruff violations" in result.output
