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
