- `clearance login --fresh` (beta): a new sign-in in the browser, also when the identity provider still has a session, for an action
  that needs a recent sign-in. The operator registers `http://127.0.0.1/callback` for the CLI's client at the provider; without
  it plain `clearance login` works as before ([how it works](docs/cli/commands.md#login-fresh),
  [#823](https://github.com/jfillman/clearance/issues/823)).
