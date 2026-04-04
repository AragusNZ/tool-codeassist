#!/usr/bin/env bash
# Two PREFIX layouts (/usr/local and /usr), man page, help/version smoke.
set -euo pipefail
: "${ROOT:?}" "${TMP:?}" "${EXPECTED_VERSION:?}"
# shellcheck source=/dev/null
source "${ROOT}/tests/harness-command.sh"

prefix_smoke() {
	local label="$1" dest="$2" prefix="$3"
	mkdir -p "${dest}"
	make -C "${ROOT}" install DESTDIR="${dest}" PREFIX="${prefix}"
	local ma
	ma="$(PATH="${dest}${prefix}/bin:${PATH}" command -v codeassist)"
	readlink -f "${ma}" | grep -q 'lib/codeassist' || die "codeassist not resolved under lib/codeassist (${ma}) (${label})"
	local _m
	_m="$(MANPATH="${dest}${prefix}/share/man" PATH="${dest}${prefix}/bin:${PATH}" man codeassist 2>&1)" || die "man codeassist (${label})"
	[[ "${_m}" == *codeassist* ]] || die "man codeassist body (${label})"
	mkdir -p "${TMP}/proj-${label}"
	(
		cd "${TMP}/proj-${label}"
		[[ "$(PATH="${dest}${prefix}/bin:${PATH}" codeassist help 2>&1)" == *codeassist* ]] || die "help (${label})"
		[[ "$(PATH="${dest}${prefix}/bin:${PATH}" codeassist --version 2>&1)" == *"codeassist ${EXPECTED_VERSION}"* ]] || die "--version (${label})"
		[[ "$(PATH="${dest}${prefix}/bin:${PATH}" codeassist -v 2>&1)" == *"codeassist ${EXPECTED_VERSION}"* ]] || die "-v (${label})"
	)
}

prefix_smoke local "${TMP}/stage-local" /usr/local
prefix_smoke usr "${TMP}/stage-usr" /usr

printf '%s\n' "${TMP}/stage-local/usr/local/bin" >"${TMP}/.codeassist_test_bindir"
