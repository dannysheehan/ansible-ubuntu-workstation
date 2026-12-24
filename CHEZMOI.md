# Chezmoi guide

Start with [developer identity and an optional dotfiles checkout](docs/bootstrap.md#6-optional-chezmoi-setup). Use your own source. These examples assume the default source unless configured otherwise.

## What Chezmoi Is In This Repo

This repository provisions workstation packages with Ansible, and uses chezmoi to manage user dotfiles.

In this setup:

- Ansible installs tools like zsh, chezmoi, and starship.
- Ansible creates a minimal `~/.zshrc` only if one does not exist.
- Your real shell setup should be managed in chezmoi (for example `dot_zshrc.tmpl`).
- This keeps machine provisioning (Ansible) separate from personal shell config (chezmoi).

## Quick Start

Use this sequence when setting up or updating shell dotfiles.

1. Confirm chezmoi is available

   ```bash
   chezmoi --version
   ```

2. Check where your source files live

   ```bash
   chezmoi source-path
   ```

3. Initialize chezmoi from your dotfiles repo (first time only)

   ```bash
   chezmoi init https://github.com/<you>/<dotfiles-repo>.git
   ```

4. Edit managed files

   ```bash
   chezmoi edit ~/.zshrc
   chezmoi edit ~/.config/starship.toml
   ```

5. Review pending changes

   ```bash
   chezmoi diff
   ```

6. Apply changes to your home directory

   ```bash
   chezmoi apply
   ```

7. Reload shell

   ```bash
   exec zsh
   ```

## Typical Day-To-Day Workflow

1. Edit with chezmoi:

   ```bash
   chezmoi edit ~/.zshrc
   ```

2. If templates are involved, test rendering:

   ```bash
   chezmoi execute-template < "$(chezmoi source-path)/dot_zshrc.tmpl" | zsh -n
   ```

3. See what will change:

   ```bash
   chezmoi diff
   ```

4. Apply:

   ```bash
   chezmoi apply
   ```

5. Commit and push your dotfiles repo (optional but recommended):

   ```bash
   cd "$(chezmoi source-path)"
   git status
   git add -A
   git commit -m "Update zsh config"
   git push
   ```

## Commands Cheat Sheet

### Inspect

```bash
chezmoi doctor
chezmoi source-path
chezmoi status
chezmoi diff
```

### Edit

```bash
chezmoi edit ~/.zshrc
chezmoi edit ~/.config/starship.toml
chezmoi add ~/.zshrc
chezmoi add ~/.config/starship.toml
```

### Apply / Render

```bash
chezmoi apply
chezmoi apply --dry-run --verbose
chezmoi execute-template < "$(chezmoi source-path)/dot_zshrc.tmpl"
```

### Run One Template Only (zsh)

Render only the zsh template (no files written):

```bash
chezmoi execute-template < "$(chezmoi source-path)/dot_zshrc.tmpl"
```

Render and lint with zsh parser:

```bash
chezmoi execute-template < "$(chezmoi source-path)/dot_zshrc.tmpl" | zsh -n
```

Apply only the managed zsh file (not all chezmoi targets):

```bash
chezmoi apply ~/.zshrc
```

Reload shell:

```bash
exec zsh
```

### Git Sync (if source dir is a git repo)

```bash
cd "$(chezmoi source-path)"
git pull --rebase
chezmoi apply
```

## Repo-Specific Notes

- This repo documents shell guidance in README under "Shell and Dotfiles".
- Manage shell plugin initialization in chezmoi templates, not in Ansible role tasks.
- For this workstation config, zsh plugins and tools are installed by apt, then sourced in `dot_zshrc.tmpl` with guards like `command -v ...` or `[[ -r ... ]]`.
- Current recommended zsh initializations include:
  - zsh-autosuggestions
  - zsh-syntax-highlighting
  - zoxide
  - fzf (`source <(fzf --zsh)`)
  - starship (`eval "$(starship init zsh)"`)

## Optional: Let Ansible Apply Chezmoi During Provisioning

If you want playbook runs to apply dotfiles automatically at the end:

1. Set these values in group vars or extra vars:

   ```yaml
   chezmoi_apply_enabled: true
   chezmoi_source_repo: "https://github.com/<you>/<dotfiles-repo>.git"
   ```

2. Run the playbook:

   ```bash
   ansible-playbook -K playbook.yaml
   ```

Alternatively, leave `chezmoi_source_repo` empty and set `chezmoi_source_dir` to an existing checkout on the target. Use `--check --diff` first. Ansible reports pending paths, initializes a missing repository on apply, checks the exact origin URL of an existing default checkout, and stops on conflicts. Update an existing checkout separately so the revision stays under your control.

## Troubleshooting

### Direct edits, overwrite behavior, and guardrails

If you edit a managed target file directly in your home directory, a later `chezmoi apply` can overwrite that change to match source state.

Verified behavior from chezmoi docs:

- `chezmoi apply` ensures target state and prompts when a target was modified since chezmoi last wrote it.
- `chezmoi re-add` syncs modified target files back to source, but does not overwrite templates.
- `chezmoi merge` performs a three-way merge (destination, source, target) and is the safer path when templates are involved.

Recommended safety workflow before applying:

```bash
chezmoi status
chezmoi diff
chezmoi apply --dry-run --verbose
```

If you edited a non-template managed file directly and want to keep the edit:

```bash
chezmoi re-add ~/.zshrc
chezmoi diff
chezmoi apply ~/.zshrc
```

If the target is generated from a template (for example `dot_zshrc.tmpl`):

```bash
chezmoi merge ~/.zshrc
chezmoi execute-template < "$(chezmoi source-path)/dot_zshrc.tmpl" | zsh -n
chezmoi apply ~/.zshrc
```

Extra guardrails you can use:

- `chezmoi apply --interactive` for prompt-driven changes.
- Commit source state before major applies.
- Prefer `chezmoi edit <target>` over editing home files directly.

Reference docs:

- [Apply command](https://www.chezmoi.io/reference/commands/apply/)
- [Re-add command](https://www.chezmoi.io/reference/commands/re-add/)
- [Merge command](https://www.chezmoi.io/reference/commands/merge/)

### Changes do not appear after apply

```bash
chezmoi status
chezmoi diff
chezmoi apply --verbose
```

### Template errors in zshrc

```bash
chezmoi execute-template < "$(chezmoi source-path)/dot_zshrc.tmpl" > /tmp/zshrc.rendered
zsh -n /tmp/zshrc.rendered
```

### Command exists but init line fails

Add guards in `dot_zshrc.tmpl`:

```zsh
command -v starship >/dev/null 2>&1 && eval "$(starship init zsh)"
command -v fzf >/dev/null 2>&1 && source <(fzf --zsh)
[[ -r /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh ]] && source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
[[ -r /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]] && source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
command -v zoxide >/dev/null 2>&1 && eval "$(zoxide init zsh)"
```

## Suggested Order For New Machines

1. Provision machine with this repo (`ansible-playbook -K playbook.yaml`).
2. Initialize chezmoi (`chezmoi init ...`) if needed.
3. Edit and apply your dotfiles (`chezmoi edit`, `chezmoi diff`, `chezmoi apply`).
4. Start a fresh shell (`exec zsh`).
5. Verify plugin behavior (autosuggestions, syntax highlighting, fzf keys, zoxide, starship).

## Chezmoi: Syncing Live Dotfile Changes Back Into Templates

A quick reference for the situation where you've edited a dotfile on disk
(e.g. `~/.gitconfig`) and need that change reflected back in your chezmoi
source template — without wrestling the 3-way merge tooling.

---

### Why This Is Confusing

`chezmoi merge <file>` opens a 3-way merge with three panes:

| Pane | What it is |
| --- | --- |
| **Destination** | The live file in `$HOME` that you edited |
| **Source** | Your template, including `{{ }}` directives |
| **Target state** | What the template currently renders to |

The trap: your edits must land in the **source (template)** pane, which means
hand-weaving changes in around the template syntax — in vimdiff, by default.
For small changes there are far easier paths.

---

### Option 1 — Skip the Merge (Recommended for Most Changes)

The least tooling, the least risk to your template markup:

```bash
# 1. See exactly what changed on disk vs the template's output
chezmoi diff ~/.gitconfig

# 2. Open the TEMPLATE in your editor
chezmoi edit ~/.gitconfig

# 3. Manually copy the changed lines in (keep any {{ }} bits intact), save

# 4. Confirm the drift is gone
chezmoi apply
chezmoi diff ~/.gitconfig   # should now be clean
```

For a two-line change, this is genuinely faster than driving any merge tool.

---

### Option 2 — `re-add` (Only for Non-Templated Files)

One command, done:

```bash
chezmoi re-add ~/.config/starship.toml
```

This copies the live file straight back into the source state.

> ⚠️ **Caveat:** on a *templated* file this overwrites the template with the
> plain rendered content — destroying your `{{ }}` directives. Only use it on
> files without templating (hooks, `starship.toml`, an untemplated `.zshrc`).
>
> **Trick:** if only a small section is templated (e.g. the `[user]` email in
> `.gitconfig`), you can `re-add` and then re-insert the one template
> directive by hand — often quicker than merging.

---

### Option 3 — Make the Merge Tool Pleasant

If you do want proper 3-way merging, ditch vimdiff. In
`~/.config/chezmoi/chezmoi.toml`:

```toml
# Meld — the friendliest option (brew install --cask meld)
[merge]
    command = "meld"
```

Or for VS Code (per the chezmoi docs — the doubled braces are required
because chezmoi's own config file is template-processed):

```toml
[merge]
    command = "bash"
    args = [
        "-c",
        "cp {{ "{{ .Target }}" }} {{ "{{ .Target }}" }}.base && code --new-window --wait --merge {{ "{{ .Destination }}" }} {{ "{{ .Target }}" }} {{ "{{ .Target }}" }}.base {{ "{{ .Source }}" }}",
    ]
```

Then:

```bash
chezmoi merge ~/.gitconfig   # one file
chezmoi merge-all            # every file that has drifted
```

Remember: the pane you are editing **towards** is the source/template pane.

---

### Prevention — The Habit That Avoids All of This

Drift only accumulates when the destination file is edited directly. Instead,
edit *through* chezmoi:

```bash
# Opens the template, applies it on save — one step, no drift
chezmoi edit --apply ~/.gitconfig
```

And check occasionally whether anything has slipped:

```bash
chezmoi status
```

---

### Quick Decision Guide

| Situation | Do this |
| --- | --- |
| Small change, templated file | **Option 1** — `diff` + `edit` + paste |
| Any change, non-templated file | **Option 2** — `re-add` |
| Large/complex drift, templated file | **Option 3** — proper merge with Meld/VS Code |
| Every day, going forward | `chezmoi edit --apply` so drift never happens |
