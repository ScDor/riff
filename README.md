
# Riff
[![PyPI version](https://badge.fury.io/py/riff.svg)](https://badge.fury.io/py/riff)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/charliermarsh/ruff/main/assets/badge/v1.json)](https://github.com/charliermarsh/ruff)
[![Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://choosealicense.com/licenses/mit/)


Ruff + diff = Riff

Run [**Ruff**](https://ruff.rs)⚡, and filter out violations not caused by your branch.
Riff uses `git diff` to detect code lines modified in the current branch, and filters Ruff's output accordingly.
Riff only fails when violations are detected in modified lines.


### Rationale
Ruff doesn't have a baseline feature, so Riff can come handy for enforcing Ruff rules in larger repositories quickly, without having to fix every single existing violation.


## Usage

### As a CLI tool
* Make sure Ruff (>=0.0.291) is installed
* Run `riff`, followed by (optional) Riff arguments, and (optional) Ruff arguments.
* Running `riff` without arguments will run it in the current directory.
* Riff expects to be run in a repository folder.

### As a pre-commit hook

Copy this to your [`.pre-commit-config`](https://pre-commit.com/#plugins) file
####
```
- repo: https://github.com/ScDor/riff
  rev: v0.2
  hooks:
  - id: riff
    additional_dependencies: ["ruff>=0.0.291"] # minimal is 0.0.291, consider using the latest version
```

To pass other arguments to Riff (and Ruff), add the `args` key, e.g.
```
    args: ["--base-branch=origin/master"]
```

### Riff Arguments
* `always-fail-on`: repeat this option for each Ruff error code. When detected by Ruff, Riff will consider them as failures, even if they're not in lines modified in the current branch.
* `print-github-annotation`: boolean (default `false`). When set to `true`, will add [GitHub Annotations](https://dailystuff.nl/blog/2023/extending-github-actions-with-annotations), making the violations more visible when reviewing code in GitHub's `Modified Files` tab.
* `base-branch`: string (default `origin/main`). Change to `origin/master` or whatever your base branch is named.

## Limitations
* When using Ruff's `--fix` feature, Ruff will fix everything it is [configured](https://beta.ruff.rs/docs/configuration/) to, regardless of the modified lines. Riff cannot control this behavior.
* Riff cannot _currently_ run Ruff with a `--output-format` configuration. (see [here](https://github.com/ScDor/riff/issues/9))

## Alternatives
* [GENWAY-AI/snaplint](https://github.com/GENWAY-AI/snaplint)

## Development

Riff supports Python 3.10 and newer. Install [mise](https://mise.jdx.dev/)
2026.5.0, review and trust `mise.toml`, then run these commands from the repository root.

```sh
mise install
mise run install-hooks
mise run focus riff/riff.py
mise run test riff/tests/riff_test.py
mise run check
```

hk runs the repository hooks. The pre-commit integration above remains available
to projects that consume Riff. With no paths, `mise run focus` selects staged
files. It reads the working copy without fixing or staging changes. Use
`mise run fix path/to/file.py` to apply fixes and review the diff before staging.

Pre-push runs the all-file checks, including Ruff, ty, dead code, package and
Renovate validation, and jscpd (zero existing clones). The full check also
syncs dependencies from `uv.lock`, runs pytest, builds the wheel and source
distribution, and checks both archives. Run `mise run test-min` for the
separate Python 3.10 compatibility check.
