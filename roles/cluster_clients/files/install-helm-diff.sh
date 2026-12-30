#!/bin/bash
# Run as the workstation user. Never erase a local plugin to repair an error.
set -euo pipefail
if helm diff version >/dev/null 2>&1; then exit 0; fi
[[ $(helm version --short) == v4.* ]] || { echo 'Helm 4 is required for signature verification.' >&2; exit 1; }
plugins=$(helm env HELM_PLUGINS)
[[ $plugins = /* && ! -e "$plugins/diff" && ! -L "$plugins/diff" && ! -e "$plugins/helm-diff" ]] ||
  { echo 'Inspect the existing plugin directory before retrying.' >&2; exit 1; }

umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export GNUPGHOME="$work"
fingerprint=C5645EF47482257A1F806D2BEA17A2A206AFF8CD
release=https://github.com/databus23/helm-diff/releases/download/v3.15.16
archive=helm-diff-linux-amd64.tgz
digest=41396f43a9cbd78831d72cd28f30e828a2d8f158d0c9c1acacfe1bafbaeb703f
fetch() {
  curl --proto '=https' --retry 3 --max-time 120 -fsSL "$1" -o "$work/$2"
}
fetch https://github.com/databus23.gpg keys.asc
gpg --no-autostart --batch --import "$work/keys.asc"
gpg --no-autostart --batch --export "$fingerprint" > "$work/trusted.gpg"
test -s "$work/trusted.gpg"
fetch "$release/$archive" "$archive"
fetch "$release/$archive.prov" "$archive.prov"
printf '%s  %s\n' "$digest" "$work/$archive" | sha256sum --check
helm plugin verify "$work/$archive" --keyring "$work/trusted.gpg"

# The signed tarball contains diff/, not a directory named after the archive.
# Publish only the verified manifest and binary. Avoid the upstream download hook.
mkdir -p "$plugins"
stage=$(mktemp -d "$plugins/.staging.XXXXXXXX")
trap 'rm -rf "$work" "$stage"' EXIT
# Emulated Ubuntu 26.04 cannot reliably extract nested paths with GNU tar.
python3 -I - "$work/$archive" "$stage" <<'PYTHON'
import sys
import tarfile

with tarfile.open(sys.argv[1], "r:gz") as bundle:
    files = [bundle.getmember(name) for name in ("diff/plugin.yaml", "diff/bin/diff")]
    if not all(member.isfile() for member in files):
        raise SystemExit("Expected regular Helm Diff files")
    bundle.extractall(sys.argv[2], members=files, filter="data")
PYTHON
HELM_PLUGINS="$stage" helm diff version
mv -Tn "$stage/diff" "$plugins/diff"
test ! -e "$stage/diff"
helm diff version
