#!/usr/bin/env bash
# Python unit tests (unittest, no extra deps). Discovers tests/python/test_*.py.
# - Exercises lib/convert (pipeline, detect, codec) and lib/codeassist (CLI smoke).
# - Sets PYTHONPATH=REPO_ROOT/lib so `convert` and `codeassist` packages resolve.
# - Fixtures: tests/fixtures/array-convert/
# Usage: run-python-tests.sh [options] REPO_ROOT
# Options: --filter SUBSTR (repeatable; unittest -k, OR combined with " or ")
#          --list        print test module paths and exit 0
#          --quiet, -q   non-verbose unittest (no -v)
# Env:     CODEASSIST_TEST_QUIET=1  same as --quiet
# REPO_ROOT is always last (same convention as other test runners + ci-test.sh).
set -euo pipefail

ROOT=""
filters=()
list_only=0
quiet="${CODEASSIST_TEST_QUIET:-0}"
[[ "${quiet}" == "1" ]] || quiet=0

while [[ $# -gt 0 ]]; do
	case "$1" in
		--filter)
			[[ $# -ge 2 ]] || {
				echo "run-python-tests: --filter needs a value" >&2
				exit 2
			}
			filters+=("$2")
			shift 2
			;;
		--list)
			list_only=1
			shift
			;;
		--quiet | -q)
			quiet=1
			shift
			;;
		-*)
			echo "run-python-tests: unknown option $1" >&2
			exit 2
			;;
		*)
			ROOT="$1"
			shift
			break
			;;
	esac
done

if [[ -z "${ROOT}" ]] && [[ $# -ge 1 ]]; then
	ROOT="$1"
	shift
fi

ROOT="${ROOT:?run-python-tests: repo root required (last argument)}"

[[ -d "${ROOT}/lib/convert" ]] || {
	echo "run-python-tests: bad repo root (need lib/convert): ${ROOT}" >&2
	exit 2
}

TESTS_PY="${ROOT}/tests/python"
shopt -s nullglob
mapfile -t test_modules < <(printf '%s\n' "${TESTS_PY}"/test_*.py | LC_ALL=C sort)
shopt -u nullglob

if [[ "${list_only}" -eq 1 ]]; then
	printf '%s\n' "${test_modules[@]}"
	exit 0
fi

if [[ ${#test_modules[@]} -eq 0 ]]; then
	echo "run-python-tests: no test_*.py under ${TESTS_PY}" >&2
	exit 1
fi

k_expr=""
if [[ ${#filters[@]} -gt 0 ]]; then
	k_expr="${filters[0]}"
	for ((_i = 1; _i < ${#filters[@]}; _i++)); do
		k_expr="${k_expr} or ${filters[_i]}"
	done
fi

export PYTHONPATH="${ROOT}/lib"
cd "${ROOT}"

unittest_args=(discover -s tests/python -p 'test_*.py')
if [[ ${#filters[@]} -gt 0 ]]; then
	unittest_args+=(-k "${k_expr}")
fi
if [[ "${quiet}" -eq 0 ]]; then
	unittest_args+=(-v)
fi

python3 -m unittest "${unittest_args[@]}"
