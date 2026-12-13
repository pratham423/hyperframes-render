#!/usr/bin/env bash
# Swap the narration for your own voice.
#
# 1. Read the five beat lines (the exact text is in audio_request.json, the
#    "lines" array, ids beat1..beat5) in your own voice, calm and even.
# 2. Save each take as WAV here:   assets/voice/beat1.wav ... beat5.wav
#    (mono or stereo, any sample rate — the pipeline normalises to 48 kHz mono.
#    A phone recording is fine; record somewhere quiet and speak close to the mic.)
# 3. Run this script. It trims the pauses between sentences, re-times the
#    captions to your words, rebuilds the scenes, and checks the result.
#
#     bash scripts/use_my_voice.sh
#
# Then render:  node ~/.agents/skills/hyperframes/scripts/plugin-cli.mjs render .
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PROJ="$(cd "$HERE/.." && pwd)"
CLI="$HOME/.agents/skills/hyperframes/scripts/plugin-cli.mjs"
WD="${WHISPER_DIR:-/tmp/opencode/whisper}"
cd "$PROJ"

for i in 1 2 3 4 5; do
  [ -f "assets/voice/beat$i.wav" ] || { echo "missing assets/voice/beat$i.wav"; exit 1; }
done

echo "== 1/4  trimming pauses (fit_vo.py) =="
python3 scripts/fit_vo.py

echo
echo "== 2/4  re-transcribing your voice for caption timing =="
mkdir -p "$WD"
for i in 1 2 3 4 5; do
  whisper "assets/audio/vo/vo_beat$i.wav" --model base.en --language en \
    --word_timestamps True --output_format json --output_dir "$WD" \
    --fp16 False --verbose False
done

echo
echo "== 3/4  rebuilding scenes + captions =="
WHISPER_DIR="$WD" python3 scripts/build_scenes.py

echo
echo "== 4/4  checking =="
node "$CLI" check .

cat <<'EOF'

Done. If a beat prints "overruns the next beat", your take for that line is
longer than the reference — say it a little faster, or tell the assistant and
the scene/timing can be re-cut to match.
EOF
