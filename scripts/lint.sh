#!/usr/bin/env bash
# codeassist: ShellCheck (scripts/, tests/*.sh) + Ruff check/format (lib/, tests/python/, bin/codeassist).
# Same gates as .github/workflows/ci.yml. Optional: --tests (full ci-test.sh), --deb (build + lintian).
# Usage: from repo root — bash scripts/lint.sh [--tests|-t] [--deb] [--all]
#        Needs: shellcheck, ruff (PATH or .ci-venv/bin/ruff — PEP 668–safe setup in run_ruff).
#        CI uses VERSION=0.0.0-ci for release dry-runs; locally omit VERSION to use share/VERSION (see build-deb.sh).
set -euo pipefail

ROOT="$(cd "$(dirname "${0}")/.." && pwd)"
cd "${ROOT}"

run_shellcheck() {
	command -v shellcheck >/dev/null 2>&1 || {
		echo "lint.sh: shellcheck not found (e.g. apt install shellcheck)" >&2
		return 127
	}
	# bin/codeassist is Python; shell Bash lives under scripts/ and tests/ only.
	shellcheck -x --source-path=SCRIPTDIR \
		scripts/ci-test.sh \
		scripts/build-deb.sh \
		scripts/lint.sh \
		scripts/version-push.sh \
		tests/run-lib-tests.sh \
		tests/run-command-tests.sh \
		tests/run-python-tests.sh \
		tests/harness-lib.sh \
		tests/harness-command.sh \
		tests/commands/*.sh
	shopt -s nullglob
	_lib_tests=(tests/lib/*.sh)
	shopt -u nullglob
	if [[ ${#_lib_tests[@]} -gt 0 ]]; then
		shellcheck -x --source-path=SCRIPTDIR "${_lib_tests[@]}"
	fi
}

run_ruff() {
	local ruff_bin=""
	if command -v ruff >/dev/null 2>&1; then
		ruff_bin="$(command -v ruff)"
	elif [[ -x "${ROOT}/.ci-venv/bin/ruff" ]]; then
		ruff_bin="${ROOT}/.ci-venv/bin/ruff"
	else
		echo "lint.sh: ruff not found." >&2
		echo "  Debian/Ubuntu block system pip (PEP 668). From repo root, same as CI:" >&2
		echo "    python3 -m venv .ci-venv && .ci-venv/bin/pip install ruff" >&2
		echo "  Or install globally via pipx: pipx install ruff" >&2
		return 127
	fi
	"${ruff_bin}" check lib tests/python bin/codeassist
	"${ruff_bin}" format --check lib tests/python bin/codeassist
}

run_deb_lintian() {
	command -v lintian >/dev/null 2>&1 || {
		echo "lint.sh: lintian not found (e.g. apt install lintian)" >&2
		return 127
	}
	# Match scripts/build-deb.sh: VERSION env or share/VERSION; .deb name uses sanitized deb_version.
	local pkg_version="${VERSION:-}"
	if [[ -z "${pkg_version}" ]]; then
		pkg_version="$(tr -d '\r\n' <"${ROOT}/share/VERSION")"
	fi
	pkg_version="${pkg_version:?Set VERSION or populate share/VERSION}"
	local deb_version="${pkg_version//[^a-zA-Z0-9.+~-]/}"
	VERSION="${pkg_version}" bash "${ROOT}/scripts/build-deb.sh"
	lintian --fail-on warning "${ROOT}/codeassist_${deb_version}_all.deb"
}

do_tests=0
do_deb=0
while [[ "${#}" -gt 0 ]]; do
	case "${1}" in
		--tests | -t) do_tests=1 ;;
		--deb) do_deb=1 ;;
		--all)
			do_tests=1
			do_deb=1
			;;
		*)
			echo "lint.sh: unknown option: ${1}" >&2
			echo "usage: bash scripts/lint.sh [--tests|-t] [--deb] [--all]" >&2
			exit 2
			;;
	esac
	shift
done

run_shellcheck
echo "lint.sh: shellcheck OK"

run_ruff
echo "lint.sh: ruff OK"

if [[ "${do_tests}" -eq 1 ]]; then
	bash "${ROOT}/scripts/ci-test.sh"
	echo "lint.sh: ci-test OK"
fi

if [[ "${do_deb}" -eq 1 ]]; then
	run_deb_lintian
	echo "lint.sh: deb+lintian OK"
fi
