# Ubuntu on WSL 2

For a local install, run the commands below as your normal **Ubuntu user**
inside WSL. The same distribution runs Ansible and receives the packages.
You can skip SSH server setup, mirrored networking and Windows firewall changes.
For a separate Linux controller, go to [remote access](#windows-prerequisites-for-remote-use).

## Local install from a fresh distribution

### 1. Prepare Ubuntu

Tested on Ubuntu 26.04 under WSL 2 on x86-64. Check that `uname -m` reports
`x86_64` and that the kernel name contains `microsoft` or `WSL`.
You need sudo and outbound HTTPS access to Ubuntu mirrors, GitHub, Python
package indexes, Ansible Galaxy and vendor download sites.

```sh
uname -mr
sudo apt-get update
sudo apt-get install -y ca-certificates curl git make python3 python3-apt python3-venv
python3 --version
export PATH="$HOME/.local/bin:$PATH"
command -v uv
```

If `uv` is missing, download the [official installer](https://docs.astral.sh/uv/getting-started/installation/)
and review it before running it as your Ubuntu user. Skip this block if
`uv --version` already works.

```sh
installer=$(mktemp)
curl -fsSL https://astral.sh/uv/install.sh -o "$installer" && cat "$installer"
```

After reviewing the download, run the following in the same terminal.

```sh
UV_NO_MODIFY_PATH=1 UV_INSTALL_DIR="$HOME/.local/bin" sh "$installer"
rm -f "$installer"
uv --version
```

### 2. Prepare the local controller

Keep the checkout in the Linux home directory. The public HTTPS clone
requires no GitHub account. If you already have a checkout, start with `cd`.

```sh
mkdir -p ~/PROJECTS
git clone https://github.com/dannysheehan/ansible-ubuntu-workstation.git ~/PROJECTS/ansible-ubuntu-workstation
cd ~/PROJECTS/ansible-ubuntu-workstation
make setup
```

This creates `.venv` and installs the controller dependencies and the pinned
Galaxy collection. Use the Make commands as your normal user. The playbook
requests sudo only for tasks that need it.

### 3. Choose packages and preview

For the tested CLI selection, copy the [WSL example](../inventory/examples/wsl-local.yml)
into a private local inventory. It leaves out gocryptfs, Prometheus and YARA-X.
Review existing files before reusing them. The copy commands preserve them.

```sh
mkdir -p inventory/private/host_vars
if [ ! -e inventory/private/local.ini ]; then
  cp inventory/hosts inventory/private/local.ini
fi
if [ ! -e inventory/private/host_vars/localhost.yml ]; then
  cp inventory/examples/wsl-local.yml inventory/private/host_vars/localhost.yml
fi
export TARGET=inventory/private/local.ini
make target-ping
make target-plan
```

To use the full repository defaults instead, set `TARGET=inventory/hosts`
before running the checks. In either case expect only `localhost`, environment
`wsl`, GUI and Snaps disabled, and Neovim from a release. Check the planned
package list. AI tools and automatic dotfile deployment are opt-in.

```sh
make target-check ARGS=-K
```

At `BECOME password` enter your Ubuntu sudo password. The preview reports
proposed changes. Keep the terminal open so `TARGET` and `PATH` stay set.
The older `make check` and `make apply` commands target Vagrant.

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

## Apply and verify

After reviewing the preview, run the following with the same inventory.

```sh
make target-apply ARGS=-K
make target-check ARGS=-K
```

Check for `failed=0` and `unreachable=0`. On the repeat preview, investigate
unexpected changes. Some downloads and the Helm plugin run only on apply.
After a failure, fix the first failed task and repeat the apply with the same
inventory. A fresh clone is unnecessary.

Open another Ubuntu terminal to pick up the new Zsh login shell. Restore the
exports when returning to this checkout. Adjust TARGET if you chose defaults.

```sh
cd ~/PROJECTS/ansible-ubuntu-workstation
export PATH="$HOME/.local/bin:$PATH"
export TARGET=inventory/private/local.ini
echo "$SHELL"
zsh --version
nvim --version
chezmoi --version
starship --version
fzf --version
helm diff version
op --version
```

### Optional personal configuration

- Ansible installs chezmoi and preserves an existing `~/.zshrc`. Follow the
  [dotfiles guide](bootstrap.md#6-optional-chezmoi-setup) to preview your
  source and run `chezmoi verify` after applying. Skip this if already managed.
- For a private checkout, unlock your [WSL GitHub key](bootstrap.md#4-optional-github-access-from-the-target)
  in the WSL terminal. An SSH provisioning session may lack your login agent.
- Git authentication and commit signing are separate. To reuse a 1Password
  signing key, follow the [Windows WSL signing guide](https://developer.1password.com/docs/ssh/integrations/wsl/).
  Use the WSL-specific signing program from the Windows app in the appropriate
  [Git identity](bootstrap.md#5-choose-a-git-author-and-optional-signing-key).
  The Ubuntu CLI alone does not supply the Windows signing agent. Verify the
  effective settings inside a personal checkout before signing a test commit.

## Windows prerequisites for remote use

The remote path assumes an authorized private LAN, Windows 11 with WSL 2
and systemd inside Ubuntu. Only follow the remaining sections if another
computer will manage WSL over SSH.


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
if [ ! -e inventory/private/wsl.ini ]; then
  cp inventory/examples/wsl.ini inventory/private/wsl.ini
fi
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
