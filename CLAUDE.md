# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an Ansible-based automation repository for setting up Ubuntu DevOps workstations. It manages software installation, repository configuration, and system setup for development environments.

## Architecture

- **Main playbook**: `playbook.yaml` - Orchestrates all installation tasks and role execution
- **Inventory**: `inventory/hosts` - Defines target hosts (configured for localhost by default)
- **Roles**: Modular components in `roles/` directory:
  - `base/` - Bootstrap packages, user groups, system configuration
  - `apt-repositories/` - Centralised APT repository management (hashicorp, google, microsoft, aquasecurity, helm, warp, insync, onepassword)
  - `cli-tools/` - GitHub and 1Password CLI packages. Optional groups manage infrastructure tools.
  - `gui-applications/` - Desktop applications (chrome, warp-terminal, insync, snaps) — GUI environments only
  - `vagrant/` - Optional vagrant/libvirt setup
- **Requirements**: `requirements.yaml` - Git sources and commit SHAs for Ansible collections (community.general)

## Common Commands

```bash
# Install Ansible collections from upstream Git pins
make install-requirements

# Run the full playbook (asks for sudo password)
ansible-playbook -K playbook.yaml

# Dry run
ansible-playbook -K playbook.yaml --check

# Run against vagrant VM
ansible-playbook -i vagrant/vagrant-inventory.ini playbook.yaml

# Check syntax
ansible-playbook --syntax-check playbook.yaml
```

## Key Implementation Details

- Uses `deb822_repository` module for modern APT repository management (Ubuntu 22.04+, ansible-core >= 2.15)
- GPG keys fetched via `get_url` to `/usr/share/keyrings/` (best practice)
- Handles package installation through multiple channels: APT, Snap, pipx, and GitHub releases
- Includes user group management for virtualization (libvirt, kvm groups)
- Uses the shared SHA-256 release installer for base and optional user binaries
- Environment auto-detected: GUI, headless, or WSL — drives conditional role execution

## Variable Structure

Main variables in playbook.yaml:

- `packages_to_install` - Standard APT packages
- `snaps_to_install` - Snap packages with classic/strict confinement options
- `pipx_to_install` - Python applications via pipx
- `deb_to_install` - Direct .deb file installations
- `applications_to_install` - GitHub release-based installations with version/checksum management
