"""Exercise the AI-only entry point with fake CLIs and no vendor traffic."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[3]
runner = root / ".venv/bin/ansible-playbook"
with tempfile.TemporaryDirectory() as scratch:
    home = Path(scratch)
    binary = home / ".local/bin/ai-fixture"
    cli = home / ".opencode/bin/opencode"
    cli.parent.mkdir(parents=True)
    installer = home / "fixture.sh"
    installer.write_text("""set -eu
mkdir -p "$HOME/.local/bin"
printf '#!/bin/sh\\necho fixture-1\\n' > "$HOME/.local/bin/ai-fixture"
chmod 700 "$HOME/.local/bin/ai-fixture"
""")
    spec = {"url": installer.as_uri(), "checksum": hashlib.sha256(installer.read_bytes()).hexdigest()}
    options = {
        "ai_tools_home": scratch,
        "ai_tools_catalog": {"opencode": spec, "ai-fixture": spec},
        "ai_tools_selected": ["opencode", "ai-fixture"],
    }

    def run(expected, *args, failure=False):
        print(f"Checking fixture outcome: {expected}", flush=True)
        result = subprocess.run(
            [str(runner) if runner.exists() else "ansible-playbook", "-i", "localhost,",
             "-c", "local", "ai-tools.yml", "-e", json.dumps(options), *args],
            cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "ANSIBLE_NOCOLOR": "1", "ANSIBLE_FORCE_COLOR": "0"},
        )
        if (result.returncode != 0) != failure or expected not in result.stdout:
            raise RuntimeError(result.stdout)

    def version(value):
        cli.write_text(f"#!/bin/sh\necho '{value}'\n")
        cli.chmod(0o700)

    version("1.19.5")
    run("changed=2", "--check")
    run("changed=0", "-e", "ai_tools_audit_only=true")
    run("ai_tools_allow_opencode_migration=true", failure=True)
    assert not binary.exists()
    version("opencode v3.0.0")
    run("Review the existing OpenCode", "--check", failure=True)
    version("opencode v2.6.3")
    run("changed=1", "--check")
    run("fixture-1")
    run("changed=0")
    options["ai_tools_selected"] = ["opencode"]
    run("OK opencode 2.6.3", "-e", "ai_tools_action=verify")
    cli.unlink()
    # The real user bin directory is excluded from the fixture PATH.
    run("MISSING opencode", "--check", "-e", "ai_tools_action=upgrade")
    assert not cli.exists()
    options["ai_tools_selected"] = ["unknown"]
    run("select tools from the catalog", failure=True)
    print("AI preview, audit, local install, repeat run and invalid selection passed")
