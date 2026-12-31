#!/usr/bin/env python3
"""Install Ansible collections from upstream Git at pinned commit SHAs."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

REQUIREMENTS = Path("requirements.yaml")
SHA = re.compile(r"^[a-f0-9]{40}$")
GIT_SOURCE = re.compile(r"^https://github\.com/[\w.-]+/[\w.-]+\.git$")


def load_collections():
    data = yaml.safe_load(REQUIREMENTS.read_text()) or {}
    collections = data.get("collections") or []
    if not collections:
        sys.exit("requirements.yaml lists no collections")
    for entry in collections:
        if not isinstance(entry, dict):
            sys.exit("each collection must be a mapping with a Git source and commit SHA")
        source = entry.get("name", "")
        version = str(entry.get("version", ""))
        if entry.get("type") != "git" or not GIT_SOURCE.fullmatch(source):
            sys.exit(f"{source or entry!r} must install from an upstream GitHub repository")
        if not SHA.fullmatch(version):
            sys.exit(f"{source} must be pinned to a full 40-character commit SHA")
    if data.get("roles"):
        sys.exit("roles must also be listed as Git sources pinned to commit SHAs")
    return collections


def main():
    if not shutil.which("git"):
        sys.exit("git is required to install collections from upstream repositories")
    galaxy = sys.argv[1] if len(sys.argv) > 1 else "ansible-galaxy"
    extra = [arg for arg in sys.argv[2:] if arg not in ("--no-deps", "-n")]
    load_collections()
    subprocess.run(
        [galaxy, "collection", "install", "--no-deps", "-r", str(REQUIREMENTS), *extra],
        check=True,
    )


if __name__ == "__main__":
    main()
