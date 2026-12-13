#!/usr/bin/env python3
"""Regenerate the "dead at the desk" plate (panel 02) with a realistic pill
bottle, using Gemini image editing (Nano Banana) instead of the code-drawn
sprite in pill_bottle.py.

Sends the pristine cleaned plate (assets/stills/p02_clean.jpg) to the model and
asks for ONE minimal edit: a real-looking prescription bottle, toppled, with
pills spilled on the desk wood — everything else left byte-for-byte as-is in
spirit (same framing, same figure, same lamp light).

    export GEMINI_API_KEY=...          # or leave it in project/.env
    python3 scripts/gen_pill_gemini.py            # 2 candidates -> assets/stills/_pill/
    python3 scripts/gen_pill_gemini.py --n 3
    python3 scripts/gen_pill_gemini.py --pick 2   # install candidate 2 as p02.jpg

Candidates land in assets/stills/_pill/candN.png and are never auto-installed
unless --pick is given; the current p02.jpg is backed up first.
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
STILLS = PROJ / "assets" / "stills"
CLEAN = STILLS / "p02_clean.jpg"
OUT = STILLS / "p02.jpg"
CAND = STILLS / "_pill"

W, H = 1512, 2688

ENV_FILES = [PROJ / ".env", Path.home() / ".env"]

PROMPT = (
    "Edit this illustration with ONE small addition and change nothing else. "
    "On the clear desk wood in the lower-left of the desk, just left of the "
    "phone, add a realistic orange-and-white prescription pill bottle lying "
    "toppled on its side, its open mouth facing the lower-left, with a small "
    "fan of loose white and amber capsules and round tablets spilled out onto "
    "the wood beside it. The bottle must look physically real: correct tapered "
    "cylinder and cap proportions, a paper pharmacy label with faint small "
    "print on the body, soft contact shadow on the desk, and warm key light "
    "coming from the lamp on the right so it matches the room. Render it in the "
    "exact same painted 2D animation style, palette and lighting as the rest of "
    "the frame — same soft shading, same line weight, no photorealism, no 3D "
    "render look. Do NOT move, resize, redraw or restyle the man, the chair, the "
    "lamp, the mug, the papers, the phone, the window or the rain. Do not add "
    "any text, headline, caption or watermark. Keep the exact same framing and "
    "aspect ratio."
)

MODELS = ["gemini-3-pro-image", "gemini-3.1-flash-image", "gemini-2.5-flash-image"]


def load_key():
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"].strip()
    for f in ENV_FILES:
        if f.exists():
            for line in f.read_text().splitlines():
                line = line.strip()
                if line.startswith("GEMINI_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("GEMINI_API_KEY not found in env or .env")


def generate(key, model, ref_b64, extra=None):
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model}:generateContent?key={key}")
    parts = [{"text": PROMPT}]
    if extra:
        parts.append({"text": extra})
    parts.append({"inline_data": {"mime_type": "image/jpeg", "data": ref_b64}})
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "imageConfig": {"aspectRatio": "9:16"},
        },
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.load(r)
    imgs, txt = [], []
    for cand in data.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            if "inlineData" in p or "inline_data" in p:
                d = p.get("inlineData") or p.get("inline_data")
                imgs.append(base64.b64decode(d["data"]))
            elif "text" in p:
                txt.append(p["text"])
    if not imgs:
        raise RuntimeError("no image returned: " + json.dumps(data)[:600])
    return imgs[0], ("\n".join(txt).strip() or None)


def fit(png_bytes, dest, src_suffix=".png"):
    """Save bytes, then normalise to exactly W×H."""
    raw = dest.with_suffix(".raw" + src_suffix)
    raw.write_bytes(png_bytes)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(raw),
         "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H}",
         str(dest)], check=True)
    raw.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2, help="candidates to generate")
    ap.add_argument("--model", default=MODELS[0])
    ap.add_argument("--pick", type=int, default=0,
                    help="install candidate N (1-based) as p02.jpg")
    ap.add_argument("--install", default=None,
                    help="install an arbitrary image file as p02.jpg (no API call)")
    args = ap.parse_args()

    if args.install:
        src = Path(args.install)
        if not src.exists():
            sys.exit(f"not found: {src}")
        if OUT.exists() and not (STILLS / "p02_codecomposite.jpg").exists():
            (STILLS / "p02_codecomposite.jpg").write_bytes(OUT.read_bytes())
            print("  backed up old composite -> p02_codecomposite.jpg")
        fit(src.read_bytes(), OUT, src.suffix)
        print(f"  installed {src} -> assets/stills/p02.jpg  ({W}x{H})")
        return

    key = load_key()
    ref_b64 = base64.b64encode(CLEAN.read_bytes()).decode()
    CAND.mkdir(parents=True, exist_ok=True)
    print(f"model={args.model}  ref={CLEAN.name}  {len(ref_b64)//1024} KB b64")

    made = []
    for i in range(1, args.n + 1):
        # nudge each candidate slightly so they are genuinely different takes
        extra = None
        if i == 2:
            extra = ("Variation: tip the bottle a little more, a few more pills "
                     "scattered, and let the cap sit loose beside the mouth.")
        elif i >= 3:
            extra = ("Variation: a smaller amber bottle with round tablets only, "
                     "placed a touch closer to the phone.")
        try:
            img, note = generate(key, args.model, ref_b64, extra)
        except Exception as e:
            print(f"  cand{i}: FAILED — {e}")
            continue
        dest = CAND / f"cand{i}.png"
        fit(img, dest)
        made.append(dest)
        print(f"  cand{i}: wrote {dest.relative_to(PROJ)}  ({dest.stat().st_size//1024} KB)"
              + (f"  note={note[:60]!r}" if note else ""))
    if not made:
        sys.exit("no candidates produced")

    if args.pick:
        src = CAND / f"cand{args.pick}.png"
        if not src.exists():
            sys.exit(f"cand{args.pick}.png not found")
        if OUT.exists():
            bak = STILLS / "p02_codecomposite.jpg"
            if not bak.exists():
                bak.write_bytes(OUT.read_bytes())
                print(f"  backed up old composite -> {bak.name}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src),
                        "-q:v", "2", str(OUT)], check=True)
        print(f"  installed {src.name} -> assets/stills/p02.jpg  ({H}px tall)")


if __name__ == "__main__":
    main()
