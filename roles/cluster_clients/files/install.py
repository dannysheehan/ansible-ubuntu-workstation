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
from urllib.request import urlopen


def download(asset, dest):
    if not asset["url"].startswith("https://"):
        raise ValueError("HTTPS required")
    digest = hashlib.sha256()
    with urlopen(asset["url"], timeout=120) as response, dest.open("xb") as out:
        if not response.geturl().startswith("https://"):
            raise ValueError("Insecure redirect")
        for block in iter(lambda: response.read(1024 * 1024), b""):
            digest.update(block)
            out.write(block)
    if digest.hexdigest() != asset["sha256"]:
        raise ValueError("Release SHA-256 mismatch")


def unpack(asset, archive, target, name):
    # Read only the expected regular file. Never extract archive paths or links.
    if "member" in asset:
        member = "age/age-keygen" if name == "age-keygen" else asset["member"]
        with tarfile.open(archive, "r:gz") as bundle:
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


def install(assets, preview, upgrade):
    home = Path.home()
    bindir = home / ".local/bin"
    root = home / ".local/share/cluster-clients"
    search = os.pathsep.join([str(bindir), os.environ["PATH"], "/usr/local/bin", "/usr/sbin"])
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
    print(json.dumps(install(json.loads(os.environ["CLUSTER_ASSETS"]),
                             sys.argv[1] == "preview", sys.argv[2] == "upgrade")))
