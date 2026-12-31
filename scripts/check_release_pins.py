"""Reject version-only changes to checksum-pinned downloads on pull requests."""
import os
from pathlib import Path
import re
import subprocess

import yaml


def read(path, revision):
    if revision:
        if not re.fullmatch("[0-9a-f]{40}", revision):
            raise ValueError("Expected a full base commit SHA")
        return subprocess.check_output(["git", "show", f"{revision}:{path}"], text=True)
    return Path(path).read_text()


def assets(revision):
    tools = yaml.safe_load(read("roles/ai_tools/vars/main.yml", revision))
    for platform, digest in tools["ai_tools_archives"].items():
        yield f"opencode/{platform}", tools["ai_tools_opencode_version"], digest
    for platform, entries in tools["ai_tools_assets"].items():
        for name, entry in entries.items():
            version = entry["version"]
            if not revision and not re.search(r"(?<!\d)" + re.escape(version) + r"(?!\d)", entry["url"]):
                raise SystemExit(f"{name}/{platform}: update the archive URL with the version")
            yield f"{name}/{platform}", version, entry["digest"]
    desktop = yaml.safe_load(read("roles/workstation_tools/vars/main.yml", revision))
    for arch, item in desktop["workstation_tools_cryptomator_archives"].items():
        yield f"cryptomator/{arch}", desktop["workstation_tools_cryptomator_version"], item["sha256"]


base = os.environ.get("PR_BASE_SHA")
previous = {key: (version, digest) for key, version, digest in assets(base)} if base else {}
for key, version, digest in assets(None):
    if key in previous:
        old_version, old_digest = previous[key]
        if version != old_version and digest == old_digest:
            raise SystemExit(f"{key}: update the reviewed checksums with the release version")
