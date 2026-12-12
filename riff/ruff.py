import json
import subprocess

from packaging.version import InvalidVersion, Version

from riff.logger import logger
from riff.violation import Violation


class RuffError(Exception):
    """Ruff could not provide findings. The diagnostic has been logged."""


def _invoke(*args: str, check: bool) -> subprocess.CompletedProcess[str]:
    command = ["ruff", *args]
    logger.debug(f"running '{' '.join(command)}'")
    # Use the caller's installed Ruff and pass arguments without a shell.
    return subprocess.run(  # noqa: S603
        command, capture_output=True, text=True, check=check
    )


def validate_ruff_installation() -> None:
    """
    Check whether ruff is installed, and its version is supported.
    """

    try:
        ruff_version_process = _invoke("--version", check=True)
    except FileNotFoundError as error:
        logger.exception("Make sure ruff is installed.")
        raise RuffError from error

    try:
        version = Version(
            ruff_version_process.stdout.removeprefix("ruff ").rstrip("\n")
        )
        logger.debug(f"ruff {version=!s}")
    except InvalidVersion as e:
        logger.error(f"cannot parse version {version}")
        raise RuffError from e

    if version < Version("0.0.291"):  # minimal version with --output-format
        logger.error(f"Found Ruff {version!s}, but 0.0.291 or newer is required.")


def run_ruff(ruff_args: list[str]) -> tuple[Violation, ...]:
    args = ruff_args.copy() or ["."]
    if "--output-format" in args:
        logger.error("the `--output-format` argument is not (yet) supported")
        raise RuffError
    if "check" in args:
        args.remove("check")

    # Ruff exits 1 for findings, which Riff still needs to filter.
    result = _invoke("check", *args, "--output-format=json", check=False)
    if result.stderr:
        logger.error(f"Ruff failed running, stderr:\n{result.stderr}")
        raise RuffError
    return parse_ruff_output(result.stdout)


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
