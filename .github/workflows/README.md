# GitHub Actions Workflows

This repository follows GitHub Flow. The only upstream long-lived branch is
`main`; changes are made on short-lived feature branches and merged through pull
requests into `main`.

## CI (`ci.yml`)

The CI workflow runs on:

- pushes to `main`
- pull requests targeting `main`
- manual `workflow_dispatch` runs

The workflow validates the Ansible workstation automation by:

- checking shell scripts and Markdown with pre-commit on pushes and manual runs
  (pull requests run these checks once in the full Controller tests suite)
- installing the repository Python tooling from the hash-checked `requirements.lock`
- installing Ansible collections from the Git pins in `requirements.yaml`
- running `ansible-lint playbook.yaml`
- validating `inventory/hosts`
- running an Ansible syntax check for `playbook.yaml`

The deployment matrix runs the full headless play against disposable Ubuntu
24.04 and 26.04 containers. It previews, applies twice, checks the second
recap for zero changes and runs `make smoke`. The profile uses the Neovim
release installer, Helm Diff, Socket and development tools. Desktop, Snap
and real WSL sessions need separate validation.

## Cross-platform checks

The weekly parity job compares the two public default branches and reports
differences independently of pull request checks. Run it manually in Actions
or use `make parity` locally. It only reads the other checkout. Forks can
run it manually with a public sibling named `ansible-macos-workstation`.

## Branch Protection

Protect `main` and require Controller tests and Dependency review from
`review.yml`, Lint and validate Ansible from `ci.yml`, and Check pinned
dependencies from `supply-chain-guard.yml` before merging.

## Notes

The previous autorelease and gitflow automation has been removed. There are no
scheduled release branch creation workflows, release PR workflows, or upstream
`develop` branch requirements.
