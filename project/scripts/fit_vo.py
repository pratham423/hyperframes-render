#!/usr/bin/env python3
"""Install the Gemini TTS beat VO with its padding trimmed.

Gemini TTS renders each line with long silences between sentences (the first
take totalled 82 s). We keep the performance but cap every inter-sentence pause
to PAUSE seconds and strip the leading/trailing silence, which brings the five
beats to ~54 s so they fit the locked 0:60 runtime with no time-stretch.

Input :  assets/voice/beat1.wav .. beat5.wav   (raw Gemini TTS output)
Output:  assets/audio/vo/vo_beat1.wav .. vo_beat5.wav   (what index.html mounts)

    python3 scripts/fit_vo.py
"""
import subprocess
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
SRC = PROJ / "assets" / "voice"
DST = PROJ / "assets" / "audio" / "vo"
PAUSE = 0.30  # seconds of silence kept between sentences


def dur(path):
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
        ).decode().strip()
    )


def main():
    DST.mkdir(parents=True, exist_ok=True)
    af = (
        "silenceremove=start_periods=1:start_duration=0.08:start_threshold=-40dB:"
        f"stop_periods=-1:stop_duration={PAUSE}:stop_threshold=-35dB:stop_silence={PAUSE - 0.02:.2f}"
    )
    total = 0.0
    for i in range(1, 6):
        src, dst = SRC / f"beat{i}.wav", DST / f"vo_beat{i}.wav"
        if not src.exists():
            raise SystemExit(f"missing {src} — run scripts/make_vo_gemini.sh first")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", "48000", "-ac", "1", str(dst)],
            check=True,
        )
        d = dur(dst)
        total += d
        print(f"  vo_beat{i}.wav  {d:6.2f}s")
    print(f"  TOTAL {total:.2f}s")


if __name__ == "__main__":
    main()
