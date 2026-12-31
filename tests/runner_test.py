"""Offline routing, source isolation and lifecycle checks. No hypervisor is invoked."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import runner


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.checkout = Path(self.temp.name) / "checkout"
        runner.snapshot(self.checkout)
        self.stage = ["create"]

    def test_cleanup_error(self):
        def fail():
            raise RuntimeError("delete failed")

        with self.assertRaises(RuntimeError):
            runner.cleanup(self.stage, fail)
        self.assertEqual(self.stage, ["cleanup"])

    def test_inventory_isolation(self):
        self.assertTrue((self.checkout / "playbook.yaml").is_file())
        self.assertTrue((self.checkout / "roles/base/tasks/main.yml").is_file())
        for path in (".git", "Makefile.local", "inventory/private", "inventory/host_vars", ".venv"):
            self.assertFalse((self.checkout / path).exists())
        self.assertEqual(list((self.checkout / "inventory").iterdir()), [])

    @patch.dict(os.environ, {"TARGET": "private", "ARGS": "--limit localhost",
                             "INVENTORY": "private", "PROVIDER": "", "BOX": "", "PROFILE": ""})
    @patch("runner.platform.system", return_value="Darwin")
    @patch("runner.platform.machine", return_value="arm64")
    @patch("runner.run")
    def test_plan_never_launches(self, command, *_):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main("e2e-plan"), 0)
            self.assertEqual(runner.main("integration-plan"), 0)
        command.assert_not_called()
        for key in ("PROVIDER", "BOX", "PROFILE"):
            with patch.dict(os.environ, {key: "../unknown"}), self.assertRaises(ValueError):
                runner.main("e2e")

    def test_matrix(self):
        for action, os_name, arch, provider in (
            ("integration", "Darwin", "arm64", "docker"),
            ("integration", "Linux", "x86_64", "docker"),
            ("e2e", "Darwin", "arm64", "orbstack"),
            ("e2e", "Linux", "x86_64", "libvirt"),
        ):
            self.assertEqual(runner.select(action, os_name, arch, "", "", ""),
                             (provider, runner.RELEASES, "ci"))
        with self.assertRaises(ValueError):
            runner.select("e2e", "Darwin", "arm64", "", "ubuntu-26.04-desktop", "")
        for version in runner.RELEASES:
            for box in (version, version + "-desktop"):
                self.assertIn(f'"{box}" =>', (runner.ROOT / "vagrant/Vagrantfile").read_text())

    @patch("runner.run")
    def test_failed_create_never_deletes(self, command):
        command.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            runner.orb("fixture", runner.UBUNTU_IMAGES["24.04"], self.checkout, "ci", self.stage)
        self.assertEqual(command.call_count, 1)

    @patch("runner.run")
    def test_failed_upload_deletes_own_guest(self, command):
        command.side_effect = [None, RuntimeError(), None]
        with self.assertRaises(RuntimeError):
            runner.orb("fixture", runner.UBUNTU_IMAGES["24.04"], self.checkout, "ci", self.stage)
        self.assertIn("--isolated", command.call_args_list[0].args)
        self.assertIn("--isolate-network", command.call_args_list[0].args)
        self.assertEqual(command.call_args.args, ("orbctl", "delete", "-f", "fixture"))

    @patch("runner.run")
    def test_remote_docker_refused(self, command):
        command.return_value.stdout = "tcp://example.com"
        with self.assertRaises(ValueError):
            runner.docker("fixture", runner.UBUNTU_IMAGES["24.04"], self.checkout, "ci", self.stage)
        self.assertEqual(command.call_count, 1)

    @patch("runner.run")
    def test_container_failure(self, command):
        command.side_effect = [subprocess.CompletedProcess([], 0, "unix:///tmp/docker.sock"),
                               None, None, None, subprocess.CompletedProcess([], 0, "1"), None]
        with self.assertRaises(RuntimeError):
            runner.docker("fixture", runner.UBUNTU_IMAGES["24.04"], self.checkout, "ci", self.stage)
        self.assertEqual(command.call_args.args[-3:], ("rm", "-f", "fixture"))

    @patch.dict(os.environ, {"VAGRANT_CWD": "private", "VAGRANT_DOTFILE_PATH": "private"})
    @patch("runner.run")
    def test_vagrant_project(self, command):
        runner.vagrant("libvirt", "ubuntu-26.04", self.checkout, "ci", self.stage)
        for call in command.call_args_list[1:]:
            self.assertEqual(call.kwargs["cwd"], self.checkout.parent)
            self.assertNotIn("VAGRANT_CWD", call.kwargs["env"])
            self.assertNotIn("VAGRANT_DOTFILE_PATH", call.kwargs["env"])
        self.assertEqual(command.call_args.args, ("vagrant", "destroy", "-f", "ubuntu-26.04"))

    @patch.dict(os.environ, {"BOX": "", "PROVIDER": "", "PROFILE": ""})
    @patch("runner.shutil.which", return_value="docker")
    @patch("runner.execute", side_effect=[RuntimeError(), None])
    def test_early_failure(self, execute, _which):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(runner.main("integration"), 1)
        self.assertEqual(execute.call_count, 2)


if __name__ == "__main__":
    unittest.main()
