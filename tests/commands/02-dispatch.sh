#!/usr/bin/env bash
set -euo pipefail
: "${ROOT:?}" "${TMP:?}" "${EXPECTED_VERSION:?}"
# shellcheck source=/dev/null
source "${ROOT}/tests/harness-command.sh"

if codeassist not_a_real_subcommand_zz 2>/dev/null; then
	die "unknown subcommand should fail"
fi

if codeassist --dry-run 2>/dev/null; then
	die "bogus flag-first argv should not succeed as a subcommand"
fi

_ec=0
codeassist convert 2>/dev/null || _ec=$?
[[ "${_ec}" -eq 1 ]] || die "codeassist convert (no subcommand) should exit 1"

if codeassist convert not_a_convert_sub_zz 2>/dev/null; then
	die "unknown convert subcommand should fail"
fi

codeassist convert help >/dev/null 2>&1 || die "codeassist convert help"
