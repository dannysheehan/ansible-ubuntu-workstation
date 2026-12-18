# Security

Review the current main branch, package repositories and installer sources
before running a playbook with administrator access. Third-party programs
retain their own licenses, update channels and data policies.

Use GitHub's **Security → Report a vulnerability** for sensitive reports when
available. If private reporting is unavailable, request a private contact
channel from the maintainer without publishing exploit details. Include the
affected revision, operating system, impact and a minimal redacted reproduction.

Never attach inventories, private keys, vault files, full Ansible diffs, shell
histories or unredacted agent logs. If a credential was exposed, revoke it at
the provider first. Removing a file from the latest commit leaves older copies
in Git history.

Keep host-key checking enabled on real machines. Review changed fingerprints
at the target console. Keep an independent recovery session open when changing
SSH or firewall rules. See the [bootstrap guide](docs/bootstrap.md).
