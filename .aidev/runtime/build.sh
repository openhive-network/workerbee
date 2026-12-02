#!/usr/bin/env bash
# Build the test runtime image of .aidev/runtime/Dockerfile locally, the way AIDEV
# builds it on the followed base of .aidev/project.yaml (`environment.base`), and
# print its tag, for running a suite by hand (see .aidev/README.md). AIDEV builds and
# rebuilds the runtime itself; nothing this script builds is pinned or pushed.
#
#   .aidev/runtime/build.sh [<tag>]   # default tag: workerbee-aidev-runtime:local
#
# Needs the npm-common-config submodule checked out at the commit HEAD records
# (git submodule update --init npm-common-config).
set -euo pipefail

cd "$(dirname "$0")/../.."

TAG="${1:-workerbee-aidev-runtime:local}"

base="$(sed -n 's/^ *base: *{ *image: *"\([^"]*\)".*/\1/p' .aidev/project.yaml)"
if [ -z "$base" ]; then
    echo "no environment.base image in .aidev/project.yaml" >&2
    exit 1
fi

want="$(git ls-tree HEAD npm-common-config | awk '{print $3}')"
have="$(git -C npm-common-config rev-parse HEAD 2>/dev/null || true)"
if [ "$have" != "$want" ]; then
    echo "npm-common-config is at '${have:-not checked out}', HEAD records $want:" \
         "git submodule update --init npm-common-config" >&2
    exit 1
fi

docker build --pull --build-arg BASE_IMAGE="$base" -f .aidev/runtime/Dockerfile -t "$TAG" . >&2
echo "$TAG"
