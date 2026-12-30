# Disposable workstation tests

Use a trusted checkout. Run `make setup` once for the controller suite.
The plan commands need only Python 3.9+ and Make. They print the platform,
provider, target and profile without contacting a runtime or creating anything.

```zsh
make test-runner
make test
make integration-plan
make e2e-plan PROFILE=developer
```

`make test-runner` checks selection, failure handling and cleanup with simulated
providers. `make test` also runs the controller suite. The provisioning commands
below download packages and run privileged tasks **inside disposable guests**.
They copy tracked deployment files including working tree edits, plus the test
fixtures. Stage new role files to include them. Each guest gets a fresh local
inventory. Do not use private data in tracked files. The runner leaves out
`.git`, private inventories, `Makefile.local`, controller environments and SSH
agent sockets. Use a trusted local configuration because Make reads overrides
before invoking any target.

The guest runs doctor, plan, check, apply and a second apply. The second recap
must show zero changes and failures. Integration verifies the result immediately.
E2E verifies it after a restart. A failing guest or failed cleanup fails the
command. Check the printed temporary target name if an external interruption
prevents cleanup. Never remove a template or an unrelated machine.

## Ubuntu providers

| Command | macOS | Linux |
| --- | --- | --- |
| `make integration` | Docker context `orbstack` | Docker context `default` |
| `make e2e` | OrbStack Linux machines on Apple Silicon | Vagrant with libvirt on x86-64 |
| `make e2e PROVIDER=virtualbox` | Unsupported | Vagrant with VirtualBox on x86-64 |

Start the appropriate local runtime first. Docker requires a local Unix socket.
The integration runner uses the same `tests/deploy.sh` and headless configuration
as CI. CI supplies Neovim release metadata separately. Local tests request it
from GitHub without passing through your credentials.

Both commands default to Ubuntu 24.04 and 26.04 on AMD64. Several pinned
binaries require x86-64. OrbStack runs these images with translation and shares
a kernel. The runner uses `orbctl` directly with isolated networking and
`orbctl push`. No Vagrant plugin is required on macOS.

```zsh
make integration BOX=ubuntu-24.04
make e2e BOX=ubuntu-26.04 PROFILE=developer
```

The Vagrant runner uses a separate temporary project, disabled synced folders
and the existing Vagrantfile. Install the matching Vagrant provider and make
sure the cloud boxes are available for it. Use the existing
[interactive Vagrant targets](reference.md#vagrant-testing) for manual sessions.

## Profiles

The default `ci` profile uses `tests/deploy.yml` (headless, no Snap, Helm and
Helm Diff, Socket Firewall and development checks). Other profiles override
this fixture. `minimal` turns off those extras. `developer` selects Git, Go and
development checks. `devops` selects IaC, `kubernetes` includes kubectl, and
`security` selects security utilities.

Use a full Linux VM for `desktop`, `vagrant` or `full`. Desktop targets include
the GNOME overlay and Snap. The Vagrant profile checks installation inside
the guest. It does not start nested VMs. The full profile combines desktop,
developer, IaC, security, Kubernetes and Vagrant. Use the plan to inspect the
exact selection. Graphical sign-in still needs a manual check.

```zsh
make e2e-plan BOX=ubuntu-26.04-desktop
make e2e BOX=ubuntu-26.04-desktop
```
