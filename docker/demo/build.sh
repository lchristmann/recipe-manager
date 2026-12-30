#!/bin/sh
# Builds the two demo images locally from the committed source of the current branch and (optionally) loads them
# onto the server with `docker save | ssh ... docker load`. Nothing is pushed to any registry.
#
#   docker/demo/build.sh                    # build only
#   docker/demo/build.sh user@server        # build, then transfer
#
# AUTH_JSON (default: ./auth.json) is the Flux Pro licence. It is handed to the build as a BuildKit secret, is
# excluded from the build context (.dockerignore) and therefore never lands in an image layer or on the server.
set -eu

REPO=$(git rev-parse --show-toplevel)
AUTH_JSON=${AUTH_JSON:-$REPO/auth.json}
TAG=${TAG:-local}
SERVER=${1:-}

[ -f "$AUTH_JSON" ] || { echo "Flux Pro licence not found: $AUTH_JSON (set AUTH_JSON=...)" >&2; exit 1; }

# Build from a clean export of HEAD so untracked/ignored local files (.env, vendor, ...) can never leak in
SRC=$(mktemp -d)
trap 'rm -rf "$SRC"' EXIT
git -C "$REPO" archive HEAD | tar -x -C "$SRC"
cd "$SRC"

export DOCKER_BUILDKIT=1
docker build --pull=false \
  -f docker/deployment/php-fpm/Dockerfile \
  --secret id=composer_auth,src="$AUTH_JSON" \
  -t "recipe-manager-demo:$TAG" -t "leanderchristmann/recipe-manager:demo-$TAG" .

# The nginx Dockerfile copies the public assets out of the php-fpm image of the given VERSION (the local tag above)
docker build --pull=false \
  --build-arg VERSION="demo-$TAG" \
  -f docker/deployment/nginx/Dockerfile \
  -t "recipe-manager-demo-nginx:$TAG" .

if [ -n "$SERVER" ]; then
  docker save "recipe-manager-demo:$TAG" "recipe-manager-demo-nginx:$TAG" | ssh "$SERVER" docker load
fi
