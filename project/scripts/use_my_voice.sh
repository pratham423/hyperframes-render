#!/usr/bin/env bash
# Swap the narration for your own voice.
#
# 1. Read the five beat lines in assets/voice/LINES.txt (also in
#    audio_request.json) in your own voice, calm and even.
# 2. Save one file per beat in assets/voice/ as beat1..beat5.
#    WAV preferred, but .m4a/.mp3/.flac/.aac/.ogg/.opus/.webm all work — this
#    script converts them. Any sample rate / channels. A phone recording is
#    fine: record somewhere quiet, speak close to the mic, ~15 cm away.
# 3. Run this script. It trims pauses, re-times the captions to your words,
#    rebuilds the scenes, and checks the result.
#
#     bash scripts/use_my_voice.sh
#
# Then render on the cloud (recommended) or locally.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PROJ="$(cd "$HERE/.." && pwd)"
CLI="$HOME/.agents/skills/hyperframes/scripts/plugin-cli.mjs"
WD="${WHISPER_DIR:-/tmp/opencode/whisper}"
WHISPER_BIN="$(command -v whisper || true)"
[ -n "$WHISPER_BIN" ] || WHISPER_BIN="$HOME/.local/bin/whisper"
cd "$PROJ"

mkdir -p assets/voice

# accept any common audio extension; normalise to beatN.wav
for i in 1 2 3 4 5; do
  if [ ! -f "assets/voice/beat$i.wav" ]; then
    found=""
    for ext in m4a mp3 flac aac ogg opus webm wav; do
      if [ -f "assets/voice/beat$i.$ext" ]; then found="assets/voice/beat$i.$ext"; break; fi
    done
    [ -n "$found" ] || { echo "missing assets/voice/beat$i.(wav|m4a|mp3|flac|...)"; exit 1; }
    echo "converting $found -> beat$i.wav"
    ffmpeg -v error -y -i "$found" -ar 48000 -ac 1 "assets/voice/beat$i.wav"
  fi
done

echo "== 1/4  trimming pauses (fit_vo.py) =="
python3 scripts/fit_vo.py

echo
echo "== 2/4  re-transcribing your voice for caption timing =="
mkdir -p "$WD"
for i in 1 2 3 4 5; do
  "$WHISPER_BIN" "assets/audio/vo/vo_beat$i.wav" --model base.en --language en \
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
