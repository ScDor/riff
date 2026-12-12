from collections.abc import Iterable
from pathlib import Path
from typing import NoReturn

import typer

from riff.logger import logger
from riff.ruff import RuffError, run_ruff, validate_ruff_installation
from riff.utils import (
    parse_git_modified_lines,
    validate_repo_path,
)
from riff.violation import Violation

app = typer.Typer(no_args_is_help=True, invoke_without_command=True)


def filter_violations(
    violations: Iterable[Violation],
    git_modified_lines: dict[Path, set[int]],
    always_fail_on: Iterable[str] | None,
) -> tuple[Violation, ...]:
    always_fail_on = set(always_fail_on or ())
    """
    Filters a collection of violations based on certain criteria.

    This function takes a collection of violations, a dictionary of Git-modified lines,
    and a set of error codes that should always result in a failure.
    It filters the violations based on whether they meet any of the following conditions:
    1. The error code is in the `always_fail_on` set.
    2. The starting line of the violation is among the modified lines for the corresponding file.

    Parameters:
    - violations (Iterable[Violation]): A collection of violation objects to be filtered.
    - git_modified_lines (dict[Path, set[int]]): A dictionary where keys are file paths and values
      are sets of modified line numbers for each file.
    - always_fail_on (Iterable[str] | None): A collection of error codes that should always
      result in a failure. If None, no error codes are treated as always failing.

    Returns:
    tuple[Violation, ...]: A tuple of sorted violation objects that meet the filtering criteria.
    """

    return tuple(
        sorted(
            (
                violation
                for violation in violations
                if (violation.error_code in always_fail_on)
                or (violation.line_start in git_modified_lines.get(violation.path, ()))
            ),
            key=lambda violation: str(
                (violation.path, violation.line_start, violation.error_code),
            ),
        )
    )


@app.command(
    context_settings={
        "allow_extra_args": True,
        "ignore_unknown_options": True,
    }
)
def main(  # dead: disable
    context: typer.Context,  # ruff args
    always_fail_on: list[str] = None,  # type:ignore[assignment] # noqa: RUF013  # typer doesn't support `| None`
    print_github_annotation: bool = False,
    base_branch: str = "origin/main",
) -> NoReturn:
    validate_repo_path()  # raises if a repo isn't found at cwd or above
    try:
        validate_ruff_installation()

        if not (modified_lines := parse_git_modified_lines(base_branch)):
            logger.info("No git-modified lines detected, exiting.")
            raise typer.Exit(0)

        violations = run_ruff(context.args)
    except RuffError:
        raise typer.Exit(1) from None

    if not (
        filtered_violations := filter_violations(
            violations=violations,
            git_modified_lines=modified_lines,
            always_fail_on=always_fail_on,
        )
    ):
        logger.success("No ruff violations found ⚡")
        raise typer.Exit(0)

    print(f"Found {len(filtered_violations)} ruff violations:")  # noqa: T201
    for violation in filtered_violations:
        logger.error(violation)
        if print_github_annotation:
            print(violation.github_annotation)  # noqa: T201
    raise typer.Exit(1)


if __name__ == "__main__":
    app()
