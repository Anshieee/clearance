- `clearance policy check <bundle.json>...` (beta): checks policy bundles offline with the code the core loads them with, so a
  bundle that a new version refuses is found before the upgrade stops the old core. It prints each bundle's digest and its
  highest rule cost beside the limit. `--source NAME=FILE` gives a local copy of a source, and `--without-sources` checks the rest
  ([the command](docs/cli/commands.md#clearance-policy-check-beta)).
