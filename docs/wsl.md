# Ubuntu on WSL 2

## Pick a connection

For local setup, run the Ubuntu [quick start](../README.md#quick-start)
inside the distribution. No SSH server, Windows network changes or Ansible on
Windows are needed. For remote provisioning run Ansible on a separate Linux
controller. The following assumes an authorized private LAN, Ubuntu on WSL 2,
Windows 11 22H2 or later and systemd inside the distribution. The release
assets selected by default require x86-64.

## First preview

Use the distribution's `/usr/bin/python3` on the target. The controller's
virtual environment runs Ansible, while target modules use Ubuntu's Python
packages. The playbook installs `python3-debian` for deb822 sources on apply,
even when a host overrides `base_bootstrap_packages`.

A preview cannot install that dependency or refresh indexes for new sources.
If the dependency is absent the preview lists deferred repositories. To see
the source diffs before applying, optionally run `sudo apt-get install python3-debian`
on the target and repeat the preview. When sources change, the preview lists
vendor packages pending the first real APT refresh. After applying, run
`make target-check ARGS=-K` with the same TARGET to check actual package state.

## Windows prerequisites for remote use

Check `wsl --version` and `wsl --list --verbose` in PowerShell. If appropriate
merge the following into `%UserProfile%\.wslconfig`, preserving other settings.

```ini
[wsl2]
networkingMode=mirrored
```

Save work before running `wsl --shutdown`, which stops all distributions.
Reopen Ubuntu. Check `wslinfo --networking-mode`, `uname -m` and
`ps -p 1 -o comm=`. See Microsoft's [networking guide](https://learn.microsoft.com/en-us/windows/wsl/networking)
and [systemd guide](https://learn.microsoft.com/en-us/windows/wsl/systemd).
Managed PCs may restrict these features. Use the local path if required.

## Ubuntu console

Start with a fresh distribution. For an existing SSH installation review
its port, socket activation and included configuration before changing them.
Install the **controller public key** as described in [SSH access](bootstrap.md#2-establish-ssh-access-from-the-controller).
Keep a console open and confirm `ssh-keygen -lf ~/.ssh/authorized_keys` shows
the expected fingerprint. Choose an unused port, for example 2222.

```sh
sudo install -d -m 755 /etc/ssh/sshd_config.d
sudoedit /etc/ssh/sshd_config.d/00-wsl.conf
```

Put the following in the new file before installing the server.

```sshconfig
Port 2222
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
AllowAgentForwarding no
```

```sh
sudo apt update
sudo apt install openssh-server python3 python3-apt
sudo /usr/sbin/sshd -t
sudo /usr/sbin/sshd -T | grep -E '^(port|passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication|permitrootlogin) '
sudo systemctl daemon-reload
sudo systemctl enable --now ssh.service
sudo ss -lntp | grep ':2222 '
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Stop on validation errors or an unexpected port. With socket activation check
`systemctl status ssh.socket` and its effective listeners after a port change.
Keep the distribution running for the duration of remote provisioning.

## Windows firewall

Only if needed and permitted, in elevated PowerShell use a Hyper-V inbound
rule scoped to the controller's actual address. Replace the documentation IP.
Review existing allow rules as a narrower rule does not cancel a broader one.

```powershell
New-NetFirewallHyperVRule -Name "WSL-Ansible" -DisplayName "WSL SSH from controller" `
  -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' `
  -Protocol TCP -LocalPorts 2222 -RemoteAddresses 192.0.2.10 -Action Allow
```

Use `Remove-NetFirewallHyperVRule -Name "WSL-Ansible"` to remove this specific
rule when retiring access. Keep the port off the public internet.

## Controller

```sh
mkdir -p inventory/private/host_vars
cp -n inventory/examples/wsl.ini inventory/private/wsl.ini
```

Edit the private file. Use the Windows LAN address, the Linux username and
the port above. Verify `ssh -a -p 2222 developer@windows.example.com hostname`
against the console fingerprint. From the prepared controller run

```sh
export TARGET=inventory/private/wsl.ini
make target-ping
make target-plan
make target-check ARGS=-K
```

Expect exactly one WSL target, no desktop apps or snaps and release-based
Neovim. Review the package list and diffs before `make target-apply ARGS=-K`.
The BECOME prompt expects the Ubuntu user's password. Run the preview again.
GitHub authentication uses a separate key created inside WSL. Continue with
[GitHub access](bootstrap.md#4-optional-github-access-from-the-target).
