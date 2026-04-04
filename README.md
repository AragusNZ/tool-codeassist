# codeassist

Code Assistant for tackling menial coding tasks: `help`, `convert array`, `update` (GitHub release check), and `--version`. The CLI is **Python 3.10+** (`bin/codeassist`); extend behavior under [`lib/codeassist/`](lib/codeassist/).

## Requirements

- `python3` **3.10+** (CLI and `convert array`; the codebase uses modern typing syntax)
- `git` (for git-based `codeassist update`)
- `curl` or `wget` optional (faster downloads; otherwise `urllib` is used)

**Bash** is used only for development tooling: [`scripts/*.sh`](scripts/) and [`tests/**/*.sh`](tests/).

Set **`NO_COLOR`** to any non-empty value to disable ANSI colors in CLI output (same convention as [no-color.org](https://no-color.org/)).

## Convert array

Convert structured data between the same set of **input** and **output** types: **JSON**, **CSV**, **JavaScript** (JSON subset), **Python** literals (`ast.literal_eval`, dict/list with string keys only), **Ruby** literals (our hash/array syntax), **YAML** subset (scalars, lists, mappings—no anchors, tags, or dates), **TypeScript** (`export const … = … as const` or `export default …`; body is **JSON**, not arbitrary TS object literal syntax), **PHP serialize**, and **PHP export** (`<?php return array (...);` or short `return [...];`, as produced by this tool or typical Laravel seed data). Each format has a matching parser and serializer so round-trips work for supported data. Detection infers the format when possible (valid JSON is detected as `json`, not `javascript`). Arbitrary PHP source outside the supported export subset is not accepted.

**Input subsets (real-world tolerant, not full languages):**

| Format | What the parser accepts |
| ------ | ------------------------ |
| `json` / `javascript` | Strict JSON; UTF-8 BOM and surrounding whitespace are ignored. |
| `typescript` | `export const name = …` or `export default …`; value must be JSON; optional trailing `as const` / `;`. |
| `php_export` | Literal arrays (`array()` / `[]`), scalars, `=>` maps with quoted keys; `//` before `return` and `//` / `/* */` between tokens; no variables or calls. |
| `ruby` | `nil` / `true` / `false`, numbers, double- and single-quoted strings, arrays, `{ … }` hashes with string or symbol keys (`:sym`, `:"sym"`). |
| `yaml` | Block mappings/lists (2-space indent), optional `---` / `...` document markers, `|` / `|-` block scalars; see man page for limits. |
| `csv` | Same delimiter sniffing for detection and parse; UTF-8 BOM stripped before parsing. |
| `python` | `ast.literal_eval` on dicts/lists with string keys only (clearer error message on failure). |

```bash
codeassist convert array   # prompts: input file, format menu, output name
codeassist convert array --input ./data.json --to-format csv --output out.csv
```

`--input` and `--output` must not contain `..` path segments (rejected before read/write).

Use **`--transform` / `-T`** (repeatable) to reshape parsed data before serialization. `codeassist convert array --help` lists every name in the epilog; full behavior is in [`man/codeassist.1`](man/codeassist.1).

**Transforms (tabular data is usually a JSON array of row arrays):**

| Name | Role |
| ---- | ---- |
| `dedupe_rows` | Drop duplicate rows (stable). |
| `dicts_to_rows` | List of objects → header row + rows (sorted keys; string keys only). |
| `drop_empty_columns` | Remove columns empty on every row. |
| `drop_empty_rows` | Remove rows whose cells are all blank (after strip for strings). |
| `first_column_keys` | Header row + key column → nested object. |
| `first_row_keys` | Header row → list of objects. |
| `pad_rows` | Pad ragged rows with `""` to a common width. |
| `reverse_rows` | Reverse row order. |
| `transpose` | Swap rows and columns (ragged rows padded with `""`). |
| `trim_cells` | Strip string cells. |

**Parameterized** (single `-T` argument each):

- `remove_column:N` — drop a column from every row. For **list** rows, `N` is a **0-based** column index. For a uniform **list of objects** (string keys), `N` is either a 0-based index into each row’s key order (every row must use the same key order) or a **field name**; removing a missing field by name is a no-op.
- `remove_row:N` — drop the row at **0-based** index `N` (works for list or object rows).
- `remove_rows_where:COL=VALUE` — drop rows where that column/field exists and `str(cell).strip()` equals `VALUE.strip()`. For list rows, `COL` is a 0-based index. For object rows, `COL` is an index (same key-order rule) or a field name; rows without the field are kept.

Other transforms still expect list-of-list tables unless you run `dicts_to_rows` first.

Python packages (flat under [`lib/`](lib/)):

- [`lib/convert/`](lib/convert/) — `detect`, `parsers/`, `serializers/`, `pipeline`, `array_cli`
- [`lib/codeassist/`](lib/codeassist/) — dispatch, `help`, `update`

From a git checkout, with `PYTHONPATH=lib`: `python3 -m convert.array_cli --help` or `python3 -m codeassist --help`. Installed layout sets path via `bin/codeassist`.

**Output formats:** `json`, `csv`, `javascript`, `php_serialize`, `php_export`, `python`, `ruby`, `yaml`, `typescript`. For `typescript`, use `--ts-export-name NAME` to set the exported identifier (default `data`).

## Tests

| Layer | What it covers | How to run |
| ----- | -------------- | ---------- |
| **Command / integration** | Staged `make install`, real `codeassist` on `PATH`, man page smoke | [`tests/run-command-tests.sh`](tests/run-command-tests.sh) (via `ci-test.sh`) |
| **Python unit** | `convert` pipeline/detect/transforms/`array_cli` help, PHP serialize (bounded parse limits), fixtures, and `codeassist` dispatch; mocked `update` API paths | [`tests/run-python-tests.sh`](tests/run-python-tests.sh); needs `PYTHONPATH=lib` (set automatically) |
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
