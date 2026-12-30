"""Offline tests for preview, existing clients, release integrity and repeat installs."""

import hashlib
import io
import os
from pathlib import Path
import runpy
import tempfile
import zipfile
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
ns = runpy.run_path(str(root / "roles/cluster_clients/files/install.py"))
install = ns["install"]
payload = b"#!/bin/sh\nexit 0\n"
asset = {"url": "https://example.org/tool", "sha256": hashlib.sha256(payload).hexdigest()}


class Response(io.BytesIO):
    def geturl(self):
        return asset["url"]


with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, {"HOME": home, "PATH": ""}):
    tool = "workstation-fixture"
    dest = Path(home) / ".local/bin" / tool
    tools = {tool: asset}
    assert install(tools, True, False)["changed"] == [tool]
    assert not dest.parent.exists()
    with patch.dict(install.__globals__, urlopen=lambda *a, **kw: Response(b"untrusted")):
        try:
            install(tools, False, False)
        except ValueError as error:
            assert "SHA-256" in str(error)
        else:
            raise AssertionError("Digest mismatch accepted")
    assert not dest.exists()
    with patch.dict(install.__globals__, urlopen=lambda *a, **kw: Response(payload)):
        assert install(tools, False, False)["changed"] == [tool]
        assert dest.is_symlink() and dest.read_bytes() == payload
        assert install(tools, False, False)["changed"] == []
        assert install(tools, False, True)["changed"] == []
        dest.unlink()
        dest.write_bytes(b"external")
        dest.chmod(0o755)
        assert install(tools, False, True)["changed"] == []
        assert dest.read_bytes() == b"external"
print("Offline client installer checks passed")

with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, {"HOME": home, "PATH": ""}):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("fixture", payload)
        bundle.writestr("../ignored", b"other")
    data = archive.getvalue()
    zipped = {"url": "https://example.org/file.zip", "member": "fixture", "sha256": hashlib.sha256(data).hexdigest()}
    with patch.dict(install.__globals__, urlopen=lambda *a, **kw: Response(data)):
        for expected in (["fixture"], []):
            assert install({"fixture": zipped}, False, False, "workstation-tools")["changed"] == expected
        link = Path(home) / ".local/bin/fixture"
        assert link.read_bytes() == payload
        assert link.resolve().is_relative_to(Path(home).resolve() / ".local/share/workstation-tools")
        assert not list(Path(home).rglob("ignored"))

# User-level tools must be available at a predictable location even over SSH.
with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, {"HOME": home, "PATH": "/usr/bin"}):
    binary = Path(home) / ".local/bin/true"
    assert install({"true": asset}, True, False, "base-tools")["changed"] == ["true"]
    assert not binary.parent.exists()
    with patch.dict(install.__globals__, urlopen=lambda *a, **kw: Response(payload)):
        assert install({"true": asset}, False, False, "base-tools")["changed"] == ["true"]
        assert binary.resolve().is_relative_to(Path(home).resolve() / ".local/share/base-tools")
        assert install({"true": asset}, False, False, "base-tools")["changed"] == []
        binary.unlink()
        binary.write_bytes(b"local")
        binary.chmod(0o755)
        assert install({"true": asset}, False, True, "base-tools")["changed"] == []
        assert binary.read_bytes() == b"local"
