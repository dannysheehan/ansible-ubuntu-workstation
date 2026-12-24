# Ubuntu DevOps Workstations

See [optional CLI, Git, security, IaC, networking and container tools](docs/workstation-tools.md) for per-host profiles, prerequisites and upgrades.

Use Ansible to provision Ubuntu desktops, headless systems or Ubuntu under
WSL. The baseline includes Zsh, Git tooling, Neovim, chezmoi, Terraform, Vault,
Trivy and Helm. Review the [package lists](group_vars/all.yml) before applying.
A private dotfiles repository and GitHub account are optional.

## Start here

| Situation | Guide |
| --- | --- |
| Ubuntu on this computer | Quick start below |
| Remote Linux desktop or server | [SSH bootstrap](docs/bootstrap.md) and [environment selection](docs/reference.md#provisioning-desktops-over-ssh) |
| Windows with Ubuntu WSL | [Rebuild](docs/wsl.md#prepare-windows-for-a-rebuild), [local install from scratch](docs/wsl.md#local-install-from-a-fresh-distribution) or [remote access](docs/wsl.md#windows-prerequisites-for-remote-use) |
| Test without provisioning your computer | [Disposable Vagrant machines](docs/reference.md#vagrant-testing) |

## Quick start

On a new WSL distribution, start with the [WSL walkthrough](docs/wsl.md).
For encrypted GitHub CLI logins, review [Windows Hello and WSL keyring setup](docs/wsl.md#windows-hello-and-github-cli)
**before the first preview**. The keyring is opt-in. You can install the
workstation without a GitHub account, Windows Hello or 1Password.

The controller needs Python 3.12+, venv, [uv](https://docs.astral.sh/uv/),
Make and Git. The Ubuntu target needs Python 3, python3-apt and a sudo-capable
user. The default release assets require x86-64. For local provisioning they are the same machine. From the repo root run

```sh
make setup
export TARGET=inventory/hosts
make target-ping
make target-plan
make target-check ARGS=-K
```

For remote provisioning change TARGET to your edited copy of
[remote.ini](inventory/examples/remote.ini) **before** the ping and preview.
On fresh targets the playbook installs `python3-debian` before managing APT
sources. Check mode [reports deferred package checks](docs/wsl.md#first-preview)
until the new indexes exist.
Review proposed repository changes, package selection and the switch to Zsh.
Then run

```sh
make target-apply ARGS=-K
make target-check ARGS=-K
```

Keep your existing session open while testing a fresh login. Check
`zsh --version`, `~/.local/bin/chezmoi --version` and `nvim --version`
on the target. The older `make check` and `make apply` targets start Vagrant.

## Customize and maintain

- [Personal and work Git identities](docs/bootstrap.md#5-choose-a-git-author-and-optional-signing-key) covers email privacy, signing keys and a disposable verification test.
- [Bootstrap sequence](docs/bootstrap.md) covers controller SSH, GitHub authentication, Git authors, signing and optional dotfiles.
- [Configuration and operations](docs/reference.md) covers environment overrides, package groups, testing and maintenance.
- [Chezmoi](CHEZMOI.md) explains editable templates and conflict recovery.
- [Key-only SSH hardening](roles/ssh_hardening/README.md) is a separate opt-in for a local Ubuntu desktop.
- [WSL Socket and AI setup](docs/wsl.md#socket-and-ai-clients) includes work and personal examples, Zsh alias checks and the AI maintenance commands.
- [AI tools](roles/ai_tools/README.md) documents `make ai-check AI_INVENTORY="$TARGET"` and explicit upgrades.
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

SSH host-key checking is enabled for real machines. Regenerate old Vagrant
inventories with `make inventory`. Run `make syntax` and `make lint` in the
activated controller environment for development checks.

## Optional Kubernetes and GitOps clients

Follow the [client guide](docs/cluster-tools.md) to choose Kubernetes tools,
Argo CD, Flux, SOPS, age, Cilium, Hubble, Rollouts and Workflows.
Use `make cluster-check` before `make cluster-install` with your chosen TARGET.
