"""Manage reviewed Pi and reporting releases as the workstation user."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen


def fetch(spec, archive):
    digest = hashlib.new(spec["algorithm"])
    if not spec["url"].startswith("https://"):
        raise ValueError("HTTPS required")
    with urlopen(spec["url"], timeout=120) as response, archive.open("xb") as out:
        if not response.geturl().startswith("https://"):
            raise ValueError("insecure redirect")
        for data in iter(lambda: response.read(1024 * 1024), b""):
            digest.update(data)
            out.write(data)
    if digest.hexdigest() != spec["digest"]:
        raise ValueError("release digest mismatch")


def unpack(tool, archive, dest):
    if tool == "ah":
        shutil.copyfile(archive, dest / "ah")
        (dest / "ah").chmod(0o755)
        return
    # Pi needs its bundled resources. Only copy regular files below pi/.
    with tarfile.open(archive, "r:gz") as bundle:
        for entry in bundle:
            if entry.isdir():
                continue
            if not entry.isfile():
                raise ValueError("unexpected archive link or special file")
            path = Path(entry.name)
            if tool == "pi":
                if path.is_absolute() or ".." in path.parts or path.parts[0] != "pi":
                    raise ValueError("invalid Pi archive path")
                target = dest / path.relative_to("pi")
            elif entry.name == "package/bin/ccusage":
                target = dest / "ccusage"
            else:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.extractfile(entry) as src, target.open("xb") as out:
                shutil.copyfileobj(src, out)
            target.chmod(0o755 if entry.mode & 0o111 or target.name == tool else 0o644)


def version(binary):
    # Never read real conversation histories or load workspace extensions for probes.
    with tempfile.TemporaryDirectory() as scratch:
        env = {"HOME": scratch, "PATH": os.environ["PATH"], "DO_NOT_TRACK": "1",
               "PI_CODING_AGENT_DIR": scratch, "PI_SKIP_VERSION_CHECK": "1"}
        output = subprocess.check_output([str(binary), "--version"], cwd=scratch,
                                         env=env, text=True, timeout=30)
    match = re.fullmatch(r"(?:pi |ah |ccusage )?v?(\d+\.\d+\.\d+)", output.strip())
    if not match:
        raise ValueError("unrecognized version")
    return match[1]


def publish(tool, spec, root, link):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    link.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    release = root / spec["digest"]
    with tempfile.TemporaryDirectory(dir=root) as folder:
        if not release.exists():
            archive = Path(folder) / "archive"
            fetch(spec, archive)
            stage = Path(folder) / "stage"
            stage.mkdir()
            unpack(tool, archive, stage)
            if version(stage / tool) != spec["version"]:
                raise ValueError("unexpected release version")
            stage.rename(release)
        if version(release / tool) != spec["version"]:
            raise ValueError("unexpected cached version")
        with tempfile.TemporaryDirectory(dir=link.parent) as tmp:
            candidate = Path(tmp) / tool
            candidate.symlink_to(release / tool)
            candidate.replace(link)


def manage(tool, spec, action, preview, hold=False):
    home = Path.home()
    root = home / ".local/share/ansible-ai" / tool
    link = home / ".local/bin" / tool
    found = shutil.which(tool)
    managed = link.is_symlink() and link.readlink().parent.parent == root and link.readlink().name == tool
    current = version(found) if found else None
    target = spec["version"]
    result = dict(installed=current, reviewed=target, changed=False, path=found)
    own = managed and found == str(link)
    result["owner"] = "ansible" if own else "external" if found else "absent"
    if action == "outdated":
        # Only explicit audits contact upstream. Installation always uses the pin.
        if tool == "ccusage":
            with urlopen("https://registry.npmjs.org/ccusage/latest", timeout=30) as response:
                result["upstream"] = json.load(response)["version"]
        else:
            repo = {"pi": "earendil-works/pi", "ah": "nihen/ah"}[tool]
            base = f"https://github.com/{repo}/releases"
            target = subprocess.check_output(
                ["/usr/bin/curl", "-qfsS", "--max-time", "25", "-o", os.devnull,
                 "-w", "%{redirect_url}", base + "/latest"], text=True, timeout=30,
            ).strip()
            match = re.fullmatch(re.escape(base + "/tag/") + r"v?(\d+\.\d+\.\d+)", target)
            if not match:
                raise ValueError("unexpected GitHub release redirect")
            result["upstream"] = match[1]
    if not found and action == "verify":
        raise ValueError(f"{tool} is missing")
    if action == "install" and not current:
        if os.path.lexists(link) and not managed:
            raise ValueError(f"refusing to overwrite {link}")
        result["changed"] = True
    elif action == "upgrade" and own and not hold:
        old = tuple(map(int, current.split(".")))
        new = tuple(map(int, target.split(".")))
        result["changed"] = old[0] == new[0] and old < new
        if old[0] != new[0]:
            result["review_major"] = True
    if result["changed"] and not preview:
        publish(tool, spec, root, link)
        result.update(installed=target, path=str(link), owner="ansible")
    if tool == "ccusage" and (action in ("install", "verify") or (action == "upgrade" and not hold)) and (found or result["changed"]):
        config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config") / "ccusage/telemetry.json"
        disabled = config.is_file() and json.loads(config.read_text()).get("enabled") is False
        if not disabled:
            if action == "verify":
                raise ValueError("ccusage telemetry opt-out missing")
            result["changed"] = True
            if not preview:
                subprocess.run([result["path"], "telemetry", "disable"], check=True,
                               stdout=subprocess.DEVNULL, timeout=30)
                if json.loads(config.read_text()).get("enabled") is not False:
                    raise ValueError("ccusage telemetry opt-out failed")
    return result


if __name__ == "__main__":
    plans = json.loads(os.environ["AI_RELEASES"])
    print(json.dumps({tool: manage(tool, **plan) for tool, plan in plans.items()}))
