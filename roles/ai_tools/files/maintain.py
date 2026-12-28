"""Run on the desktop with its system Python, without root or extra packages."""

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ARCH = "arm64" if platform.machine() in ("arm64", "aarch64") else "amd64"
SYSTEM = platform.system().lower()
FEEDS = {
    "codex": ("https://releases.openai.com/codex/channels/latest", "tag_name"),
    "opencode": ("https://registry.npmjs.org/@opencode%2fcli/latest", "version"),
    "claude": ("https://downloads.claude.ai/claude-code-releases/stable", None),
    "agy": (
        "https://antigravity-cli-auto-updater-974169037036.us-central1.run.app"
        f"/manifests/{SYSTEM}_{ARCH}.json",
        "version",
    ),
    "grok": ("https://x.ai/cli/unified/latest", None),
}
GITHUB_REPOS = {"copilot": "github/copilot-cli", "hermes": "NousResearch/hermes-agent"}
UPDATERS = {
    "opencode": ["upgrade", "{target}"],
    "agy": ["update"],
    "grok": ["update", "--version", "{target}"],
    "hermes": ["update", "--channel", "stable", "--backup", "--yes"],
}


def run(*args, timeout=45):
    # Don't print raw vendor output, which may include login or service details.
    return subprocess.run(
        args,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=True,
        timeout=timeout,
    ).stdout.strip()


def version(text):
    match = re.fullmatch(r"v?(\d+\.\d+\.\d+)", text)
    if not match:
        raise ValueError("expected a stable three-part version")
    return match[1]


def numbers(value):
    return tuple(map(int, value.split(".")))


def installed(binary):
    output = run(binary, "--version")
    match = re.match(
        r"^(?:codex-cli |opencode |Hermes Agent |GitHub Copilot CLI |grok |agy )?(v?\d+\.\d+\.\d+)(?:\.?\s|\.?$)",
        output,
    )
    return version(match[1] if match else "")


def latest(name):
    if name in GITHUB_REPOS:
        # The public latest-release redirect gives us the tag without a REST request.
        base = f"https://github.com/{GITHUB_REPOS[name]}/releases"
        target = run(
            "/usr/bin/curl", "-qfsS", "--max-time", "25", "-o", os.devnull,
            "-w", "%{redirect_url}", base + "/latest",
        )
        prefix = base + "/tag/"
        if not target.startswith(prefix):
            raise ValueError("unexpected GitHub release redirect")
        return version(target[len(prefix):])
    url, key = FEEDS[name]
    data = run("/usr/bin/curl", "-qfsSL", "--proto", "=https", "--max-time", "25", url)
    value = json.loads(data)[key] if key else data
    if name == "codex":
        if not value.startswith("rust-v"):
            raise ValueError("unexpected Codex release tag")
        value = value[5:]
    return version(value)


def gateway(binary):
    service = json.loads(run(binary, "gateway", "service-status", "--json"))
    state = Path(os.environ["HERMES_HOME"]) / "gateway_state.json"
    info = json.loads(state.read_text()) if state.exists() else {}
    if info.get("gateway_state") != "running":
        if service["enabled"]:
            raise ValueError("enabled Hermes gateway is not running")
        return None
    pid = int(info["pid"])
    if pid <= 1:
        raise ValueError("invalid Hermes gateway PID")
    os.kill(pid, 0)
    return version(info["code_version"])


def backup(binary):
    folder = Path(tempfile.mkdtemp(prefix=".hermes-backup-", dir=Path.home()))
    archive = folder / "hermes.zip"
    run(binary, "backup", "-o", archive, timeout=900)
    with zipfile.ZipFile(archive) as saved:
        if not saved.namelist() or saved.testzip() is not None:
            raise ValueError("Hermes backup failed integrity check")
    print(f"Backup verified: {archive}", flush=True)


def wait_for_gateway(binary, target):
    for _ in range(20):
        try:
            if gateway(binary) == target:
                return
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            pass
        time.sleep(3)
    raise ValueError("Hermes gateway did not return on the expected version")


def upgrade(name, binary, current, target):
    running = False
    if name == "hermes":
        before = gateway(binary)
        if before is not None and before != current:
            raise ValueError("resolve gateway version mismatch before upgrading")
        running = before is not None
        backup(binary)
    # Recheck the preconditions immediately before calling a vendor updater.
    if installed(binary) != current or latest(name) != target:
        raise ValueError(
            "release or installation changed during preflight, preview again"
        )
    args = [arg.format(target=target) for arg in UPDATERS[name]]
    try:
        run(binary, *args, timeout=1800)
        if installed(binary) != target:
            raise ValueError("unexpected version after update, inspect before retrying")
    finally:
        if running:
            wait_for_gateway(binary, installed(binary))
    print(f"UPDATED {name} {current} -> {target}")


def maintain(name, action, policy, allow_hermes):
    if policy not in ("native", "manual", "hold") or (
        policy == "manual" and name not in UPDATERS and name != "codex"
    ):
        raise ValueError("unsupported policy")
    binary = shutil.which(name)
    if not binary:
        if action == "verify":
            raise ValueError("missing executable")
        print(f"MISSING {name} (use ai-install)")
        return
    current = installed(binary)
    if action == "verify":
        if name == "opencode" and numbers(current)[0] != 2:
            raise ValueError("expected OpenCode V2")
        if name == "hermes" and gateway(binary) not in (None, current):
            raise ValueError("gateway version differs from Hermes CLI")
        print(f"OK {name} {current} {binary}")
        return
    target = latest(name)
    old, new = numbers(current), numbers(target)
    label = f"{name} {current} (stable {target}, {policy})"
    if old >= new:
        print(("CURRENT " if old == new else "AHEAD ") + label)
    elif old[0] != new[0] or (name == "opencode" and old[0] != 2):
        print("REVIEW MAJOR " + label)
    elif action == "outdated" or policy != "manual":
        print("OUTDATED " + label)
    elif name == "hermes" and not allow_hermes:
        print("APPROVAL REQUIRED " + label)
    else:
        expected = (
            Path.home()
            / (".opencode" if name == "opencode" else ".local")
            / "bin"
            / name
        )
        if (
            Path(binary) != expected
            or Path.home().resolve() not in Path(binary).resolve().parents
        ):
            raise ValueError("review external installation before updating")
        if name == "codex":
            root = Path.home() / ".codex/packages/standalone/releases"
            if not expected.is_symlink() or root not in expected.resolve().parents:
                raise ValueError("review non-standalone Codex before updating")
            if action == "upgrade":
                print(f"INSTALL codex {target}")
                return
        if action == "preview":
            print("WOULD UPDATE " + label)
        elif action == "upgrade":
            upgrade(name, binary, current, target)


def main():
    action = os.environ["AI_ACTION"]
    policy = json.loads(os.environ["AI_POLICY"])
    approved = json.loads(os.environ["AI_HERMES_APPROVED"])
    failed = False
    for name in json.loads(os.environ["AI_SELECTION"]):
        try:
            maintain(name, action, policy[name], approved)
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            subprocess.SubprocessError,
            zipfile.BadZipFile,
        ) as exc:
            detail = str(exc) if type(exc) is ValueError else type(exc).__name__
            print(f"ERROR {name}: {detail}")
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
