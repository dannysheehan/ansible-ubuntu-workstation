"""Check Make routing without running Ansible, Vagrant or the user's local overrides."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[1]
mac = (repo / "inventory/local").exists()
default = "inventory/local" if mac else "inventory/hosts"
env = {"PATH": os.environ["PATH"]}


def run(*args, fail=False, overrides=None):
    result = subprocess.run(["make", "-n", *args], cwd=tmp, env={**env, **(overrides or {})},
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert bool(result.returncode) == fail, result.stdout
    return result.stdout


def routes(target, *args, overrides=None):
    commands = ["ping", "doctor", "plan", "check", "apply", "smoke", "ai-check",
                "ai-verify", "cluster-check", "extras-check", "identity-check",
                "target-apply", "target-check", "target-plan", "target-ping"]
    if mac:
        commands.append("omlx-check")
    output = run(*commands, *args, overrides=overrides)
    assert "vagrant up" not in output
    calls = [line for line in output.splitlines() if " -i " in line]
    assert len(calls) == len(commands) - 4, output
    assert all(f'-i "{target}"' in line for line in calls), output


with tempfile.TemporaryDirectory() as tmp:
    shutil.copy(repo / "Makefile", tmp)
    routes(default)
    routes("legacy.ini", "INVENTORY=legacy.ini")
    routes("remote.ini", overrides={"TARGET": "remote.ini"})
    assert '-i "ai.ini"' in run("ai-check", "AI_INVENTORY=ai.ini")
    Path(tmp, "Makefile.local").write_text("TARGET := private.ini\n")
    routes("private.ini")
    routes("private.ini", overrides={"AI_INVENTORY": "stale.ini"})
    routes("legacy.ini", "INVENTORY=legacy.ini", overrides={"AI_INVENTORY": "stale.ini"})
    assert '-i "ai.ini"' in run("ai-check", "TARGET=other.ini", "AI_INVENTORY=ai.ini")
    routes("remote.ini", "TARGET=remote.ini", overrides={"AI_INVENTORY": "old.ini"})
    refused = subprocess.run(["make", "apply", "TARGET=missing.ini", "ANSIBLE_BIN=/missing"],
                             cwd=tmp, env=env, capture_output=True, text=True)
    assert refused.returncode and "Missing inventory" in refused.stderr
    assert "vagrant up" not in refused.stdout
    for alias, name in (("ping", "target-ping"), ("plan", "target-plan"),
                        ("check", "target-check"), ("apply", "target-apply")):
        assert run(alias) == run(name)
    if not mac:
        assert "vagrant-apply" in run("apply", "VAGRANT_TARGET=ubuntu-24.04", fail=True)
        for action in ("apply", "check"):
            for output in (run("vagrant-" + action, "VAGRANT_TARGET=ubuntu-26.04-desktop"),
                           run(action + "-ubuntu-26-04-desktop")):
                assert "vagrant up" in output and "vagrant/ubuntu-26.04-desktop-inventory.ini" in output
                assert "private.ini" not in output
print("Make inventory routing passed")
