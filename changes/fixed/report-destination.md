- A provider's report about a change counts only when the provider may speak for the change's cluster (its `protection` entries) and the
  report's destination is the change's own. Any other `deploy.outcome`, `deploy.exception` or `deploy.degraded` is recorded with
  `unattached` and the reason, and does not change the change it names. One from a sender that may not speak for the cluster changes
  nothing at all; one about another destination still counts for that destination. A provider without `protection` entries still counts for clusters that no provider's
  entries name. A gate exemption asked for another cluster is answered 403. Evidence packets list such reports under `reports_not_counted`,
  and neither the row of the change they name nor a Map count reflects them. **A packet made again for an old period can differ from the earlier one:** releases before
  0.80.0 let a `deploy.outcome` that the core had not attached (a change of another destination, one it did not know, a malformed id, a
  Terraform plan) set the row of the change it named. It now has a row of its own, and assertion results can differ with it. The records and the chain are the same in both packets, and both verify. **Before the upgrade:** give every provider that reports for a cluster an entry for it. New metric:
  `clearance_reports_not_acted_on_total`.
  **A new value in evidence records:** a `deploy.exception` or `deploy.degraded` that names a change the core does not know now has
  `unattached: no such change: ...`, as a `deploy.outcome` has had. What the core does with it is the same.
  See [the upgrade note](docs/upgrade/notes-by-release.md#reports-own-cluster).
