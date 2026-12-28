"""Exercise real version and policy decisions without touching installed tools."""

import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "files"))
import maintain as m  # noqa: E402


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.bin = self.home / ".local/bin"
        self.bin.mkdir(parents=True)
        patcher = patch.dict(
            os.environ,
            HOME=tmp.name,
            PATH=str(self.bin),
            HERMES_HOME=str(self.home / ".hermes"),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.cli = self.bin / "agy"
        self.cli.write_text("""#!/bin/sh
case "$1" in
  --version) if [ -f "$HOME/done" ]; then echo 1.10.0; else echo 1.9.9; fi ;;
  update) echo updated >> "$HOME/done" ;;
  *) exit 1 ;;
esac
""")
        self.cli.chmod(0o700)

    def invoke(self, action="upgrade", policy="manual", name="agy", approved=False):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            m.maintain(name, action, policy, approved)
        return output.getvalue()

    def test_github_latest_redirect(self):
        for tool, repo in (("hermes", "NousResearch/hermes-agent"), ("copilot", "github/copilot-cli")):
            base = f"https://github.com/{repo}/releases"
            with patch.object(m, "run", return_value=base + "/tag/v1.2.3") as request:
                self.assertEqual(m.latest(tool), "1.2.3")
                self.assertEqual(request.call_args.args[-1], base + "/latest")
                for bad in ("", base + "/tag/v1.2.3-rc1", "https://example.org/tag/v1.2.3"):
                    request.return_value = bad
                    with self.assertRaises(ValueError):
                        m.latest(tool)

    def test_codex_standalone(self):
        binary = self.home / ".codex/packages/standalone/releases/test/bin/codex"
        binary.parent.mkdir(parents=True)
        binary.write_text("#!/bin/sh\necho codex-cli 0.178.0\n")
        binary.chmod(0o700)
        link = self.bin / "codex"
        link.symlink_to(binary)
        with patch.object(m, "run", return_value='{"tag_name":"rust-v0.179.0"}'):
            self.assertEqual(m.latest("codex"), "0.179.0")
        with patch.object(m, "latest", return_value="0.179.0"):
            self.assertIn("OK codex", self.invoke("verify", name="codex"))
            self.assertIn("WOULD UPDATE", self.invoke("preview", name="codex"))
            self.assertIn("OUTDATED", self.invoke(policy="hold", name="codex"))
            self.assertEqual(self.invoke(name="codex").strip(), "INSTALL codex 0.179.0")
            link.unlink()
            link.symlink_to(self.cli)
            with patch.object(m, "installed", return_value="0.178.0"):
                with self.assertRaises(ValueError):
                    self.invoke(name="codex")

    def test_no_writes(self):
        for target, expected in [
            ("1.9.8", "AHEAD"),
            ("1.9.9", "CURRENT"),
            ("2.0.0", "REVIEW MAJOR"),
        ]:
            with patch.object(m, "latest", return_value=target):
                self.assertIn(expected, self.invoke())
        with patch.object(m, "latest", return_value="1.10.0"):
            self.assertIn("WOULD UPDATE", self.invoke("preview"))
            self.assertIn("OUTDATED", self.invoke("outdated"))
            for policy in ["native", "hold"]:
                self.assertIn("OUTDATED", self.invoke(policy=policy))
        self.assertFalse((self.home / "done").exists())

    def test_repeat(self):
        with patch.object(m, "latest", return_value="1.10.0"):
            self.assertIn("UPDATED", self.invoke())
            self.assertIn("CURRENT", self.invoke())
        self.assertEqual((self.home / "done").read_text(), "updated\n")

    def test_verify_and_missing(self):
        self.assertIn("OK", self.invoke("verify"))
        self.cli.unlink()
        self.assertIn("MISSING", self.invoke())
        with self.assertRaisesRegex(ValueError, "missing"):
            self.invoke("verify")

    def test_feed_failure(self):
        for data in ["1.2.3-rc.1", "1.2.3;false", "not a release"]:
            with patch.object(m, "run", return_value=data), self.assertRaises(
                ValueError
            ):
                m.latest("grok")
        with patch.object(m, "latest", side_effect=OSError), self.assertRaises(OSError):
            self.invoke()
        with patch.object(
            m, "latest", side_effect=["1.10.0", "2.0.0"]
        ), self.assertRaises(ValueError):
            self.invoke()
        self.assertFalse((self.home / "done").exists())

    def test_gateway_protection(self):
        self.cli.rename(self.bin / "hermes")
        with patch.object(m, "latest", return_value="1.10.0"), patch.object(
            m, "gateway", return_value="1.9.9"
        ):
            self.assertIn("APPROVAL REQUIRED", self.invoke(name="hermes"))
            with self.assertRaises(m.subprocess.CalledProcessError):
                self.invoke(name="hermes", approved=True)
            self.assertFalse((self.home / "done").exists())
            with patch.object(m, "backup") as saved, patch.object(
                m, "wait_for_gateway"
            ) as ready:
                self.assertIn("UPDATED", self.invoke(name="hermes", approved=True))
                saved.assert_called_once()
                ready.assert_called_once_with(str(self.bin / "hermes"), "1.10.0")

    def test_private_backup(self):
        def fake_backup(binary, command, flag, archive, **kwargs):
            self.assertEqual((command, flag), ("backup", "-o"))
            self.assertEqual(archive.parent.stat().st_mode & 0o777, 0o700)
            with zipfile.ZipFile(archive, "w") as saved:
                saved.writestr("config.yaml", "fixture")

        with patch.object(m, "run", fake_backup):
            m.backup("hermes")


if __name__ == "__main__":
    unittest.main()
