#!/usr/bin/env bash
# Staged install: convert array CLI and Python package layout.
set -euo pipefail
: "${ROOT:?}" "${TMP:?}" "${EXPECTED_VERSION:?}"
# shellcheck source=/dev/null
source "${ROOT}/tests/harness-command.sh"

_bindir="$(tr -d '\r\n' <"${TMP}/.codeassist_test_bindir")"
PATH="${_bindir}:${PATH}"

[[ -f "${ROOT}/lib/convert/array_cli.py" ]] || die "python package missing"

_staged="${TMP}/stage-local/usr/local"
[[ -f "${_staged}/lib/codeassist/lib/convert/array_cli.py" ]] || die "staged python missing"

printf '%s\n' '[{"n":1},{"n":2}]' >"${TMP}/ca-in.json"
PATH="${PATH}" codeassist convert array --input "${TMP}/ca-in.json" --output out.csv --to-format csv >"${TMP}/ca-log.txt" 2>&1 || die "convert array failed"
[[ -f "${TMP}/out.csv" ]] || die "output not beside input"
grep -q '^n$' "${TMP}/out.csv" || die "csv header"

PATH="${PATH}" codeassist convert array --help | grep -q -- '--to-format' || die "help should mention --to-format"
PATH="${PATH}" codeassist convert array --help | grep -q -- '--transform' || die "help should mention --transform"
PATH="${PATH}" codeassist convert array --help | grep -q 'dedupe_rows' || die "help should list a transform name"
PATH="${PATH}" codeassist convert array --help | grep -q 'remove_column' || die "help should mention remove_column"

_fixture="${ROOT}/tests/fixtures/array-convert/sample.json"
[[ -f "${_fixture}" ]] || die "fixture missing"
PATH="${PATH}" codeassist convert array --input "${_fixture}" --output "${TMP}/ca-out.json" --to-format json --from-format json \
	>"${TMP}/ca-log2.txt" 2>&1 || die "convert with --from-format"
grep -q '"id"' "${TMP}/ca-out.json" || die "fixture json round-trip"

PATH="${PATH}" codeassist convert array --help >/dev/null || die "convert array --help"

rm -f "${TMP}/ca-in.json" "${TMP}/out.csv" "${TMP}/ca-out.json" "${TMP}/ca-log.txt" "${TMP}/ca-log2.txt"
