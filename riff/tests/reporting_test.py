from pathlib import Path

import pytest
from git import Repo
from typer.testing import CliRunner

from riff.riff import app


@pytest.mark.parametrize(
    ("config", "options"),
    [
        ("fix = true", []),
        ("fix-only = true", []),
        ("fix = true", ["--no-fix-only"]),
        ("fix-only = true", ["--no-fix"]),
        ("fix = true", ["--no-fix", "--no-fix-only"]),
    ],
)
def test_reporting_preserves_source(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    config: str,
    options: list[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    repo = Repo.init(tmp_path)
    source = tmp_path / "example.py"
    source.write_bytes(b"import os\n")
    repo.index.add(["example.py"])
    repo.index.commit("base")
    (tmp_path / "ruff.toml").write_text(config)
    original = b"import os\nimport sys\n"
    source.write_bytes(original)

    result = CliRunner().invoke(
        app, ["--base-branch", "HEAD", "--select", "F401", *options, "."]
    )

    assert source.read_bytes() == original
    assert result.exit_code == 1
    assert "Found 1 ruff violations" in result.stdout
