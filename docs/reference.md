# Ubuntu configuration and operations

## Layout

- `playbook.yaml`: top-level orchestration
- `group_vars/all.yml`: workstation package and application lists
- `roles/base`: core packages and system configuration (all environments)
- `roles/apt-repositories`: centralised APT repository management
- `roles/cli-tools`: GitHub CLI, 1Password CLI and explicit APT selections
- `roles/snap-packages`: shared Snap installation for CLI and GUI package lists
- `roles/neovim`: default editor configuration and official-release fallback
- `roles/gui-applications`: desktop APT applications and the Zed installer (GUI only)
- `roles/vagrant`: optional Vagrant and libvirt test/development setup

## Features

### Environment Detection

The playbook automatically detects your environment:

- **GUI Desktop**: Full desktop with X11/Wayland, or an active display manager (gdm3, lightdm, sddm)
- **Headless Server**: Terminal-only, no GUI
- **WSL**: Windows Subsystem for Linux

Based on detection, it installs appropriate packages:

- CLI tools install on all environments
- GUI applications only install on desktop environments
- Snap packages skip WSL environments

#### Provisioning desktops over SSH

SSH sessions do not expose `DISPLAY` or `WAYLAND_DISPLAY`, so auto-detection alone may classify a real desktop machine as headless and skip GUI roles. Use one of these approaches:

1. **Inventory override (recommended for production desktops):** add the host to a `desktops` group and set `workstation_environment_override: gui` in `inventory/group_vars/desktops.yml` (see the included example file).
2. **Fact-based fallback:** when no override is set and the host is classified as headless, the playbook checks whether a display manager is active and promotes the host to GUI before roles run.
3. **Vagrant desktop targets:** `bootstrap.sh` injects `workstation_environment=gui` into generated inventories for desktop VMs.

Example inventory for a physical desktop provisioned over SSH:

```ini
[desktops]
my-workstation ansible_host=desktop.example.com ansible_user=developer

[desktops:vars]
workstation_environment_override=gui
```

Alternatively select the GUI environment in group variables. Keep privilege escalation scoped to the tasks that require it.

### Supported Environments

| Environment | CLI Tools | CLI Snaps | GUI Apps / Snaps | 1Password |
| --- | --- | --- | --- | --- |
| GUI Desktop | ✅ | ✅ | ✅ | CLI + Desktop |
| Headless Server | ✅ | ✅ | ❌ | CLI only |
| WSL | ✅ | ❌ | ❌ | CLI only |

WSL uses the official-release installation method for Neovim instead.

## Prerequisites

- Ubuntu workstation with `sudo` access
- `python3`, `python3-venv`, `uv`, and `git`
- Network access to GitHub and the configured package repositories

## Local Setup

Create a virtual environment for this repository's Ansible tooling:

```bash
python3 -m venv .venv
. .venv/bin/activate
uv pip install --require-hashes --only-binary=:all: -r requirements.lock
```

Install required Ansible collections:

```bash
make install-requirements
```

This clones each collection from its upstream Git repository at the commit
SHA pinned in `requirements.yaml`. Galaxy is not used.

### Python Packages and Applications

- Local Python dependencies for working on this repository belong in `requirements.txt` and are installed into the activated virtual environment with `uv pip install --require-hashes --only-binary=:all: -r requirements.lock`.
- Python command-line applications provisioned onto a workstation belong in `base_uv_tools_to_install` in `group_vars/all.yml`; the `base` role installs them with `uv tool install`.
- For target binaries, review the fixed release URL, SHA-256 and regular archive member together in [the catalog](../group_vars/all.yml) and [uv pins](../roles/base/vars/main.yml). Verify the archive digest against upstream metadata before committing an update.
- Existing filters using `repository` still work. Replace any custom `gh-release-install` entries with `name`, `repository`, `url`, `sha256` and `member` fields as shown in the catalog. The x86-64 installer writes under `~/.local/share/base-tools` and links into `~/.local/bin`.
- Existing executables in the user bin directory are preserved. Preview a managed pin change with `make check ARGS="-K -e base_releases_upgrade=true"` and use the same arguments with `make apply`. Back up and move any older unmanaged executable yourself before adopting the new pin. This also applies to uv installed during manual controller bootstrap.
- The base workstation user's login shell is controlled by `base_user_name`, `base_user_home`, and `base_user_shell`; the default configuration installs `zsh` and sets the base user shell to `/bin/zsh`.

### Shell and Dotfiles

- The base role installs `zsh`, `chezmoi`, and `starship`, but it does not manage shell startup files or prompt configuration.
- The base role creates a minimal `~/.zshrc` only when the file is absent, to suppress `zsh-newuser-install` on first login.
- Manage `~/.zshrc` in chezmoi, typically as `dot_zshrc.tmpl`, and initialize Starship there with `eval "$(starship init zsh)"`.
- Manage Starship configuration in chezmoi as `dot_config/starship.toml.tmpl`, which applies to `~/.config/starship.toml`.
- For WSL-specific prompt settings, use chezmoi template data such as `.chezmoi.os` and `.chezmoi.kernel.osrelease` in the Starship template.
- To apply dotfiles as part of bootstrap, set `chezmoi_apply_enabled=true` and select either `chezmoi_source_dir` or `chezmoi_source_repo`. Check mode previews pending paths. See [the shared dotfiles guide](../CHEZMOI.md).

### Snap packages

`roles/snap-packages` installs snapd and manages both package lists from
`group_vars/all.yml`:

- `cli_snap_packages`: terminal tools such as Neovim, on desktops and servers.
- `gui_apps_snap_packages`: desktop applications, added only when
  `workstation_install_gui_apps` is enabled.

Each entry supports `name`, optional `channel` (default `latest/stable`),
`classic` (default `false`) and `enabled` (default `true`). The Neovim entry is
conditioned on `neovim_enabled` and the selected installation method.
`workstation_install_snaps` defaults to true on regular Ubuntu and false on WSL.
The playbook reuses the shared role for each list, retaining the `cli-tools` and
`gui` tags; `--skip-tags gui` also excludes desktop Snaps.
Use `--tags snaps` on the main playbook to select the shared role; existing
`always`-tagged bootstrap and repository tasks also run. For just Neovim, use
`neovim.yaml`, which selects only its entry from the CLI Snap list.

### Neovim and updates

Neovim replaces Vim in the managed workstation configuration. On regular Ubuntu,
Ansible installs the `nvim` Snap with classic confinement and tracks
`latest/stable`. Snapd automatically refreshes it between Ansible runs according
to the machine's existing refresh policy. No cron job or separate updater is
needed. Existing Snap refresh holds and schedules are respected.
See [Snap's update policy](https://snapcraft.io/docs/how-to-guides/manage-snaps/manage-updates/).

This choice keeps a managed package current enough for the existing LazyVim
configuration. Ubuntu 24.04's APT package is 0.9.5, whereas current LazyVim needs
Neovim 0.11.2 or newer. The stable Snap was 0.12.7 when checked on 2026-12-06.
See the [Ubuntu package](https://packages.ubuntu.com/noble/neovim),
[LazyVim requirements](https://www.lazyvim.org/) and
[Neovim Snap](https://snapcraft.io/nvim).

Deploy or check only the editor on your workstation, without running unrelated
roles tagged `always` in the main playbook:

```sh
ansible-playbook -K --check --diff neovim.yaml
ansible-playbook -K neovim.yaml
```

The full `playbook.yaml` runs the shared Snap role before configuring Neovim. Configuration lives in
`group_vars/all.yml`:

```yaml
neovim_enabled: true
neovim_install_method: snap       # snap or release
neovim_release_version: latest   # Used only by the release method
neovim_set_default_editor: true
```

The role selects Neovim for Ubuntu's `editor` alternative and the workstation
user's `~/.selected_editor`. A small `/usr/local/bin/neovim-editor` wrapper
invokes the executable explicitly, including when called through `editor`.
Existing Vim packages are not uninstalled and the `vim` command is not aliased.
Shell settings such as `EDITOR` and `VISUAL` can override the system default;
keep `export EDITOR=nvim` and `export VISUAL=nvim` in your chezmoi-managed shell
configuration. Neovim configuration and LazyVim/plugin updates remain separate
from updating the editor executable.

No AppImage migration or legacy executable cleanup is performed. Existing
Neovim configuration and user-local binaries are left alone; ensure your shell's
`nvim` resolves to the installation you intend to use.

On WSL the default is `release`, consistent with this repository avoiding Snap
there. It downloads the official stable Linux archive, verifies its SHA-256 from
GitHub release metadata, and retains the full runtime in a versioned directory
under `/opt/neovim`. A newly downloaded version must pass a headless runtime
check before `/usr/local/bin/nvim` switches to it. Old version directories are
retained. This method updates on each Ansible apply, not in the background;
`neovim_release_version: vX.Y.Z` can pin an available stable release with a
published archive digest. Linux x86-64 and ARM64 archives are supported.

The headless CI jobs fetch public Neovim metadata once with the runner's
read-only GitHub token. Each container reuses the same release and SHA-256
digest for the preview and both applies. Only the metadata enters the container.
Normal workstation runs query GitHub directly.

For VM testing, bootstrap the existing Vagrant target and run the focused
playbook with its generated inventory:

```sh
make vagrant-bootstrap
ansible-playbook -i vagrant/ubuntu-24.04-inventory.ini neovim.yaml
ansible-playbook -i vagrant/ubuntu-24.04-inventory.ini neovim.yaml
ansible-playbook -i vagrant/ubuntu-24.04-inventory.ini tests/neovim-smoke.yml
```

### Zed and Brave

The existing desktop roles also install:

- **Brave** from its [official stable APT repository](https://brave.com/linux/).
  The `apt-repositories` role manages its signing key and deb822 source; the
  `gui-applications` role installs `brave-browser` from `gui_apps_apt_packages`.
  Updates come through normal APT upgrades. Adding this repository does not
  enable unattended updates for third-party packages.
- **Zed** using its [official Linux installer](https://zed.dev/docs/linux), since
  upstream does not provide an Ubuntu APT package. A small task in
  `gui-applications` installs the stable build as the workstation user, including
  the `~/.local/bin/zed` command and desktop launcher. Repeat runs leave it in
  place; Zed's [built-in update check](https://zed.dev/docs/reference/all-settings#auto-update)
  is enabled by default. Existing settings are preserved. Set
  `gui_apps_zed_enabled: false` to omit it.

Both are included on the next desktop deployment with `make apply ARGS=-K`.
The package list in `group_vars/all.yml` overrides the role defaults, so keep both
lists in sync when changing the standard applications. Zed requires a working
Vulkan graphics driver and desktop portal backend; the playbook installs runtime
libraries but does not replace graphics drivers.

## Common Commands

Run from the checkout after `make setup`. Confirm the inventory before
deployment. For an SSH target append `TARGET=inventory/private/remote.ini`
to each command. Direct Ansible invocations ignore Makefile.local.

```sh
make inventory
make doctor
make plan
make check ARGS=-K
make apply ARGS=-K
make smoke
```

## Selective Installation

Preview a selection with tags. Replace `check` with `apply` after review. The base and repository tasks use the always tag and can also run.

```bash
# Select CLI tools
make check ARGS="-K --tags cli-tools"

# Select GUI applications
make check ARGS="-K --tags gui"

# Install base packages only
make check ARGS="-K --tags base"

# Install everything except GUI apps
make check ARGS="-K --skip-tags gui"
```

## Configuration

### Environment Override

Override auto-detection if needed:

```bash
# Force GUI apps on headless system
make check ARGS="-K -e workstation_install_gui_apps=true"

# Skip GUI apps on desktop
make check ARGS="-K -e workstation_install_gui_apps=false"
```

### Optional Features

Set optional features in the selected inventory’s host variables file.

```yaml
# Enable Vagrant/libvirt support
vagrant_workstation_enabled: true

# Enable 1Password (CLI on all, desktop on GUI)
onepassword_enabled: true
```

Or via command line:

```bash
make check ARGS="-K -e vagrant_workstation_enabled=true"
```

### Published plugins and local gems

Set both lists in private host variables. Published plugins are installed
by name. For local plugins, use absolute paths on the target to trusted
RubyGems builds with their original `name-version.gem` filenames.

```yaml
vagrant_workstation_enabled: true
vagrant_workstation_plugins: [vagrant-libvirt, vagrant-hostmanager]
vagrant_workstation_gems:
  - "/opt/packages/vagrant-talos-0.1.0.pre.1.gem"
```

The published list defaults to `[vagrant-libvirt]` on Ubuntu and `[]` on macOS.
The local list defaults to `[]` on both. Empty lists leave existing plugins
installed. Use only one source per plugin. A matching local version is skipped,
so bump the version for changed builds. Move any previous `vagrant_talos_gem`
path into `vagrant_workstation_gems` as a list entry.

For the experimental [Talos provider](https://github.com/dannysheehan/vagrant-talos),
build a reviewed checkout with Ruby 3.1+ using `gem build vagrant-talos.gemspec`
from its root. Copy the resulting gem to the selected target path.

Set `vagrant_workstation_plugins: []` for local gems only. Ubuntu configures
libvirt packages and groups separately.

After confirming the inventory, preview with `make check ARGS="-K --tags vagrant"`,
apply with `make apply ARGS="-K --tags vagrant"` and verify with
`make smoke ARGS="--tags vagrant"`. The main playbook also runs its
always-tagged base and repository tasks. Supply talosctl and credentials
separately at runtime. These steps do not contact a Talos node.

## Installed Software

### Base Packages (All Environments)

- Bootstrap: ca-certificates, curl, git, gpg
- CLI utilities include Zsh, plugins, zoxide, tree and bat.
- Pinned GitHub releases include uv, uvx, chezmoi, Starship and fzf.

### CLI Tools (All Environments)

- Editor: Neovim (stable Snap on regular Ubuntu; official releases on WSL)
- GitHub: gh
- Select Terraform and Vault with `iac`, Trivy with `security` and Helm with the [cluster settings](cluster-tools.md).
- 1Password CLI: op command (when enabled)

### GUI Applications (Desktop Only)

- Browsers: Brave (official APT repository), Google Chrome
- Terminals: Warp Terminal
- Cloud sync: Insync
- Development: Zed (official stable installer), VS Code, PowerShell
- 1Password desktop app (when enabled)
- Snap packages: obsidian, telegram-desktop, postman, slack

### Optional: Vagrant/libvirt

- Vagrant, libvirt/QEMU packages
- vagrant-libvirt plugin
- User added to kvm and libvirt groups

## Vagrant Testing

This repo includes a Vagrant/libvirt harness for testing the playbook against a fresh Ubuntu VM.

This is an integration test harness, not a replacement for `ansible-lint`. The recommended workflow is:

```bash
make syntax
make lint
make vagrant-bootstrap
make vagrant-check
```

The default Vagrant target is `ubuntu-24.04`. To run the same workflow against the Ubuntu 26.04 desktop target:

```bash
make vagrant-bootstrap VAGRANT_TARGET=ubuntu-26.04-desktop
make vagrant-check VAGRANT_TARGET=ubuntu-26.04-desktop
```

Convenience targets are also available:

```bash
make check-ubuntu-26-04-desktop
make apply-ubuntu-26-04-desktop
make destroy-ubuntu-26-04-desktop
make ssh-ubuntu-26-04-desktop
make status-ubuntu-26-04-desktop
make provision-ubuntu-26-04-desktop
```

The desktop targets use the Ubuntu cloud-image Vagrant boxes with a minimal GUI overlay instead of separate desktop boxes.
Vagrant installs `ubuntu-desktop-minimal`, sets the `vagrant` user's password to `vagrant` for graphical login, switches the VM to `graphical.target`, enables `gdm3.service`, and configures libvirt graphics as SPICE by default so the GNOME/Wayland greeter is available from `virt-manager` or `virt-viewer`.
During the desktop package install, Vagrant keeps the VM on `systemd-networkd`, temporarily defers service starts and restarts with `policy-rc.d`, and holds the already-running 24.04 `systemd` packages until the overlay install is complete. Without those guards, Ubuntu 24.04 can drop the active SSH provisioner session while configuring desktop dependencies such as `systemd` and NetworkManager.
If a 24.04 desktop VM was created before this workaround and no longer answers SSH, recreate that disposable target with `make destroy-ubuntu-24-04-desktop` followed by `make apply-ubuntu-24-04-desktop`.

Cloud-image boxes ship the `vagrant` user as SSH-key-only with a *locked* password, so the provisioning runs both `chpasswd` and `passwd -u vagrant` to set a fresh hash and clear the lock.
Without the unlock step GDM rejects `vagrant`/`vagrant` even though the password appears to be set (`passwd -S vagrant` reports `L` instead of `P`).
Both commands are idempotent, so re-running `vagrant provision` (or `make provision-ubuntu-26-04-desktop`) repairs an already-created VM whose account is still locked.

### Connecting to the desktop console

The desktop targets expose a SPICE display, but `vagrant-libvirt` binds it to a local socket rather than a TCP port, so you must attach through libvirt rather than connect to a network address. Find the domain name, then attach with `virt-viewer`:

```bash
# List the libvirt domains (vagrant-libvirt uses the system connection)
virsh --connect qemu:///system list --all

# Attach to the SPICE console — the --attach flag is required for socket-bound
# displays; a plain `virt-viewer spice://...` fails with
# "Display can only be attached through libvirt with --attach".
virt-viewer --attach --connect qemu:///system vagrant_ubuntu-26.04-desktop
```

`virt-manager --connect qemu:///system` is the GUI equivalent — double-click the running VM and it attaches the same way. Log in at the GDM greeter with `vagrant` / `vagrant` (click **Not listed?** and type `vagrant` if the user is not shown).

Because Ansible still connects over SSH, the SSH session does not inherit `DISPLAY` or `WAYLAND_DISPLAY` from the graphical console. The generated inventory therefore writes GUI variables for desktop targets so SSH-based Ansible runs exercise the desktop roles while the VM still has a real graphical stack.

Some third-party APT repositories do not publish packages for a new Ubuntu codename immediately. Repository-specific suite overrides in `group_vars/all.yml`, such as the HashiCorp `resolute` to `noble` fallback, let the playbook keep testing new Ubuntu releases without changing the host's detected distribution release globally.

What each step proves:

- `make syntax` verifies Ansible can parse the playbook, roles, handlers, and variables.
- `make lint` catches style, idempotence, and common Ansible correctness issues.
- `make vagrant-bootstrap` creates or starts the Ubuntu VM, generates a temporary inventory, and verifies SSH connectivity with Ansible.
- `make vagrant-check` runs the workstation playbook against the VM in Ansible check mode with diffs enabled.

`make vagrant-check` is useful before changing a real workstation because it exercises host facts, privilege escalation, repositories, package task structure, handlers, role ordering, and variable wiring on a clean Ubuntu target.

For a full convergence test, run the playbook against the disposable VM:

```bash
make vagrant-apply
make vagrant-apply
```

The first `make vagrant-apply` performs the installation. The second run should be mostly idempotent.

For faster feedback, test one role at a time:

```bash
make vagrant-check ARGS="--tags base"
make vagrant-check ARGS="--tags cli-tools"
make vagrant-check ARGS="--tags gui"
make vagrant-check ARGS="--extra-vars vagrant_workstation_enabled=true --tags vagrant"
```

Destroy and recreate the VM when you need a clean target:

```bash
make vagrant-destroy
make vagrant-bootstrap
```

Common test commands:

```bash
make vagrant-bootstrap
make vagrant-check
make vagrant-apply
make vagrant-apply-smoke
make vagrant-ssh
make vagrant-status
make vagrant-destroy
```

The VM inventory is generated at `vagrant/<target>-inventory.ini` from `vagrant ssh-config`. Pass extra Ansible arguments with `ARGS`:

```bash
make vagrant-check ARGS="--tags base"
```

## Migration from Previous Version

If upgrading from the previous structure:

### Variable Changes

Old variables have been renamed for clarity:

| Old Variable | New Variable |
| --- | --- |
| `common_workstation_bootstrap_packages` | `base_bootstrap_packages` |
| `common_workstation_packages_to_install` | `base_cli_packages` |
| `common_workstation_user_groups` | `base_user_groups` |
| `common_workstation_deb_to_install` | `base_deb_to_install` |
| `common_workstation_pipx_to_install` | `base_uv_tools_to_install` |
| `common_workstation_applications_to_install` | `base_github_releases` |
| `common_workstation_snaps_to_install` | `gui_apps_snap_packages` |
| `common_workstation_snaps_enabled` | `workstation_install_snaps` (auto-detected) |

### Role Changes

- `common` → `base`
- `insync` → split into `apt-repositories`, `cli-tools`, and `gui-applications`
- `vscode` → merged into `apt-repositories` and `gui-applications`
- `onepassword` → merged into `apt-repositories`, `cli-tools` (CLI), and `gui-applications` (desktop)

### Behaviour Changes

1. **Environment-aware installation**: GUI apps won't install on headless systems by default
2. **1Password**: Now installs CLI on all systems, desktop app on GUI systems
3. **Repository management**: Centralised in `apt-repositories` role
4. **Snap packages**: Only install on GUI non-WSL systems

## Notes

- `ansible.cfg` sets the default inventory and roles path for this repository.
- Privilege escalation is handled explicitly in tasks and roles rather than forced globally.
- `group_vars/all.yml` is the main place to add or remove workstation packages, snaps, uv tools, and GitHub release installs.
- `vagrant_workstation_enabled` controls whether workstation deploys install Vagrant/libvirt support.
- `onepassword_enabled` controls 1Password installation (CLI everywhere, desktop on GUI).
- Environment detection can be overridden with `workstation_install_gui_apps` variable.

## Architecture

The refactored structure follows these principles:

1. **Separation of concerns**: Each role has a single, clear purpose
2. **Environment awareness**: Automatic detection and conditional installation
3. **Centralised repository management**: All APT repositories in one place
4. **Reusability**: Roles can be used independently
5. **Best practices**: Following patterns from ansible-desktop-ubuntu reference
