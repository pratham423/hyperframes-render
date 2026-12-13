#!/usr/bin/env python3
"""Re-time the film from the reference VO cadence to the recorded VO cadence.

The reference (Gemini) beats started at 0.80/8.50/24.30/38.10/48.90 with
generous music-only gaps. The recorded take is ~58 s of speech and needs its
own schedule: 0.40 s lead-in, 0.30 s between beats, whatever tail is left.

Every old time (scene cues, one-shot SFX) is mapped through one piecewise
linear function anchored on the old and new beat starts, so scenes and hits
stay locked to the narration. Captions use real word timings, only the mount
offsets change.

Writes build_scenes.py (SCENES, SFX starts, VO_START, VO_FALLBACK) and
make_captions.py (VO_START). Backs both up to *.retime.bak.
"""
import json
import re
import subprocess
from pathlib import Path

PROJ = Path("/home/pratham/hyperframes-cloud/hyperframes-render/project")
BS = PROJ / "scripts" / "build_scenes.py"
MC = PROJ / "scripts" / "make_captions.py"
TOTAL = 60.0
LEAD = 0.40
GAP = 0.30

OLD = [0.00, 0.80, 8.50, 24.30, 38.10, 48.90, 60.00]


def vo_durs():
    out = []
    for i in range(1, 6):
        p = PROJ / "assets" / "audio" / "vo" / f"vo_beat{i}.wav"
        d = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(p)]).decode().strip())
        out.append(d)
    return out


DURS = vo_durs()


def new_anchors():
    a = [0.0, LEAD]
    for i in range(1, 5):
        a.append(round(a[-1] + DURS[i - 1] + GAP, 3))
    a.append(round(a[-1] + DURS[4], 3))
    return a


NEW = new_anchors()


def f(t):
    if t <= OLD[0]:
        return NEW[0]
    for i in range(len(OLD) - 1):
        if t <= OLD[i + 1]:
            r = (t - OLD[i]) / (OLD[i + 1] - OLD[i])
            return NEW[i] + r * (NEW[i + 1] - NEW[i])
    return NEW[-1]


SCENE_RE = re.compile(
    r'^(\s*\(")(\w+)(",\s*")(\d+)(",\s*)([\d.]+)(,\s*)([\d.]+)(,\s*\(.*)$')
SFX_RE = re.compile(
    r'(audio_clip\(")([^"]+)(",\s*"[^"]+",\s*)([\d.]+)(,\s*)([\d.]+)(,\s*\d+,\s*vol=[\d.]+\))')
VO_RE = re.compile(r'VO_START = \[[0-9., ]+\]')
FB_RE = re.compile(r'VO_FALLBACK = \[[0-9., ]+\]')


def main():
    bs = BS.read_text()
    mc = MC.read_text()
    BS.with_suffix(".py.retime.bak").write_text(bs)
    MC.with_suffix(".py.retime.bak").write_text(mc)

    # ---- SCENES: map cue, rebuild dur so consecutive slots overlap by XF
    lines = bs.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("SCENES = ["))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == "]")
    idxs = [i for i in range(start + 1, end) if SCENE_RE.match(lines[i])]
    old_cues = [float(SCENE_RE.match(lines[i]).group(6)) for i in idxs]
    new_cues = [round(f(c), 2) for c in old_cues]
    XF = 0.55
    for k, i in enumerate(idxs):
        cue = new_cues[k]
        dur = (round(new_cues[k + 1] - new_cues[k] + XF, 2)
               if k + 1 < len(new_cues) else round(TOTAL - new_cues[k], 2))
        m = SCENE_RE.match(lines[i])
        lines[i] = f"{m.group(1)}{m.group(2)}{m.group(3)}{m.group(4)}{m.group(5)}{cue:.2f}{m.group(7)}{dur:.2f}{m.group(9)}"
    print("  scenes")
    for i, c in zip(idxs, new_cues):
        print("   ", lines[i].strip())
    bs = "\n".join(lines)

    # ---- SFX: map start only (never stretch a one-shot), skip the music bed
    def sfx(m):
        name = m.group(2)
        if name == "music":
            return m.group(0)
        s = float(m.group(4))
        return f"{m.group(1)}{name}{m.group(3)}{f(s):.2f}{m.group(5)}{m.group(6)}{m.group(7)}"

    bs = SFX_RE.sub(sfx, bs)

    # ---- VO mounts + fallback lengths
    vo_new = "[" + ", ".join(f"{v:.2f}" for v in NEW[1:6]) + "]"
    fb_new = "[" + ", ".join(f"{d:.2f}" for d in DURS) + "]"
    bs = VO_RE.sub(f"VO_START = {vo_new}", bs)
    bs = FB_RE.sub(f"VO_FALLBACK = {fb_new}", bs)
    mc = VO_RE.sub(f"VO_START = {vo_new}", mc)

    bs = bs.replace(
        "# Timed to the trimmed Gemini VO: beat starts 0 / 8.0 / 23.6 / 37.4 / 48.2.",
        f"# Timed to the trimmed recorded VO: beat starts {vo_new[1:-1]}.")

    BS.write_text(bs)
    MC.write_text(mc)

    print(f"\n  OLD anchors {OLD}")
    print(f"  NEW anchors {NEW}  (tail {TOTAL - NEW[-1]:.2f}s)")
    print(f"  VO_START {vo_new}")
    print(f"  VO_FALLBACK {fb_new}")
    print("\n  music/sfx lines")
    for l in bs.split("\n"):
        if "audio_clip(" in l:
            print("   ", l.strip())
    print("\n  wrote build_scenes.py + make_captions.py (backups .retime.bak)")


if __name__ == "__main__":
    main()
