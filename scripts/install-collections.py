"""Install the locked collections, with a verified source for Galaxy outages."""

import hashlib
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import yaml

# Upstream community.general tag 12.6.0, peeled to its release commit.
COMMIT = "25b09239f67f73b82a81418017dd0dfd58e50d6f"
SHA256 = "8823223c153892324149cb6d106eb1e0b98c34ca281a7ce45ad846ebbfbe7974"
LOCK = {"collections": [{"name": "community.general", "version": "12.6.0"}]}


def main():
    install = [sys.argv[1], "collection", "install", *sys.argv[2:]]
    requirements = Path("requirements.yaml")
    result = subprocess.run([*install, "-r", str(requirements)])
    if not result.returncode:
        return
    if yaml.safe_load(requirements.read_text()) != LOCK:
        sys.exit("Galaxy failed and the fallback does not match requirements.yaml")

    print("Galaxy install failed. Verifying upstream community.general 12.6.0.", flush=True)
    url = f"https://codeload.github.com/ansible-collections/community.general/tar.gz/{COMMIT}"
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.tar.gz"
        with urllib.request.urlopen(url, timeout=60) as response:
            archive.write_bytes(response.read())
        if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
            sys.exit("Unexpected community.general archive checksum")
        with tarfile.open(archive) as source:
            source.extractall(tmp, filter="data")
        collection = Path(tmp) / f"community.general-{COMMIT}"
        subprocess.run([*install, "--offline", str(collection)], check=True)


if __name__ == "__main__":
    main()
