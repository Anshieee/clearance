- Charts: a number given as text with a leading zero is refused or read as a decimal, no longer turned into another number
  ([#782](https://github.com/jfillman/clearance/issues/782)). **Look at what is running** if one of these settings is text with a
  leading zero: until now `core.recordsInflight.max: "0100"` gave 64 and `"08"` turned the bound off, and
  `extauthz.maxCallsInFlight: "0100"` gave 64.
  - The `clearance` chart refuses such a text in `core.recordsInflight.max` and `extauthz.maxCallsInFlight`, and a text over the
    maximum in those two and in `core.recordsRateLimit.burst`. The message says what to write. `extauthz.maxCallsInFlight: "1.5"`
    is refused too; it gave 1. `core.recordsInflight.max: "0"` still turns the bound off.
  - The `clearance-argocd-agent` chart reads `010m` as 10 minutes in `alerts.checkedAtStaleAfter`, `statusHeartbeat` and
    `grantExpiry.maxCacheAge`, as the agent does; its checks and its alert used 8.
  - A `helm upgrade` that is refused changes nothing: the release you have keeps running. Correct the value and run it again.
