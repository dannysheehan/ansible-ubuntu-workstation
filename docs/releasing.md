# Before a public release

1. Back up local inventory, host variables and SSH configuration outside the
   checkout. Updating older clones may remove formerly tracked inventory files.
2. Inspect `git ls-files` and `git log --all --stat`. Review authors, email
   addresses, hostnames, network addresses, paths, logs and screenshots.
   Check branches, tags, issues, pull requests and CI artifacts separately.
3. Run [Gitleaks](https://github.com/gitleaks/gitleaks) on a full clone with
   `gitleaks git --log-opts=--all --redact=100 .` and on the extracted release
   with `gitleaks dir --redact=100 .`. Rotate exposed credentials before
   publishing. Automated scans can miss personal information and secrets.
4. If history contains private details, keep the original repository private.
   Start a separate public repository from a reviewed `git archive HEAD` export.
   Preserve attribution and check third-party licenses and notices.
5. Test the archive without local overrides. Follow the README on a disposable
   local machine and a remote target. Check login from a fresh session, run
   the playbook twice and record unexpected changes and untested platforms.
6. Review the changelog, license, security reporting channel and CI permissions.
   Confirm the intended files and history before making anything public.
