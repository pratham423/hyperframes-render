#!/usr/bin/env bash
# Generate "The Last Trade" VO with local Kokoro (free, offline, no key).
#   VOICE=am_michael SPEED=0.95 ./make_vo_kokoro.sh
set -euo pipefail
PROJ="$(cd "$(dirname "$0")/.." && pwd)"
CLI="$HOME/.agents/skills/hyperframes/scripts/plugin-cli.mjs"
export HYPERFRAMES_PYTHON="${HYPERFRAMES_PYTHON:-$HOME/.venvs/hf-tts/bin/python}"
VOICE="${VOICE:-am_michael}"
SPEED="${SPEED:-0.95}"
OUT="$PROJ/assets/audio/vo"
mkdir -p "$OUT"
cd "$PROJ"

declare -A T
T[1]="This is where they found me. The app says zero. Let me tell you how I got here."
T[2]="I had a job, a wife, a kid. Then I lost the job, and they kept the house running without me. They worked; I sat there. A man who can't provide, I believed, is a man nobody respects."
T[3]="So I found another way to earn. A guy from my old job had made his in a week. The first trade worked, two hundred became six while I slept. I went bigger. When I lost, I borrowed to cover it."
T[4]="The wins got smaller. The loans got bigger. Lenders started calling. I watched the screen at three in the morning like it owed me my name back."
T[5]="They wanted it all back by Friday. So I put everything into one last trade. For a minute I was up. Then the line went red. And then I was here. Zero."

total=0
for i in 1 2 3 4 5; do
  node "$CLI" tts "${T[$i]}" -o "$OUT/vo_beat${i}.wav" --voice "$VOICE" --speed "$SPEED" >/dev/null 2>&1
  d=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$OUT/vo_beat${i}.wav")
  printf 'beat %s : %6.2fs\n' "$i" "$d"
  total=$(python3 -c "print($total+$d)")
done
echo "-----"
printf 'voice=%s speed=%s\n' "$VOICE" "$SPEED"
printf 'VO total : %6.2fs\n' "$total"
