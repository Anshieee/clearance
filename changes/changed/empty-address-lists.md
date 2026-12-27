- Charts `clearance-argocd-agent`, `clearance-observe-k8s` and `clearance-observe-aws`: with `networkPolicy.enabled: true`, an empty
  `apiServerCIDRs`, `controlPlaneCIDRs` or `clearancePorts`, or both `clearanceCIDRs` and `clearancePeers` empty, is refused. It
  rendered a rule that **allowed every address** (or port). Set the lists; every address is `[0.0.0.0/0]`,
  and `::/0` for IPv6. **On Cilium** addresses do not match the cluster's nodes and pods: read the note first
  ([upgrade note](docs/upgrade/notes-by-release.md#empty-address-lists), [#794](https://github.com/jfillman/clearance/issues/794)).
