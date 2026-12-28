# AI command-line tools

Run as the desktop user, without sudo. The role is optional in the main
workstation playbook (`ai_tools_enabled: true`). The separate `ai-tools.yml`
entry point runs only this role. It needs an internet connection, Git, curl,
tar and the normal desktop prerequisites. No Galaxy role download is needed.
The macOS and Ubuntu workstation repositories vendor identical copies of
this directory and the standalone playbook so either archive is self-contained.

## First use

Use the appropriate inventory. The examples target the local machine.
For a remote workstation use `TARGET=inventory/private/remote.ini` on every command.
The status command runs each available executable with `--version` and
reports duplicate paths. The preview reports what would be installed.

```sh
make ai-status
make ai-check
make ai-install
make ai-check
```

The standalone playbook selects all seven tools by default. On a work machine
set a list in host vars or pass it to every invocation, for example

```sh
make ai-check ARGS='-e "{\"ai_tools_selected\":[\"copilot\"]}"'
make ai-install ARGS='-e "{\"ai_tools_selected\":[\"copilot\"]}"'
```

Open a new Zsh terminal. Use the vendor sign-in flow when you first run
each client. For Hermes run `hermes setup` when ready to choose a provider.
Keep auth, workspace trust, history, gateway state, agent memory and
application-generated settings on each device. The shared personal chezmoi
profile supplies the PATH and Grok completions. Review `chezmoi status` after
vendor installs. Do not import entire application directories.

## Maintenance

Run in the workstation repository as the desktop user. On the controller add
`TARGET=inventory/private/remote.ini` to **every** command targeting a remote workstation.
The defaults are local. The examples below use the current local inventory.

```sh
make ai-verify
make ai-outdated
make ai-upgrade ARGS=--check
# Review the preview and close clients before proceeding.
make ai-upgrade
make ai-verify
make ai-upgrade ARGS=--check
```

- `ai-verify` checks that every selected command runs and reports a recognizable
  version. It also checks OpenCode V2 and the default Hermes gateway if enabled
  or running. It doesn't test API credentials or send a chat request.
- `ai-outdated` compares installed versions with vendor stable feeds. Missing tools
  are reported separately. Use `ai-install` for those. A feed failure fails
  the audit instead of claiming a tool is current.
  For Pi, ah, Copilot and Hermes, the role reads the public latest-release
  redirect and accepts only a stable version tag from the expected repository.
- `ai-upgrade` updates only eligible native installations. The preview marks
  these as WOULD UPDATE. A second preview after a successful update should
  show no eligible changes unless another release has appeared.
- A newer local version stays in place. Major releases require a separate
  migration review. Unknown or prerelease version formats fail closed.
  Ansible never schedules desktop upgrades. A vendor's own background updates
  can still run independently.

| Tool | Default policy | How releases are handled |
| --- | --- | --- |
| Codex | manual | Compare the OpenAI stable channel and rerun the verified installer for the selected release. |
| OpenCode V2 | manual | npm stable, `opencode upgrade <version>` |
| Claude Code | native | Compare with the stable feed. Leave updates to Claude. |
| Antigravity | manual | Platform manifest, `agy update` |
| Copilot | native | GitHub stable release. Leave updates to Copilot. |
| Grok Build | manual | Unified stable feed, `grok update --version <version>` |
| Hermes | manual with approval | GitHub stable release, backup and `hermes update --channel stable --backup --yes` |

Manual means eligible for an explicit upgrade run. Native means the role
only reports versions. To exclude a tool from upgrades, set a partial
override in inventory. This doesn't disable the tool's own updater.

```yaml
ai_tools_update_policy:
  agy: hold
```

The role checks versions immediately before and after invoking the vendor.
Antigravity and Hermes resolve stable at update time. If the vendor changes
the release during that window, a mismatch fails verification. Updates aren't
transactional. Review errors before retrying. Only installed commands in the
expected per-user locations are eligible. Keep secrets out of Ansible arguments.

### Hermes maintenance window

Review `hermes update --plan` on the target and allow for service interruption.
To approve only Hermes, use the following from the appropriate repository.

```sh
make ai-upgrade ARGS='-e "{\"ai_tools_selected\":[\"hermes\"],\"ai_tools_allow_hermes_update\":true}"'
```

Before updating, the role runs `hermes backup` into a new owner-only
`~/.hermes-backup-*/` directory and checks the ZIP. The archive contains
sensitive application data, excludes the code checkout and stays on that
machine. Retain or remove it according to your recovery needs. The role
checks the previously running default gateway's PID and code version after
the update. Check other profiles and messaging integrations separately.
There is no automatic rollback of application state.

### Installer review

The AI installer integrity workflow checks bootstrap scripts weekly on the
default branch. A mismatch fails the check. Reproduce with
`.venv/bin/python roles/ai_tools/tests/check_installers.py`. Inspect the
script, verify its origin and compute its SHA-256 independently before
accepting it. In GitHub Actions run **AI installer integrity** from main
with the tool name and reviewed digest. It rechecks the download and opens
a pull request for a changed hash. This requires repository permission for
Actions to create pull requests. The workflow never executes the download or
merges the PR. If Actions cannot open PRs, run the checker locally with
`--tool NAME --reviewed-sha256 DIGEST` and submit the diff for review.
Repeat for both repositories. OpenCode package pins are reviewed separately.

## Installation policy

- [OpenCode](https://opencode.ai/docs/migrate-v1/) installs V2 when missing or
  replacing native V1. Exit OpenCode first. Review existing JSONC and plugins
  before converting configuration. To approve the native V1 migration run
  `make ai-install ARGS="-e ai_tools_allow_opencode_migration=true"`.
  Existing V2 releases stay in place during installation.
- [Claude Code](https://code.claude.com/docs/en/setup) uses the stable native
  installer. It can update itself after installation.
- [Antigravity](https://antigravity.google/docs/cli/reference/) installs `agy`
  in the user's local bin directory.
- [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/install-copilot-cli)
  uses GitHub's standalone installer. No proxy is installed.
- [Grok Build](https://docs.grok.com/build/whats-new) uses the unified stable
  CLI. Its installer also supplies compatibility command names.
- [Hermes Agent](https://hermes-agent.nousresearch.com/) uses the stable CLI
  installer with interactive setup, gateway service, browser and computer-use
  installation disabled. Existing installs and services are left alone.

The role checks SHA-256 for each bootstrap before running it. These scripts
run as user processes and may download further software. Socket shell aliases
do not cover these installs. Vendor self-updates remain independent of Ansible.
Use vendor update commands for routine upgrades. To refresh a failed checksum,
review the new script against the official source before updating the catalog.
For OpenCode also check the platform tarball SHA-512 against npm dist.integrity
and change the version and all hashes together. Test both architectures and
run `python3 roles/ai_tools/tests/smoke.py` from the repository root.

## OpenCode recovery

The role prints a private `~/.opencode-v1.XXXXXXXX` backup path before replacing
a native V1 binary. The backup contains the old CLI, configuration, data and
state when present, including possible credentials. Never commit or share it.
If rollback is needed, exit OpenCode, move the current files to another private
backup, then copy the corresponding directories from that backup to their
original paths under your home. Verify `~/.opencode/bin/opencode --version`
and exclude OpenCode from the next run until the migration issue is resolved.

## Codex on Linux, WSL and macOS

Add `codex` to any explicit `ai_tools_selected` list. The role checks the
[OpenAI installer](https://developers.openai.com/codex/cli/) against a reviewed
SHA-256, then runs it noninteractively with a user-local install directory.
The installer verifies its release archive. WSL uses the Linux executable at
`~/.local/bin/codex` independently of the Windows app. Run `codex` to sign in.

Existing commands are preserved. Explicit upgrades only target standalone
symlinks into `~/.codex/packages/standalone/releases`. Use the original package
manager for other installations. Setting `ai_tools_update_policy: {codex: hold}`
prevents Ansible upgrades. Vendor background updates are separate.

Share reviewed instructions in `~/.codex/AGENTS.md` and individual skills in
`~/.agents/skills`. Keep Codex sign-in, project trust, history and local settings
on each device.

## Pi, local usage reports and session search

Keep the seven existing assistants or add `pi` to your own `ai_tools_selected`.
The following narrow example installs Pi and ccusage. Use `ai_tools_selected: []`
for a utilities-only standalone run. The full play uses `ai_tools_enabled` for
assistants and `ai_utilities_enabled` independently for utilities.

```yaml
ai_tools_enabled: true
ai_tools_selected: [pi]
ai_utilities_enabled: true
ai_utilities_selected: [ccusage]  # Add ah only where local session search is wanted.
```

Put this in the private host variables for the target. Make uses the same TARGET for AI commands. The same commands work over SSH and locally.

```sh
make ai-check
make ai-install
make ai-verify
make ai-check
make ai-outdated
make ai-upgrade ARGS=--check
```

- [Pi](https://github.com/earendil-works/pi) uses the standalone archive, including
  its bundled resources. Run `pi` in a trusted checkout and use `/login`. Pi can
  run commands with your user privileges. Review extensions before loading them
  and isolate untrusted repositories. Existing `~/.agents/skills` are discoverable.
- [ccusage](https://github.com/ccusage/ccusage) uses the platform binary from
  the official npm distribution without installing Node. Selecting it opts out
  of telemetry even for a pre-existing installation. Confirm with
  `ccusage telemetry status`. Use `ccusage daily --by-agent --offline` to avoid
  network pricing requests. Cached prices and log coverage can be incomplete.
  Use the provider billing page for actual charges and subscription allowances.
- [ah](https://github.com/nihen/ah) is optional. Start with `ah log` inside a
  project. `ah search 'example' -a` searches all known directories and can show
  sensitive content. `ah resume -a -i` requires a compatible picker and starts
  the selected agent. Never publish raw reports or share session directories.

### Release policy

The role stages verified releases under `~/.local/share/ansible-ai` and links
commands into `~/.local/bin`. Existing external installations stay with their
original package manager. `ai-outdated` contacts official release feeds for
the selected tools and reports installed, reviewed and upstream versions.
It does not scan transcripts. An explicit `make ai-upgrade` advances managed
executables only to newer reviewed pins within the same major release.
Use `ai_tools_update_policy: {pi: hold}` to exclude a tool from upgrades.
Review major migrations separately. Disabling a selection leaves files intact.

To refresh the pins in `vars/main.yml`, check the upstream release and all
four architecture URLs. Use the GitHub release asset SHA-256 for Pi and ah.
For ccusage, check the parent package's optional dependencies, then convert
each native package's `dist.integrity` SHA-512 from base64 to hex. Run
`python3 roles/ai_tools/tests/test_releases.py`, the check, install and verify
commands and a repeat preview before rollout.
