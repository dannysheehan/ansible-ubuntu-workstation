"""Offline tests for preview, existing clients, release integrity and repeat installs."""

import hashlib
import io
import os
from pathlib import Path
import runpy
import tempfile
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
