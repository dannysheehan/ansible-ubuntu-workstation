#!/usr/bin/env bash
# Executed only inside a disposable guest by deploy.sh or machine.sh.
set -euo pipefail
[[ $EUID == 0 && $PWD == /checkout && $(dpkg --print-architecture) == amd64 ]] || exit 2
phase=$1
profile=$2
if [[ $phase != smoke ]]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get -qq update
  apt-get -qy install --no-install-recommends sudo python3 python3-venv python3-apt make ca-certificates git curl
  useradd -m -s /bin/bash fixture
  echo 'fixture ALL=(ALL) NOPASSWD: ALL' >/etc/sudoers.d/fixture
  chmod 0440 /etc/sudoers.d/fixture
  chown -R fixture:fixture /checkout
fi
runuser -u fixture -- bash -eu -o pipefail -s -- "$phase" "$profile" <<'TEST'
export PATH="$HOME/.local/bin:$PATH"
export ARGS="-e @tests/deploy.yml"
if [[ $2 != ci ]]; then
  test -s tests/profile.json
  ARGS+=" -e @tests/profile.json"
fi
if [[ -f /run/neovim.json ]]; then
  ARGS+=" -e @/run/neovim.json"
fi
if [[ $1 != smoke ]]; then
  python3 -m venv .venv
  make lock-check
  .venv/bin/python -m pip install --require-hashes --only-binary=:all: -r requirements.lock
  make install-requirements
  make doctor plan check
  test ! -e "$HOME/.local/bin/chezmoi"
  make apply
  make apply | tee /tmp/repeat.log
  if ! grep -Eq '^localhost +: .*changed=0 +unreachable=0 +failed=0' /tmp/repeat.log; then
    echo 'Repeat deployment must report zero changes. Review these tasks:' >&2
    awk '/^(TASK|RUNNING HANDLER) / { task=$0 } /^changed:/ && !seen[task]++ { print task }' /tmp/repeat.log >&2
    exit 1
  fi
fi
if [[ $1 != deploy ]]; then
  make smoke
fi
TEST
