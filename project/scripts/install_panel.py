#!/usr/bin/env python3
"""Upscale a freshly generated storyboard panel to 1512x2688, remove the Gemini
sparkle watermark, and write it to a destination (default assets/stills/p02.jpg).

The sparkle is a small, dim, translucent 4-point star stamped near the bottom
right, and on this frame it sits right on the desk's front edge. A blind inpaint
blurs that edge, so instead we:

  1. Poisson-clone (seamlessClone) a clean patch from the left, shifted to follow
     the desk-edge slope, to build a "no-star" candidate; then
  2. blend only the star region (feathered) back into the ORIGINAL, so every
     pixel outside the star is the untouched original and the seam sits inside
     clean wood.

Keeps the previous destination as p02_codecomposite.jpg when dst is p02.jpg.

    python3 scripts/install_panel.py --in "/path/panel_13.png" --out assets/stills/p02.jpg
"""
import argparse
import shutil
from pathlib import Path

import cv2
import numpy as np

PROJ = Path(__file__).resolve().parents[1]
STILLS = PROJ / "assets" / "stills"
W, H = 1512, 2688

# Star sits near here (measured on panel_13 at 1512x2688).
CX, CY = 1265, 2445
PATCH = 220          # seamlessClone patch size
DX, DY = 290, 75     # sample offset to the left / upward along the edge slope


def star_mask(base):
    hsv = cv2.cvtColor(base, cv2.COLOR_BGR2HSV)
    s, v = hsv[:, :, 1], hsv[:, :, 2]
    m = np.zeros(v.shape, np.uint8)
    box = np.zeros(v.shape, bool)
    box[CY - 65:CY + 70, CX - 65:CX + 85] = True
    m[box & (s < 60) & (v > 48)] = 255
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", dest="dst", default=str(STILLS / "p02.jpg"))
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    base = cv2.imread(str(src), cv2.IMREAD_COLOR)
    if base is None:
        raise SystemExit(f"cannot read {src}")
    if (base.shape[1], base.shape[0]) != (W, H):
        base = cv2.resize(base, (W, H), interpolation=cv2.INTER_LANCZOS4)
        print(f"  upscaled {src.name} -> {W}x{H}")

    # 1) clean candidate via Poisson clone of a left patch
    h = PATCH // 2
    t0y, t1y, t0x, t1x = CY - h, CY + h, CX - h, CX + h
    patch = base[t0y - DY:t1y - DY, t0x - DX:t1x - DX].copy()
    pmask = np.full((PATCH, PATCH), 255, np.uint8)
    pmask[:10, :] = pmask[-10:, :] = pmask[:, :10] = pmask[:, -10:] = 0
    fixed = cv2.seamlessClone(patch, base.copy(), pmask, (CX, CY), cv2.NORMAL_CLONE)

    # 2) feather only the star back into the original
    m = star_mask(base)
    core = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    a = cv2.GaussianBlur(m, (0, 0), 12).astype(np.float32)
    a = np.maximum(a, core.astype(np.float32)) / 255.0
    a3 = cv2.merge([a] * 3)
    out = (fixed.astype(np.float32) * a3 + base.astype(np.float32) * (1 - a3)).astype(np.uint8)

    if dst.exists() and dst.name == "p02.jpg" and not (STILLS / "p02_codecomposite.jpg").exists():
        shutil.copy2(dst, STILLS / "p02_codecomposite.jpg")
        print("  backed up old p02.jpg -> p02_codecomposite.jpg")

    dst.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dst), out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f"  de-watermarked ~{int(m.sum()/255)} px -> {dst} ({W}x{H})")


if __name__ == "__main__":
    main()
