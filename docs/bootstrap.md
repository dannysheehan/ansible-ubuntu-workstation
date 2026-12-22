# From a new workstation to a verified Git checkout

A **controller** runs Ansible. The **target** receives packages. They can be
the same computer. For local provisioning use the [local quick start](../README.md#local-quick-start) and skip to step 4. GitHub,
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

For remote management, pass the inventory explicitly from the controller.
Check the host list before contacting it. Local users can follow the
[README](../README.md#local-quick-start) instead.

```sh
make inventory TARGET=inventory/private/remote.ini
make ping TARGET=inventory/private/remote.ini
make doctor TARGET=inventory/private/remote.ini
make plan TARGET=inventory/private/remote.ini
make check TARGET=inventory/private/remote.ini ARGS=-K
```

Review the preview. Some package checks need an initial installation.
Use `ARGS=-K` when prompted privileges are needed. The password belongs to
the target user's sudo account.

```sh
make apply TARGET=inventory/private/remote.ini ARGS=-K
make smoke TARGET=inventory/private/remote.ini
make check TARGET=inventory/private/remote.ini ARGS=-K
```

Investigate failed or unreachable hosts and recurring changes. Pass the
same target to [AI maintenance commands](../roles/ai_tools/README.md).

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

Configure the author even if you skip signing. Choose one signing method
per identity, [1Password SSH](#personal-ssh-signing-with-1password),
[OpenSSH](#personal-ssh-signing-with-openssh-alone) or
[OpenPGP](#work-signing-with-openpgp), then [test locally](#test-before-enabling-automatic-signing).
If your dotfiles manage directory rules, apply those rules before the test.

Push access, authorship and signing are separate. Check the commit
separately to see who it names and which key signed it.

| Question | What controls it |
| --- | --- |
| Can I clone and push? | The SSH authentication key or HTTPS credential for the remote |
| Which account does `gh` use? | The GitHub CLI login or a token override |
| Whose name and email appear in history? | Git's author and committer settings, possibly overridden by the environment |
| Which key signs a commit? | `user.signingkey` and `gpg.format` for the committer |

Use a separate SSH login key per device. If policy permits, reuse one
1Password signing key for a personal identity across approved devices.
Use a different signing key for work. A signing key proves control of that
key. Review the email separately, especially on a shared computer.

### Choose the name and email

For GitHub, choose a [verified address](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address) on the intended account. For privacy,
copy the exact [GitHub noreply address](https://github.com/settings/emails)
shown under **Settings → Emails**. A private repository can still expose
commit metadata if you later publish its history. A new email setting
affects future commits only. For work use the approved name and email.

Replace the examples before running these commands. Create only the
identities you need on this machine. Keep both files local.

```sh
git config --file ~/.gitconfig-personal user.name "Personal Name"
git config --file ~/.gitconfig-personal user.email "personal@example.org"
```

```sh
git config --file ~/.gitconfig-work user.name "Work Name"
git config --file ~/.gitconfig-work user.email "work@example.org"
```

### Select by checkout location

On a single-identity machine you can use `git config --global user.name`
and `git config --global user.email` with your own values instead. If you
choose that approach, use `--global` in place of `--file FILE` throughout
the signing examples. Skip the directory rules in that case.

If your dotfiles already supply these rules, skip this block. Otherwise,
merge it into `~/.gitconfig`, adapting the directories for your projects.
Do not overwrite existing credential helpers. Move any catch-all name,
email and signing settings into the appropriate identity file.

```gitconfig
[user]
    useConfigOnly = true
[includeIf "gitdir:~/PROJECTS/"]
    path = ~/.gitconfig-personal
[includeIf "gitdir:~/PERSONAL/"]
    path = ~/.gitconfig-personal
[includeIf "gitdir:~/dotfiles/.git"]
    path = ~/.gitconfig-personal
[includeIf "gitdir:~/WORK/"]
    path = ~/.gitconfig-work
[includeIf "gitdir:~/GITHUB/"]
    path = ~/.gitconfig-work
```

Git evaluates the [conditional includes](https://git-scm.com/docs/git-config#_conditional_includes)
against the repository's Git directory. A standalone identity file has no
effect until included. Repository-local settings and later global values
can override a match. With no matching identity or other configured author,
`user.useConfigOnly` prevents Git from guessing.

### Check the effective identity

Run these inside an actual checkout for each identity. Check both names and
emails before signing. Optional keys print nothing when unset.

```sh
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
git config --show-origin --get-all user.email
git config --show-origin --get user.signingkey
git config --show-origin --get gpg.format
git config --show-origin --get gpg.ssh.program
git config --show-origin --get commit.gpgsign
```

### Personal SSH signing with 1Password

1. Check `git --version` for Git 2.34 or later. In the 1Password desktop
   app, open your existing signing item. For a new identity choose [New
   Item → SSH Key](https://developer.1password.com/docs/ssh/manage-keys/), generate an Ed25519 key where permitted, give it a
   distinct signing label and save it in the appropriate vault. Enable the
   [1Password SSH agent](https://developer.1password.com/docs/ssh/agent/)
   under Developer and confirm the key is available.
2. Copy only the **public key**. In the intended GitHub account open
   [Settings → SSH and GPG keys](https://github.com/settings/keys), choose
   **New SSH key**, set **Key type → Signing key**, paste it and save.
   Register once per key. Never paste a private key into Git configuration,
   GitHub or a repository.
3. Open the SSH key item in 1Password and select
   [Configure Commit Signing → Copy Snippet](https://developer.1password.com/docs/ssh/git-commit-signing/).
   Take the public key and program path from this machine's snippet.
   Avoid global automatic configuration on machines with several identities.
   Leave automatic signing off until the test below succeeds.

Run only the block for your platform. Continue when you see `Signer found`.
If the path differs, use the path supplied by your installed app.

**Ubuntu desktop** with the standard 1Password package

```sh
signer=/opt/1Password/op-ssh-sign
test -x "$signer" && echo "Signer found"
```

**Ubuntu on WSL** uses Linux Git and a helper from the Windows desktop
app. In **Configure Commit Signing**, select **Configure for Windows
Subsystem for Linux (WSL)** before copying the snippet. Use its exact
`gpg.ssh.program` value. For example, replace `WINDOWS_USER` below with
your Windows profile directory on a current MSIX installation.

```sh
signer='/mnt/c/Users/WINDOWS_USER/AppData/Local/Microsoft/WindowsApps/op-ssh-sign-wsl.exe'
test -x "$signer" && echo "Signer found"
```

The [WSL signer path](https://developer.1password.com/docs/ssh/integrations/wsl/)
changed in 1Password for Windows 8.11.18. If the check fails, recopy the
snippet after checking Windows interoperability. Keep Git transport settings
separate. Changing `core.sshCommand` to `ssh.exe` also changes which SSH
client and configuration Git uses for network access.

Replace the entire public key example and set `signer` to your verified
program path in the same terminal. Keep the quotes around paths with spaces.

```sh
identity="$HOME/.gitconfig-personal"
git config --file "$identity" gpg.format ssh
git config --file "$identity" gpg.ssh.program "$signer"
git config --file "$identity" user.signingkey 'ssh-ed25519 REPLACE_WITH_PUBLIC_KEY'
```

For an approved work SSH key, repeat with `identity="$HOME/.gitconfig-work"`
and the work public key.

### Personal SSH signing with OpenSSH alone

If you use a dedicated signing key in your SSH agent, skip the 1Password
steps. Register its public key as a signing key with your Git host.
Substitute the actual signing public key path below. Leave `gpg.ssh.program`
unset for the default SSH signer. Check for inherited overrides.

```sh
git config --file ~/.gitconfig-personal gpg.format ssh
git config --file ~/.gitconfig-personal user.signingkey "$HOME/.ssh/id_ed25519_signing.pub"
```

Continue with the [disposable signing test](#test-before-enabling-automatic-signing).
Enable automatic signing only after verification succeeds.

### Work signing with OpenPGP

If your organisation requires OpenPGP, follow its key provisioning or
smart-card process. Keep this signing configuration in the work file.
Find the **full fingerprint** of the approved signing identity locally.

```sh
gpg --list-secret-keys --keyid-format long --fingerprint
git config --file ~/.gitconfig-work gpg.format openpgp
git config --file ~/.gitconfig-work user.signingkey "REPLACE_WITH_FULL_FINGERPRINT"
```

Confirm the work email matches a key identity. Register the public key with
your approved Git host. For GitHub follow the
[GPG registration guide](https://docs.github.com/en/authentication/managing-commit-signature-verification/adding-a-gpg-key-to-your-github-account).
Use only the public export from `gpg --armor --export FINGERPRINT`.
Keep corporate keys and addresses off personal machines.

### Test before enabling automatic signing

Run the following in one terminal. For work replace `PERSONAL` with `WORK`
in the first line. The test uses a new repository with no remote. Check the
two identities and signing key before proceeding. Stop if any command fails
or the selected identity is wrong.

```sh
parent="$HOME/PERSONAL"
mkdir -p "$parent"
trial=$(mktemp -d "$parent/signing-test.XXXXXXXX")
git init -q "$trial"
git -C "$trial" var GIT_AUTHOR_IDENT
git -C "$trial" var GIT_COMMITTER_IDENT
git -C "$trial" config --show-origin --get user.signingkey
git -C "$trial" config --show-origin --get gpg.format
```

```sh
git -C "$trial" commit --allow-empty -S -m "Test commit signing"
git -C "$trial" log -1 --format=fuller
```

Approve the expected prompt. For **SSH** verification, replace the email
and public key below with the signer you independently trust. This file
belongs to the test repository only. For an OpenSSH file-based setup paste
the contents of the public `.pub` file.

```sh
printf '%s\n' 'personal@example.org ssh-ed25519 REPLACE_WITH_PUBLIC_KEY' > "$trial/.git/allowed_signers"
git -C "$trial" -c gpg.ssh.program=ssh-keygen \
  -c gpg.ssh.allowedSignersFile="$trial/.git/allowed_signers" verify-commit HEAD
```

For **OpenPGP** run `git -C "$trial" verify-commit HEAD` and check the
reported key against the approved fingerprint. After successful verification
enable automatic signing **only for the identity you tested**. Choose one.

```sh
git config --file ~/.gitconfig-personal commit.gpgsign true
```

```sh
git config --file ~/.gitconfig-work commit.gpgsign true
```

Confirm `git -C "$trial" config --show-origin --get commit.gpgsign` reports
the intended file and `true`. You can now remove the disposable test folder
after checking its path. On your next normal push inspect the exact commit
on GitHub and open the [Verified badge](https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification)
for details. Local SSH verification uses your allowed signers file. GitHub
uses the public signing keys registered with the account.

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
