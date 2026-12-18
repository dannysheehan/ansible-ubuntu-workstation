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

- running Super-Linter for Bash and Markdown checks
- installing the repository Python tooling from `requirements.txt`
- installing Ansible collections from `requirements.yaml`
- running `ansible-lint playbook.yaml`
- validating `inventory/hosts`
- running an Ansible syntax check for `playbook.yaml`

## Branch Protection

For the current GitHub Flow model, protect `main` and require the CI status check
from `ci.yml` before merging pull requests.

## Notes

The previous autorelease and gitflow automation has been removed. There are no
scheduled release branch creation workflows, release PR workflows, or upstream
`develop` branch requirements.
