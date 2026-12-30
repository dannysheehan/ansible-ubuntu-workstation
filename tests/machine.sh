#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 && $0 == /checkout/tests/machine.sh && -d /run/systemd/system ]] || exit 2
cd /checkout
case $1 in
  deploy|smoke) exec bash tests/provision.sh "$1" "$2" ;;
  *) exit 2 ;;
esac
