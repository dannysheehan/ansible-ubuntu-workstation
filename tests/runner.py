"""Disposable workstation tests. Never pass workstation inventory or Make overrides to a guest."""
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Digest-pinned Ubuntu images used by Docker and OrbStack tests.
# renovate: datasource=docker depName=ubuntu versioning=docker
UBUNTU_24_04_IMAGE = "ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09"
# renovate: datasource=docker depName=ubuntu versioning=docker
UBUNTU_26_04_IMAGE = "ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd"
UBUNTU_IMAGES = {"24.04": UBUNTU_24_04_IMAGE, "26.04": UBUNTU_26_04_IMAGE}


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def snapshot(dest):
    # Include tracked edits but never a local inventory, Makefile.local or .git.
    paths = run("git", "ls-files", "-z", "--", "Makefile", "ansible.cfg",
                "doctor.yml", "playbook.yaml", "verify.yaml", "workstation-plan.yml", "requirements.yaml",
                "requirements.txt", "requirements.lock", "roles", "tasks", "scripts", "group_vars", "action_plugins",
                "Brewfile*", stdout=subprocess.PIPE, cwd=ROOT).stdout
    for entry in paths.decode().split("\0"):
        if not entry:
            continue
        path = Path(entry)
        source = ROOT / path
        if source.is_file():
            if source.resolve() != source:
                raise ValueError(f"Unexpected symlink in checkout: {path}")
            (dest / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest / path)
            shutil.copymode(source, dest / path)
    (dest / "inventory").mkdir()
    (dest / "tests").mkdir()


DESKTOP = {"workstation_environment_override": "gui", "workstation_install_snaps": True}
PROFILES = {
    "ci": {},
    "minimal": {"kubernetes_tools_enabled": False, "socket_firewall_enabled": False, "workstation_tools_groups": []},
    "developer": {"workstation_tools_groups": ["dev_checks", "go", "git"]},
    "devops": {"workstation_tools_groups": ["iac"]},
    "security": {"workstation_tools_groups": ["security"]},
    "kubernetes": {"kubernetes_tools_enabled": True, "kubernetes_tools_selected": ["kubectl", "helm", "helm-diff"]},
    "vagrant": {"vagrant_workstation_enabled": True},
    "desktop": DESKTOP,
    "full": {
        **DESKTOP,
        "workstation_tools_groups": ["dev_checks", "go", "git", "iac", "security"],
        "vagrant_workstation_enabled": True,
        "kubernetes_tools_enabled": True,
        "kubernetes_tools_selected": ["kubectl", "helm", "helm-diff"],
    },
}

STEPS = {"integration": "linux/amd64 check apply repeat smoke",
         "e2e": "amd64 check apply repeat restart smoke"}
RELEASES = ("ubuntu-24.04", "ubuntu-26.04")


def select(testing, system, arch, provider, box, profile):
    profile = profile or "ci"
    if profile not in PROFILES:
        raise ValueError("Choose PROFILE from " + ", ".join(PROFILES))
    if system not in ("Linux", "Darwin"):
        raise ValueError("Use Linux or macOS")
    if testing == "integration":
        provider = provider or "docker"
        if provider != "docker":
            raise ValueError("Integration requires Docker")
    else:
        provider = provider or ("orbstack" if system == "Darwin" else "libvirt")
        if provider == "orbstack":
            if system != "Darwin" or arch != "arm64":
                raise ValueError("OrbStack E2E requires Apple Silicon")
        elif provider not in ("libvirt", "virtualbox") or system != "Linux" or arch != "x86_64":
            raise ValueError("Use orbstack on Apple Silicon or libvirt/virtualbox on x86_64 Linux")
    if box and box.endswith("-desktop"):
        if profile not in ("desktop", "full", "ci"):
            raise ValueError("Desktop boxes require the desktop profile")
        if profile != "full":
            profile = "desktop"
    if profile in ("desktop", "full", "vagrant") and provider not in ("libvirt", "virtualbox"):
        raise ValueError("Desktop and Vagrant profiles require a full VM")
    allowed = tuple(x + ("-desktop" if profile in ("desktop", "full") else "") for x in RELEASES)
    if box and box != "all" and box not in allowed:
        raise ValueError("Choose BOX=all or " + ", ".join(allowed))
    return provider, (box,) if box and box != "all" else allowed, profile


def docker(name, image, checkout, profile, stage):
    context = "orbstack" if platform.system() == "Darwin" else "default"
    cli = ["docker", "--context", context]
    endpoint = run(*cli, "context", "inspect", context, "--format", "{{.Endpoints.docker.Host}}",
                   stdout=subprocess.PIPE, text=True).stdout.strip()
    if not endpoint.startswith("unix://"):
        raise ValueError("Docker tests require a local Unix socket")
    run(*cli, "create", "--name", name, "--platform", "linux/amd64", "-w", "/checkout",
        image, "bash", "tests/deploy.sh", profile)
    try:
        stage[0] = "upload"
        run(*cli, "cp", str(checkout) + "/.", name + ":/checkout/")
        stage[0] = "deployment"
        run(*cli, "start", "-a", name)
        code = run(*cli, "inspect", "--format", "{{.State.ExitCode}}", name,
                   stdout=subprocess.PIPE, text=True).stdout.strip()
        if code != "0":
            raise RuntimeError("Container exited with " + code)
    finally:
        cleanup(stage, run, *cli, "rm", "-f", name)


def orb(name, image, checkout, profile, stage):
    run("orbctl", "create", "--isolated", "--isolate-network", "--arch", "amd64", image, name)
    try:
        guest = ["orbctl", "run", "-m", name, "-u", "root", "-w", "/"]
        stage[0] = "upload"
        run("orbctl", "push", "-m", name, str(checkout), "/")
        for phase in ("deploy", "smoke"):
            if phase == "smoke":
                stage[0] = "restart"
                run("orbctl", "restart", name)
                run(*guest, "timeout", "120", "bash", "-c",
                    "until systemctl is-active --quiet multi-user.target; do sleep 1; done")
            stage[0] = phase
            run(*guest, "bash", "/checkout/tests/machine.sh", phase, profile)
    finally:
        cleanup(stage, run, "orbctl", "delete", "-f", name)


def vagrant(provider, box, checkout, profile, stage):
    # An independent project and machine state prevent reuse of a developer's VM.
    project = checkout.parent
    shutil.copyfile(ROOT / "vagrant/Vagrantfile", project / "Vagrantfile")
    env = {k: v for k, v in os.environ.items() if k in ("HOME", "PATH", "LANG", "USER", "TMPDIR")}
    env.update(VAGRANT_TARGET=box, VAGRANT_DEFAULT_PROVIDER=provider, VAGRANT_NO_PARALLEL="1")

    def vm(*args):
        run("vagrant", *args, cwd=project, env=env)

    archive = project / "checkout.tar"
    run("tar", "-cf", str(archive), "-C", str(project), "checkout")
    try:
        vm("up", box, "--provider", provider)
        stage[0] = "upload"
        vm("upload", str(archive), "/tmp/workstation.tar", box)
        vm("ssh", box, "-c", "sudo tar -xf /tmp/workstation.tar -C /")
        stage[0] = "deploy"
        vm("ssh", box, "-c", f"sudo bash /checkout/tests/machine.sh deploy {profile}")
        stage[0] = "restart"
        vm("reload", box, "--no-provision")
        stage[0] = "smoke"
        vm("ssh", box, "-c", f"sudo bash /checkout/tests/machine.sh smoke {profile}")
    finally:
        cleanup(stage, vm, "destroy", "-f", box)


def execute(provider, box, profile, checkout, testing, stage):
    name = "workstation-" + uuid.uuid4().hex[:12]
    image = UBUNTU_IMAGES[box.split("-")[1]]
    (checkout / "inventory/hosts").write_text("localhost ansible_connection=local ansible_python_interpreter=/usr/bin/python3\n")
    for file in ("deploy.sh", "deploy.yml", "machine.sh", "provision.sh"):
        shutil.copyfile(ROOT / "tests" / file, checkout / "tests" / file)
    (checkout / "tests/profile.json").write_text(json.dumps(PROFILES[profile]))
    stage[0] = "create"
    print(f"Temporary target: {name if provider in ('docker', 'orbstack') else checkout.parent.name}", flush=True)
    if provider == "docker":
        docker(name, image, checkout, profile, stage)
    elif provider == "orbstack":
        orb(name, image, checkout, profile, stage)
    else:
        vagrant(provider, box, checkout, profile, stage)


def cleanup(stage, command, *args):
    # Keep the original stage on successful cleanup, even when a test failed.
    previous = stage[0]
    stage[0] = "cleanup"
    command(*args)
    stage[0] = previous


def main(action):
    testing = action.removesuffix("-plan")
    if testing not in ("integration", "e2e"):
        raise ValueError("Expected integration or e2e")
    provider, boxes, profile = select(testing, platform.system(), platform.machine(),
                                      os.getenv("PROVIDER"), os.getenv("BOX"), os.getenv("PROFILE"))
    print("Test overrides:", json.dumps(PROFILES[profile], sort_keys=True))
    print("Baseline: tests/deploy.yml")
    if provider == "docker":
        print("Docker context:", "orbstack" if platform.system() == "Darwin" else "default")
    for box in boxes:
        print(f"{testing} {provider} {box} profile={profile} | {STEPS[testing]} | delete", flush=True)
    if action.endswith("-plan"):
        return 0
    tool = {"libvirt": "vagrant", "virtualbox": "vagrant", "orbstack": "orbctl"}.get(provider, provider)
    if not shutil.which(tool):
        raise ValueError(f"Missing {tool}. See docs/testing.md for prerequisites.")
    failures = []
    for box in boxes:
        stage = ["setup"]
        try:
            with tempfile.TemporaryDirectory(prefix="workstation-") as folder:
                checkout = Path(folder) / "checkout"
                snapshot(checkout)
                execute(provider, box, profile, checkout, testing, stage)
        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as error:
            print(f"{box} ({stage[0]}): {error}", file=sys.stderr)
            failures.append(f"{box} ({stage[0]})")
        else:
            print(f"PASSED: {box}", flush=True)
    print(f"{len(boxes)-len(failures)} passed, {len(failures)} failed")
    for failure in failures:
        print(f"FAILED: {failure}", file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    def interrupt(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    try:
        sys.exit(main(sys.argv[1]))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
