# Contributing

Start from main. Describe the affected OS, architecture, local or SSH connection
and whether the machine was new or already provisioned. Use fictional example
hosts. Keep real inventory and host variables in the ignored `inventory/private/`
directory. Avoid adding personal defaults, credentials or mandatory accounts.

Read the [bootstrap guide](docs/bootstrap.md). Run the repository's syntax
and lint checks and `python3 tests/identity.py`. For AI role changes run
`python3 roles/ai_tools/tests/test_maintenance.py` and
`python3 roles/ai_tools/tests/smoke.py` using the controller environment.
Keep the standalone identity and AI roles usable from an extracted archive.

On a disposable target, review check mode, apply and check again. Document
any non-idempotent tasks, limitations and untested platforms. Include a
recovery procedure for changes that affect login, networking or user data.
Review `git diff --cached` and `git diff --cached --check` before publishing.
Report sensitive findings through [SECURITY.md](SECURITY.md).
See the [release checklist](docs/releasing.md) before publishing.

## GitHub Flow

Branch from current `main`, make a focused change and open a pull request.
Use a short-lived branch such as `fix/shell-startup`. Resolve review threads,
update the branch after changes to `main` and squash merge once checks pass.
The sole maintainer can merge their own PR after CI. Seek a second reviewer
for changes to login, installers, privileges and workflows whenever possible.

Renovate handles dependency updates for Git-pinned Ansible collections,
GitHub Actions, Python controller packages, pre-commit hooks, digest-pinned
container images and annotated version variables. Dependabot version updates
are disabled so the two bots do not overlap. Keep Dependabot security alerts
enabled in the repository settings. Review release notes, upstream commit
hashes and any new permissions before merging. Keep Actions pinned to full
commit hashes. Review maintainer-approved fork runs carefully before starting
them.

Install collections with `make install-requirements`. That command clones
each collection from its upstream Git repository at the commit SHA in
`requirements.yaml` and passes `--no-deps`. List every required collection
explicitly, including transitive dependencies. Do not install from Galaxy.

Dependency review blocks newly introduced moderate or higher vulnerabilities
in supported dependencies. CodeQL checks source and workflow code. Review
collection updates and external installer checksums separately. When Renovate
bumps a checksum-pinned tool version, update the matching archive digest in
the same change. The hosted tests use temporary homes and disposable machines.
Never supply workstation secrets.

## Local hooks

On a development machine, include `dev_checks` in `workstation_tools_groups`
or install pre-commit 3.6+, Gitleaks 8.30.1, ShellCheck and Zsh yourself.
The `security` group still provides pre-commit and Gitleaks. The playbook
provides tools on the target. Enable hooks separately where you commit.

Review `.pre-commit-config.yaml` before installing or running hooks. They
execute code from this checkout and pinned upstream projects. The first
run downloads Python environments. In WSL run the Linux tools inside WSL.
Skip this step for tarballs and repositories managed by a corporate hooks
policy. Leave an existing `core.hooksPath` in place.

From a trusted Git checkout run

```sh
make hooks-install
make hooks-check
```

- Installation is local to the checkout. The standard installer chains an
  existing pre-commit hook. Use `make hooks-uninstall` to restore it.
- Commits check staged content. Review any whitespace, line ending or final
  newline fixes with `git diff`, then stage only the intended edits and retry.
- `make hooks-check` runs file checks across tracked files without installing
  a Git hook. Gitleaks still checks only staged changes. Before publication
  scan history with `gitleaks git --log-opts=--all --redact=100 .`.
- Zizmor audits workflow and hook configurations offline, without a GitHub
  token. CI also runs actionlint to check workflow syntax and expressions.
- Markdownlint checks headings, lists, links and fenced blocks. Long lines
  and table spacing are unrestricted. A skill's front matter can supply its
  title. The first run downloads an isolated Node runtime and npm packages.
- Use `make hooks-update` for a manual refresh. Review the frozen revisions
  and run the checks before committing. Renovate also proposes updates.
  Coordinate changes with the other workstation repository using `make parity`.

The required **Controller tests** job scans the PR commit range with Gitleaks
before running hooks, checks workflow files with actionlint, tests hook
installation in a temporary repository and runs Ansible lint. A fixup commit
will leave an earlier leaked secret in the scan range. Follow [SECURITY.md](SECURITY.md)
if a real credential is exposed.

## Controller Python lock

Use Python 3.12 or newer and run `make setup`. Add `SOCKET_FIREWALL=1`
to setup and lock commands when using Socket Firewall. Use a fresh virtual
environment to verify a clean install. Existing packages are not rehashed.

Edit `requirements.txt` and run `make lock` to regenerate `requirements.lock`.
Use `make lock-update` for an intentional refresh of compatible pins. Both
use uv, a seven-day release cutoff and binary wheels. Review all version,
marker and hash changes before committing the same files in both workstation
repositories. Python 3.12 uses Ansible 2.21 and newer interpreters use 2.22.

`make lock-check` checks the input fingerprint, direct names and hashed
pin format offline. Installation verifies downloaded wheels. If a wheel is
missing, check platform support and review a compatible release. Keep hash
verification enabled. Hook environments are managed separately by pre-commit.

On Intel macOS, the locked cryptography release lacks a compatible wheel.
Use an Apple Silicon or Linux controller and target the workstation over SSH.
Keep the locked version and binary-only policy in place.
