#!/usr/bin/env zsh
# Local only. OpenSSH owns the passphrase prompt. No key material goes to Ansible.
emulate -L zsh
setopt errexit nounset
umask 077
(( EUID != 0 )) || { print -u2 'Run as the workstation user.'; exit 1; }
name=${GITHUB_KEY_NAME:-id_ed25519_github}
[[ $name == [[:alnum:]]* && $name != *[^[:alnum:]_.-]* ]] || {
  print -u2 'GITHUB_KEY_NAME must be a filename inside ~/.ssh'
  exit 1
}
key="$HOME/.ssh/$name"
if [[ ! -e $key && ! -e $key.pub && ! -L $key && ! -L $key.pub ]]; then
  [[ -t 0 && -t 1 ]] || { print -u2 'Run interactively on the target.'; exit 1; }
  mkdir -p -m 700 "$HOME/.ssh"
  print 'Choose a unique passphrase for this device.'
  ssh-keygen -a 100 -t ed25519 -f "$key" -C "$(hostname) GitHub"
elif [[ ! -f $key || ! -f $key.pub || -L $key || -L $key.pub ]]; then
  print -u2 'Incomplete or symlinked key pair. Inspect ~/.ssh before continuing.'
  exit 1
fi
ssh-keygen -lf "$key.pub"
print 'Register this public key as an authentication key at https://github.com/settings/ssh/new'
cat "$key.pub"
