# Kubernetes and GitOps clients

Use the normal controller setup first. Confirm the selected inventory with `make doctor`. Helm needs sudo for APT. Run the base play first for curl and GnuPG. For example, use `inventory/private/local.ini` on WSL or
`inventory/local` on a Mac.

```sh
make cluster-check ARGS="-K -e @inventory/examples/cluster-tools.yml"
make cluster-install ARGS="-K -e @inventory/examples/cluster-tools.yml"
make cluster-check ARGS="-K -e @inventory/examples/cluster-tools.yml"
```

To persist your choices, merge the [example](../inventory/examples/cluster-tools.yml)
into the selected inventory's `host_vars/HOST.yml`. Keep existing host settings.
Use `localhost.yml` for a local connection. Omit ARGS after saving the profile.
A complete workstation run also respects these settings. Turning a group off
leaves existing clients in place.

| Switch | Clients and purpose |
| --- | --- |
| `kubernetes_tools_enabled` | kubectl for the API, k9s for inspection, kubectx and kubens for navigation, Stern for logs, Kustomize for overlays, kubeconform for schemas, Helm and Helm Diff for charts |
| `gitops_tools_enabled` | Flux and Argo CD for reconciliation status, SOPS and age for encrypted configuration |
| `cilium_tools_enabled` | Cilium CLI for network diagnostics and Hubble for flow inspection |
| `argo_rollouts_enabled` | kubectl and the `kubectl argo rollouts` plugin for progressive deployments |
| `argo_workflows_enabled` | `argo` for workflow jobs, separate from `argocd` |

For optional diagnostics, add `kube-linter` and `k8sgpt` to your existing
`kubernetes_tools_selected` list. KubeLinter checks manifests locally.
Choose the K8sGPT backend and credentials on the target before use.
Verify the commands with `kube-linter version` and `k8sgpt version`.

Select only the clients you need. For example, enable Argo CD alone in a
private host file with the following settings.

```yaml
gitops_tools_enabled: true
gitops_tools_selected: [argocd]
```

After enabling groups, narrow an individual run with
`make cluster-check ARGS="--tags gitops"`. Other group tags are `kubernetes`,
`cilium` and `argo`. A tag never enables a disabled group. Use
`make cluster-upgrade` with the same inventory and selections for intentional
upgrades. Review the downloads and versions first.

## Verify without contacting a cluster

```sh
kubectl version --client
helm diff version
argocd version --client --short
flux --version
```

For the optional Argo clients use `kubectl argo rollouts version` and
`argo version --short`. Review [kubectl version compatibility](https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/)
and match clients to your servers before connecting. Argo CD has a separate
server context. Check `argocd context` and `kubectl config current-context`
independently. Keep kubeconfigs, login tokens and age private keys outside
Git. No cluster controllers, credentials or local Kubernetes runtime are
provisioned by this role.

## Ubuntu and WSL

All groups are opt-in and target x86-64. Selecting Helm Diff includes Helm.
Both the full play and standalone commands configure Helm through APT.
Fresh plugin installations require Helm 4. The [installer](../roles/cluster_clients/files/install-helm-diff.sh)
checks the pinned archive digest and uses `helm plugin verify` with the
release signing fingerprint before extracting the manifest and binary.
Review the upstream release, key fingerprint and checksum before updating
the pin. Working plugins are preserved without re-verifying their provenance.
Inspect a broken installation manually and move it aside before retrying.
For a user-only run, omit Helm and Helm Diff from the selection.

The [catalog](../roles/cluster_clients/vars/main.yml) pins upstream URLs and
SHA-256 digests. Update both together after checking the upstream release.
The installer preserves commands already on PATH, including Docker Desktop's
kubectl, even on upgrade. It links verified binaries into `~/.local/bin` and
keeps previous versions under `~/.local/share/cluster-clients`. Add the bin
directory to PATH before using the tools. Selecting age includes age-keygen.
