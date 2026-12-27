#!/usr/bin/env bash
# Tests tools/node-images.sh with a docker and a kubectl of its own: no cluster, no network, no waiting.
# REFUSE holds the names the registry refuses, one per line; a name with "N " before it is refused N times only.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/bin"
cat > "$work/bin/kubectl" <<'S'
#!/usr/bin/env bash
echo node-1
S
cat > "$work/bin/docker" <<'S'
#!/usr/bin/env bash
echo "$*" >> "$WORK/calls"
case "$*" in *"crictl pull"*) ;; *) exit 0 ;; esac
name=${!#}
tries=$(grep -cxF -- "$*" "$WORK/calls")
while read -r a b; do
  if [ "$a" = "$name" ] || { [ "$b" = "$name" ] && [ "$tries" -le "$a" ]; }; then
    echo "E1226 first line" >&2
    echo "failed to pull $name: 429 Too Many Requests" >&2
    exit 1
  fi
done <<< "$REFUSE"
echo "Image is up to date for sha256:0"
S
cat > "$work/bin/sleep" <<'S'
#!/usr/bin/env bash
echo "$1" >> "$WORK/sleeps"
S
chmod +x "$work/bin"/*
export WORK=$work PATH="$work/bin:$PATH" REFUSE=""
# shellcheck source=tools/node-images.sh
. "$here/node-images.sh"

n=0
bad() { echo "FAIL $1"; sed 's/^/     /' "$work/err"; exit 1; }
# t NAME WANT_STATUS WANT_STDOUT REFUSE CMD...
t() {
  local name=$1 want=$2 out=$3 rc=0 got
  export REFUSE=$4; shift 4
  : > "$work/calls"; : > "$work/sleeps"
  got=$("$@" 2> "$work/err") || rc=$?
  [ "$rc" = "$want" ] || bad "$name: status $rc, want $want"
  [ "$got" = "$out" ] || bad "$name: printed '$got', want '$out'"
  n=$((n + 1))
}
pulls() { grep -c 'crictl pull' "$work/calls"; }

hub=docker.io/library
aws=public.ecr.aws/docker/library
d=@sha256:0123

t "a short name is Docker Hub's" 0 "$hub/postgres:17$d" "" node_image "postgres:17$d"
[ "$(pulls)" = 1 ] || bad "one pull was enough"
t "refused twice, then given" 0 "$hub/postgres:17" "2 $hub/postgres:17" node_image postgres:17
[ "$(tr '\n' ' ' < "$work/sleeps")" = "5 10 " ] || bad "the waits are 5 and 10 seconds"
t "a digest from the second source" 0 "$aws/postgres:17$d" "$hub/postgres:17$d" node_image "postgres:17$d"
[ "$(pulls)" = 4 ] || bad "three tries at the first source, one at the second"
t "the mirror's image from Docker Hub" 0 "$hub/redis:8" "$aws/redis:8" node_image "$aws/redis:8"
t "the mirror's other name" 0 "$hub/redis:8" "ecr-public.aws.com/docker/library/redis:8" node_image ecr-public.aws.com/docker/library/redis:8
t "another image has one source" 1 "" "quay.io/a/b:v1" node_image quay.io/a/b:v1
[ "$(pulls)" = 5 ] || bad "five tries at the only source"
grep -q '^::error::no registry gave the image quay.io/a/b:v1, .*quay.io/a/b:v1: failed to pull quay.io/a/b:v1: 429 Too Many Requests;$' "$work/err" ||
  bad "the refusal names the image and the answer"
t "both sources refuse" 1 "" "$hub/postgres:17
$aws/postgres:17" node_image postgres:17
grep '^::error::' "$work/err" | grep "$hub/postgres:17: failed" | grep -q "$aws/postgres:17: failed" || bad "both answers are given"
NODE_PULL_DEADLINE=0 t "no second try after the deadline" 1 "" "quay.io/a/b:v1" node_image quay.io/a/b:v1
[ "$(pulls)" = 1 ] || bad "one try after the deadline"
KIND_NODE=other t "the node can be named" 0 quay.io/a/b:v1 "" node_image quay.io/a/b:v1
grep -q '^exec other ' "$work/calls" || bad "the pull is in the named node"

t "named again after the second source" 0 "" "$aws/redis:8" node_image_as "$aws/redis:8"
grep -q "images tag --force $hub/redis:8 $aws/redis:8\$" "$work/calls" || bad "no tag"
t "not named again when it has its name" 0 "" "" node_image_as "$aws/redis:8"
if grep -q 'images tag' "$work/calls"; then bad "a tag that is not needed"; fi
t "a short name is not named again either" 0 "" "" node_image_as redis:8
if grep -q 'images tag' "$work/calls"; then bad "a tag that is not needed"; fi
t "a digest under its own name" 0 "" "" node_image_as "$aws/redis$d"
t "a digest is not named again" 1 "" "$aws/redis$d" node_image_as "$aws/redis$d"
t "named again: refused" 1 "" "quay.io/a/b:v1" node_image_as quay.io/a/b:v1

cat > "$work/in.yaml" <<Y
    image:
      description: a field of a CRD, not an image
      - image: "quay.io/a/b:v1"
        imagePullPolicy: Always
      - name: db
        image: postgres:17.6$d
        imagePullPolicy: IfNotPresent
        image: postgres:17x6$d
        env: [{name: P, value: Always}]
Y
t "a manifest" 0 "    image:
      description: a field of a CRD, not an image
      - image: quay.io/a/b:v1
        imagePullPolicy: IfNotPresent
      - name: db
        image: $aws/postgres:17.6$d
        imagePullPolicy: IfNotPresent
        image: $hub/postgres:17x6$d
        env: [{name: P, value: Always}]" "$hub/postgres:17.6$d" node_manifest "$work/in.yaml"
t "a manifest with a refused image" 1 "" "quay.io/a/b:v1" node_manifest "$work/in.yaml"
echo "kind: Namespace" > "$work/none.yaml"
t "a manifest without an image" 1 "" "" node_manifest "$work/none.yaml"
# The repository's own files: every image in them is found.
for f in chart-install-test/postgres.yaml gateway-conformance/workloads.yaml gateway-conformance/client.yaml; do
  want=$(sed -E "s#image: (postgres|python):#image: $aws/\\1:#" "$here/$f")
  t "$f" 0 "$want" "$(sed -n 's/^ *image: *\(p[^ ]*\)$/docker.io\/library\/\1/p' "$here/$f")" node_manifest "$here/$f"
done
echo "node-images: $n tests passed"
