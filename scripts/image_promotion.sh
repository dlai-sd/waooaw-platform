#!/usr/bin/env bash
# Build once, promote by digest: the validated candidate image of a pull request is the image that is published on merge.
#
#   scripts/image_promotion.sh key                          the content key of the tree being built (git tree of HEAD)
#   scripts/image_promotion.sh resolve REPO NAME KEY        print the digest of REPO/NAME:cand-KEY, or nothing when there is none
#   scripts/image_promotion.sh promote REPO NAME DIGEST TAG point REPO/NAME:TAG at DIGEST without building (a registry-side copy, same digest)
#
# Why: the pull-request job built and validated an image that was thrown away, and the merge job built the same service again from a cold cache
# (a cache written on a pull-request branch is not readable from main). The pull request now publishes the validated image as cand-<tree>; the merge
# job looks it up by the tree it checked out and promotes that digest. A squash merge of an up-to-date branch has the tree the pull-request merge
# ref had, so the digest is identical and the image that was scanned and smoke-tested is the image that ships. When the tree differs (main moved),
# nothing resolves and the merge job builds exactly as before: this script can only skip a build, never substitute a different image.
#
# Nothing here signs anything: the merge job still attests the digest it publishes (actions/attest-build-provenance), bound to the merge commit.
set -euo pipefail

command="${1:-}"

case "$command" in
  key)
    git rev-parse 'HEAD^{tree}'
    ;;
  resolve)
    repo="${2:?repository prefix}"; name="${3:?image name}"; key="${4:?content key}"
    ref="$repo/$name:cand-$key"
    # `imagetools inspect` exits non-zero when the tag does not exist; that is the normal "nothing to promote" answer
    if digest="$(docker buildx imagetools inspect "$ref" --format '{{ .Manifest.Digest }}' 2>/dev/null)" && [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
      printf '%s\n' "$digest"
    fi
    ;;
  promote)
    repo="${2:?repository prefix}"; name="${3:?image name}"; digest="${4:?digest}"; tag="${5:?target tag}"
    [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "not a digest: $digest" >&2; exit 2; }
    docker buildx imagetools create --tag "$repo/$name:$tag" "$repo/$name@$digest"
    after="$(docker buildx imagetools inspect "$repo/$name:$tag" --format '{{ .Manifest.Digest }}')"
    [ "$after" = "$digest" ] || { echo "promotion changed the digest: $digest -> $after" >&2; exit 1; }
    ;;
  *)
    echo "usage: image_promotion.sh key | resolve REPO NAME KEY | promote REPO NAME DIGEST TAG" >&2
    exit 2
    ;;
esac
