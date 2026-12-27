#!/usr/bin/env bash
# Installs the binary check tools in the versions pinned in
# tool-versions.env, each download verified against its pinned SHA-256.
# Trivy (dependency vulnerability scan), jscpd (duplicated code) and
# actionlint (workflows).
#
# Usage: install_tools.sh [install-dir]   (default: ~/.local/bin)
#
# Trivy is installed from the release archive, not through a GitHub Action:
# in March 2026 the trivy-action tags were hijacked (CVE-2026-33634). A pinned
# checksum makes a replaced download fail instead of run.
set -euo pipefail
if [ "$(uname -sm)" != "Linux x86_64" ]; then
  echo "Only Linux x86_64 is supported; CI runs these checks." >&2
  exit 1
fi
cd "$(dirname "$0")"
# shellcheck source=tool-versions.env
source tool-versions.env

dest="${1:-$HOME/.local/bin}"
mkdir -p "$dest"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

fetch_verified() { # url file expected-sha256
  curl -fsSL --retry 3 -o "$work/$2" "$1"
  actual="$(sha256sum "$work/$2" | cut -d' ' -f1)"
  if [ "$actual" != "$3" ]; then
    echo "::error::Checksum mismatch for $2: expected $3, got $actual" >&2
    exit 1
  fi
}

echo "== Trivy $TRIVY_VERSION"
trivy_tgz="trivy_${TRIVY_VERSION}_Linux-64bit.tar.gz"
fetch_verified "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VERSION}/${trivy_tgz}" "$trivy_tgz" "$TRIVY_SHA256"
# Cross-check: the release's own checksum file must list the pinned value too.
curl -fsSL --retry 3 -o "$work/trivy_checksums.txt" \
  "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VERSION}/trivy_${TRIVY_VERSION}_checksums.txt"
if ! grep -qx "${TRIVY_SHA256}  ${trivy_tgz}" "$work/trivy_checksums.txt"; then
  echo "::error::Pinned Trivy checksum is not listed in the release's checksum file" >&2
  exit 1
fi
tar -xzf "$work/$trivy_tgz" -C "$dest" trivy

echo "== jscpd $JSCPD_VERSION"
jscpd_tgz="jscpd-linux-x64-gnu-${JSCPD_VERSION}.tgz"
fetch_verified "https://registry.npmjs.org/jscpd-linux-x64-gnu/-/${jscpd_tgz}" "$jscpd_tgz" "$JSCPD_SHA256"
tar -xzf "$work/$jscpd_tgz" -C "$dest" --strip-components=2 package/bin/jscpd

echo "== actionlint $ACTIONLINT_VERSION"
actionlint_tgz="actionlint_${ACTIONLINT_VERSION}_linux_amd64.tar.gz"
fetch_verified "https://github.com/rhysd/actionlint/releases/download/v${ACTIONLINT_VERSION}/${actionlint_tgz}" "$actionlint_tgz" "$ACTIONLINT_SHA256"
tar -xzf "$work/$actionlint_tgz" -C "$dest" actionlint

"$dest/trivy" --version
"$dest/jscpd" --version
"$dest/actionlint" --version
