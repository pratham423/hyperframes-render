#!/usr/bin/env python3
"""Remove the Gemini sparkle watermark from the working plates.

The watermark is a 4-point star stamped at a fixed spot on every panel
(~108 px, near 1272,2451 at 1512x2688). We build one precise mask from a
dark panel, then OpenCV-inpaint it out of all of them, finishing with a
feathered smoothing so no interpolation streak survives.

Raw (pre-clean) plates are copied to assets/stills/_raw/ once.

    python3 scripts/clean_plates.py
"""
import shutil
from pathlib import Path

import cv2
import numpy as np

PROJ = Path(__file__).resolve().parents[1]
STILLS = PROJ / "assets" / "stills"
RAW = STILLS / "_raw"
BOX = (1140, 2330, 1420, 2580)  # x0, y0, x1, y1 around the stamp
PANELS = [f"p{i:02d}.jpg" for i in range(1, 13)]


def build_mask(gray, box):
    x0, y0, x1, y1 = box
    roi = gray[y0:y1, x0:x1]
    bg = float(np.median(np.concatenate([roi[0, :], roi[-1, :], roi[:, 0], roi[:, -1]])))
    th = max(bg + 22, 55)
    m = (roi > th).astype(np.uint8) * 255
    n, lab, stats, cent = cv2.connectedComponentsWithStats(m, 8)
    cx, cy = 1272 - x0, 2451 - y0
    best = None
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA]
        if area <= 60:
            continue
        d2 = (cent[i][0] - cx) ** 2 + (cent[i][1] - cy) ** 2
        score = area - d2 * 0.05
        if best is None or score > best[0]:
            best = (score, i)
    if best is None:
        raise RuntimeError("sparkle blob not found")
    mask = (lab == best[1]).astype(np.uint8) * 255
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    full = np.zeros(gray.shape, np.uint8)
    full[y0:y1, x0:x1] = mask
    return full


def clean(path, mask):
    im = cv2.imread(str(path))
    if im is None:
        raise RuntimeError(f"cannot read {path}")
    h, w = im.shape[:2]
    if (h, w) != mask.shape:
        raise RuntimeError(f"size mismatch {path}: {(h, w)} vs {mask.shape}")
    te = cv2.inpaint(im, mask, 7, cv2.INPAINT_TELEA)
    soft = cv2.GaussianBlur(te, (0, 0), 4)
    fm = cv2.GaussianBlur(mask, (0, 0), 7).astype(np.float32) / 255.0
    fm = cv2.merge([fm] * 3)
    out = (te.astype(np.float32) * (1 - fm) + soft.astype(np.float32) * fm).astype(np.uint8)
    cv2.imwrite(str(path), out, [cv2.IMWRITE_JPEG_QUALITY, 95])


def main():
    RAW.mkdir(exist_ok=True)
    first = STILLS / PANELS[0]
    mask = build_mask(cv2.cvtColor(cv2.imread(str(first)), cv2.COLOR_BGR2GRAY), BOX)
    print(f"mask: {int(mask.sum() / 255)} px")
    for name in PANELS:
        p = STILLS / name
        if not p.exists():
            print(f"  skip (missing) {name}")
            continue
        keep = RAW / name
        if not keep.exists():
            shutil.copy2(p, keep)
        clean(p, mask)
        print(f"  cleaned {name}")


if __name__ == "__main__":
    main()
