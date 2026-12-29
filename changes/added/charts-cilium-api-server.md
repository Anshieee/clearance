- Charts `clearance-argocd-agent` and `clearance-observe-k8s`: `networkPolicy.kubeAPIServer.ciliumEntity`, as the `clearance` chart
  has it. Set it to true on Cilium, where an address does not match an API server on the cluster's nodes: the chart then also renders
  a `CiliumNetworkPolicy` for the API server, and `apiServerCIDRs` and `controlPlaneCIDRs` may be empty. In Cilium's tunnel mode, its default,
  the collector's audit events also need a policy of your own, which the docs give. Default false: nothing changes
  ([On Cilium](docs/install/values-workloads.md#on-cilium), [#795](https://github.com/jfillman/clearance/issues/795)).
