#!/usr/bin/env bash
# Never mount the checkout or host home.
set -euo pipefail
[[ -f /.dockerenv && $EUID == 0 && $PWD == /checkout ]] || exit 2
exec bash tests/provision.sh integration "${1:-ci}"
