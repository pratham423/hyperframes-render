#!/usr/bin/env python3
"""Emit the scene compositions + index.html for "The Last Trade" (0:60, 9:16).

Scaffold: run once, then the emitted HTML is the source of truth you can edit
in HyperFrames Studio. Re-running overwrites compositions/sceneNN.html and
index.html, so keep creative edits here if you intend to re-run.

    python3 scripts/build_scenes.py
"""
import json
import math
import random
import subprocess
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
COMP = PROJ / "compositions"
XF = 0.55          # crossfade overlap (seconds) between consecutive scenes
TOTAL = 60.0       # locked runtime
W, H = 1080, 1920

# cue = nominal start, dur = slot length (consecutive slots overlap by XF so
# the incoming scene's fade-in lands on top of the outgoing scene).
# Timed to the trimmed recorded VO: beat starts 0.40, 6.90, 21.08, 36.07, 46.57.
SCENES = [
    # id,      panel, cue,    dur,   move(scale0,scale1, x0,x1, y0,y1), glow(color@x,y), rain
    ("s01", "01", 0.00, 2.81, (1.03, 1.11, 0, -12, 0, -6), "#ffb45a@42,62", True),
    ("s02", "02", 2.26, 2.74, (1.06, 1.15, 6, -4, 0, -10), "#7fd4ff@58,58", False),
    ("s03", "03", 4.45, 2.58, (1.05, 1.13, 0, 0, 8, -4), "#7fd4ff@50,45", False),
    ("s04", "04", 6.48, 5.01, (1.05, 1.10, -14, 10, 0, -4), "#9fb6c8@55,40", False),
    ("s05", "05", 10.94, 5.30, (1.04, 1.10, 10, -8, 0, -4), "#ffd9a0@62,55", False),
    ("s06", "06", 15.69, 5.31, (1.05, 1.12, -4, 4, 0, -8), "#ffbf80@45,55", False),
    ("s07", "07", 20.45, 5.20, (1.05, 1.14, 0, 0, 6, -6), "#63ff9b@50,45", False),
    ("s08", "08", 25.10, 5.65, (1.08, 1.20, 0, -6, 6, -4), "#7fe0ff@50,42", False),
    ("s09", "09", 30.20, 5.66, (1.05, 1.12, 0, 0, 4, -4), "#63ff9b@50,48", False),
    ("s10", "10", 35.31, 5.68, (1.06, 1.13, -6, 6, 0, -4), "#ff5a5a@50,50", False),
    ("s11", "11", 40.44, 6.00, (1.05, 1.11, 0, 0, 0, -6), "#6fa8ff@45,45", False),
    ("s12", "12", 45.89, 10.37, (1.06, 1.16, 0, 0, 4, -6), "#ff4444@50,50", False),
    ("s13", "02", 55.71, 4.29, (1.06, 1.13, 4, -2, 0, -6), "#7fd4ff@58,58", False),
]

GRAIN = "assets/grain.png"

# Where each VO beat begins in film time, and its length if the file is missing
# (used only for a fallback). Real lengths are read from the audio files, so
# swapping the narration for another voice needs no edit here.
VO_START = [0.40, 6.90, 21.08, 36.07, 46.57]
VO_FALLBACK = [6.20, 13.88, 14.69, 10.20, 13.01]
VO_DIR = "assets/audio/vo"


def media_dur(rel):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(PROJ / rel)]
        ).decode().strip()
        return float(out)
    except Exception:
        return None


def rgba(hexc, a):
    h = hexc.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{a})"


def flicker(track, sid, base, dur, seed):
    """Finite opacity keyframe chain (seek-safe) for the motivated-light glow."""
    rnd = random.Random(seed)
    n = max(4, int(dur / 0.9) + 4)
    pts = []
    for i in range(n + 1):
        t = dur * i / n
        v = base * (0.72 + 0.28 * (0.5 + 0.5 * math.sin(i * 1.9))) + rnd.uniform(-0.03, 0.03)
        pts.append((round(t, 3), round(max(0.05, min(1.0, v)), 3)))
    js = []
    prev_t, prev = pts[0]
    for i, (t, v) in enumerate(pts[1:], start=1):
        dt = max(round(t - prev_t, 3), 0.01)
        # Only the first fromTo (at position 0) renders immediately; the rest
        # must not, or a seek before the chain runs would pick up their "from"
        # values instead of the resting baseline.
        extra = "" if i == 1 else ", immediateRender:false"
        js.append(
            f'      tl.fromTo("#{sid}-glow", {{opacity:{prev}}}, '
            f'{{opacity:{v}, duration:{dt}, ease:"sine.inOut"{extra}}}, {prev_t});'
        )
        prev_t, prev = t, v
    return "\n".join(js)


def scene_html(sid, panel, cue, dur, move, glow, rain, seed):
    s0, s1, x0, x1, y0, y1 = move
    color, at = glow.split("@")
    gx, gy = at.split(",")
    # First scene is already on screen at t=0 (no fade-from-black); every later
    # scene starts clear and fades in over the crossfade so it lands on top of
    # the outgoing scene.
    stage0 = 1.0 if cue == 0 else 0.0
    fade_js = (
        ""
        if cue == 0
        else f'      tl.fromTo("#{sid}-stage", {{ opacity: 0 }}, '
        f'{{ opacity: 1, duration: {XF}, ease: "power2.out" }}, 0);'
    )
    glow_base = 0.55
    glow_js = flicker(None, sid, glow_base, dur, seed)

    rain_css = ""
    rain_el = ""
    rain_js = ""
    if rain:
        rain_css = f"""
    #{sid}-rain {{
      position: absolute; inset: -20% 0; pointer-events: none; opacity: .5;
      background-image:
        repeating-linear-gradient(104deg, rgba(190,215,255,0) 0 7px, rgba(190,215,255,.18) 7px 8px, rgba(190,215,255,0) 8px 17px),
        repeating-linear-gradient(99deg, rgba(210,230,255,0) 0 11px, rgba(210,230,255,.12) 11px 12px, rgba(210,230,255,0) 12px 27px);
      background-size: 220px 900px, 320px 1300px;
    }}"""
        rain_el = f'\n      <div id="{sid}-rain"></div>'
        rain_js = (
            f'\n      tl.fromTo("#{sid}-rain", {{backgroundPositionY:0}}, '
            f'{{backgroundPositionY:-1600, duration:{dur}, ease:"none"}}, 0);'
        )

    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    #{sid}-stage {{ position: absolute; inset: 0; opacity: {stage0}; }}
    #{sid}-frame {{ position: absolute; inset: 0; overflow: hidden; }}
    #{sid}-plate {{
      position: absolute; left: 0; top: 0; width: 100%; height: 100%;
      object-fit: cover; will-change: transform;
    }}
    #{sid}-glow {{
      position: absolute; inset: 0; pointer-events: none; opacity: 0; mix-blend-mode: screen;
      background: radial-gradient(58% 42% at {gx}% {gy}%, {rgba(color,0.55)} 0%,
        {rgba(color,0.20)} 34%, {rgba(color,0.0)} 72%);
    }}
    #{sid}-grain {{
      position: absolute; inset: 0; pointer-events: none; opacity: .38; mix-blend-mode: overlay;
      background-image: url("../{GRAIN}"); background-repeat: repeat; background-size: 512px 512px;
    }}
    #{sid}-vig {{
      position: absolute; inset: 0; pointer-events: none;
      background: radial-gradient(120% 88% at 50% 44%, rgba(0,0,0,0) 36%,
        rgba(0,0,0,.30) 72%, rgba(0,0,0,.62) 100%);
    }}{rain_css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
    <div id="{sid}-stage">
      <div id="{sid}-frame">
        <img id="{sid}-plate" src="../assets/stills/p{panel}.jpg" alt="" data-layout-allow-overflow>
      </div>{rain_el}
      <div id="{sid}-glow"></div>
      <div id="{sid}-grain"></div>
      <div id="{sid}-vig"></div>
    </div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#{sid}-plate", {{ scale: {s0}, x: {x0}, y: {y0} }},
        {{ scale: {s1}, x: {x1}, y: {y1}, duration: {dur}, ease: "sine.inOut" }}, 0);
{fade_js}{rain_js}
{glow_js}
      window.__timelines["{sid}"] = tl;
    }})();
  </script>
</template>
"""


def audio_clip(cid, src, start, dur, lane, vol=1.0, fade_in=0, fade_out=0):
    attrs = [
        f'id="{cid}"',
        'class="clip"',
        f'data-start="{start}"',
        f'data-duration="{dur}"',
        f'data-track-index="{lane}"',
        f'data-volume="{vol}"',
    ]
    if fade_in:
        attrs.append(f'data-fade-in="{fade_in}"')
    if fade_out:
        attrs.append(f'data-fade-out="{fade_out}"')
    return f'    <audio {" ".join(attrs)} src="{src}"></audio>'


def index_html():
    hosts = []
    for sid, panel, cue, dur, move, glow, rain in SCENES:
        hosts.append(
            f'    <div id="{sid}" data-composition-id="{sid}" '
            f'data-composition-src="compositions/{sid}.html" '
            f'data-start="{cue}" data-duration="{dur}" '
            f'data-width="{W}" data-height="{H}" data-track-index="1"></div>'
        )

    # Caption layer: one overlay composition spanning the whole film, stacked
    # above every scene (track-index 2 > 1). Generated by make_captions.py.
    hosts.append(
        f'    <div id="captions" data-composition-id="captions" '
        f'data-track-kind="captions" '
        f'data-composition-src="compositions/captions.html" '
        f'data-start="0" data-duration="{TOTAL}" '
        f'data-width="{W}" data-height="{H}" data-track-index="2"></div>'
    )

    vo_lines = []
    for i in range(5):
        src = f"{VO_DIR}/vo_beat{i + 1}.wav"
        d = media_dur(src)
        if d is None:
            d = VO_FALLBACK[i]
            print(f"    (! {src} missing — using fallback length {d}s)")
        vo_lines.append(audio_clip(f"vo{i + 1}", src, VO_START[i], round(d, 3), 30, vol=1.0))

    audio = vo_lines + [
        audio_clip("music", "assets/audio/music.mp3", 0, 60, 26, vol=0.5, fade_in=2.5, fade_out=4),
        audio_clip("sfx-rain", "assets/audio/rain.wav", 0, 9, 22, vol=0.35, fade_in=1, fade_out=2),
        audio_clip("sfx-t1", "assets/audio/tick.wav", 22.06, 0.06, 24, vol=0.35),
        audio_clip("sfx-t2", "assets/audio/tick2.wav", 24.01, 0.06, 24, vol=0.35),
        audio_clip("sfx-t3", "assets/audio/tick.wav", 25.97, 0.06, 24, vol=0.4),
        audio_clip("sfx-t4", "assets/audio/tick2.wav", 27.92, 0.06, 24, vol=0.4),
        audio_clip("sfx-t5", "assets/audio/tick.wav", 29.88, 0.06, 24, vol=0.45),
        audio_clip("sfx-t6", "assets/audio/tick2.wav", 31.83, 0.06, 24, vol=0.45),
        audio_clip("sfx-buzz1", "assets/audio/buzz.wav", 37.43, 1.3, 24, vol=0.5),
        audio_clip("sfx-buzz2", "assets/audio/buzz.wav", 39.86, 1.3, 24, vol=0.5),
        audio_clip("sfx-sting", "assets/audio/sting.wav", 53.49, 1.8, 24, vol=0.7),
        audio_clip("sfx-thud", "assets/audio/thud.wav", 55.71, 1.0, 24, vol=0.8),
    ]

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width={W}, height={H}">
  <title>The Last Trade</title>
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: #04060a; }}
  </style>
</head>
<body>
  <div
    id="root"
    data-composition-id="main"
    data-width="{W}"
    data-height="{H}"
    data-start="0"
    data-duration="{TOTAL}"
    style="position: relative; width: {W}px; height: {H}px; overflow: hidden; background: #04060a"
  >
{chr(10).join(hosts)}

{chr(10).join(audio)}
  </div>

  <script>
    window.__timelines = window.__timelines || {{}};
    window.__timelines["main"] = gsap.timeline({{ paused: true }});
  </script>
</body>
</html>
"""


def main():
    COMP.mkdir(exist_ok=True)
    for i, (sid, panel, cue, dur, move, glow, rain) in enumerate(SCENES):
        (COMP / f"{sid}.html").write_text(scene_html(sid, panel, cue, dur, move, glow, rain, 1000 + i))
        print(f"  wrote compositions/{sid}.html  (cue {cue}s + {dur}s)")
    import make_captions
    make_captions.main()
    (PROJ / "index.html").write_text(index_html())
    print("  wrote index.html")

    # VO fit: does each beat end before its scene slot / the next beat begins?
    print("  VO fit:")
    for i in range(5):
        d = media_dur(f"{VO_DIR}/vo_beat{i + 1}.wav") or VO_FALLBACK[i]
        end = VO_START[i] + d
        nxt = VO_START[i + 1] if i + 1 < 5 else TOTAL
        flag = "" if end < nxt - 0.15 else "  <-- overruns the next beat"
        print(f"    beat{i + 1}  {VO_START[i]:5.2f} + {d:5.2f} = {end:5.2f}s  (next {nxt:5.2f}){flag}")


if __name__ == "__main__":
    main()
