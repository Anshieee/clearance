- The App's deployment protection rule, for a commit with several changes ([docs/provenance-app.md](docs/provenance-app.md)):
  - An approval that GitHub did not take at once, and that stands on more changes when it is sent again, has a `deploy.answer`
    record on each of them, and its comment names them all.
  - A waiting run is rejected as soon as the change that its commit is answered from under another commit is denied, expires or
    is superseded, and as soon as its commit is registered for a change that has ended. Before, it was rejected once its own
    change was decided.
