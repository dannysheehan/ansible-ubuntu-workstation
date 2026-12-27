# Ubuntu troubleshooting

## Check the target and environment first

Confirm the selected inventory with `make doctor`. Run
`make plan` and `make check ARGS=-K` from the repository.
Keep the output local because inventory and diffs can contain private data.

A desktop reached over SSH may have no display variables. The playbook
checks for an active display manager even during a preview. WSL users
can set `workstation_environment_override: wsl` to keep a CLI-only profile
with WSLg. See the [WSL guide](wsl.md) for Windows prerequisites.

## Duplicate package sources after a desktop install

List filenames without printing repository credentials.

```sh
grep -rilE 'downloads[.]1password[.]com|apt[.]insync[.]io' /etc/apt/sources.list.d
apt-cache policy 1password 1password-cli insync
```

The stable 1Password desktop installer writes `1password.sources`.
Earlier playbooks also wrote `onepassword.sources`. With 1Password enabled,
the playbook creates the vendor file before removing the recognised duplicate.
Both the CLI and desktop share repository and package verification setup.

If migration stops, inspect both files locally. Back up custom sources outside
the APT directory. Preserve intentional channel, architecture or signing key
changes. To keep a separate custom configuration, disable management with
`onepassword_enabled: false` before rerunning. Resolve duplicate sources
manually in that case. Keep signature verification enabled.

Insync's installer searches for an older HTTP address before adding a list
file. A comment in `insync.sources` satisfies that check. The active source
uses HTTPS. The playbook removes the obsolete `insync.list` during migration.

## Preview skips packages or a repository download fails

On a fresh system the preview can defer repository checks until
`python3-debian` exists and APT indexes are refreshed. Review the deferred
packages, then apply and repeat the preview with the same inventory.
For recurring connection resets, check the approved proxy and CA configuration
on the target. Keep TLS verification enabled. Review the specific failing
task before retrying.

## Vagrant and repeated changes

Run `vagrant plugin list` as the workstation user. Each configured plugin
should appear once. See [the VM reference](reference.md) for SPICE access,
inventory generation and desktop login. Regenerate the inventory after
recreating a VM because its address can change.

For a repeatability check, run the same apply twice on a disposable VM.
Compare the task names reporting changes and separate explicit upgrades
from the baseline. Reverting a Git commit alone leaves installed packages
and local system settings in place. Restore a VM snapshot for a clean retry.

## Ansible Galaxy is unavailable

Run `make install-requirements` after preparing the controller. If Galaxy
fails, the installer checks that the entire collection list still matches
the reviewed pin. It downloads the corresponding community.general release
commit from GitHub, verifies SHA-256 and installs the local source offline.
A checksum mismatch stops installation. When changing the collection pin,
review the release commit and archive checksum in
[`scripts/install-collections.py`](../scripts/install-collections.py) together.
