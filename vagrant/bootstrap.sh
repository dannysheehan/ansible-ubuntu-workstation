#!/usr/bin/env bash
set -euo pipefail

inventory_file="${1:-vagrant-inventory.ini}"
vagrant_target="${2:-${VAGRANT_TARGET:-ubuntu-24.04}}"
export VAGRANT_TARGET="$vagrant_target"
ssh_config="$(vagrant ssh-config "$vagrant_target")"

get_ssh_value() {
  awk -v key="$1" '$1 == key { print $2; exit }' <<<"$ssh_config"
}

host_name="$(get_ssh_value HostName)"
port="$(get_ssh_value Port)"
user="$(get_ssh_value User)"
identity_file="$(get_ssh_value IdentityFile)"

if [[ -z "$host_name" || -z "$port" || -z "$user" || -z "$identity_file" ]]; then
  echo "Unable to parse Vagrant SSH configuration." >&2
  exit 1
fi

if [[ "$vagrant_target" == *desktop* ]]; then
  workstation_vars="workstation_environment=gui workstation_gui_enabled=true workstation_install_gui_apps=true workstation_install_snaps=true"
else
  workstation_vars=""
fi

cat >"$inventory_file" <<EOF
[vagrant_hosts]
vagrant ansible_host=${host_name} ansible_port=${port} ansible_user=${user} ansible_ssh_private_key_file=${identity_file} ansible_connection=ssh ansible_host_key_checking=false ansible_python_interpreter=/usr/bin/python3 ${workstation_vars}
EOF

echo "Wrote ${inventory_file}"
