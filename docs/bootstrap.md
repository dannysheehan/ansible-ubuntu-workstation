# From a new workstation to a verified Git checkout

A **controller** runs Ansible. The **target** receives packages. They can be
the same computer. For local provisioning skip SSH access entirely. GitHub,
commit signing, 1Password and a dotfiles repository are optional.

## 1. Choose a target

Follow the [platform prerequisites](../README.md) on the target and prepare the
controller environment. Use an unprivileged account. For a remote target,
install Python 3 and enable its SSH server. Ansible runs on the controller only.

For a remote workstation copy the example on the controller. Replace the sample
DNS name and user in the copy. Keep overrides alongside it in
`inventory/private/host_vars/HOST.yml`, where HOST is the inventory alias.
Ansible loads those automatically. Store passwords outside inventory.

```sh
mkdir -p inventory/private/host_vars
cp -n inventory/examples/remote.ini inventory/private/remote.ini
export TARGET=inventory/private/remote.ini
```

## 2. Establish SSH access from the controller

Use an existing controller authentication key or create one on the controller
with a passphrase. Keep its private half there. Choose a new filename if the
example already exists. At the target console authorize the **public** line in
`~/.ssh/authorized_keys`, preserving other entries. Set directory mode 700
and file mode 600. Compare the host fingerprint with the target's
`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` before accepting it.

```sh
# On the controller, only when a new key is needed
ssh-keygen -t ed25519 -a 100 -f ~/.ssh/id_ed25519_controller
cat ~/.ssh/id_ed25519_controller.pub
```

When using a named key, merge a specific entry above wildcard defaults in the
controller's `~/.ssh/config`. Make the Host match the inventory's ansible_host.

```sshconfig
Host workstation.example.com
    User developer
    IdentityFile ~/.ssh/id_ed25519_controller
    IdentitiesOnly yes
    ForwardAgent no
```

Use the real hostname. Unlock the key in the controller's SSH agent before
running Ansible. First connect interactively, then verify noninteractive login.

```sh
ssh -a developer@workstation.example.com hostname
ssh -a -o BatchMode=yes developer@workstation.example.com hostname
```

Keep an existing session open until fresh access works. A changed fingerprint
requires verification on the machine. Avoid disabling host-key checks.

## 3. Inspect, preview, deploy and repeat

Run from the repository root with TARGET set to one inventory file. The
controller and the remote target have different home directories. Inspect
host selection before applying anything.

```sh
.venv/bin/ansible-playbook -i "$TARGET" playbook.yaml --list-hosts
make target-ping
make target-check
```

On Ubuntu pass `ARGS=-K` to preview and apply when sudo requires a password.
The BECOME prompt asks for the target user's sudo password. See the macOS
README for installer-specific privilege requirements. Check mode cannot fully
model a first installation when a package source or executable is still absent.
Review failures and resolve missing prerequisites before deployment.

```sh
make target-apply
make target-check
```

Check the recap for failed or unreachable hosts and investigate recurring
changes. For maintenance use [the AI guide](../roles/ai_tools/README.md)
with `AI_INVENTORY="$TARGET"`. Inspect package upgrades separately.

## 4. Optional GitHub access from the target

The target needs its own authentication key only if it will use SSH with GitHub.
Run this step **on the target** as the workstation user. With this repository
available there, `make identity-key` runs the [local Zsh helper](../scripts/github-key.zsh).
It prompts via OpenSSH, preserves an existing pair, rejects incomplete pairs
and prints the public key. Override the basename with `GITHUB_KEY_NAME`.

Without a copy of this repository, run the equivalent commands in the target
terminal. Use a unique passphrase. Save it in your password manager.

```sh
mkdir -p -m 700 ~/.ssh
key="$HOME/.ssh/id_ed25519_github"
if [ ! -e "$key" ] && [ ! -e "$key.pub" ]; then
  ssh-keygen -t ed25519 -a 100 -f "$key" -C "$(hostname) GitHub"
fi
ssh-keygen -lf "$key.pub"
cat "$key.pub"
```

Add only the public line at [GitHub SSH keys](https://github.com/settings/ssh/new)
as an **Authentication Key** named for the device. Merge this entry into the
target's SSH config. If multiple GitHub accounts share the machine, use a
distinct Host alias with `HostName github.com` and use that alias in Git URLs.

```sshconfig
Host github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_github
    IdentitiesOnly yes
    AddKeysToAgent yes
```

Compare [GitHub's published fingerprints](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints)
on first connection. Run `ssh -T git@github.com`. A successful greeting names
your account and [returns status 1](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/testing-your-ssh-connection).
If the wrong key is offered, check `ssh -G github.com` and `ssh-add -l`.
On Linux, if there is no session agent, run `eval "$(ssh-agent -s)"` once
in that terminal, then `ssh-add ~/.ssh/id_ed25519_github`. On macOS with
Apple's client use `/usr/bin/ssh-add --apple-use-keychain ~/.ssh/id_ed25519_github`.
Remote Ansible sessions may lack the agent used in your interactive shell.
Clone privately in the target terminal before using Ansible's directory mode.

## 5. Choose a Git author and optional signing key

Authentication controls push access. Author settings determine the name and
email in a commit. Signing proves possession of a separate signing key.
On a single-identity device use `git config --global user.name "Your Name"`
and `git config --global user.email "you@example.org"`. On a mixed-use
machine, set identities in separate files instead.

```sh
git config --file ~/.gitconfig-personal user.name "Personal Name"
git config --file ~/.gitconfig-personal user.email "personal@example.org"
git config --file ~/.gitconfig-work user.name "Work Name"
git config --file ~/.gitconfig-work user.email "work@example.org"
```

Merge these rules into your Git configuration only if your dotfiles do not
already provide them. Adjust the directory names for your checkouts.

```gitconfig
[user]
    useConfigOnly = true
[includeIf "gitdir:~/dotfiles/.git"]
    path = ~/.gitconfig-personal
[includeIf "gitdir:~/PERSONAL/"]
    path = ~/.gitconfig-personal
[includeIf "gitdir:~/WORK/"]
    path = ~/.gitconfig-work
```

A standalone identity file does nothing until Git includes it. Check inside
a real repository with `git config --show-origin --get-all user.email` and
`git var GIT_AUTHOR_IDENT`. Later global, repository or environment settings
can override the expected author. Keep credential helpers local.

For optional [SSH or GPG signing](https://docs.github.com/en/authentication/managing-commit-signature-verification/telling-git-about-your-signing-key),
register the signing public key with your Git host and configure the matching
identity's `gpg.format` and `user.signingkey`. Test a signed commit with
`git commit -S` in a disposable repository before enabling `commit.gpgsign`.
Never distribute private signing keys in a playbook or dotfiles checkout.

For example, with a dedicated signing key loaded in your SSH agent, run
these commands inside a disposable checkout under `~/PERSONAL/`. Substitute
your signing public key path. Enable automatic signing only if the test succeeds.

```sh
git config --file ~/.gitconfig-personal gpg.format ssh
git config --file ~/.gitconfig-personal user.signingkey "$HOME/.ssh/id_ed25519_signing.pub"
git commit --allow-empty -S -m "Test signing" &&
  git config --file ~/.gitconfig-personal commit.gpgsign true
```

## 6. Optional chezmoi setup

Use a repository you control. Replace OWNER and REPO. If you have an existing
source, inspect `chezmoi source-path` first and back up local changes.

```sh
repo=git@github.com:OWNER/REPO.git
git ls-remote "$repo" HEAD
git clone "$repo" ~/dotfiles
chezmoi --source "$HOME/dotfiles" managed
chezmoi --source "$HOME/dotfiles" diff
```

Review any scripts in the source and protect machine-only files before applying.
Set `sourceDir` to the absolute checkout root at the top of the local
`~/.config/chezmoi/chezmoi.toml`. Run `chezmoi apply`, then `chezmoi verify`.
A reviewed archive can replace the clone. No profile names are required by
these playbooks. For automated deployment set `chezmoi_apply_enabled: true`
and supply exactly one of `chezmoi_source_dir` or `chezmoi_source_repo`.
For subsequent updates review `git pull --ff-only` in the clean source,
then preview and apply again. Restore backed-up files if a preview was missed.

## 7. Optional audit from the controller

```sh
make identity-check
make identity-check ARGS='-e developer_identity_checkout=/absolute/path/to/target/repo'
```

This standalone play inspects the public fingerprint and reports the names of
configured Git fields. A missing optional setting is informational. Override
`developer_identity_key_name` for a custom filename. Pass
`-e developer_identity_check_github=true` only for an explicit noninteractive
GitHub connection test. It needs a trusted host key and the matching key loaded in an SSH agent
accessible to the target session. It bypasses SSH config and uses github.com on port 22. Presence of signing settings alone cannot establish a valid signature.
