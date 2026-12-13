#!/usr/bin/env python3
"""Add a toppled prescription bottle with spilled pills to panel 02.

Panel 02 (the slumped figure) is used twice: as the film's opening body (s02)
and as the closing body (s13). The bottle + scattered pills turn the "asleep"
read into "dead" — an overdose at the desk.

Runs AFTER clean_plates.py, drawing a flat-vector bottle that matches the art
style (soft gradient + dark line + warm lamp light from the right) onto the
clear desk wood just left of the phone.

    python3 scripts/build_scenes.py         # not required for the art
    python3 scripts/pill_bottle.py          # writes assets/stills/p02.jpg

Pristine (no-pill) cleaned plate is kept at assets/stills/p02_clean.jpg; this
script always reads that, so re-running is idempotent.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PROJ = Path(__file__).resolve().parents[1]
STILLS = PROJ / "assets" / "stills"
CLEAN = STILLS / "p02_clean.jpg"
OUT = STILLS / "p02.jpg"

W, H = 1512, 2688


def bottle_sprite():
    """A vertical prescription bottle on a transparent canvas."""
    tw, th = 150, 300
    s = Image.new("RGBA", (tw, th), (0, 0, 0, 0))

    # body as a vertical capsule with a cylindrical horizontal gradient
    bx0, bx1, by0, by1 = 20, 130, 74, 288
    grad = Image.new("RGBA", (bx1 - bx0, by1 - by0))
    gd = ImageDraw.Draw(grad)
    stops = [
        (0.00, (108, 56, 18)),
        (0.16, (176, 104, 40)),
        (0.34, (232, 164, 84)),
        (0.52, (198, 122, 50)),
        (0.78, (146, 80, 30)),
        (1.00, (86, 44, 14)),
    ]
    for i in range(grad.width):
        t = i / max(grad.width - 1, 1)
        for j in range(len(stops) - 1):
            a, ca = stops[j]
            b, cb = stops[j + 1]
            if a <= t <= b:
                k = (t - a) / (b - a)
                col = tuple(int(ca[m] + (cb[m] - ca[m]) * k) for m in range(3))
                gd.line([(i, 0), (i, grad.height)], fill=col + (255,))
                break
    mask = Image.new("L", (bx1 - bx0, by1 - by0), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, grad.width - 1, grad.height - 1], radius=(bx1 - bx0) // 2, fill=255
    )
    s.paste(grad, (bx0, by0), mask)

    # label
    d = ImageDraw.Draw(s)
    d.rounded_rectangle([34, 140, 116, 232], radius=6, fill=(233, 225, 205, 255),
                        outline=(96, 80, 56, 255), width=2)
    d.line([(44, 158), (106, 158)], fill=(150, 140, 120, 255), width=3)
    d.line([(44, 172), (98, 172)], fill=(176, 168, 150, 255), width=3)
    d.line([(44, 184), (104, 184)], fill=(176, 168, 150, 255), width=3)
    d.rectangle([34, 200, 116, 216], fill=(196, 70, 58, 255))  # warning band
    d.line([(44, 224), (92, 224)], fill=(150, 140, 120, 255), width=3)

    # open neck (cap off): a short throat with a dark elliptical mouth
    d.rectangle([56, 44, 94, 78], fill=(150, 92, 36, 255), outline=(42, 22, 8, 255), width=2)
    d.ellipse([53, 34, 97, 56], fill=(58, 32, 14, 255), outline=(30, 16, 6, 255), width=3)

    # outline the whole vessel
    d.rounded_rectangle([20, 74, 130, 288], radius=55, outline=(38, 20, 6, 255), width=4)
    return s


def pill_sprite(size=(34, 25)):
    w, h = size
    p = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.ellipse([1, 1, w - 2, h - 2], fill=(238, 231, 216, 255), outline=(66, 56, 46, 255), width=2)
    d.arc([4, 3, w - 5, h - 4], 200, 320, fill=(255, 253, 248, 255), width=3)
    d.line([(w // 2, 4), (w // 2, h - 5)], fill=(150, 138, 120, 255), width=2)
    return p


def drop_shadow(alpha, blur, offset, opacity, canvas):
    sh = Image.new("RGBA", canvas, (0, 0, 0, 0))
    sh.paste((8, 6, 4, int(255 * opacity)), offset, alpha)
    return sh.filter(ImageFilter.GaussianBlur(blur))


def main():
    base = Image.open(CLEAN).convert("RGB")
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))

    # --- bottle: toppled, OPEN mouth to the lower-left, lying along the desk grain
    bott = bottle_sprite()
    bott = bott.resize((int(bott.width * 0.9), int(bott.height * 0.9)), Image.LANCZOS)
    bott = bott.rotate(118, expand=True, resample=Image.BICUBIC)
    bx, by = 905, 2086        # centre of the downed bottle
    bl = Image.new("RGBA", base.size, (0, 0, 0, 0))
    bl.alpha_composite(bott, (bx - bott.width // 2, by - bott.height // 2))
    ov.alpha_composite(drop_shadow(bl.split()[3], 9, (10, 16), 0.42, base.size))
    ov.alpha_composite(bl)

    # --- spilled pills fanning out from the open mouth (lower-left), on the desk
    pills = pill_sprite()
    spots = [(-122, 30, 18), (-148, 52, -40), (-108, 58, 30), (-166, 14, -12),
             (-76, 62, 55), (-100, 44, -25), (-172, 58, 70), (-132, 64, -60)]
    for dx, dy, rot in spots:
        pr = pills.rotate(rot, expand=True, resample=Image.BICUBIC)
        pl = Image.new("RGBA", base.size, (0, 0, 0, 0))
        pl.alpha_composite(pr, (bx + dx - pr.width // 2, by + dy - pr.height // 2))
        ov.alpha_composite(drop_shadow(pl.split()[3], 3, (4, 6), 0.40, base.size))
        ov.alpha_composite(pl)

    # soften the composite so it sits in the painterly plate
    ov = ov.filter(ImageFilter.GaussianBlur(0.6))

    out = Image.alpha_composite(base.convert("RGBA"), ov)

    # a whisper of plate grain over the new paint to match the texture
    rng = np.random.default_rng(7)
    arr = np.asarray(out).astype(np.int16)
    noise = rng.normal(0, 3.2, arr[:, :, :3].shape)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + noise, 0, 255)
    out = Image.fromarray(arr.astype(np.uint8))

    out.convert("RGB").save(OUT, quality=95)
    print(f"wrote {OUT.relative_to(PROJ)} ({out.size[0]}x{out.size[1]})")


if __name__ == "__main__":
    if not CLEAN.exists():
        Image.open(OUT).save(CLEAN, quality=95)
        print(f"seeded {CLEAN.relative_to(PROJ)} from current {OUT.name}")
    main()
