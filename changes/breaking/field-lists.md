- For an agent with a field list (`repos.fieldAllow`, `repos.fieldDeny` or `vocabulary.baselineDenyFields`), every YAML or JSON file
  in a pull request call now needs `before`: the file's current content, or an empty text for a new file. A file that cannot be
  compared is refused with `R020`, Helm templates included, and a denied field also counts when it comes or goes with the part
  around it. A policy bundle's `documents` need `before` too. Have your agents send it before you upgrade
  ([upgrade note](docs/upgrade/notes-by-release.md#field-lists)).
