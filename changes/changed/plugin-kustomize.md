- The Argo CD plugin image has kustomize 5.8.3, the version of Argo CD 3.4.19, 3.5.13 and 3.6.7 (before: 5.8.1). A
  `secretGenerator` that merges into a Secret now keeps the Secret's `stringData`, so an Application with such a Secret
  renders differently and needs a new clearance
  ([upgrade note](docs/upgrade/notes-by-release.md#plugin-kustomize)).
- The plugin's git uses a bare repository only when a command names it (`safe.bareRepository=explicit`), as Argo CD's own
  git does since these versions.
