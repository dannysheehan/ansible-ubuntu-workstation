# Optional workstation tools

## Configure a workstation

After setup, open [all-options.yml](../inventory/examples/all-options.yml)
to see the package groups, AI agents, cluster clients and platform settings.
The template starts with empty extras and AI lists. A full play still
installs the base workstation. Use the same inventory for every command.

| Where you run Ansible | TARGET | File to edit |
| --- | --- | --- |
| On Ubuntu with the default inventory | `inventory/hosts` | `inventory/host_vars/localhost.yml` |
| Inside WSL after the [WSL walkthrough](wsl.md) | `inventory/private/local.ini` | `inventory/private/host_vars/localhost.yml` |
| On an SSH controller | Your private inventory file | `inventory/private/host_vars/HOST.yml` |

For SSH, replace `HOST` with the inventory alias. Keep the file on the
controller. For WSL, preserve the environment override and skip desktop groups.

### Start a local profile

Run these commands from the repo root for the default local inventory.
If you already have a profile or followed the WSL walkthrough, skip the copy and
edit the file from the table. Keep existing settings when merging changes.

```sh
mkdir -p inventory/host_vars
cp -n inventory/examples/all-options.yml inventory/host_vars/localhost.yml
chmod 600 inventory/host_vars/localhost.yml
git check-ignore inventory/host_vars/localhost.yml
nano inventory/host_vars/localhost.yml
```

### Select tools and verify the plan

For example, to install delta, lazygit, tea and development checks,
uncomment the `git`, `gitea` and `dev_checks` lines inside
`workstation_tools_groups`. Keep the commas. The short form is equivalent.

```yaml
workstation_tools_groups: [git, gitea, dev_checks]
```

Keep one copy of the key. Add to existing lists because a host list replaces
inherited choices. Save your changes. Set `target` once in the same shell,
using the inventory from the table.

```sh
# Default local Ubuntu inventory
target=inventory/hosts
```

If you followed the WSL walkthrough, use its private inventory instead.

```sh
target=inventory/private/local.ini
```

Check which host and packages Ansible selected.

```sh
make inventory TARGET="$target"
make plan TARGET="$target"
make extras-check TARGET="$target" ARGS=-K
```

Expect only the intended host. Look for all three groups under `extras` in
the plan. If the list is empty, check the inventory directory and host alias
before proceeding. After reviewing the preview, install and check again.

```sh
make extras-install TARGET="$target" ARGS=-K
make extras-check TARGET="$target" ARGS=-K
```

On the workstation run `tea --version` and `actionlint -version`.
For other sections use `make cluster-check` or `make ai-check` with the
same target. Standalone AI commands use `ai_tools_selected` even when
`ai_tools_enabled` is false in the full play. Review the list first.

## Go development

Add `go` to your existing `workstation_tools_groups` list. For Go alone use
`workstation_tools_groups: [go]`. This selects the Ubuntu packages `golang-go`, `gopls` and `delve`. Enable the Universe component for the editor and debugger packages.

```zsh
make extras-check
make extras-install ARGS=-K
go version
gopls version
dlv version
```

Preview updates with `make extras-upgrade ARGS=--check` and apply them with
`make extras-upgrade ARGS=-K`. These commands cover all selected groups.

Each project tracks its dependencies in `go.mod` and checksums in `go.sum`.
Run `go test ./...` from the module root without activating a virtual environment.
With [automatic toolchain selection](https://go.dev/doc/toolchain), Go 1.21+
can download a newer compiler when a project requires one. Check
`go env GOTOOLCHAIN` and compare `go version` inside the project with
`GOTOOLCHAIN=local go version` to see which compiler is active. The first
download needs network access. Editor and debugger versions still follow
the package manager and may lag behind the project's compiler.

## Group reference

Choose groups in `inventory/host_vars/localhost.yml` for the default inventory
or `inventory/private/host_vars/HOST.yml` for a private inventory.
For a minimal development check setup select `workstation_tools_groups: [dev_checks]`.
Add `dev_checks` to any existing selection to preserve other groups.
Ubuntu 24.04+ provides Python 3.12 or newer through python3. The role checks the target interpreter and reuses the pinned Gitleaks release on x86-64.
Preview with `make extras-check` and install with `make extras-install`.
On the target check `python3 --version`, `shellcheck --version` and `gitleaks version`.

All groups default to off. Select just `[git]` for example, or combine groups as shown below.

```yaml
workstation_tools_groups: [cli, git, security, iac, network, containers, dev_checks]
socket_firewall_enabled: true
ai_tools_enabled: true
ai_tools_selected: [opencode, codex, claude, agy, copilot, grok, hermes]
```

| Group | What it adds |
| --- | --- |
| `media` | Convert and inspect audio and video with FFmpeg and download media with yt-dlp. |
| `encryption` | Install gocryptfs on Ubuntu. Mounting requires FUSE support. No mounts or credentials are configured. |
| `go` | Install the [Go development tools](#go-development) including gofmt, gopls and Delve. |
| `dev_checks` | Install Python 3.12+, ShellCheck, Gitleaks, pre-commit, Bats and actionlint. [Enable hooks](../CONTRIBUTING.md#local-hooks) per trusted checkout. |
| `cli` | Query JSON and YAML with jq and Mike Farah yq. Search with ripgrep and fd, preview with bat, read Markdown with Glow, inspect resources with btop and dust. Use tmux for persistent sessions, direnv for project environments, just for tasks, xh for HTTP, tealdeer for `tldr`, ShellCheck and shfmt for scripts. Benchmark commands with hyperfine and rerun them with watchexec. |
| `github` | Run selected GitHub Actions locally with act using an existing Docker-compatible engine. |
| `atlassian` | Install the Teamwork Graph CLI (`twg`). Sign in separately on the workstation when needed. |
| `ai_security` | Install NVIDIA SkillSpector with uv to review skill directories. APT provides the compiler and Python and OpenSSL headers for building yara-python. |
| `embedded_desktop` | Install Arduino IDE and Etcher on a graphical workstation. |
| `embedded` | Install esptool and mpremote with uv for ESP and MicroPython boards. |
| `cryptomator` | Install the pinned CLI and, on native Ubuntu desktops, the Cryptomator AppImage and menu entry. |
| `gitea` | Install `tea` for existing Gitea workflows using the checksum-pinned [Linux amd64 release](https://dl.gitea.com/tea/0.16.0/). [Gitea retired tea](https://blog.gitea.com/release-of-gitea-cli-1.0.0/) in favour of `gt`. |
| `git` | Inspect changes with delta and stage hunks in lazygit. Git settings stay in your dotfiles. |
| `security` | Scan for secrets with Gitleaks, assess images with Trivy, generate SBOMs with Syft and verify signatures with Cosign. Check project dependencies with OSV-Scanner. Install pre-commit hooks separately in trusted repositories. |
| `iac` | Plan with Terraform or OpenTofu, orchestrate with Terragrunt, check modules with TFLint, generate documentation with terraform-docs, build images with Packer and use Vault. Check playbooks with ansible-lint and yamllint. |
| `network` | Diagnose DNS with dig and doggo, paths with mtr and gping, throughput with iperf3 and traffic with tcpdump. Includes socat, netcat, whois, OpenSSL and grpcurl. Manage ACME certificates with lego. |
| `containers` | Inspect running workloads with lazydocker, layers with Dive and registry images with Skopeo and Crane. Check Dockerfiles with Hadolint. No runtime is installed by this group. |

For example, to test vaults and develop shell scripts, merge the following
groups into the workstation's existing selection.

```yaml
workstation_tools_groups: [dev_checks, cryptomator]
```

Check `cryptomator-cli --version` and `cryptomator-cli list-mounters` after
installation. Ubuntu uses FUSE 3 on x86-64. Select `encryption` as well to keep
gocryptfs available during migration. The personal dotfiles switch
`manageVault` installs the separate `vault.sh` helper. Vault creation and
mounting are explicit user actions.

With `workstation_install_gui_apps` enabled on native Ubuntu, launch Cryptomator
from the applications menu or run `cryptomator`. Lock a vault before switching
between the CLI and the desktop app. WSL and headless installations select
only the CLI. Turning off desktop installation leaves existing files in place.

Run the base workstation setup before selecting the uv groups. The extras
installer preserves existing Python commands. Use `uv tool upgrade` with
the package name to update a uv-managed command. Keep logins, vault paths
and credentials on the target.

For a self-hosted Gitea instance, add `gitea` to your existing
`workstation_tools_groups`, for example `[git, gitea]`. After installation,
check `tea --version` and use `tea login add` interactively on the target.
Keep the server address and credentials in the local client configuration.

```sh
make extras-check
make extras-install ARGS=-K
make extras-check
```

The full play also honors the groups. To update the selected tools explicitly,
preview with `make extras-upgrade ARGS=--check` and run `make extras-upgrade ARGS=-K`.
Removing a group stops managing it and leaves installed programs in place.
Review project files before enabling direnv or hooks.

Socket is a separate opt-in. Source `~/.config/socket/aliases.zsh` from interactive
zsh if your dotfiles do not already do so. Check `alias npm uv` in a new terminal.
The aliases cover cargo, pip, pip3, uv, npm and npx. They do not intercept direct
binary calls, scripts or other shells. Remove the source hook to stop using them.

AI tools have their own lifecycle. Use `make ai-check`, `make ai-install`
and `make ai-verify`. Sign in interactively. The installer leaves the Hermes
gateway service disabled on fresh installs. Use `make ai-outdated` for update review.

## Ubuntu and WSL

The full play and extras commands configure HashiCorp and Trivy sources when selected. The complete
profile targets x86-64 Ubuntu 26.04. Check package availability on older releases.
APT changes require sudo. Use `make extras-install ARGS="--skip-tags system-packages"`
for only the pinned user binaries and Socket aliases. Add `~/.local/bin` to PATH.
The `cli` group installs dust and xh from pinned Linux releases. The `git`
and `security` groups do the same for lazygit and cosign respectively.
These four commands do not require distribution packages on Ubuntu 24.04.
Ubuntu provides `fdfind` and `batcat`. Existing external executables are preserved.
Check `yq --version` if another yq is on PATH. To refresh user binaries, review
the URL, archive member and SHA-256 together in `roles/workstation_tools/vars/main.yml`
and run the explicit upgrade. APT uses the configured package indexes.

For Docker Desktop, enable integration for the distribution in Windows first.
Set `workstation_tools_verify_desktop: true` with the containers group to check
Docker server access, Compose and Buildx. The checks use your current Docker context.
They never install an engine, switch contexts or read kubeconfigs.

## Optional AI utilities

For [Pi, ccusage and ah](../roles/ai_tools/README.md#pi-local-usage-reports-and-session-search),
use the separate AI commands above. Keep session search opt-in on personal
hosts and check workplace policy before installing log readers.

## Reading Markdown

Select the `cli` group to include [Glow](https://github.com/charmbracelet/glow).
Run `glow README.md` to render a local file or `glow -p README.md` to page through it.

On x86-64 Ubuntu and WSL the installer checks the pinned SHA-256 before
extracting only the Glow executable into user storage. This avoids adding a
system-wide APT source. For a new pin, verify the release's `checksums.txt`
against `checksums.txt.sigstore.json` with Sigstore. Check the GitHub Actions
issuer, Charm's shared release workflow and the Glow repository and version
tag before copying the Linux archive digest. The installer uses the reviewed
digest on each download. Use `make extras-upgrade` to refresh managed links.
