# One workstation per invocation. Makefile.local is a trusted, untracked override.
.DEFAULT_GOAL := help
-include Makefile.local
INVENTORY ?= inventory/hosts
target_origin := $(origin TARGET)
TARGET ?= $(INVENTORY)
ifeq ($(origin INVENTORY),command line)
TARGET := $(INVENTORY)
endif
# A saved or explicit target wins over an old AI_INVENTORY export.
# Make still gives an explicit command-line AI_INVENTORY highest priority.
ifneq ($(target_origin),undefined)
AI_INVENTORY := $(TARGET)
else ifeq ($(origin INVENTORY),command line)
AI_INVENTORY := $(TARGET)
else
AI_INVENTORY ?= $(TARGET)
endif

.PHONY: help up inventory ping bootstrap check apply apply-smoke destroy ssh status provision lint syntax install-requirements check-ubuntu-24-04-desktop apply-ubuntu-24-04-desktop destroy-ubuntu-24-04-desktop ssh-ubuntu-24-04-desktop status-ubuntu-24-04-desktop provision-ubuntu-24-04-desktop check-ubuntu-26-04-desktop apply-ubuntu-26-04-desktop destroy-ubuntu-26-04-desktop ssh-ubuntu-26-04-desktop status-ubuntu-26-04-desktop provision-ubuntu-26-04-desktop

# Refuse legacy VM commands that would otherwise silently run on localhost.
ifneq ($(origin VAGRANT_TARGET),undefined)
ifneq ($(filter check apply apply-smoke inventory ping bootstrap smoke target-apply target-check target-ping,$(MAKECMDGOALS)),)
$(error Use make vagrant-check or vagrant-apply with VAGRANT_TARGET, or unset VAGRANT_TARGET)
endif
endif
VAGRANT_DIR ?= vagrant
VAGRANT_TARGET ?= ubuntu-24.04
PLAYBOOK ?= playbook.yaml
ARGS ?=
export VAGRANT_DEFAULT_PROVIDER ?= libvirt
export VAGRANT_TARGET
override VM_INVENTORY := $(VAGRANT_DIR)/$(VAGRANT_TARGET)-inventory.ini

# ansible-core 2.21.7 and 2.22.1 import DSA even on local runs (ansible/ansible#88014).
# Remove when upstream drops the import. An explicit PYTHONWARNINGS takes priority.
export PYTHONWARNINGS ?= ignore:DSA is deprecated and support will be removed in a future release. Use a more modern signature algorithm.:UserWarning:ansible._internal._ssh._ssh_agent

# Keep combined apply and verification in sequence even with make -j.
.NOTPARALLEL:
.PHONY: doctor plan target-plan smoke require-ai-target
inventory ping syntax check apply smoke: require-target
ai-status ai-check ai-install ai-outdated ai-upgrade ai-verify: require-ai-target

require-ai-target:
	@test -n "$(AI_INVENTORY)" && test -f "$(AI_INVENTORY)" || { echo 'Missing AI inventory. Check TARGET and AI_INVENTORY.'; exit 2; }

doctor: require-target ## Inspect the selected host, profile and tool availability
	@test -x "$(ANSIBLE_BIN)/ansible-playbook" || { echo 'Controller missing. Run make setup first.'; exit 2; }
	@echo "Inventory: $(TARGET) | AI inventory: $(AI_INVENTORY)"
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" doctor.yml --check $(ARGS)

plan: require-target ## Show selected packages and features without installing
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" workstation-plan.yml --check $(ARGS)

target-plan: plan ## Alias for plan

help: ## Show available commands
	@grep -E '^[a-zA-Z0-9_-]+:.*##' Makefile | awk -F ':.*## ' '{printf "  %-34s %s\n", $$1, $$2}'

SOCKET_FIREWALL ?= 0
ifeq ($(SOCKET_FIREWALL),1)
UV_INSTALL = "$(HOME)/.local/bin/sfw" uv
else ifeq ($(SOCKET_FIREWALL),0)
UV_INSTALL = uv
else
$(error SOCKET_FIREWALL must be 0 or 1)
endif

.PHONY: setup
.PHONY: lock lock-check lock-update
lock: ## Refresh controller lock, keeping compatible pins
	python3 -I scripts/python-lock.py --write $(if $(filter 1,$(SOCKET_FIREWALL)),--socket)

lock-update: ## Re-resolve eligible controller dependencies
	python3 -I scripts/python-lock.py --write --upgrade $(if $(filter 1,$(SOCKET_FIREWALL)),--socket)

lock-check: ## Verify input fingerprint and hashed pins offline
	python3 -I scripts/python-lock.py

setup: lock-check ## Prepare controller tooling without starting Vagrant
	uv venv --allow-existing .venv
	$(UV_INSTALL) pip install --python .venv/bin/python --only-binary=:all: --require-hashes -r requirements.lock
	$(MAKE) install-requirements

install-requirements: ## Install Git-pinned Ansible collections
	$(ANSIBLE_BIN)/python scripts/install-collections.py $(ANSIBLE_BIN)/ansible-galaxy

syntax: ## Run playbook syntax check
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" --syntax-check $(PLAYBOOK) $(ARGS)
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" --syntax-check doctor.yml
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" --syntax-check workstation-plan.yml
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" --syntax-check verify.yaml

lint: ## Run ansible-lint against the playbook
	$(ANSIBLE_BIN)/ansible-lint $(PLAYBOOK) doctor.yml workstation-plan.yml verify.yaml $(ARGS)

inventory: ## Show inventory groups and hosts
	$(ANSIBLE_BIN)/ansible-inventory -i "$(TARGET)" --graph

ping: ## Check connectivity to the selected workstation
	$(ANSIBLE_BIN)/ansible -i "$(TARGET)" all -m ansible.builtin.ping $(ARGS)

bootstrap: ping ## Check the selected workstation after setup

check: ## Preview workstation changes
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" --check --diff $(PLAYBOOK) $(ARGS)

apply: ## Apply the workstation profile
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" $(PLAYBOOK) $(ARGS)

smoke: ## Verify installed workstation tools
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" verify.yaml $(ARGS)

apply-smoke: apply smoke ## Apply and verify the workstation

.PHONY: vagrant-up vagrant-inventory vagrant-ping vagrant-bootstrap vagrant-check vagrant-apply vagrant-smoke vagrant-apply-smoke
.PHONY: vagrant-destroy vagrant-ssh vagrant-status vagrant-provision
vagrant-up: ## Start the selected VM
	cd "$(VAGRANT_DIR)" && vagrant up "$(VAGRANT_TARGET)"

vagrant-inventory: vagrant-up ## Generate the VM inventory
	cd "$(VAGRANT_DIR)" && ./bootstrap.sh "$(notdir $(VM_INVENTORY))" "$(VAGRANT_TARGET)"

vagrant-ping: vagrant-inventory ## Verify VM connectivity
	$(ANSIBLE_BIN)/ansible -i "$(VM_INVENTORY)" vagrant_hosts -m ping $(ARGS)

vagrant-bootstrap: vagrant-ping ## Start the VM and test SSH

vagrant-check: vagrant-inventory ## Preview the workstation on the VM
	$(ANSIBLE_BIN)/ansible-playbook -i "$(VM_INVENTORY)" --check --diff $(PLAYBOOK) $(ARGS)

vagrant-apply: vagrant-inventory ## Provision the VM
	$(ANSIBLE_BIN)/ansible-playbook -i "$(VM_INVENTORY)" $(PLAYBOOK) $(ARGS)

vagrant-smoke: vagrant-inventory ## Verify the VM
	$(ANSIBLE_BIN)/ansible-playbook -i "$(VM_INVENTORY)" verify.yaml $(ARGS)

vagrant-apply-smoke: vagrant-apply vagrant-smoke ## Provision and verify the VM

vagrant-destroy: ## Destroy the selected disposable VM
	cd "$(VAGRANT_DIR)" && vagrant destroy -f "$(VAGRANT_TARGET)"

vagrant-ssh: ## Connect to the VM
vagrant-status: ## Show VM status
vagrant-provision: ## Rerun VM provisioning
vagrant-ssh vagrant-status vagrant-provision:
	cd "$(VAGRANT_DIR)" && vagrant $(patsubst vagrant-%,%,$@) "$(VAGRANT_TARGET)"

up: vagrant-up
destroy: vagrant-destroy
ssh: vagrant-ssh
status: vagrant-status
provision: vagrant-provision

check-ubuntu-24-04-desktop: ## Run check mode against Ubuntu 24.04 desktop VM
	$(MAKE) vagrant-check VAGRANT_TARGET=ubuntu-24.04-desktop

apply-ubuntu-24-04-desktop: ## Run playbook against Ubuntu 24.04 desktop VM
	$(MAKE) vagrant-apply VAGRANT_TARGET=ubuntu-24.04-desktop

destroy-ubuntu-24-04-desktop: ## Destroy the Ubuntu 24.04 desktop VM
	$(MAKE) vagrant-destroy VAGRANT_TARGET=ubuntu-24.04-desktop

ssh-ubuntu-24-04-desktop: ## SSH into the Ubuntu 24.04 desktop VM
	$(MAKE) vagrant-ssh VAGRANT_TARGET=ubuntu-24.04-desktop

status-ubuntu-24-04-desktop: ## Show status of the Ubuntu 24.04 desktop VM
	$(MAKE) vagrant-status VAGRANT_TARGET=ubuntu-24.04-desktop

provision-ubuntu-24-04-desktop: ## Re-run provisioning for the Ubuntu 24.04 desktop VM
	$(MAKE) vagrant-provision VAGRANT_TARGET=ubuntu-24.04-desktop

check-ubuntu-26-04-desktop: ## Run check mode against Ubuntu 26.04 desktop VM
	$(MAKE) vagrant-check VAGRANT_TARGET=ubuntu-26.04-desktop

apply-ubuntu-26-04-desktop: ## Run playbook against Ubuntu 26.04 desktop VM
	$(MAKE) vagrant-apply VAGRANT_TARGET=ubuntu-26.04-desktop

destroy-ubuntu-26-04-desktop: ## Destroy the Ubuntu 26.04 desktop VM
	$(MAKE) vagrant-destroy VAGRANT_TARGET=ubuntu-26.04-desktop

ssh-ubuntu-26-04-desktop: ## SSH into the Ubuntu 26.04 desktop VM
	$(MAKE) vagrant-ssh VAGRANT_TARGET=ubuntu-26.04-desktop

status-ubuntu-26-04-desktop: ## Show Ubuntu 26.04 desktop VM status
	$(MAKE) vagrant-status VAGRANT_TARGET=ubuntu-26.04-desktop

provision-ubuntu-26-04-desktop: ## Re-run provisioning for the Ubuntu 26.04 desktop VM
	$(MAKE) vagrant-provision VAGRANT_TARGET=ubuntu-26.04-desktop

# Prefer the isolated controller, with a PATH fallback for existing installations.
ANSIBLE_BIN ?= $(if $(wildcard .venv/bin/ansible-playbook),.venv/bin,$(or $(patsubst %/,%,$(dir $(shell command -v ansible-playbook))),.venv/bin))

# Use the controller warning policy and run only against this Ubuntu machine.
# The keyring task has its own WSL kernel guard.
.PHONY: github-credentials-check github-credentials-apply
github-credentials-check: ## Preview local gh and WSL keyring prerequisites
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local github-credentials.yml --check -e github_wsl_keyring_enabled=true $(ARGS)

github-credentials-apply: ## Install local gh and WSL keyring prerequisites
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local github-credentials.yml -e github_wsl_keyring_enabled=true $(ARGS)

.PHONY: ai-status ai-check ai-install
ai-status: ## Audit AI CLI paths and versions without installing
	$(ANSIBLE_BIN)/ansible-playbook -i "$(AI_INVENTORY)" ai-tools.yml $(ARGS) -e '{"ai_tools_audit_only":true}'

ai-check: ## Preview missing AI tools and OpenCode V1 migrations
	$(ANSIBLE_BIN)/ansible-playbook -i "$(AI_INVENTORY)" ai-tools.yml --check $(ARGS)

ai-install: ## Install selected AI CLIs as the desktop user
	$(ANSIBLE_BIN)/ansible-playbook -i "$(AI_INVENTORY)" ai-tools.yml $(ARGS)

.PHONY: ssh-hardening-check ssh-harden
ssh-hardening-check: ## Preview local SSH hardening after a round-trip login test
	$(ANSIBLE_BIN)/ansible-playbook -i inventory/hosts ssh-hardening.yml --check --diff -K $(ARGS)

ssh-harden: ## Require SSH keys on this Ubuntu desktop and test access from a second host
	$(ANSIBLE_BIN)/ansible-playbook -i inventory/hosts ssh-hardening.yml -K $(ARGS)

.PHONY: ai-outdated ai-upgrade ai-verify
ai-outdated: ## Compare installed AI tools with vendor stable releases
ai-upgrade: ## Update eligible AI tools (ARGS=--check previews)
ai-verify: ## Verify AI tool versions and default Hermes gateway
ai-outdated ai-upgrade ai-verify:
	$(ANSIBLE_BIN)/ansible-playbook -i "$(AI_INVENTORY)" ai-tools.yml $(ARGS) -e ai_tools_action=$(patsubst ai-%,%,$@)


.PHONY: require-target target-ping target-check target-apply identity-key identity-check
require-target:
	@test -n "$(TARGET)" && test -f "$(TARGET)" || { echo 'Missing inventory. Set TARGET to an existing inventory file.' >&2; exit 2; }

target-ping: ping ## Alias for ping
target-check: check ## Alias for check
target-apply: apply ## Alias for apply

identity-key: ## Interactively prepare a GitHub key on this machine
	./scripts/github-key.zsh

identity-check: require-target ## Inspect public fingerprint and Git configuration (TARGET=path)
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" developer-identity.yml $(ARGS)

.PHONY: cluster-check cluster-install cluster-upgrade
cluster-check: require-target ## Preview the selected Kubernetes, GitOps and Cilium clients
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" cluster-tools.yml --check $(ARGS)

cluster-install: require-target ## Install the selected clients without changing clusters
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" cluster-tools.yml $(ARGS)

cluster-upgrade: require-target ## Refresh selected managed clients to the reviewed versions
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" cluster-tools.yml $(ARGS) -e cluster_tools_upgrade=true

.PHONY: extras-check extras-install extras-upgrade
extras-check: require-target ## Preview optional workstation groups
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" workstation-tools.yml --check $(ARGS)

extras-install: require-target ## Install selected workstation groups
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" workstation-tools.yml $(ARGS)

extras-upgrade: require-target ## Refresh only selected workstation groups
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" workstation-tools.yml $(ARGS) -e workstation_tools_upgrade=true

.PHONY: parity
PEER ?= ../ansible-macos-workstation
parity: ## Compare shared settings against the other checkout (PEER=path)
	$(ANSIBLE_BIN)/python scripts/check-parity.py "$(PEER)"

.PHONY: hooks-install hooks-check hooks-update hooks-uninstall
hooks-install: ## Prepare hooks for this trusted checkout only
	@for tool in gitleaks shellcheck zsh pre-commit; do command -v "$$tool" >/dev/null || { echo "Missing $$tool"; exit 1; }; done
	pre-commit install-hooks
	pre-commit install

hooks-check: ## Run repository checks without installing Git hooks
	pre-commit run --all-files

hooks-update: ## Refresh frozen hook revisions for review
	pre-commit autoupdate --freeze

hooks-uninstall: ## Restore the previous pre-commit hook if present
	pre-commit uninstall

.PHONY: test-runner integration-plan integration e2e-plan e2e
export BOX PROVIDER PROFILE
test-runner: ## Exercise test routing and cleanup without creating guests
	python3 -B tests/runner_test.py

integration-plan: ## Preview isolated integration targets
integration: ## Run disposable provisioning tests
e2e-plan: ## Preview disposable machines and profiles
e2e: ## Provision, repeat, restart and verify disposable machines
integration-plan integration e2e-plan e2e:
	@python3 -B tests/runner.py $@

.PHONY: test
test: test-runner ## Run offline controller and selection checks
	python3 tests/make-targets.py
	python3 tests/identity.py
	python3 tests/cluster-clients.py
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local tests/workstation-tools.yml
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local tests/cluster-selection.yml
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local tests/vagrant.yml --check
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local tests/vagrant.yml
