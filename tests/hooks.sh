#!/usr/bin/env bash
# Exercise a real commit in an isolated repository, including hook migration.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_CONFIG_PARAMETERS GIT_CONFIG_COUNT
git init -q --template= "$tmp"
cp Makefile .pre-commit-config.yaml "$tmp/"
cd "$tmp"
git config user.name Fixture
git config user.email fixture@example.com
mkdir -p .git/hooks
printf '#!/bin/sh\ntouch .git/previous-hook-ran\n' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
cp .git/hooks/pre-commit .git/original
make hooks-install
printf 'safe\n' > example.txt
git add example.txt
git commit -qm baseline
test -f .git/previous-hook-ran
base=$(git rev-parse HEAD)

# Construct a disposable detector fixture without storing a token in this file.
printf 'token=ghp_%s\n' "$(python3 -c 'import secrets; print(secrets.token_hex(18))')" > example.txt
git add example.txt
if git commit -qm rejected > .git/result 2>&1; then
  echo 'The staged secret was accepted' >&2
  exit 1
fi
grep -q 'hook id: gitleaks' .git/result
test "$(git rev-parse HEAD)" = "$base"
make hooks-uninstall
cmp .git/original .git/hooks/pre-commit

# A clean final tree must not hide a secret committed earlier in the PR.
git commit -qm fixture
git restore --source="$base" --staged --worktree example.txt
git commit -qm clean
git diff --exit-code "$base" HEAD
result=0
gitleaks git --log-opts="$base..HEAD" --redact=100 --exit-code=42 . > .git/scan 2>&1 || result=$?
test "$result" = 42
