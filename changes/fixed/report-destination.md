- A provider's report about a change counts only when the provider may speak for the change's cluster (its `protection` entries) and the
  report's destination is the change's own. Any other `deploy.outcome`, `deploy.exception` or `deploy.degraded` is recorded with
  `unattached` and the reason, and changes nothing. A provider without `protection` entries still counts for clusters that no provider's
  entries name. **Before the upgrade:** give every provider that reports for a cluster an entry for it. New metric:
  `clearance_reports_not_acted_on_total`.
  See [the upgrade note](docs/upgrade/notes-by-release.md#reports-own-cluster).
