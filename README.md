# Ubuntu DevOps Workstations

See [optional CLI, Git, security, IaC, networking and container tools](docs/workstation-tools.md) for per-host profiles, prerequisites and upgrades.

Use Ansible to provision Ubuntu desktops, headless systems or Ubuntu under
WSL. The baseline includes Zsh, Git tooling, Neovim, chezmoi, Starship, fzf
and uv. Select infrastructure tools by group. Review the [package lists](group_vars/all.yml) before applying.
A private dotfiles repository and GitHub account are optional.

Contributors can [enable local Git checks](CONTRIBUTING.md#local-hooks) in a trusted checkout.

## Start here

| Situation | Guide |
| --- | --- |
| Test in disposable guests | [Integration and end-to-end testing](docs/testing.md) |
| Choose software and feature switches | [Annotated host configuration](inventory/examples/all-options.yml) |
| Ubuntu on this computer | Quick start below |
| APT conflicts, preview differences or desktop issues | [Troubleshooting](docs/troubleshooting.md) |
| Remote Linux desktop or server | [SSH bootstrap](docs/bootstrap.md) and [environment selection](docs/reference.md#provisioning-desktops-over-ssh) |
| Windows with Ubuntu WSL | [Rebuild](docs/wsl.md#prepare-windows-for-a-rebuild), [local install from scratch](docs/wsl.md#local-install-from-a-fresh-distribution) or [remote access](docs/wsl.md#windows-prerequisites-for-remote-use) |
| Test without provisioning your computer | [Disposable Vagrant machines](docs/reference.md#vagrant-testing) |

## Upgrading an existing profile

A routine apply preserves installed tools. Fresh installs leave Terraform,
Vault, Trivy, Helm, FFmpeg and gocryptfs out of the baseline. Prometheus
and YARA-X are no longer in the release catalog. To keep managing the
DevOps tools, merge only the desired groups into your host variables.
Each [group](docs/workstation-tools.md) includes additional tools.

```yaml
workstation_tools_groups: [iac, security, media]
kubernetes_tools_enabled: true
kubernetes_tools_selected: [helm, helm-diff]
```

Use `encryption` only where gocryptfs is needed. Existing explicit APT
lists still work. To retain the previous CLI selection without adding
whole groups, set `cli_tools_packages: [gh, terraform, vault, trivy, helm, ffmpeg]`.
Review custom [release definitions](docs/reference.md#python-packages-and-applications)
before applying. Run `make plan`, `make check ARGS=-K`, `make apply ARGS=-K`,
then `make smoke`. The smoke test reads service states on native systemd
hosts. Those states alone cannot confirm firewall rules or patch coverage.

## Local quick start

**Upgrading an existing checkout?** Make defaults to the computer running
the command. Previously `make apply` targeted Vagrant. Check
`make inventory` before applying. Use `make vagrant-check` and `make vagrant-apply` for a test VM.

**WSL 2 users** should follow the [WSL walkthrough](docs/wsl.md#local-install-from-a-fresh-distribution)
for a CLI-only profile and optional Windows Hello setup before the first preview.

On x86-64 Ubuntu with Python 3.12 or newer, run as your normal user.

```sh
sudo apt-get update
sudo apt-get install -y ca-certificates curl git make python3 python3-apt python3-venv
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

If uv is missing, follow the [reviewed installer steps](docs/wsl.md#1-prepare-ubuntu).
Then prepare the controller.

```sh
mkdir -p ~/PROJECTS
git clone https://github.com/dannysheehan/ansible-ubuntu-workstation.git ~/PROJECTS/ansible-ubuntu-workstation
cd ~/PROJECTS/ansible-ubuntu-workstation
make setup
```

The first check may [defer vendor packages](docs/wsl.md#first-preview)
until the playbook installs python3-debian and refreshes the APT indexes.

If you already cloned the project, skip the clone and run setup from
the existing directory. Make uses the project virtual environment directly.
No global Ansible installation or GitHub login is needed.

### Choose optional tools

Follow the [worked example](docs/workstation-tools.md#configure-a-workstation)
to select tools from [all-options.yml](inventory/examples/all-options.yml).
Ansible reads the host file beside your selected inventory. Editing the
example alone leaves your workstation unchanged.

### Preview and apply

```sh
make inventory
make doctor
make plan
make check ARGS=-K
```

Expect only `localhost` for a local install. Review the package list and
shell changes. The `-K` prompt asks for your Ubuntu sudo password.
Open a fresh terminal after the first apply to pick up Zsh.

```sh
make apply ARGS=-K
make smoke
make check ARGS=-K
```

### Choose a persistent target

The default inventory is `inventory/hosts`. Store local feature flags in
`inventory/host_vars/localhost.yml`. For a different inventory, create a
trusted, Git-ignored `Makefile.local` beside the Makefile with one line
pointing at an existing inventory.

```makefile
TARGET := inventory/private/local.ini
```

Ansible loads host variables beside the inventory, so a private inventory
uses `inventory/private/host_vars/HOST.yml`. Use the inventory alias for HOST.
Keep passwords out of both files. `Makefile.local` runs as Make code. A saved `TARGET :=` takes
precedence over an exported TARGET. AI commands follow a saved or explicit
TARGET even if AI_INVENTORY was exported earlier. To override just the AI
target, pass `AI_INVENTORY=path` on the Make command line. Use the command
line for a one-off run.

A command-line target overrides the saved selection. For a
[remote workstation](docs/bootstrap.md#2-establish-ssh-access-from-the-controller),
check the host before deploying.

```sh
make inventory TARGET=inventory/private/remote.ini
make check TARGET=inventory/private/remote.ini ARGS=-K
```

Use `make doctor` to confirm the selected inventory after reopening a terminal.
AI, cluster and extras commands follow the same target. Remove old
`TARGET`, `INVENTORY` and `AI_INVENTORY` exports when switching to this
workflow. The older `make target-*` aliases and explicit inventory overrides
still work. `make identity-key` always runs on the current computer.
The SSH hardening and GitHub credential helpers remain local.
See [Vagrant testing](docs/reference.md#vagrant-testing) for disposable machines.

### After the first install

Use a new terminal for Zsh. Keep your original session open until the new
one works. If using your own dotfiles, set up GitHub SSH access, select
the correct chezmoi profile, and review `chezmoi diff` before applying.
Check `chezmoi verify` and your Git author in a real checkout.

For optional assistants and Socket Firewall, set `ai_tools_enabled: true`
and `socket_firewall_enabled: true` in the selected host file. Review
the tool list first. A full apply installs the enabled tools. Use
`make ai-verify` and check `alias uv npm` in a fresh Zsh terminal.
If chezmoi owns your shell, include the Socket loader in its Zsh template.
Upgrades are explicit. Preview them with `make ai-upgrade ARGS=--check`.

## Check the two playbooks for drift

After `make setup`, run `make parity` if the other workstation repository is
checked out alongside this one. Use `make parity PEER=/path/to/other/checkout`
for a different location. This optional offline check compares shared commands,
role files, Socket aliases, client selections, package groups, controller
requirements and CI test coverage. It reports differences without reading
private inventories or executing code from the other checkout. Native package
managers, WSL and Mac-only integrations are outside this comparison.
The Ubuntu repository also runs this check weekly against both main branches.

## Customize and maintain

- [Personal and work Git identities](docs/bootstrap.md#5-choose-a-git-author-and-optional-signing-key) covers email privacy, signing keys and a disposable verification test.
- [Bootstrap sequence](docs/bootstrap.md) covers controller SSH, GitHub authentication, Git authors, signing and optional dotfiles.
- [Configuration and operations](docs/reference.md) covers environment overrides, package groups, testing and maintenance.
- [Chezmoi](CHEZMOI.md) explains editable templates and conflict recovery.
- [Key-only SSH hardening](roles/ssh_hardening/README.md) is a separate opt-in for a local Ubuntu desktop.
- [WSL Socket and AI setup](docs/wsl.md#socket-and-ai-clients) includes work and personal examples, Zsh alias checks and the AI maintenance commands.
- [AI tools](roles/ai_tools/README.md) documents `make ai-check` and explicit upgrades.
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

SSH host-key checking is enabled for real machines. Regenerate old Vagrant
inventories with `make vagrant-inventory`. Run `make syntax` and `make lint` after setup for development checks.

## Optional Kubernetes and GitOps clients

Follow the [client guide](docs/cluster-tools.md) to choose Kubernetes tools,
Argo CD, Flux, SOPS, age, Cilium, Hubble, Rollouts and Workflows.
Use `make cluster-check` before `make cluster-install` with your chosen TARGET.

## AI-assisted maintenance

The maintainer uses AI tools to help maintain this project, including its
documentation. The maintainer decides which changes to merge and remains
responsible for the project.
