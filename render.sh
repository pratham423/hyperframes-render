#!/usr/bin/env bash
# Render a HyperFrames project inside a GitHub Codespace (or any Linux box).
#
#   ./render.sh                          # render ./project  -> out/video.mp4
#   ./render.sh project                  # same
#   ./render.sh project -q draft --start 0 --end 5     # 5s preview (fast)
#   QUALITY=delivery RESOLUTION=portrait ./render.sh project
#
# Flags after the project dir are passed straight through to `hyperframes render`.
#
# Cloud machines have no GPU, so we pass --no-browser-gpu (otherwise the GPU
# probe stalls ~180s before falling back to software rendering). Set GPU=1 to
# omit it on a machine that really has one.
set -euo pipefail

DIR="${1:-project}"
shift || true
mkdir -p out

ARGS=(render "$DIR"
  -o out/video.mp4
  --workers auto
  -q "${QUALITY:-looks}"
  --resolution "${RESOLUTION:-portrait}")

[ "${GPU:-0}" = "1" ] || ARGS+=(--no-browser-gpu)

echo "hyperframes ${ARGS[*]} $*"
hyperframes "${ARGS[@]}" "$@"

echo
ls -lh out/video.mp4
echo "Done -> out/video.mp4   (right-click the file in the Explorer and Download)"
