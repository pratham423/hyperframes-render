#!/usr/bin/env bash
# Generate "The Last Trade" VO with Gemini TTS via the HyperFrames media-use engine.
#   Needs GEMINI_API_KEY in project/.env or the environment.
#   VOICE=Charon ./make_vo_gemini.sh
set -euo pipefail
PROJ="$(cd "$(dirname "$0")/.." && pwd)"
CLI_ENTRY="$HOME/.npm/_npx/110f701c48e68d66/node_modules/hyperframes/bin/hyperframes.mjs"
[ -f "$CLI_ENTRY" ] || CLI_ENTRY="$(find "$HOME/.npm/_npx" -path '*hyperframes/bin/hyperframes.mjs' 2>/dev/null | head -1)"
export HYPERFRAMES_CLI_ENTRY="$CLI_ENTRY"
export HYPERFRAMES_PYTHON="${HYPERFRAMES_PYTHON:-$HOME/.venvs/hf-tts/bin/python}"

REQ="$PROJ/audio_request.json"
if [ -n "${VOICE:-}" ]; then
  python3 - "$REQ" "$VOICE" <<'PY'
import json,sys
p,v=sys.argv[1],sys.argv[2]
d=json.load(open(p)); d["voice"]=v
json.dump(d,open(p,"w"),indent=2)
print("voice ->",v)
PY
fi

node /home/pratham/.agents/skills/media-use/audio/scripts/audio.mjs \
  --request "$REQ" --hyperframes "$PROJ" --out "$PROJ/audio_meta.json" --only tts

echo
echo "--- voices ---"
python3 - "$PROJ/audio_meta.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
tot=0
for v in d.get("voices",[]):
    print(f'  {v["path"]:32} {v.get("duration_s",0):6.2f}s')
    tot+=v.get("duration_s",0)
print(f'  TOTAL {tot:6.2f}s   provider={d.get("tts_provider")}')
PY
