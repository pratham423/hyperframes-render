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

# Keep render scratch (Chrome profiles, segmented-capture temps) on disk, not in a
# RAM-backed /tmp. GitHub runners give ~7 GB RAM; a long render can otherwise OOM.
# Override by exporting TMPDIR before running this script.
export TMPDIR="${TMPDIR:-$HOME/.cache/hyperframes/tmp}"
mkdir -p "$TMPDIR"

# Resolve the hyperframes CLI. Codespaces installs it globally (`npm i -g hyperframes`)
# so it is on PATH. Locally it may only exist behind the skill launcher — fall back to that.
HF=(hyperframes)
if ! command -v hyperframes >/dev/null 2>&1; then
  LAUNCHER="$HOME/.agents/skills/hyperframes/scripts/plugin-cli.mjs"
  if [ -f "$LAUNCHER" ]; then
    HF=(node "$LAUNCHER")
  else
    echo "error: 'hyperframes' not on PATH and no skill launcher found at $LAUNCHER" >&2
    echo "       install it with: npm i -g hyperframes@latest" >&2
    exit 127
  fi
fi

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
"${HF[@]}" "${ARGS[@]}" "$@"

echo
ls -lh out/video.mp4
echo "Done -> out/video.mp4   (right-click the file in the Explorer and Download)"
