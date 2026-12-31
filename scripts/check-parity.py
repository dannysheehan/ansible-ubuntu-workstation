"""Compare shared workstation interfaces without running the other checkout."""
import argparse
from pathlib import Path
import re
import sys

import yaml


def read(root, name):
    return (root / name).read_text(encoding="utf-8")


def manifest(root):
    mac = (root / "inventory/local").is_file()
    settings = yaml.safe_load(read(root, "group_vars/all.yml"))
    groups = yaml.safe_load(read(root, "roles/workstation_tools/vars/main.yml"))["workstation_tools_catalog"]
    targets = set(re.findall(r"^([a-z][a-z0-9-]*):", read(root, "Makefile"), re.MULTILINE))
    clients = set(settings.get("kubernetes_tools_packages" if mac else "kubernetes_tools_selected", []))
    if mac:
        if "kubernetes-cli" in clients:
            clients.remove("kubernetes-cli")
            clients.add("kubectl")
        if "helm" in clients:
            clients.add("helm-diff")
        if "kubectx" in clients:
            clients.add("kubens")
    if not mac:
        # gocryptfs is a Linux-only opt-in.
        groups.pop("encryption", None)
    result = {
        "shared Make targets": {t for t in targets if not t.startswith(
            ("vagrant-", "omlx-", "github-credentials-", "ssh-hard", "ssh-ubuntu-", "destroy-ubuntu-",
             "apply-ubuntu-", "check-ubuntu-", "status-ubuntu-", "provision-ubuntu-"))
            and t not in {"destroy", "ssh", "status", "provision", "up", "test"}},
        "tool groups": set(groups),
        "hook runner groups": {name for name, tools in groups.items() if "pre-commit" in tools},
        "Kubernetes clients": clients,
        "Socket aliases": read(root, "roles/" + ("base" if mac else "workstation_tools") + "/files/socket-aliases.zsh"),
    }
    for key in ("socket_firewall_enabled", "chezmoi_apply_enabled", "ai_utilities_enabled",
                "kubernetes_tools_enabled", "gitops_tools_enabled", "gitops_tools_selected",
                "cilium_tools_enabled", "cilium_tools_selected", "argo_workflows_enabled", "argo_rollouts_enabled"):
        result[key] = settings[key]
    for name in ("ai-tools.yml", "tasks/chezmoi.yml", "requirements.yaml", "requirements.txt", "requirements.lock", "scripts/python-lock.py", "renovate.json",
                 ".pre-commit-config.yaml", ".markdownlint.json", "tests/hooks.sh", ".github/workflows/ai-installers.yml", "scripts/check-parity.py",
                 "scripts/workflow_pins.py", "scripts/test_workflow_pins.py", "scripts/check_release_pins.py"):
        result[name] = read(root, name)
    for role in ("roles/ai_tools", "roles/developer_identity"):
        for path in (root / role).rglob("*"):
            if path.is_file() and path.suffix in {".py", ".yml", ".yaml", ".sh", ".j2", ".zsh", ".md"}:
                result[str(path.relative_to(root))] = path.read_bytes()
    workflow = read(root, ".github/workflows/review.yml")
    for test in ("tests/make-targets.py", "tests/workstation-tools.yml", "tests/cluster-selection.yml",
                 "roles/ai_tools/tests/smoke.py", "tests/identity.py", "make hooks-check", "bash tests/hooks.sh", "gitleaks git --log-opts"):
        if test not in workflow:
            raise ValueError(f"Missing common CI test in {root.name}: {test}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("peer", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if (root / "inventory/local").exists() == (args.peer / "inventory/local").exists():
        parser.error("Provide the other platform's workstation checkout.")
    left, right = manifest(root), manifest(args.peer)
    different = [k for k in sorted(left.keys() | right.keys()) if left.get(k) != right.get(k)]
    for key in different:
        print(f"Mismatch in {key}", file=sys.stderr)
        if isinstance(left.get(key), set) and isinstance(right.get(key), set):
            print("  Differing names:", sorted(left[key] ^ right[key]), file=sys.stderr)
    if different:
        return 1
    print(f"Matched {len(left)} shared files and settings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
