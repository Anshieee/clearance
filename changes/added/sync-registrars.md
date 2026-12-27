- `CLEARANCE_SYNC_REGISTRARS` (chart `sync.receive.registrars`, beta, empty by default): principal globs that may register mirrored
  streams (`PUT /v1/sync/streams/{id}`) without being an admin. The list gives no other route. A registrar can still name itself a
  reader or a writer of any stream and take out its sender: [registrars](docs/sync/routes.md#registrars). Only the description of
  `streamRegistration` in `sync.schema.json` changes.
