"""Exercise the same read-only hk hook used by mise focus."""

import os
import shutil
import subprocess
from pathlib import Path
from unittest import SkipTest

import pytest
from git import Repo


@pytest.mark.parametrize("setting", ["fix", "fix-only"])
def test_focus_preserves_source(tmp_path: Path, setting: str) -> None:
    """Configured Ruff fixes must still report findings without editing files."""
    hk = shutil.which("hk")
    if hk is None:
        message = "hk unavailable (the minimum-Python job installs only uv)"
        raise SkipTest(message)
    root = Path(__file__).resolve().parents[2]
    Repo.init(tmp_path)
    shutil.copyfile(root / "hk.pkl", tmp_path / "hk.pkl")
    (tmp_path / "ruff.toml").write_text(f"{setting} = true\n")
    source = tmp_path / "example.py"
    original = b"import os\n"
    source.write_bytes(original)

    result = subprocess.run(  # noqa: S603 - installed hk, fixed arguments
        [
            hk,
            "run",
            "pre-commit",
            "--check",
            "--no-stage",
            "--stash",
            "none",
            "--",
            source.name,
        ],
        cwd=tmp_path,
        env={**os.environ, "UV_PROJECT": str(root)},
        capture_output=True,
        check=False,
    )
    if source.read_bytes() != original:
        message = f"Focus edited the source with {setting} enabled"
        raise AssertionError(message)
    if result.returncode == 0 or b"F401" not in result.stdout + result.stderr:
        message = f"Expected focus to reject the unused import: {result!r}"
        raise AssertionError(message)
