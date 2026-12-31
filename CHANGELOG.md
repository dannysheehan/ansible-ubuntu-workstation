# Changelog

## Unreleased

- Install Ansible collections only from upstream Git repositories pinned to
  release commit SHAs, and stop using Galaxy. Renovate now owns dependency
  updates, including digest-pinned Ubuntu test images.
- Reconcile Chrome, Warp and Insync APT files during desktop installation so a second apply stays clean.

- Add disposable integration and end-to-end runners with read-only test plans.

- Add the optional `go` group for Go, gopls and Delve.
- Document a local Ubuntu 26.04 WSL installation with an optional CLI profile.
- Install `python3-debian` before adding vendor repositories. On a fresh
  preview, report checks that depend on the missing module or new APT indexes.
- Read target facts explicitly, preserve existing user bin permissions and
  avoid reporting installed uv tools as changed. Make filters the specific
  Ansible DSA import warning unless `PYTHONWARNINGS` is already set.

- Add a controller and workstation bootstrap guide, example inventories and
  explicit inventory selection with `target-ping`, `target-check` and `target-apply`.
- Add local interactive GitHub key setup and an optional Ansible identity audit.
- Separate local inventory from distributed examples. Back up legacy machine
  files before updating an existing checkout.
- Enable host-key checking for real SSH hosts. Regenerate local VM inventories using the Vagrant bootstrap script.
