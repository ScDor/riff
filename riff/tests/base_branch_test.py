from pathlib import Path

import pytest
from git import Repo
from git.exc import GitCommandError
from typer.testing import CliRunner

from riff.riff import app


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    monkeypatch.chdir(tmp_path)
    repo = Repo.init(tmp_path, initial_branch="topic")
    repo.index.commit("Clean base")
    Path("example.py").write_text("import os\n", encoding="utf-8")
    repo.index.add(["example.py"])
    repo.index.commit("Add an unused import")
    return repo


def test_master_only_on_origin(repo: Repo) -> None:
    repo.git.update_ref("refs/remotes/origin/master", "HEAD~1")
    repo.git.update_ref("refs/remotes/upstream/main", "HEAD")
    repo.create_head("main")
    repo.create_head("origin/master")

    result = CliRunner().invoke(app, ["--isolated", "example.py"])

    assert "Found 1 ruff violations" in result.stdout, result.exception
    assert result.exit_code == 1


@pytest.mark.parametrize("with_master", [False, True])
def test_prefer_origin_main(repo: Repo, with_master: bool) -> None:
    repo.git.update_ref("refs/remotes/origin/main", "HEAD")
    repo.create_head("origin/main", "HEAD~1")
    if with_master:
        repo.git.update_ref("refs/remotes/origin/master", "HEAD~1")

    result = CliRunner().invoke(app, ["--isolated", "example.py"])

    assert result.exit_code == 0, result.exception


def test_missing_origin_refs_preserve_git_error(repo: Repo) -> None:
    repo.create_head("master")
    repo.git.update_ref("refs/remotes/upstream/master", "HEAD")

    result = CliRunner().invoke(app, ["--isolated", "example.py"])

    assert isinstance(result.exception, GitCommandError)
    assert "origin/main" in str(result.exception)


@pytest.mark.parametrize("base", ["HEAD~1", "origin/main"])
def test_explicit_base_wins_over_detection(repo: Repo, base: str) -> None:
    repo.git.update_ref("refs/remotes/origin/master", "HEAD")
    repo.create_head("origin/main", "HEAD~1")

    result = CliRunner().invoke(
        app, ["--base-branch", base, "--isolated", "example.py"]
    )

    assert "Found 1 ruff violations" in result.stdout, result.exception
    assert result.exit_code == 1


def test_linked_worktree(
    repo: Repo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo.git.update_ref("refs/remotes/origin/master", "HEAD~1")
    worktree = tmp_path / "linked"
    repo.git.worktree("add", "--detach", worktree, "HEAD")
    monkeypatch.chdir(worktree)

    result = CliRunner().invoke(app, ["--isolated", "example.py"])

    assert "Found 1 ruff violations" in result.stdout, result.exception
    assert result.exit_code == 1
