#!/usr/bin/env bash
# The starting releases of the upgrade test (.github/workflows/upgrade.yaml, job `plan`). Reads release tags, one per
# line, on stdin (the workflow feeds it the stable tags that do not contain HEAD) and prints the matrix JSON:
#   leg 1: the latest tag (the existing path; it may be a patch of the candidate's minor);
#   leg 2: the latest patch of the minor before the latest tag's minor (one minor further back).
# The legs depend only on the tags, not on VERSION, so the release run tests the same two as any other run. Pre-release
# tags (v1.2.3-rc.1 and the like) are ignored. One leg when leg 2 does not exist (or is leg 1).
# With FROM set (a run by hand), the only leg is that tag, which must be one of the tags read.
set -euo pipefail
tags="$(grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sort -V || true)"
latest="$(echo "$tags" | tail -1)"
test -n "$latest" || { echo "no release tag found" >&2; exit 1; }
if [ -n "${FROM:-}" ]; then
  # The form first (a value of two lines would be two patterns to grep), then the whole line, so only a tag of the list passes.
  { [[ "$FROM" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] && printf '%s\n' "$tags" | grep -qxF -e "$FROM"; } || { echo "FROM is not a stable release tag earlier than this commit" >&2; exit 1; }
  echo "{\"from\":[\"$FROM\"]}"
  exit 0
fi
prevminor="$(echo "$tags" | awk -v latest="$latest" '
  function key(v, a) { split(substr(v, 2), a, "."); return a[1] * 1000000 + a[2] }
  BEGIN { lk = key(latest) }
  key($0) < lk { last = $0 } END { print last }')"
echo "latest tag $latest, latest patch of the minor before it ${prevminor:-none}" >&2
legs="[\"$latest\"]"
if [ -n "$prevminor" ] && [ "$prevminor" != "$latest" ]; then legs="[\"$latest\",\"$prevminor\"]"; fi
echo "{\"from\":$legs}"
