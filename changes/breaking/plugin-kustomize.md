- The Argo CD plugin image has kustomize 5.8.3, the version of Argo CD 3.4.19, 3.5.13 and 3.6.7 (before: 5.8.1). It concerns an
  Application that the plugin renders with kustomize, when a `secretGenerator` with `behavior: merge` merges into a Secret that has
  `stringData`: the Secret now keeps those keys, so it renders differently and needs a new clearance. **Before the upgrade:** look
  in Git for `behavior: merge` under a `secretGenerator`, and plan the clearance. If you did not, the Application's next sync is
  held for a clearance after the upgrade, and what runs stays as it is
  ([upgrade note](docs/upgrade/notes-by-release.md#plugin-kustomize)).
- The plugin's git uses a bare repository only when a command names it (`safe.bareRepository=explicit`), as Argo CD's own
  git does since these versions. There is nothing to do.
