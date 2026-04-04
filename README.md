# codeassist

Code Assistant for tackling menial coding tasks: `help`, `convert array`, `update` (GitHub release check), and `--version`. The CLI is **Python 3.10+** (`bin/codeassist`); extend behavior under [`lib/codeassist/`](lib/codeassist/).

## Requirements

- `python3` **3.10+** (CLI and `convert array`; the codebase uses modern typing syntax)
- `git` (for git-based `codeassist update`)
- `curl` or `wget` optional (faster downloads; otherwise `urllib` is used)

**Bash** is used only for development tooling: [`scripts/*.sh`](scripts/) and [`tests/**/*.sh`](tests/).

Set **`NO_COLOR`** to any non-empty value to disable ANSI colors in CLI output (same convention as [no-color.org](https://no-color.org/)).

## Convert array

Convert structured data between **JSON**, **CSV**, **JavaScript** (JSON subset), **PHP serialize**, and **PHP export** (`<?php return array (...);` style). Input format is detected automatically; arbitrary PHP source (`array()`, `var_export`) is not accepted as input—only PHP `serialize()`-compatible payloads.

```bash
codeassist convert array   # prompts: input file, format menu, output name
codeassist convert array --input ./data.json --to-format csv --output out.csv
```

Python packages (flat under [`lib/`](lib/)):

- [`lib/convert/`](lib/convert/) — `detect`, `parsers/`, `serializers/`, `pipeline`, `array_cli`
- [`lib/codeassist/`](lib/codeassist/) — dispatch, `help`, `update`

From a git checkout, with `PYTHONPATH=lib`: `python3 -m convert.array_cli --help` or `python3 -m codeassist --help`. Installed layout sets path via `bin/codeassist`.

**Output formats:** `json`, `csv`, `javascript`, `php_serialize`, `php_export`.

## Tests

| Layer | What it covers | How to run |
| ----- | -------------- | ---------- |
| **Command / integration** | Staged `make install`, real `codeassist` on `PATH`, man page smoke | [`tests/run-command-tests.sh`](tests/run-command-tests.sh) (via `ci-test.sh`) |
| **Python unit** | `convert` pipeline/detect/PHP serialize (bounded parse limits), fixtures, and `codeassist` dispatch; mocked `update` API paths | [`tests/run-python-tests.sh`](tests/run-python-tests.sh); needs `PYTHONPATH=lib` (set automatically) |
| **Shell library** (optional) | Any future `tests/lib/*.sh` snippets | [`tests/run-lib-tests.sh`](tests/run-lib-tests.sh); skipped if the directory has no `*.sh` files |

- Full suite from repo root: `bash scripts/ci-test.sh` [--quiet|-q]
- Python only: `bash tests/run-python-tests.sh /path/to/repo` or `PYTHONPATH=lib python3 -m unittest discover -s tests/python -p 'test_*.py' -v`
- Fixtures for array conversion: [`tests/fixtures/array-convert/`](tests/fixtures/array-convert/)

## Continuous integration

- **Pull requests** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)): ShellCheck ([`scripts/lint.sh`](scripts/lint.sh)), full [`scripts/ci-test.sh`](scripts/ci-test.sh), then `build-deb` + **lintian** on the package.
- **Tagged releases** ([`.github/workflows/release.yml`](.github/workflows/release.yml)): same checks as CI before uploading the tarball and `.deb`.
- **Dependabot** ([`.github/dependabot.yml`](.github/dependabot.yml)): monthly GitHub Actions dependency updates.

## Install from source

```bash
make install PREFIX=/usr/local   # default PREFIX is /usr/local
```

`codeassist` → `PREFIX/bin/codeassist` (symlink to `PREFIX/lib/codeassist/bin/codeassist`). Python packages live under `PREFIX/lib/codeassist/lib/` (`convert/`, `codeassist/`).

## Update

`codeassist update` compares `share/VERSION` to the latest GitHub release. Set **`CODEASSIST_UPDATE_REPO_SLUG`** to `owner/repo` (ASCII letters, digits, `.`, `_`, `-` only in each segment; default: `AragusNZ/tool-codeassist` in [`lib/codeassist/update_cmd.py`](lib/codeassist/update_cmd.py)). Release `.deb` assets must match `codeassist_*_all.deb`.

## Debian package

```bash
VERSION=1.2.3 bash scripts/build-deb.sh
```

Produces `codeassist_${VERSION}_all.deb` in the repo root (or `OUTPUT_DIR`).

## Manual page

See [`man/codeassist.1`](man/codeassist.1) for the manual page source.

## License

MIT
