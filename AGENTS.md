# Working on the workstation playbooks

Assume all tracked files, commit metadata, CI output and issue comments are public.

## Protect local data

- Keep real inventories and host overrides under `inventory/private/`. Use
  example.com, documentation IP ranges and fictional users in examples.
- Never include private keys, passwords, access tokens, kubeconfigs, SSH
  configs, vault contents, personal paths or internal hostnames in commits,
  prompts, logs, screenshots, test fixtures or pull requests.
- Use runtime secret lookups. Disable Ansible logging and diffs for tasks
  handling secrets with `no_log: true` and `diff: false`. Avoid debugging
  registered values, the environment, hostvars or full inventory output.
- Keep key generation interactive on the target. Never copy private keys to
  the controller. Preserve host key verification and disable agent forwarding.
- Run tests with temporary homes and disposable targets. Get explicit approval
  before running against a real machine or changing login or firewall settings.

## Before pushing

1. Check the destination remote, branch, author email and commit range.
   Never merge private repository history into a public branch or mirror refs.
2. Stage specific paths. Review staged filenames and inspect changes locally
   without copying sensitive output into chat. Run `git diff --cached --check`.
3. Run `gitleaks git --staged --redact=100 .` before committing and
   `gitleaks git --log-opts=--all --redact=100 .` before publishing.
   Manually check for identifying details that scanners can miss.
4. Stop on a suspected leak. Report only the location and kind of exposure.
   Follow [SECURITY.md](SECURITY.md) for private reporting and rotation.
   Never paste the value or rewrite shared history without authorization.

See [CONTRIBUTING.md](CONTRIBUTING.md) for testing and the
[release checklist](docs/releasing.md) for publication.

## Repository checks

Run `make hooks-check` from a trusted checkout before publishing. Review
formatter changes and preserve partial staging. Use `bash tests/hooks.sh`
to test installation in an isolated repository. Keep installation in the
developer checkout opt-in. See [Local hooks](CONTRIBUTING.md#local-hooks).
