#!/usr/bin/env bash
# Build codeassist_<version>_all.deb from the current tree (DESTDIR install under PREFIX=/usr).
# VERSION defaults to share/VERSION when unset (override for release builds).
set -euo pipefail
ROOT="$(cd "$(dirname "${0}")/.." && pwd)"
if [[ -z "${VERSION:-}" ]]; then
	VERSION="$(tr -d '\r\n' <"${ROOT}/share/VERSION")"
fi
VERSION="${VERSION:?Set VERSION (e.g. 1.0.0 without leading v) or populate share/VERSION}"
WORKDIR="$(mktemp -d)"
trap 'rm -rf "${WORKDIR}"' EXIT
PKGROOT="${WORKDIR}/pkg"
OUTPUT_DIR="${OUTPUT_DIR:-${ROOT}}"

make -C "${ROOT}" install DESTDIR="${PKGROOT}" PREFIX=/usr

gzip -9n "${PKGROOT}/usr/share/man/man1/codeassist.1"

# Ensure installed CLI reports the same version as the .deb (e.g. CI tag).
install -d "${PKGROOT}/usr/lib/codeassist/share"
printf '%s\n' "${VERSION}" >"${PKGROOT}/usr/lib/codeassist/share/VERSION"

DOCDIR="${PKGROOT}/usr/share/doc/codeassist"
mkdir -p "${DOCDIR}"
install -m644 "${ROOT}/debian/copyright" "${DOCDIR}/copyright"

install -d "${PKGROOT}/usr/share/lintian/overrides"
cat >"${WORKDIR}/codeassist.lintian-overrides" <<'LINTIAN'
# Python modules under usr/lib/codeassist/lib are installed mode 0644 (not scripts).
codeassist: script-not-executable
LINTIAN
install -m644 "${WORKDIR}/codeassist.lintian-overrides" \
	"${PKGROOT}/usr/share/lintian/overrides/codeassist"

deb_version="${VERSION//[^a-zA-Z0-9.+~-]/}"

{
	printf 'codeassist (%s) unstable; urgency=medium\n\n' "${deb_version}"
	printf '  * Packaged release.\n\n'
	printf ' -- AragusNZ <AragusNZ@users.noreply.github.com>  %s\n' "$(date -R)"
} >"${WORKDIR}/changelog"
# Native package: doc file must be changelog.gz (not changelog.Debian.gz).
gzip -9n -c "${WORKDIR}/changelog" >"${DOCDIR}/changelog.gz"
chmod 644 "${DOCDIR}/changelog.gz"

mkdir -p "${PKGROOT}/DEBIAN"

cat >"${PKGROOT}/DEBIAN/control" <<EOF
Package: codeassist
Version: ${deb_version}
Section: utils
Priority: optional
Architecture: all
Maintainer: AragusNZ <AragusNZ@users.noreply.github.com>
Homepage: https://github.com/AragusNZ/tool-codeassist
Depends: git, python3 (>= 3.10)
Description: Code Assistant for tackling menial coding tasks
 Command-line help, convert array (JSON, CSV, JavaScript, PHP serialize,
 PHP export, optional row/column transforms), update (git-based GitHub
 release check), and --version.
 Python 3.10+; packages live under /usr/lib/codeassist/lib/ (codeassist,
 convert).
EOF

mkdir -p "${OUTPUT_DIR}"
dpkg-deb --root-owner-group --build "${PKGROOT}" "${OUTPUT_DIR}/codeassist_${deb_version}_all.deb"
