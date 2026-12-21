.PHONY: help up inventory ping bootstrap check apply apply-smoke destroy ssh status provision lint syntax install-requirements check-ubuntu-24-04-desktop apply-ubuntu-24-04-desktop destroy-ubuntu-24-04-desktop ssh-ubuntu-24-04-desktop status-ubuntu-24-04-desktop provision-ubuntu-24-04-desktop check-ubuntu-26-04-desktop apply-ubuntu-26-04-desktop destroy-ubuntu-26-04-desktop ssh-ubuntu-26-04-desktop status-ubuntu-26-04-desktop provision-ubuntu-26-04-desktop

VAGRANT_DIR ?= vagrant
VAGRANT_TARGET ?= ubuntu-24.04
INVENTORY ?= $(VAGRANT_DIR)/$(VAGRANT_TARGET)-inventory.ini
PLAYBOOK ?= playbook.yaml
ARGS ?=
export VAGRANT_DEFAULT_PROVIDER ?= libvirt
export VAGRANT_TARGET

# ansible-core 2.21.7 and 2.22.1 import DSA even on local runs (ansible/ansible#88014).
# Remove when upstream drops the import. An explicit PYTHONWARNINGS takes priority.
export PYTHONWARNINGS ?= ignore:DSA is deprecated and support will be removed in a future release. Use a more modern signature algorithm.:UserWarning:ansible._internal._ssh._ssh_agent

help: ## Show available commands
	@grep -E '^[a-zA-Z0-9_-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-34s %s\n", $$1, $$2}'

.PHONY: setup
setup: ## Prepare controller tooling without starting Vagrant
	uv venv --allow-existing .venv
	uv pip install --python .venv/bin/python -r requirements.txt
	.venv/bin/ansible-galaxy collection install -r requirements.yaml

install-requirements: ## Install Ansible Galaxy requirements
	ansible-galaxy collection install -r requirements.yaml

syntax: ## Run playbook syntax check
	ansible-playbook --syntax-check $(PLAYBOOK) $(ARGS)

lint: ## Run ansible-lint against the playbook
	ansible-lint $(PLAYBOOK) $(ARGS)

up: ## Start the Vagrant VM
	cd $(VAGRANT_DIR) && vagrant up $(VAGRANT_TARGET)

inventory: up ## Generate Ansible inventory from the current Vagrant VM
	cd $(VAGRANT_DIR) && ./bootstrap.sh $(notdir $(INVENTORY)) $(VAGRANT_TARGET)

ping: inventory ## Verify Ansible can reach the Vagrant VM
	ansible -i $(INVENTORY) vagrant_hosts -m ping $(ARGS)

bootstrap: ping ## Start VM, generate inventory, and test connectivity

check: inventory ## Run the playbook in check mode against the Vagrant VM
	ansible-playbook -i $(INVENTORY) --check --diff $(PLAYBOOK) $(ARGS)

apply: inventory ## Run the playbook against the Vagrant VM
	ansible-playbook -i $(INVENTORY) $(PLAYBOOK) $(ARGS)

destroy: ## Destroy the Vagrant VM
	cd $(VAGRANT_DIR) && vagrant destroy -f $(VAGRANT_TARGET)

ssh: ## SSH into the Vagrant VM
	cd $(VAGRANT_DIR) && vagrant ssh $(VAGRANT_TARGET)

status: ## Show Vagrant VM status
	cd $(VAGRANT_DIR) && vagrant status $(VAGRANT_TARGET)

provision: ## Re-run Vagrant provisioning for the VM
	cd $(VAGRANT_DIR) && vagrant provision $(VAGRANT_TARGET)

check-ubuntu-24-04-desktop: ## Run check mode against Ubuntu 24.04 desktop VM
	$(MAKE) check VAGRANT_TARGET=ubuntu-24.04-desktop

apply-ubuntu-24-04-desktop: ## Run playbook against Ubuntu 24.04 desktop VM
	$(MAKE) apply VAGRANT_TARGET=ubuntu-24.04-desktop

destroy-ubuntu-24-04-desktop: ## Destroy the Ubuntu 24.04 desktop VM
	$(MAKE) destroy VAGRANT_TARGET=ubuntu-24.04-desktop

ssh-ubuntu-24-04-desktop: ## SSH into the Ubuntu 24.04 desktop VM
	$(MAKE) ssh VAGRANT_TARGET=ubuntu-24.04-desktop

status-ubuntu-24-04-desktop: ## Show status of the Ubuntu 24.04 desktop VM
	$(MAKE) status VAGRANT_TARGET=ubuntu-24.04-desktop

provision-ubuntu-24-04-desktop: ## Re-run provisioning for the Ubuntu 24.04 desktop VM
	$(MAKE) provision VAGRANT_TARGET=ubuntu-24.04-desktop

check-ubuntu-26-04-desktop: ## Run check mode against Ubuntu 26.04 desktop VM
	$(MAKE) check VAGRANT_TARGET=ubuntu-26.04-desktop

apply-ubuntu-26-04-desktop: ## Run playbook against Ubuntu 26.04 desktop VM
	$(MAKE) apply VAGRANT_TARGET=ubuntu-26.04-desktop

destroy-ubuntu-26-04-desktop: ## Destroy the Ubuntu 26.04 desktop VM
	$(MAKE) destroy VAGRANT_TARGET=ubuntu-26.04-desktop

ssh-ubuntu-26-04-desktop: ## SSH into the Ubuntu 26.04 desktop VM
	$(MAKE) ssh VAGRANT_TARGET=ubuntu-26.04-desktop

status-ubuntu-26-04-desktop: ## Show Ubuntu 26.04 desktop VM status
	$(MAKE) status VAGRANT_TARGET=ubuntu-26.04-desktop

provision-ubuntu-26-04-desktop: ## Re-run provisioning for the Ubuntu 26.04 desktop VM
	$(MAKE) provision VAGRANT_TARGET=ubuntu-26.04-desktop

ANSIBLE_BIN ?= $(if $(wildcard .venv/bin/ansible-playbook),.venv/bin,$(dir $(shell command -v ansible-playbook)))

# Use the controller warning policy and run only against this Ubuntu machine.
# The keyring task has its own WSL kernel guard.
.PHONY: github-credentials-check github-credentials-apply
github-credentials-check: ## Preview local gh and WSL keyring prerequisites
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local github-credentials.yml --check -e github_wsl_keyring_enabled=true $(ARGS)

github-credentials-apply: ## Install local gh and WSL keyring prerequisites
	$(ANSIBLE_BIN)/ansible-playbook -i localhost, -c local github-credentials.yml -e github_wsl_keyring_enabled=true $(ARGS)

AI_INVENTORY ?= $(if $(filter file,$(origin INVENTORY)),inventory/hosts,$(INVENTORY))
.PHONY: ai-status ai-check ai-install
ai-status: ## Audit AI CLI paths and versions without installing
	$(ANSIBLE_BIN)/ansible-playbook -i $(AI_INVENTORY) ai-tools.yml $(ARGS) -e '{"ai_tools_audit_only":true}'

ai-check: ## Preview missing AI tools and OpenCode V1 migrations
	$(ANSIBLE_BIN)/ansible-playbook -i $(AI_INVENTORY) ai-tools.yml --check $(ARGS)

ai-install: ## Install selected AI CLIs as the desktop user
	$(ANSIBLE_BIN)/ansible-playbook -i $(AI_INVENTORY) ai-tools.yml $(ARGS)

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
	$(ANSIBLE_BIN)/ansible-playbook -i $(AI_INVENTORY) ai-tools.yml $(ARGS) -e ai_tools_action=$(patsubst ai-%,%,$@)

# Explicit target selection keeps normal workstation runs independent of Vagrant.
.PHONY: require-target target-ping target-check target-apply identity-key identity-check
require-target:
	@test -n "$(TARGET)" && test -f "$(TARGET)" || { echo 'Set TARGET to one inventory file.' >&2; exit 2; }

target-ping: require-target ## Test one workstation inventory (TARGET=path)
	$(ANSIBLE_BIN)/ansible -i "$(TARGET)" all -m ansible.builtin.ping $(ARGS)

target-check: require-target ## Preview the selected workstation (TARGET=path)
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" --check --diff $(PLAYBOOK) $(ARGS)

target-apply: require-target ## Provision the selected workstation (TARGET=path)
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" $(PLAYBOOK) $(ARGS)

identity-key: ## Interactively prepare a GitHub key on this machine
	./scripts/github-key.zsh

identity-check: require-target ## Inspect public fingerprint and Git configuration (TARGET=path)
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" developer-identity.yml $(ARGS)

.PHONY: target-plan
target-plan: require-target ## Inspect Ubuntu feature and package selection without sudo
	$(ANSIBLE_BIN)/ansible-playbook -i "$(TARGET)" workstation-plan.yml --check $(ARGS)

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
