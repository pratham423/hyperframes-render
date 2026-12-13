#!/usr/bin/env python3
"""Build the kinetic caption layer for "The Last Trade".

Reads the word-level timings that scripts/make_vo_gemini.sh + whisper produced
(tmp/whisper/vo_beatN.json, path via WHISPER_DIR), aligns them to the known
script, groups words into short cues, and emits compositions/captions.html —
a transparent overlay mounted above the scenes in index.html.

Style (see captions-overlay doctrine): a verbatim lower-third *rail* — one word
at a time, each word rising/blurring in on its spoken beat, the active word lit
in that beat's accent colour, a hairline rule wiping under the phrase. No
burned-in band: it is an overlay layer, the film stays full-bleed.

    python3 scripts/make_captions.py
"""
import difflib
import json
import os
import re
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
COMP = PROJ / "compositions"
WHISPER = Path(os.environ.get("WHISPER_DIR", "/tmp/opencode/whisper"))

VO_START = [0.40, 6.90, 21.08, 36.07, 46.57]          # beat mount times (index.html)
ACCENT = ["#ffb45a", "#ffd9a0", "#63ff9b", "#7fe0ff", "#ff5a5a"]
BASE = "#ece6d8"
MAX_WORDS = 4                                          # words per cue before a forced break
BREAK_AFTER = set(".!?;")
GAP_BREAK = 0.34                                       # a pause this long starts a new cue


def norm(w):
    w = w.lower().replace("’", "'")
    w = re.sub(r"[^a-z0-9']", "", w)
    w = {"cant": "can", "doesnt": "does", "wont": "will"}.get(w, w)
    return w


def load_script():
    req = json.loads((PROJ / "audio_request.json").read_text())
    return [ln["text"] for ln in req["lines"]]


def whisper_words(beat):
    d = json.loads((WHISPER / f"vo_beat{beat}.json").read_text())
    out = []
    for seg in d.get("segments", []):
        for w in seg.get("words", []):
            t = w["word"].strip()
            if t:
                out.append((t, float(w["start"]), float(w["end"])))
    return out


def align(script_words, ww):
    """Map each script word to (start,end) using whisper timings."""
    a = [norm(w) for w in script_words]
    b = [norm(w[0]) for w in ww]
    times = [None] * len(a)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (ww[j1 + k][1], ww[j1 + k][2])
    # interpolate any unmatched words across their matched neighbours
    idx = [i for i, t in enumerate(times) if t]
    for i, t in enumerate(times):
        if t:
            continue
        prev = max((p for p in idx if p < i), default=None)
        nxt = min((p for p in idx if p > i), default=None)
        if prev is not None and nxt is not None:
            lo, hi = times[prev][1], times[nxt][0]
            run = [k for k in range(prev + 1, nxt)]
            frac = run.index(i) + 1
            span = max(hi - lo, 0.05) / (len(run) + 1)
            times[i] = (lo + span * frac, lo + span * (frac + 1))
        elif nxt is not None:
            s = max(0.0, times[nxt][0] - 0.22 * (nxt - i))
            times[i] = (s, s + 0.2)
        else:
            e = (times[prev][1] if prev is not None else 0.0)
            times[i] = (e + 0.05 * (i - (prev or 0)), e + 0.2)
    return times


def cues(script_words, times):
    """Group adjacent words into short display cues."""
    out, cur = [], []
    for i, w in enumerate(script_words):
        cur.append((w, times[i][0], times[i][1]))
        hard = w[-1:] in BREAK_AFTER
        gap = (times[i + 1][0] - times[i][1]) if i + 1 < len(script_words) else 9
        if hard or len(cur) >= MAX_WORDS or gap > GAP_BREAK:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


CSS = """<template>
  <style>
    @font-face { font-family:"Barlow SC"; font-weight:700; font-style:normal;
      src:url("../assets/fonts/BarlowSemiCondensed-Bold.ttf") format("truetype"); }
    @font-face { font-family:"Barlow SC"; font-weight:500; font-style:normal;
      src:url("../assets/fonts/BarlowSemiCondensed-Medium.ttf") format("truetype"); }
    #root { position:absolute; inset:0; overflow:visible; pointer-events:none; }
    #cap-scrim {
      position:absolute; left:90px; right:90px; bottom:520px; height:470px; pointer-events:none;
      background: radial-gradient(50% 50% at 50% 52%, rgba(3,5,9,.50) 0%,
        rgba(3,5,9,.26) 46%, rgba(3,5,9,0) 76%);
    }
    #cap-wrap {
      position:absolute; left:88px; right:88px; bottom:672px; height:0; overflow:visible;
    }
    #caption-stage { position:absolute; left:0; right:0; bottom:0; }
    .cap {
      position:absolute; left:0; right:0; bottom:0; text-align:center; overflow:visible;
      font-family:"Barlow SC", "DejaVu Sans", sans-serif; font-weight:700;
      text-transform:uppercase; letter-spacing:.052em; line-height:1.04;
      font-size:64px; color:#ece6d8;
      text-shadow:0 3px 14px rgba(0,0,0,.82), 0 1px 2px rgba(0,0,0,.9);
    }
    .cap .w { display:inline-block; opacity:0; padding:0 .012em; }
    .cap .rule {
      display:block; width:112px; height:3px; margin:22px auto 0;
      transform:scaleX(0); transform-origin:50% 50%;
      background:linear-gradient(90deg, rgba(255,255,255,0), #ffffff, rgba(255,255,255,0));
      filter:drop-shadow(0 0 6px rgba(0,0,0,.8));
    }
    .cap.big { font-size:100px; letter-spacing:.02em; }
  </style>
  <div id="root" data-composition-id="captions" data-width="@@W@@" data-height="@@H@@">
    <div id="cap-scrim"></div>
    <div id="cap-wrap">
      <!-- Deliberate full-bleed overlay: the caption rail is sized for the frame,
           not TikTok's right action rail (this cut is a YouTube Short). -->
      <div id="caption-stage" data-layout-allow-safe-zone></div>
    </div>
  </div>
  <script>
    (function () {
      var BASE = "#ece6d8";
      var GROUPS = @@GROUPS@@;
      var stage = document.getElementById("caption-stage");
      GROUPS.forEach(function (g, gi) {
        var d = document.createElement("div");
        d.className = "cap" + (g.big ? " big" : "");
        d.id = "capc" + gi;
        g.words.forEach(function (w, j) {
          var s = document.createElement("span");
          s.className = "w"; s.id = d.id + "-w" + j; s.textContent = w.w;
          d.appendChild(s);
          if (j < g.words.length - 1) d.appendChild(document.createTextNode(" "));
        });
        var r = document.createElement("span");
        r.className = "rule"; r.id = d.id + "-r";
        d.appendChild(r);
        stage.appendChild(d);
      });
      var tl = gsap.timeline({ paused: true });
      GROUPS.forEach(function (g, gi) {
        var id = "#capc" + gi;
        tl.fromTo(id + "-r", { scaleX: 0 },
          { scaleX: 1, duration: 0.4, ease: "power3.out" }, g.start);
        g.words.forEach(function (w, j) {
          tl.fromTo(id + "-w" + j, { opacity: 0, y: 18, filter: "blur(9px)" },
            { opacity: 1, y: 0, filter: "blur(0px)", duration: 0.26, ease: "power3.out" }, w.t);
          tl.set(id + "-w" + j, { color: g.acc }, w.t);
          tl.set(id + "-w" + j, { color: BASE },
            j + 1 < g.words.length ? g.words[j + 1].t : w.e + 0.5);
        });
        tl.to(id, { opacity: 0, duration: 0.12, ease: "power2.in" }, g.exit);
        tl.set(id, { opacity: 0, visibility: "hidden" }, g.exit + 0.12);
      });
      window.__timelines["captions"] = tl;
    })();
  </script>
</template>
"""


def main():
    script = load_script()
    all_cues = []
    for b, text in enumerate(script):
        words = text.split()
        times = align(words, whisper_words(b + 1))
        abs_times = [(VO_START[b] + s, VO_START[b] + e) for s, e in times]
        for c in cues(words, abs_times):
            all_cues.append((ACCENT[b], c))

    W, H = 1080, 1920
    LAST_EXIT = 59.86                      # last caption fully gone before 60.0
    starts = [c[1][0][1] for c in all_cues]
    groups = []
    for k, (acc, cue) in enumerate(all_cues):
        peak = cue[-1][0].lower().strip(".!?,;") in ("zero", "here") and len(cue) <= 2
        # Clear this line before the next one appears so only one is ever on
        # screen (stacked/overlapping text fails the layout check and looks wrong).
        last_end = cue[-1][2]
        hold = 0.55 if peak else 0.30
        exit_at = min(last_end + hold, LAST_EXIT)
        if k + 1 < len(starts):
            exit_at = min(exit_at, starts[k + 1] - 0.16)
        exit_at = max(exit_at, cue[0][1] + 0.30)
        groups.append({
            "acc": acc, "big": peak, "start": round(cue[0][1], 3),
            "exit": round(exit_at, 3),
            "words": [{"w": w, "t": round(ws, 3), "e": round(we, 3)}
                      for (w, ws, we) in cue],
        })

    html = (CSS.replace("@@W@@", str(W)).replace("@@H@@", str(H))
               .replace("@@GROUPS@@", json.dumps(groups, ensure_ascii=False)))
    COMP.mkdir(exist_ok=True)
    (COMP / "captions.html").write_text(html)
    print(f"  wrote compositions/captions.html  ({len(all_cues)} cues)")
    for acc, cue in all_cues[:6] + all_cues[-3:]:
        print(f"    {cue[0][1]:6.2f}s  {acc}  {' '.join(w for w,_,_ in cue)}")


if __name__ == "__main__":
    main()
