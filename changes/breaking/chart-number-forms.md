- Charts: a number given as text with a leading zero is refused or read as a decimal, no longer turned into another number
  ([#782](https://github.com/jfillman/clearance/issues/782)). It concerns an install that gives one of these settings as text.
  **Before the upgrade**, look at what is running: until now `core.recordsInflight.max: "0100"` gave 64 and `"08"` turned the bound
  off, and `extauthz.maxCallsInFlight: "0100"` gave 64. Write the number you want, without the zero.
  - The `clearance` chart refuses such a text in `core.recordsInflight.max` and `extauthz.maxCallsInFlight`, and a text over the
    maximum in `core.recordsInflight.max` and `core.recordsRateLimit.burst`. `core.recordsInflight.max: "0"` still turns the bound off.
  - The `clearance-argocd-agent` chart reads `010m` as 10 minutes in `alerts.checkedAtStaleAfter`, `statusHeartbeat` and
    `grantExpiry.maxCacheAge`, as the agent does; its checks and its alert used 8. A heartbeat of `010m` with a threshold of `9m`
    rendered and is now refused. So is a number of more than 9 digits.
  - If you did not look, `helm upgrade` or the Argo CD sync stops with a message that names the setting, and what runs stays as it is
    ([upgrade note](docs/upgrade/notes-by-release.md#chart-number-forms)).
