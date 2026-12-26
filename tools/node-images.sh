# shellcheck shell=bash
# Sourced by the CI scripts that run a kind cluster: images from outside are pulled into the cluster's node before a pod
# needs them (issue 711). A kubelet that a registry refuses tries again on its own terms, and the test ends in a timeout
# that does not name the cause. Here a refusal is tried again, then the image's second source is taken, and when that
# fails too the script stops with the image's name and what the registry answered.
#
#   node_image IMAGE         pulls it, and prints the name it came under: IMAGE, or the same image at its second source
#   node_image_as IMAGE      pulls it, and makes sure that the node has it under the name IMAGE, for a chart that is used as it
#                            is. An image named by digest cannot be named again, so its second source does not help here
#   node_manifest FILE       pulls every image a manifest names, and prints the manifest with the names they came under and
#                            without `imagePullPolicy: Always`, which would ask the registry again
#
# Only a Docker Official Image has a second source: Docker Hub and the AWS mirror (public.ecr.aws/docker/library) have the
# same names, tags and digests. An image named by digest is that digest from either.
#
#   KIND_NODE            the node's container (default: the first node kubectl knows, right for a cluster of one node only)
#   NODE_PULL_DEADLINE   optional: no new try once bash's SECONDS has passed it

_node_mirror=public.ecr.aws/docker/library

# _node_sources IMAGE: the names to pull it by, in order.
_node_sources() {
  case $1 in
    public.ecr.aws/docker/library/* | ecr-public.aws.com/docker/library/*) printf '%s\n' "$1" "docker.io/library/${1#*/docker/library/}" ;;
    docker.io/library/*) printf '%s\n' "$1" "$_node_mirror/${1#docker.io/library/}" ;;
    */*) printf '%s\n' "$1" ;;
    *) printf '%s\n' "docker.io/library/$1" "$_node_mirror/$1" ;;
  esac
}

# _node_pull NODE NAME TRIES: 0 when the node has it; else the last answer is in _node_answer.
_node_pull() {
  local try wait
  for ((try = 1; ; try++)); do
    _node_answer=$(docker exec "$1" timeout 180 crictl pull "$2" 2>&1 >/dev/null </dev/null) && return 0
    _node_answer=$(printf '%s' "${_node_answer:-no answer within 180s}" | tail -n 1 | cut -c1-600)
    wait=$((5 * (1 << (try - 1))))
    echo "node-images: $2, try $try of $3: $_node_answer" >&2
    if [ "$try" -ge "$3" ] || { [ -n "${NODE_PULL_DEADLINE:-}" ] && [ $((SECONDS + wait)) -ge "$NODE_PULL_DEADLINE" ]; }; then return 1; fi
    sleep "$wait"
  done
}

node_image() {
  local node=${KIND_NODE:-} names name answers="" tries
  if [ -z "$node" ]; then node=$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}') || return 1; fi
  names=$(_node_sources "$1")
  for name in $names; do
    tries=5 # 5, 10, 20 and 40 seconds apart
    [ "$name" = "${names##*$'\n'}" ] || tries=3 # there is another source: do not wait long for this one
    if _node_pull "$node" "$name" "$tries"; then
      echo "node-images: $1 is in the node, from $name" >&2
      echo "$name"
      return 0
    fi
    answers="$answers $name: $_node_answer;"
  done
  echo "::error::no registry gave the image $1, so the test did not run. The last answers:$answers" >&2
  return 1
}

node_image_as() {
  local from name=$1 node=${KIND_NODE:-}
  case $1 in */*) ;; *) name=docker.io/library/$1 ;; esac
  from=$(node_image "$1") || return 1
  if [ "$from" = "$name" ]; then return 0; fi
  case $1 in *@*) echo "::error::the image $1 came only from $from, and one named by digest cannot be named again" >&2; return 1 ;; esac
  if [ -z "$node" ]; then node=$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}') || return 1; fi
  docker exec "$node" ctr -n k8s.io images tag --force "$from" "$name" >/dev/null </dev/null
}

node_manifest() {
  local images image name edits=""
  images=$(sed -n 's/^ *\(- \)\{0,1\}image: *"\{0,1\}\([^" {][^" {]*\)"\{0,1\} *$/\2/p' "$1" | sort -u) || return 1
  [ -n "$images" ] || { echo "node-images: $1 names no image" >&2; return 1; }
  for image in $images; do
    name=$(node_image "$image") || return 1
    edits="$edits
s#^\\( *\\(- \\)\\{0,1\\}image: *\\)\"\\{0,1\\}${image//./\\.}\"\\{0,1\\} *\$#\\1$name#"
  done
  sed -e "$edits" -e 's/^\( *imagePullPolicy: *\)Always *$/\1IfNotPresent/' "$1"
}
