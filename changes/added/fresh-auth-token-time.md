- `gate.freshAuthTokenTime` (`CLEARANCE_FRESH_AUTH_TOKEN_TIME`, beta): with a limit on the age of a sign-in, whether to `accept` or
  `refuse` a person whose identity provider does not say when they signed in. Unset accepts, as before, and now logs a warning each
  time; **a later release before 1.0 will refuse** ([upgrade note](docs/upgrade/notes-by-release.md#sign-in-time-setting)).
- Evidence revision 20: the records of clears and break-glass say in `sign_in_source` where the sign-in time came from, when a limit
  was checked.
