- Charts `clearance-argocd-agent`, `clearance-observe-k8s` and `clearance-observe-aws`: with `networkPolicy.enabled: true`, an empty
  `apiServerCIDRs`, `controlPlaneCIDRs` or `clearancePorts`, or both `clearanceCIDRs` and `clearancePeers` empty, is refused. It
  rendered a rule that **allowed every address** (or port). Set the lists, or `[0.0.0.0/0]` to keep that
  ([upgrade note](docs/upgrade/notes-by-release.md#empty-address-lists), [#794](https://github.com/jfillman/clearance/issues/794)).
