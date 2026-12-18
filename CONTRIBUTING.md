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

Dependabot checks GitHub Actions and Python dependencies weekly. Renovate
handles Ansible Galaxy collections in `requirements.yaml`. Both use the same
PR checks as human changes. Review release notes, upstream commit hashes and
any new permissions before merging. Keep Actions pinned to full commit hashes.
Review maintainer-approved fork runs carefully before starting them.

Dependency review blocks newly introduced moderate or higher vulnerabilities
in supported dependencies. CodeQL checks source and workflow code. Review
Galaxy updates and external installer checksums separately. The hosted tests
use temporary homes and disposable machines. Never supply workstation secrets.
