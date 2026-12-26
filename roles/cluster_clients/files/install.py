"""Install selected, pinned release executables without touching external tools."""

import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import zipfile
from urllib.request import Request, urlopen


def download(asset, dest):
    if not asset["url"].startswith("https://"):
        raise ValueError("HTTPS required")
    digest = hashlib.sha256()
    request = Request(asset["url"], headers={"User-Agent": "workstation-tools/1.0"})
    with urlopen(request, timeout=120) as response, dest.open("xb") as out:
        if not response.geturl().startswith("https://"):
            raise ValueError("Insecure redirect")
        for block in iter(lambda: response.read(1024 * 1024), b""):
            digest.update(block)
            out.write(block)
    if digest.hexdigest() != asset["sha256"]:
        raise ValueError("Release SHA-256 mismatch")


def unpack(asset, archive, target, name):
    # Read only the expected regular file. Never extract archive paths or links.
    if asset["url"].endswith(".zip"):
        with zipfile.ZipFile(archive) as bundle:
            entry = bundle.getinfo(asset["member"])
            if entry.is_dir() or (entry.external_attr >> 16) & 0o170000 not in (0, 0o100000):
                raise ValueError("Expected a regular ZIP member")
            with bundle.open(entry) as source, target.open("xb") as out:
                shutil.copyfileobj(source, out)
    elif "member" in asset:
        member = "age/age-keygen" if name == "age-keygen" else asset["member"]
        with tarfile.open(archive, "r:*") as bundle:
            entry = bundle.getmember(member)
            if not entry.isfile():
                raise ValueError("Expected a regular archive member")
            with bundle.extractfile(entry) as source, target.open("xb") as out:
                shutil.copyfileobj(source, out)
    elif asset["url"].endswith(".gz"):
        with gzip.open(archive, "rb") as source, target.open("xb") as out:
            shutil.copyfileobj(source, out)
    else:
        shutil.copyfile(archive, target)
    target.chmod(0o755)


def install(assets, preview, upgrade, namespace="cluster-clients"):
    home = Path.home()
    bindir = home / ".local/bin"
    root = home / ".local/share" / namespace
    search = os.pathsep.join([str(bindir), os.environ["PATH"], "/usr/local/bin", "/usr/sbin"])
    if namespace == "base-tools":
        # Other tasks invoke these via absolute user paths even over SSH.
        search = str(bindir)
    result = {"changed": [], "existing": {}}
    for tool, asset in assets.items():
        names = [tool, "age-keygen"] if tool == "age" else [tool]
        pending = []
        for name in names:
            link = bindir / name
            binary = root / asset["sha256"] / name
            found = shutil.which(name, path=search)
            managed = link.is_symlink() and link.readlink().parent.parent == root
            if found and not (upgrade and managed and link.readlink() != binary):
                result["existing"][name] = found
                continue
            if os.path.lexists(link) and not managed:
                raise ValueError(f"Refusing to overwrite {link}")
            pending.append((link, binary))
            result["changed"].append(name)
        if preview or not pending:
            continue
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        bindir.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as scratch:
            archive = Path(scratch) / "release"
            download(asset, archive)
            for link, binary in pending:
                binary.parent.mkdir(mode=0o700, exist_ok=True)
                candidate = Path(scratch) / link.name
                unpack(asset, archive, candidate, link.name)
                candidate.replace(binary)
                with tempfile.TemporaryDirectory(dir=bindir) as links:
                    staged = Path(links) / link.name
                    staged.symlink_to(binary)
                    staged.replace(link)
    return result


if __name__ == "__main__":
    namespace = sys.argv[3] if len(sys.argv) > 3 else "cluster-clients"
    variable = {"base-tools": "BASE_ASSETS", "workstation-tools": "WORKSTATION_ASSETS",
                "cluster-clients": "CLUSTER_ASSETS"}[namespace]
    print(json.dumps(install(json.loads(os.environ[variable]), sys.argv[1] == "preview",
                             sys.argv[2] == "upgrade", namespace)))
