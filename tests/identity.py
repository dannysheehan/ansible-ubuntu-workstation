"""Test the local key guard and identity audit with a temporary home."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
helper = root / "scripts/github-key.zsh"
runner = root / ".venv/bin/ansible-playbook"
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    env = dict(os.environ, HOME=tmp, GIT_CONFIG_NOSYSTEM="1", GITHUB_KEY_NAME="fixture")
    for var in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_COUNT", "XDG_CONFIG_HOME"):
        env.pop(var, None)

    def call(*cmd, ok=True):
        result = subprocess.run(
            cmd,
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if (result.returncode == 0) != ok:
            raise RuntimeError(result.stdout)
        return result.stdout

    call(helper, ok=False)  # Never create a key noninteractively.
    key = home / ".ssh/fixture"
    key.parent.mkdir(exist_ok=True)
    public = key.with_suffix(".pub")
    public.write_text("incomplete")
    call(helper, ok=False)
    assert public.read_text() == "incomplete"
    public.unlink()
    call("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", key)
    before = key.read_bytes()
    for _ in range(2):
        assert public.read_text().strip() in call(helper)
        assert key.read_bytes() == before
    env["GITHUB_KEY_NAME"] = "../fixture"
    call(helper, ok=False)
    repo = home / "project"
    call("git", "init", "-q", repo)
    call("git", "-C", repo, "config", "user.email", "test@example.invalid")
    call("git", "-C", repo, "config", "user.name", "Example Author")
    params = {
        "developer_identity_home": tmp,
        "developer_identity_checkout": str(repo),
        "developer_identity_key_name": "fixture",
        "ansible_python_interpreter": shutil.which("python3"),
    }
    args = [
        runner if runner.exists() else "ansible-playbook",
        "-i",
        "localhost,",
        "-c",
        "local",
        "developer-identity.yml",
        "--check",
        "-e",
        json.dumps(params),
    ]
    result = call(*args)
    assert "user.email" in result and "test@example.invalid" not in result
    assert call("ssh-keygen", "-lf", public).split()[1] in result
    assert "changed=0" in result
    public.unlink()
    assert "missing, run make identity-key" in call(*args)
    print("Identity guard and read-only audit passed")
