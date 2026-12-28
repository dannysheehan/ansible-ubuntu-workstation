#!/usr/bin/env bash
# Run only in a fresh disposable container. Never mount the checkout or host home.
set -euo pipefail
[[ -f /.dockerenv && $EUID == 0 && $PWD == /checkout ]] || exit 2
export DEBIAN_FRONTEND=noninteractive
apt-get -qq update
apt-get -qy install --no-install-recommends sudo python3 python3-venv python3-apt make ca-certificates git curl
useradd -m -s /bin/bash fixture
echo 'fixture ALL=(ALL) NOPASSWD: ALL' >/etc/sudoers.d/fixture
chmod 0440 /etc/sudoers.d/fixture
chown -R fixture:fixture /checkout
runuser -u fixture -- bash -eu -o pipefail <<'TEST'
export PATH="$HOME/.local/bin:$PATH"
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make install-requirements
export ARGS="-e @tests/deploy.yml"
if [[ -f /run/neovim.json ]]; then
  ARGS+=" -e @/run/neovim.json"
fi
make doctor plan check
test ! -e "$HOME/.local/bin/chezmoi"
make apply
make apply | tee /tmp/repeat.log
grep -Eq '^localhost +: .*changed=0 +unreachable=0 +failed=0' /tmp/repeat.log
make smoke
TEST
