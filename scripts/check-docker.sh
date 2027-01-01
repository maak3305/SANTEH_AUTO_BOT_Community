#!/bin/sh
# Run from the repository root with a local Docker daemon.
set -eu
image="santeh-community:check-$$"
docker build -t "$image" .
trap 'docker image rm "$image" >/dev/null' EXIT
test "$(docker image inspect --format '{{.Config.User}}' "$image")" = '65534:65534'
run_cli() {
    docker run --rm --read-only --network none --cap-drop ALL "$image" "$@"
}
catalog=$(run_cli)
printf '%s\n' "$catalog" | grep -F 'Found: 3'
comparison=$(run_cli --lang en --command '/compare DEMO-1 DEMO-2')
printf '%s\n' "$comparison" | grep -F 'Flood or water damage reported'
