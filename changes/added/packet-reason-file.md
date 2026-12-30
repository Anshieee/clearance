- `clearance packet --reason-file <path>` (Beta): when no packet is made (exit 1), the file gets one word that says why, such as
  `stream_diverged`, `stream_key_unlisted` or `failed`, so a job need not read the sentence on stderr. It can be a container's
  termination message ([the codes, and an example Job](docs/packet.md#why-no-packet-was-made-in-one-word)). The sentences and the
  exit codes stay as they are.
- The packet of a mirrored stream has the time of the last record held as a field, `header.chain.stream.last_record_ts`. The
  packet of an install's own chain does not change.
