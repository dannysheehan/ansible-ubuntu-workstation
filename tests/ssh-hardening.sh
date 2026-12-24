#!/bin/sh
# Exercise the actual parser with a temporary host key. No service or sudo needed.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ssh-keygen -q -t ed25519 -N '' -f "$tmp/key"
policy="$PWD/roles/ssh_hardening/files/00-hardening.conf"
printf 'Include %s\nPasswordAuthentication yes\nPermitRootLogin yes\nUsePAM yes\n' "$policy" > "$tmp/sshd_config"
/usr/sbin/sshd -T -h "$tmp/key" -f "$tmp/sshd_config" > "$tmp/effective"
for option in 'permitrootlogin no' 'passwordauthentication no' 'kbdinteractiveauthentication no' 'pubkeyauthentication yes'; do
    grep -Fxq "$option" "$tmp/effective"
done
