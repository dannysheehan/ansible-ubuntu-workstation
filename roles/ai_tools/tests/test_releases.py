"""Offline release tests. Keep all installs and version probes in an empty home."""

import hashlib
import io
import os
from pathlib import Path
import runpy
import tarfile
import tempfile
import unittest
from unittest.mock import patch

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "files/releases.py"))
manage = module["manage"]


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        env = patch.dict(os.environ, HOME=directory.name, PATH=str(self.home / ".local/bin"))
        env.start()
        self.addCleanup(env.stop)

    def test_github_latest_redirect(self):
        for tool, repo in (("pi", "earendil-works/pi"), ("ah", "nihen/ah")):
            base = f"https://github.com/{repo}/releases"
            spec = {"version": "1.0.0"}
            with patch("subprocess.check_output", return_value=base + "/tag/v1.2.3") as request:
                self.assertEqual(manage(tool, spec, "outdated", False)["upstream"], "1.2.3")
                self.assertEqual(request.call_args.args[0][-1], base + "/latest")
                for bad in ("", base + "/tag/v1.2.3-rc1", "https://example.org/tag/v1.2.3"):
                    request.return_value = bad
                    with self.assertRaises(ValueError):
                        manage(tool, spec, "outdated", False)

    def test_install_and_upgrade(self):
        for release in ("1.0.0", "1.1.0", "2.0.0"):
            data = f"#!/bin/sh\necho ah {release}\n".encode()
            spec = dict(version=release, url="https://example.org/ah", algorithm="sha256",
                        digest=hashlib.sha256(data).hexdigest())

            def download(url, timeout):
                response = io.BytesIO(data)
                response.geturl = lambda: url
                return response

            with patch.dict(manage.__globals__, urlopen=download):
                def check(action, **options):
                    return manage("ah", spec, action, **options)

                if release == "1.0.0":
                    self.assertTrue(check("install", preview=True)["changed"])
                    self.assertFalse((self.home / ".local").exists())
                    with self.assertRaises(ValueError):
                        manage("ah", dict(spec, digest="bad"), "install", False)
                    self.assertTrue(check("install", preview=False)["changed"])
                self.assertFalse(check("install", preview=False)["changed"])
                self.assertFalse(check("upgrade", preview=False, hold=True)["changed"])
                self.assertEqual(check("upgrade", preview=False)["changed"], release == "1.1.0")
                self.assertFalse(check("upgrade", preview=True)["changed"])
        self.assertEqual(check("verify", preview=False)["installed"], "1.1.0")

    def test_telemetry_and_external_install(self):
        binary = self.home / ".local/bin/ccusage"
        binary.parent.mkdir(parents=True)
        binary.write_text("""#!/bin/sh
case "$1" in
  --version) echo ccusage 20.0.0 ;;
  telemetry) test "$2" = disable && echo '{"enabled": false}' > "$HOME/.config/ccusage/telemetry.json" ;;
  *) exit 1 ;;
esac
""")
        binary.chmod(0o700)
        config = self.home / ".config/ccusage/telemetry.json"
        config.parent.mkdir(parents=True)
        spec = {"version": "20.1.3"}
        with patch.dict(os.environ, XDG_CONFIG_HOME=str(self.home / ".config")):
            self.assertTrue(manage("ccusage", spec, "install", True)["changed"])
            self.assertFalse(config.exists())
            self.assertTrue(manage("ccusage", spec, "install", False)["changed"])
            self.assertFalse(manage("ccusage", spec, "install", False)["changed"])
            self.assertFalse(manage("ccusage", spec, "upgrade", False)["changed"])
            self.assertEqual(manage("ccusage", spec, "verify", False)["owner"], "external")

    def test_archive_escape(self):
        archive = self.home / "bad.tgz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.addfile(tarfile.TarInfo("pi/../outside"))
        with self.assertRaises(ValueError):
            module["unpack"]("pi", archive, self.home)


if __name__ == "__main__":
    unittest.main()
