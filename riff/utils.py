import json
import pprint
from pathlib import Path

import git
import typer
from git.repo import Repo
from unidiff import PatchedFile, PatchSet

from riff.logger import logger
from riff.violation import Violation


def parse_ruff_output(ruff_stdout: str) -> tuple[Violation, ...]:
    """
    This method assumes stderr was empty
    """
    logger.debug(f"{ruff_stdout=}")

    if not ruff_stdout:
        logger.debug("No ruff output, assuming no violations")
        return ()

    try:
        raw_violations = json.loads(ruff_stdout)
    except json.JSONDecodeError:
        logger.error("Could not parse Ruff output as JSON")
        raise

    violations = tuple(map(Violation.parse, raw_violations))
    logger.debug(f"parsed {len(violations)} ruff violations")
    return violations


def parse_git_modified_lines(
    base_branch: str,
    *,
    repo: Repo | None = None,
) -> dict[Path, set[int]]:
    """
    Parse and return a dictionary mapping modified files to their changed line indices.

    This function analyzes the modifications between the current branch and the specified base branch.
    It identifies the lines that have been added (with non-empty content) in each modified file.
    The result is a dictionary where keys are file paths and values are sets of changed line indices.

    Args:
        base_branch (str): The base branch to compare modifications against.
        repo: The validated repository, discovered from the current directory if omitted.

    Returns:
        Dict[Path, Set[int]]: A dictionary mapping modified files to sets of line indices that were added.
    """

    def parse_modified_lines(patched_file: PatchedFile) -> set[int]:
        """
        Parse and return the line indices of added non-empty lines in a modified file.

        Args:
            patched_file (PatchedFile): A 'PatchedFile' object representing a modified file.

        Returns:
            set[int]: A set of line indices that have been added with non-empty content.
        """
        return {
            line.target_line_no
            for hunk in patched_file
            for line in hunk
            if line.is_added and line.value.strip() and line.target_line_no is not None
        }

    if repo is None:
        repo = Repo(search_parent_directories=True)
    repo_root = Path(repo.working_tree_dir or Path(repo.git_dir).parent)

    result = {
        (repo_root / patched_file.path): parse_modified_lines(patched_file)
        for patched_file in PatchSet(
            repo.git(c="core.quotePath=false").diff(
                base_branch,
                ignore_blank_lines=True,
                ignore_space_at_eol=True,
            ),
        )
    }
    if result:
        logger.debug(
            "modified lines:\n"
            + pprint.pformat(
                {
                    str(file): sorted(changed_lines)
                    for file, changed_lines in result.items()
                },
                compact=True,
            )
        )
    else:
        logger.warning(
            f"could not find any git-modified lines in {repo_root}: Are the files committed?"
        )
    return result


def detect_base_branch(repo: Repo) -> str:
    main_ref = "refs/remotes/origin/main"
    master_ref = "refs/remotes/origin/master"
    refs = repo.git.for_each_ref(main_ref, master_ref, format="%(refname)").splitlines()
    if main_ref in refs:
        return main_ref
    if master_ref in refs:
        return master_ref
    return "origin/main"


def validate_repo_path() -> Repo:
    """Open the nearest Git repository or exit if none is found."""
    try:
        return Repo(search_parent_directories=True)
    except git.exc.InvalidGitRepositoryError:
        logger.error(f"Cannot detect repository in {Path.cwd()}")
        raise typer.Exit(1) from None  # no need for whole stack trace
