# Ubuntu on WSL 2

## Pick a connection

For a local install, run the commands below as your normal **Ubuntu user**
inside WSL. The same distribution runs Ansible and receives the packages.
You can skip SSH server setup, mirrored networking and Windows firewall changes.
For a separate Linux controller, go to [remote access](#windows-prerequisites-for-remote-use).

| Starting point | Where to continue |
| --- | --- |
| Replacing a distribution or starting on a new PC | [Prepare Windows](#prepare-windows-for-a-rebuild) |
| Running Ansible inside Ubuntu | [Fresh local install](#local-install-from-a-fresh-distribution) |
| Managing Ubuntu from a Linux controller | [Mirrored networking and SSH](#windows-prerequisites-for-remote-use) |
| Already provisioned, only updating GitHub CLI and keyring packages | [Targeted update](#github-cli-and-encrypted-storage-on-an-existing-workstation) |

## Prepare Windows for a rebuild

In **PowerShell**, identify the distribution and verify the WSL version.

```powershell
wsl --version
wsl --list --verbose
```

If replacing an existing distribution, save work first. Use its **exact**
name below and choose a new file in an existing, protected backup directory.
Terminating it stops its jobs and SSH sessions. The export can contain
credentials, source code and private keys. On a work PC follow your
organisation's storage and recovery policy.

```powershell
wsl --terminate Ubuntu
wsl --export Ubuntu "D:\Backups\ubuntu-before-rebuild.tar"
```

Verify the export and retain the original until recovery is confirmed.
Review unpushed commits, local configuration, signing keys and certificates
before retiring it. Keep login and keyring state separate from a fresh
installation. Restore individual files after review.

For a **new** distribution, choose the Ubuntu name offered on this PC.
Replace the example below if necessary. Skip installation if your desired
distribution is already present. See [Microsoft's WSL commands](https://learn.microsoft.com/en-us/windows/wsl/basic-commands).

```powershell
wsl --list --online
wsl --install -d Ubuntu-26.04
wsl --list --verbose
```

Complete first launch, create a normal Ubuntu user and confirm the
distribution shows version `2`. Continue in Windows Terminal on this PC.

## Local install from a fresh distribution

If you want encrypted GitHub CLI credentials, start with the optional
[Windows setup](#windows-hello-and-github-cli), then return here for Ubuntu.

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
If your workplace uses an approved archive, extract the playbook into a
new Linux directory and run `make setup` from the directory containing the
Makefile. Use that directory in subsequent steps. The playbook and your
dotfiles are separate sources.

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

For the base CLI selection, copy the [WSL example](../inventory/examples/wsl-local.yml)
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
if [ ! -e Makefile.local ]; then
  printf '%s\n' 'TARGET := inventory/private/local.ini' > Makefile.local
fi
make inventory
make doctor
```

Edit `inventory/private/host_vars/localhost.yml` before running the plan.
Use the [annotated template](../inventory/examples/all-options.yml) as a
reference and [merge selected groups](workstation-tools.md#configure-a-workstation)
into that same file. Keep `workstation_environment_override: wsl` and skip
`embedded_desktop`. The private inventory above reads its own host variables,
so editing `inventory/host_vars/localhost.yml` has no effect on this setup.

For a base install leave the optional tools off. To add Socket and AI clients
later, follow [Socket and AI clients](#socket-and-ai-clients). If you enable
them now, the full workstation apply will also install them.

**Optional GNOME Keyring.** Before the first `make check`, confirm
`ps -p 1 -o comm=` reports `systemd` and `systemctl --user is-active dbus.socket`
reports `active`. If needed, follow [Microsoft's systemd guide](https://learn.microsoft.com/en-us/windows/wsl/systemd).
If no other password manager already provides the Linux Secret Service,
uncomment or add this line once in `inventory/private/host_vars/localhost.yml`.

```yaml
github_wsl_keyring_enabled: true
```

Keep `gh` in your CLI package list and the vendor preference enabled.
For remote provisioning, use the target's own host variables instead.

Confirm that doctor shows `inventory/private/local.ini` and a local connection.
If you already had a Makefile.local, review its TARGET. The default
`inventory/hosts` uses a different host variables directory.

```sh
make ping
make plan
```

In either case expect only `localhost`, environment
`wsl`, GUI and Snaps disabled, and Neovim from a release. Check the planned
package list. AI tools and automatic dotfile deployment are opt-in.

```sh
make check ARGS=-K
```

At `BECOME password` enter your Ubuntu sudo password. The preview reports
proposed changes. Make reads the saved target on each invocation.
Use `make vagrant-check` only for disposable Vagrant machines.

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
`make check ARGS=-K` with the same TARGET to check actual package state.

## Apply and verify

After reviewing the preview, run the following with the same inventory.

```sh
make apply ARGS=-K
make smoke
make check ARGS=-K
```

Check for `failed=0` and `unreachable=0`. On the repeat preview, investigate
unexpected changes. Some downloads and the Helm plugin run only on apply.
After a failure, fix the first failed task and repeat the apply with the same
inventory. A fresh clone is unnecessary.

Open another Ubuntu terminal to pick up the new Zsh login shell. The checkout remembers the inventory.

```sh
cd ~/PROJECTS/ansible-ubuntu-workstation
export PATH="$HOME/.local/bin:$PATH"
make doctor
echo "$SHELL"
zsh --version
nvim --version
chezmoi --version
starship --version
fzf --version
op --version
```

If you enabled the Helm Diff plugin, run `helm diff version` as well.
The `op` command above checks the Linux CLI. Windows Hello uses `op.exe`.
Before the first GitHub CLI sign-in, choose the account setup below.
If you only need the base workstation, you can stop here.

### Connection reset during a download

APT signing key and policy downloads, Neovim release requests and the
verified target binary installer get up to three retries, five seconds apart.
An existing key can still trigger a request to check for updates.
If all attempts fail, test the exact public URL from the error inside WSL.
For example, compare an ordinary request with one using sudo, since the
repository tasks run as root and may have different proxy settings.

```sh
url=https://apt.releases.hashicorp.com/gpg
curl -fsSL --max-time 20 -o /dev/null -w '%{http_code}\n' "$url"
sudo curl -fsSL --max-time 20 -o /dev/null -w '%{http_code}\n' "$url"
```

Expect HTTP 200. If only sudo fails, check the proxy settings available to
root. If both fail repeatedly, check the VPN and ask IT about access to
the failing hostname and any required corporate CA. Keep TLS verification
enabled. Once connectivity returns, rerun `make apply ARGS=-K`
with the same inventory.

### Optional personal configuration

Complete these in a local WSL tab, in order. Skip the steps you do not use.
On a managed PC use only approved accounts, archives, keys and vaults.

1. **GitHub SSH access.** If you clone over SSH, use `make identity-key`
   from this repository. Follow [GitHub key registration and verification](bootstrap.md#4-optional-github-access-from-the-target)
   to add the public authentication key, load it in the WSL agent and test
   `ssh -T git@github.com`. A remote provisioning session may lack that agent.
   You can do this before setting up GitHub CLI.
2. **Dotfiles.** Ansible installs chezmoi and preserves an existing
   `~/.zshrc`. Follow the [clone or reviewed archive instructions](bootstrap.md#6-optional-chezmoi-setup).
   Configure any work profile required by your source **before** applying.
   Verify `chezmoi source-path`, review `chezmoi diff`, then run `chezmoi apply`
   and `chezmoi verify`. Open a fresh Zsh tab. Skip this if already managed.
3. **Author and signing.** Follow [Git identity and signing](bootstrap.md#5-choose-a-git-author-and-optional-signing-key).
   Use the [Windows WSL signing program](https://developer.1password.com/docs/ssh/integrations/wsl/)
   for a 1Password signing key. The Ubuntu CLI alone does not supply it.
   Check each author inside an actual checkout and test signing locally.
4. **GitHub CLI.** If using encrypted storage, go to
   [storage checks and login](#check-storage-and-sign-in). Initialise your
   chosen keyring integration before `gh auth login`. Finish with the
   [restart and second-tab test](#test-a-restart).

### Optional tools after the base play

Run `make doctor` from the checkout to confirm your saved target.
Keep your selections in the same private host file.

- [CLI, Git, security, networking and containers](workstation-tools.md)
  covers the extra package groups and Socket aliases. If using Docker Desktop,
  enable integration for the new distribution in Windows before testing it.
- [Kubernetes, GitOps and Argo clients](cluster-tools.md) includes checks
  that work without connecting to a cluster.
- [Socket and AI clients](#socket-and-ai-clients) covers local installation,
  verification and ongoing maintenance.

## Socket and AI clients

Start with the [base WSL settings](../inventory/examples/wsl-local.yml).
For an existing install keep the current private inventory. Merge the desired
keys into `inventory/private/host_vars/localhost.yml` once, preserving your
keyring and package settings. These examples are additions, not complete
inventories. Review the selection before running Ansible.

- [Work](../inventory/examples/wsl-work.yml) shows Socket, Codex and Claude
  with session utilities disabled. Use only approved clients and services.
- [Personal](../inventory/examples/wsl-personal.yml) shows optional
  tool groups, all eight clients including Pi, and the separate ccusage and
  ah utilities. Review access to local session history before enabling them.

### Select the inventory

Use the saved target from step 3. Check that both inventory paths in
`make doctor` point to `inventory/private/local.ini` before proceeding.
The full play uses `ai_tools_enabled` to opt into assistants.
Standalone AI commands use `ai_tools_selected` directly, even when the full
play has assistants disabled. Set `ai_tools_selected: []` for utilities only.

```sh
cd ~/PROJECTS/ansible-ubuntu-workstation
export PATH="$HOME/.local/bin:$PATH"
make inventory
make doctor
make ping
make plan
```

Confirm the target is only localhost. Use the dedicated previews below to
check the selected binaries and clients.

### Install and verify Socket Firewall

For Socket alone set `socket_firewall_enabled: true` and leave
`workstation_tools_groups` empty. The extras targets process every selected
group. Run as your regular user. APT packages require sudo.

```sh
make extras-check
make extras-install ARGS=-K
make extras-check
```

Ensure your interactive Zsh configuration sources the file below. If
chezmoi already provides this hook, skip editing your shell configuration.
Otherwise add this line once to your Zsh startup file.

```zsh
[[ -r "$HOME/.config/socket/aliases.zsh" ]] && source "$HOME/.config/socket/aliases.zsh"
```

Reload with `exec zsh -l` and verify all six aliases.

```zsh
"$HOME/.local/bin/sfw" --version
alias cargo pip pip3 uv npm npx
```

Each alias should invoke `$HOME/.local/bin/sfw`. These aliases only affect
interactive Zsh commands. Direct executable calls, Make recipes, Ansible
installers and AI subprocesses can bypass them. Use the explicit wrapper
when required, for example `"$HOME/.local/bin/sfw" uv pip install ...`.

### Install and verify AI clients

Confirm the saved inventory after the shell reload. Run the audit and preview first. No sudo or API tokens are needed.

```sh
make doctor
make ai-status
make ai-check
```

Review the selected clients and any migration warnings. Install missing
tools, verify the executables and repeat the preview to check for drift.

```sh
make ai-install
make ai-verify
make ai-check
```

Sign in to each approved client separately. Verification checks local
executables and versions. It does not test provider accounts.

### Maintain AI clients

With the same inventory selected, check available versions and preview
eligible upgrades.

```sh
make ai-outdated
make ai-upgrade ARGS=--check
```

Only after reviewing the proposed changes, run the upgrade and verify again.

```sh
make ai-upgrade
make ai-verify
```

Routine installation leaves existing clients in place. Some clients manage
their own updates. See the [AI role guide](../roles/ai_tools/README.md)
for tool-specific policies, upgrade holds and Hermes gateway precautions.

## Windows Hello and GitHub CLI

**Optional.** Windows Hello unlocks the Windows 1Password app. GNOME Keyring
stores GitHub CLI credentials inside Ubuntu. Connecting these two is a
separate, optional dotfiles step. Ansible installs Linux prerequisites only.
Git over SSH and commit signing have their own setup.

### Before provisioning on Windows

1. Set up Windows Hello under **Windows Settings → Accounts → Sign-in options**.
   On a managed device follow your organisation's policy.
2. Open and unlock the Windows 1Password desktop app. Under **Settings → Security**
   enable [Unlock using Windows Hello](https://support.1password.com/windows-hello/).
   Under **Settings → Developer** enable [Integrate with 1Password CLI](https://developer.1password.com/docs/cli/app-integration/).
3. In **Windows PowerShell**, install the Windows CLI if missing. Open a new
   terminal after installation so the updated PATH takes effect.

   ```powershell
   winget install --id AgileBits.1Password.CLI --exact --source winget
   ```

4. In a **local Ubuntu WSL tab**, verify Windows interoperability and approve
   the 1Password request. The vault check discards its output.

   ```sh
   op.exe --version
   op.exe vault list >/dev/null && echo "Windows vault access OK"
   ```

If `op.exe` is missing, run `(Get-Command op.exe).Source` in a new PowerShell
window. Check Windows PATH and WSL interoperability before continuing.
If `op.exe whoami` says signed out, open the desktop app, check both settings,
then try `op.exe signin` and repeat the vault check. Never share sign-in codes.
For a fresh machine return to [Prepare Ubuntu](#1-prepare-ubuntu). For an
existing one use the [targeted package update](#github-cli-and-encrypted-storage-on-an-existing-workstation).

### Check storage and sign in

Run in **Ubuntu** after provisioning. Expect gh 2.108 or newer, a working
user bus and the installed tools. If the version is older, inspect
`apt-cache policy gh` and the vendor preference below.

```sh
gh --version
command -v secret-tool
command -v gnome-keyring-daemon
/usr/bin/python3 -c 'import dbus'
systemctl --user is-active dbus.socket
```

If your dotfiles provide a 1Password keyring helper, follow their onboarding
guide **before** signing in. Otherwise create and unlock a password-protected
default collection with your Linux keyring manager. The public playbook
does not provide shell functions or create a keyring password.

Test storage with a disposable marker. Continue only if this prints
`Storage OK`. If prompted, use the keyring password you chose. Never use
a real token for this check.

```sh
(
  marker=$(cat /proc/sys/kernel/random/uuid) || exit 1
  printf %s "$marker" | secret-tool store --label="WSL storage test" wsl-check "$marker" || exit 1
  trap 'secret-tool clear wsl-check "$marker"' EXIT
  [ "$(secret-tool lookup wsl-check "$marker")" = "$marker" ] && echo "Storage OK"
)
```

For the standard CLI path, sign in once per distribution from a local tab.
Skip login if your helper already verified it. This example assumes GitHub.com
and an existing SSH key. Use the browser link manually if it does not open.

```sh
gh auth login --hostname github.com --git-protocol ssh --skip-ssh-key --web
gh auth status --active --hostname github.com
gh api user --silent
```

Confirm [keyring storage and automatic token renewal](https://docs.github.com/en/github-cli/github-cli/authenticating-with-github-cli).
If status shows `hosts.yml`, fix storage and sign in again. Never print the
file or use `--show-token` for troubleshooting. Check for `GH_TOKEN` or
`GITHUB_TOKEN` overrides without printing their values.

### Test a restart

Save work first. In **Windows PowerShell** run `wsl -l -v`, then
`wsl --terminate Ubuntu` using the actual distribution name. This closes
that distribution's jobs, tunnels and SSH sessions. Reopen Ubuntu, unlock
the keyring as needed and repeat the status and API checks in two tabs.
Verify `command gh api user --silent` before using tools that bypass shell
functions. Restore any SSH tunnels afterwards.

## Windows prerequisites for remote use

The remote path assumes an authorized private LAN, Windows 11 22H2 or later
for mirrored networking, WSL 2 and systemd inside Ubuntu. Use this section
and the SSH steps below only if another computer will manage WSL over SSH.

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
make inventory TARGET=inventory/private/wsl.ini
make ping TARGET=inventory/private/wsl.ini
make plan TARGET=inventory/private/wsl.ini
make check TARGET=inventory/private/wsl.ini ARGS=-K
```

Expect exactly one WSL target, no desktop apps or snaps and release-based
Neovim. Review the package list and diffs before
`make apply TARGET=inventory/private/wsl.ini ARGS=-K`.
The BECOME prompt expects the Ubuntu user's password. Run the preview again.
GitHub authentication uses a separate key created inside WSL. Continue with
[GitHub access](bootstrap.md#4-optional-github-access-from-the-target).

## GitHub CLI and encrypted storage on an existing workstation

The normal CLI role prefers the GitHub repository for `gh` alone at priority
600. Ubuntu Pro can otherwise prefer an older build at 510. Set
`github_cli_prefer_vendor: false` before provisioning to skip this policy.
To undo an existing pin remove `/etc/apt/preferences.d/github-cli` manually.
The optional `github_wsl_keyring_enabled` installs GNOME Keyring only on WSL.
Enable it only with a functioning systemd user bus and no competing provider.

After the GitHub APT repository is configured, update just the prerequisites
on the local machine from the repository root. Use the controller virtual
environment and your own interactive sudo prompt.

```zsh
make github-credentials-check ARGS=-K
make github-credentials-apply ARGS=-K
make github-credentials-check ARGS=-K
gh --version
apt-cache policy gh
```

Both Make targets use localhost only. The dedicated playbook opts into
the vendor preference. No login, private key or token is managed by Ansible.
A preview before the pin exists defers the version check until apply.
Use a separate browser login per device. GitHub CLI can fall back to
plaintext if the keyring fails. Continue with [account setup](#optional-personal-configuration)
and the [storage checks](#check-storage-and-sign-in).

### Controller DSA import warning

Use the Make targets above after `make setup`. Direct `ansible-playbook`
commands bypass the Makefile's narrow filter for the
[upstream SSH agent import warning](https://github.com/ansible/ansible/issues/88014).
This can appear even on local connections. It does not indicate that a DSA
key was used. Explicit `PYTHONWARNINGS` settings take precedence.
