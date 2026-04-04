#!/usr/bin/env bash
# codeassist full test suite (same order as .github/workflows/ci.yml "Project tests"):
#   Bash — Layer A: CLI integration (staged make install, tests/commands/*.sh)
#   Bash — Layer C: optional tests/lib/*.sh (runner skips when empty)
#   Python — Layer B: unittest (tests/python/test_*.py, PYTHONPATH=lib)
# See .cursor/rules/tests.mdc for layers, filters, and harnesses.
# Usage: from repo root — bash scripts/ci-test.sh [--quiet|-q] [--filter …] [--list]
#        CODEASSIST_TEST_QUIET=1  suppresses passing output (same as --quiet).
set -euo pipefail

ROOT="$(cd "$(dirname "${0}")/.." && pwd)"

suppress_pass_msg="${CODEASSIST_TEST_QUIET:-0}"
[[ "${suppress_pass_msg}" == "1" ]] || suppress_pass_msg=0
for _arg in "$@"; do
	case "${_arg}" in
		--quiet|-q) suppress_pass_msg=1 ;;
	esac
done

if [[ "${suppress_pass_msg}" -eq 0 ]]; then
	echo "ci-test.sh: bash — CLI integration tests (layer A)" >&2
fi
bash "${ROOT}/tests/run-command-tests.sh" "$@" "${ROOT}"

if [[ "${suppress_pass_msg}" -eq 0 ]]; then
	echo "ci-test.sh: bash — lib tests (layer C, optional)" >&2
fi
bash "${ROOT}/tests/run-lib-tests.sh" "$@" "${ROOT}"

if [[ "${suppress_pass_msg}" -eq 0 ]]; then
	echo "ci-test.sh: python — unittest (layer B)" >&2
fi
bash "${ROOT}/tests/run-python-tests.sh" "$@" "${ROOT}"
if [[ "${suppress_pass_msg}" -eq 0 ]]; then
	echo "All ci-test.sh cases passed."
fi
