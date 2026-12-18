# Key-only SSH on the Ubuntu desktop

This opt-in playbook changes incoming SSH for every account on the local Ubuntu
machine. It disables root, password and keyboard-interactive logins and enables
public keys. It leaves PAM, the firewall and client settings alone. Run from
the desktop console as your normal user and keep an independent session open.

The existing SSH server must be running. Check that every user who needs
access has a working key. The desktop must reach `probe`, which must reach
`desktop` as the same user without a prompt. Both hosts must already
trust the other server's host key. Set both aliases explicitly with
`ARGS="-e ssh_hardening_probe_host=probe -e ssh_hardening_return_host=desktop"`.
No private key is copied or agent forwarded.

Run from the repository root. Enter the local sudo password at the Ansible
BECOME prompt. Never store it in inventory.

```sh
make ssh-hardening-check ARGS="-e ssh_hardening_probe_host=probe -e ssh_hardening_return_host=desktop"
make ssh-harden ARGS="-e ssh_hardening_probe_host=probe -e ssh_hardening_return_host=desktop"
make ssh-hardening-check ARGS="-e ssh_hardening_probe_host=probe -e ssh_hardening_return_host=desktop"
```

Preview validates the current server and tests real key access. Apply writes
`/etc/ssh/sshd_config.d/00-hardening.conf`, checks the combined configuration
and effective values, then reloads only on change. The probe must open a fresh
connection and see only publickey offered. A failed validation or probe after
a change triggers restoration of the prior drop-in and a reload. If interrupted,
check the file locally. The second preview should report zero changes.

For manual recovery from the local console, move the new drop-in outside
the include directory, restore the previous file from the Ansible backup if
there was one, then run `sudo /usr/sbin/sshd -t && sudo systemctl reload ssh`.
Retest before closing your session. A successful probe covers the tested user
and address. Review any site-specific Match rules separately.

Run `sh tests/ssh-hardening.sh` for an isolated OpenSSH parser test without sudo.
