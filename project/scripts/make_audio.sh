#!/usr/bin/env bash
# Free, deterministic audio for "The Last Trade". No samples, no downloads:
# dark-ambient bed + SFX built from ffmpeg's own signal generators.
set -euo pipefail
A="$(cd "$(dirname "$0")/.." && pwd)/assets/audio"
cd "$A"

# ---- music bed: dark ambient drone (~62s) ----
ffmpeg -y -v error \
 -f lavfi -i "sine=frequency=55:duration=62" \
 -f lavfi -i "sine=frequency=82.41:duration=62" \
 -f lavfi -i "sine=frequency=110:duration=62" \
 -f lavfi -i "anoisesrc=color=pink:duration=62:amplitude=1" \
 -filter_complex "\
[0]volume=0.55[a];[1]volume=0.30[b];[2]volume=0.20[c];\
[3]lowpass=f=700,highpass=f=120,volume=0.05[d];\
[a][b][c][d]amix=inputs=4:normalize=0[mix];\
[mix]tremolo=f=0.12:d=0.30,aecho=0.8:0.6:280|560:0.30|0.20,\
afade=t=in:st=0:d=2,afade=t=out:st=59:d=3,loudnorm=I=-16.5:TP=-2:LRA=9[out]" \
 -map "[out]" -c:a libmp3lame -q:a 4 music.mp3

# ---- SFX ----
# notification tick (short, bright, fast decay)
ffmpeg -y -v error -f lavfi -i "sine=frequency=1600:duration=0.06" \
 -af "afade=t=out:st=0.01:d=0.05,volume=0.6" -c:a pcm_s16le tick.wav
# second tick variant (slightly lower, for the rising count)
ffmpeg -y -v error -f lavfi -i "sine=frequency=1250:duration=0.06" \
 -af "afade=t=out:st=0.01:d=0.05,volume=0.5" -c:a pcm_s16le tick2.wav
# phone buzz (vibration)
ffmpeg -y -v error -f lavfi -i "sine=frequency=92:duration=1.3" \
 -af "tremolo=f=19:d=0.9,highpass=f=60,volume=0.5,afade=t=in:st=0:d=0.15,afade=t=out:st=1.05:d=0.25" \
 -c:a pcm_s16le buzz.wav
# low sting (on "the line went red")
ffmpeg -y -v error \
 -f lavfi -i "sine=frequency=58:duration=1.8" \
 -f lavfi -i "anoisesrc=color=brown:duration=1.8:amplitude=1" \
 -filter_complex "[0]volume=0.9[a];[1]lowpass=f=400,volume=0.5[b];\
[a][b]amix=inputs=2:normalize=0,afade=t=in:st=0:d=0.02,afade=t=out:st=0.6:d=1.2,volume=0.9[out]" \
 -map "[out]" -c:a pcm_s16le sting.wav
# soft impact (on the hard cut back to the body)
ffmpeg -y -v error -f lavfi -i "sine=frequency=70:duration=1.0" \
 -af "afade=t=in:st=0:d=0.01,afade=t=out:st=0.1:d=0.85,volume=0.7" -c:a pcm_s16le thud.wav
# room rain (soft, for the opening)
ffmpeg -y -v error -f lavfi -i "anoisesrc=color=pink:duration=9:amplitude=1" \
 -af "highpass=f=500,lowpass=f=6000,volume=0.22,afade=t=in:st=0:d=1,afade=t=out:st=7.5:d=1.5" \
 -c:a pcm_s16le rain.wav

echo "--- audio assets ---"
for f in music.mp3 tick.wav tick2.wav buzz.wav sting.wav thud.wav rain.wav; do
  printf '%-10s %s\n' "$f" "$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$f")s"
done
