import os
from pathlib import Path
from typing import NamedTuple

# GitHub Actions toolkit's escapeProperty encoding for workflow commands.
_GITHUB_PROPERTY_ESCAPES = str.maketrans(
    {"%": "%25", "\r": "%0D", "\n": "%0A", ":": "%3A", ",": "%2C"}
)


class Violation(NamedTuple):
    """
    Represents a code violation reported by a linter.

    Attributes:
        error_code (str): The error code associated with the violation.
        path (Path): The file path where the violation occurred.
        line_start (int): The starting line number of the violation.
        message (str): The detailed description of the violation.
        linter_name (str): The name of the linter that reported the violation.
        is_autofixable (bool, optional): Indicates whether the violation is autofixable.
        fix_suggestion (str, optional): Suggested fix for the violation.
        line_end (int, optional): The ending line number of the violation.
        column_start (int, optional): The starting column number of the violation.
        column_end (int, optional): The ending column number of the violation.
        raw (dict, optional): Original Ruff diagnostic, including unmodeled fields.
    """

    error_code: str
    path: Path
    line_start: int
    message: str
    linter_name: str
    is_autofixable: bool | None = None
    fix_suggestion: str | None = None
    line_end: int | None = None
    column_start: int | None = None
    column_end: int | None = None
    raw: dict | None = None

    @property
    def github_annotation(self: "Violation") -> str:
        return self.github_annotation_from(Path.cwd())

    def github_annotation_from(self, repo_root: Path) -> str:
        relative_path = (
            Path(os.path.relpath(self.path, repo_root))
            .as_posix()
            .translate(_GITHUB_PROPERTY_ESCAPES)
        )
        annotation_parts = [f"::error file={relative_path}", f"line={self.line_start}"]

        if self.line_end:
            annotation_parts.append(f"endLine={self.line_end}")

        if self.column_start:
            annotation_parts.append(f"col={self.column_start}")

        if self.column_end:
            annotation_parts.append(f"endColumn={self.column_end}")

        return ",".join(annotation_parts) + f"::Ruff {self.error_code}: {self.message}"

    @staticmethod
    def parse(raw: dict) -> "Violation":
        fix: dict = raw.get("fix") or {}
        return Violation(
            raw=raw,
            linter_name="Ruff",
            error_code=raw["code"],
            line_start=raw["location"]["row"],
            column_start=raw["location"]["column"],
            line_end=raw["end_location"]["row"],
            column_end=raw["end_location"]["column"],
            path=Path(raw["filename"]),
            message=raw["message"],
            fix_suggestion=fix.get("message"),
            is_autofixable=bool(fix),
        )

    def __str__(self) -> str:
        result = [f"{self.path!s}:{self.line_start}"]

        if self.column_start:
            result.append(f":{self.column_start}")

        result.append(f": {self.error_code} {self.message}")

        return "".join(result)
