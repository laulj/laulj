#!/usr/bin/env python3
"""Render the profile banner and the social preview image.

Two crops come out of one design:

    assets/banner.png   1920x480   (4:1)    sits at the top of README.md
    assets/og.png       1200x630   (1.91:1) og:image for laulj.github.io

Both follow the approved redesign of laulj.github.io (Graphite & brass, Dec 2026):
a warm near-white ground, ink-black type, and muted brass used only as an accent.
The ornament is the hero's golden-angle dot spiral, drawn still, with one dot
picked out in brass where the site's "settling" pulse would land.

Type is Geist and Geist Mono, the site's faces. Pillow needs .ttf files, so point
--font-dir at a folder holding them (the `geist` npm package ships them in
dist/fonts/), or install them system-wide.

    python3 tools/make-banner.py --font-dir node_modules/geist/dist/fonts

No monogram and no middle-dot separators, by design.
"""

import argparse
import glob
import math
import os

from PIL import Image, ImageDraw, ImageFont

# ── Text ─────────────────────────────────────────────────────────────────────
NAME = "Lau Lok Jing"
EYEBROW = "FULL-STACK ENGINEER AND SMART CONTRACT AUDITOR"
CLAIM = "I ship systems that hold up in production."
PLACE = "Kuala Lumpur, Malaysia"
URL = "laulj.github.io"

# ── Tokens (approved mock, Graphite & brass) ─────────────────────────────────
GROUND = (252, 251, 248)  # #FCFBF8
INK = (20, 20, 20)  # #141414
MUTED = (87, 85, 79)  # #57554F, 7.1:1 on GROUND
RULE = (229, 226, 219)  # #E5E2DB
BRASS = (127, 98, 55)  # #7F6237, 5.6:1 on GROUND

SUPERSAMPLE = 3


def find_fonts(explicit_dir=None):
    want = {
        "sans_semibold": "Geist-SemiBold.ttf",
        "sans_regular": "Geist-Regular.ttf",
        "mono_medium": "GeistMono-Medium.ttf",
    }
    roots = [explicit_dir] if explicit_dir else []
    roots += [
        "node_modules/geist/dist/fonts",
        os.path.expanduser("~/Library/Fonts"),
        "/Library/Fonts",
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        os.path.expanduser("~/.local/share/fonts"),
    ]
    found = {}
    for root in filter(None, roots):
        for key, name in want.items():
            if key not in found:
                hits = glob.glob(os.path.join(root, "**", name), recursive=True)
                if hits:
                    found[key] = hits[0]
    missing = [want[k] for k in want if k not in found]
    if missing:
        raise SystemExit(
            "Geist fonts not found: " + ", ".join(missing) + "\nPass --font-dir (e.g. node_modules/geist/dist/fonts)."
        )
    return found


def tracked(draw, xy, text, font, fill, tracking, anchor_y="m", centre=False):
    width = sum(font.getlength(c) for c in text) + tracking * (len(text) - 1)
    x, y = xy
    if centre:
        x -= width / 2
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor="l" + anchor_y)
        x += font.getlength(ch) + tracking
    return width


def spiral(draw, cx, cy, step, n=320, dot=2.6, s=1):
    """The hero's golden-angle (Vogel) spiral: r = c*sqrt(n), theta = n*137.5 deg.

    Opacity falls off outwards exactly as in the mock (0.42 * (1 - 0.8 n/N)),
    blended onto the ground by hand because the canvas is RGB.
    """
    g = math.pi * (3 - math.sqrt(5))
    points = []
    for i in range(1, n + 1):
        r = step * math.sqrt(i)
        a = i * g
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        o = 0.42 * (1 - 0.8 * i / n)
        col = tuple(round(gc + (bc - gc) * o) for gc, bc in zip(GROUND, BRASS))
        d = dot * s
        draw.ellipse([x - d, y - d, x + d, y + d], fill=col)
        points.append((x, y))
    return points


def pulse(draw, x, y, s):
    """One settled dot: solid brass with a hairline halo."""
    for r, w, col in ((14, 1.4, (215, 200, 176)), (8, 1.4, (178, 152, 112))):
        draw.ellipse([x - r * s, y - r * s, x + r * s, y + r * s], outline=col, width=max(1, round(w * s)))
    d = 4.2 * s
    draw.ellipse([x - d, y - d, x + d, y + d], fill=BRASS)


def render(spec, fonts):
    s = SUPERSAMPLE
    w, h = spec["w"] * s, spec["h"] * s
    img = Image.new("RGB", (w, h), GROUND)
    draw = ImageDraw.Draw(img)

    sz = spec["sizes"]
    name_f = ImageFont.truetype(fonts["sans_semibold"], sz["name"] * s)
    claim_f = ImageFont.truetype(fonts["sans_regular"], sz["claim"] * s)
    eyebrow_f = ImageFont.truetype(fonts["mono_medium"], sz["eyebrow"] * s)
    small_f = ImageFont.truetype(fonts["mono_medium"], sz["small"] * s)

    cx, cy, step = (v * s for v in spec["spiral"])
    pts = spiral(draw, cx, cy, step, s=s * spec.get("dot", 1.0))
    px, py = pts[spec["pulse_index"]]
    pulse(draw, px, py, s)

    m = spec["margin"] * s
    if spec["layout"] == "row":
        x = m
        tracked(draw, (x, 150 * s), EYEBROW, eyebrow_f, BRASS, sz["eyebrow"] * s * 0.14)
        draw.text((x, 232 * s), NAME, font=name_f, fill=INK, anchor="lm")
        draw.text((x, 312 * s), CLAIM, font=claim_f, fill=MUTED, anchor="lm")
        draw.line([(x, h - 76 * s), (w - m, h - 76 * s)], fill=RULE, width=s)
        tracked(draw, (x, h - 44 * s), PLACE, small_f, MUTED, s)
        uw = sum(small_f.getlength(c) for c in URL) + s * (len(URL) - 1)
        tracked(draw, (w - m - uw, h - 44 * s), URL, small_f, INK, s)
    else:
        x = m
        tracked(draw, (x, 170 * s), EYEBROW, eyebrow_f, BRASS, sz["eyebrow"] * s * 0.12)
        draw.text((x, 262 * s), NAME, font=name_f, fill=INK, anchor="lm")
        draw.text((x, 348 * s), CLAIM, font=claim_f, fill=MUTED, anchor="lm")
        draw.line([(x, h - 96 * s), (w - m, h - 96 * s)], fill=RULE, width=s)
        tracked(draw, (x, h - 60 * s), PLACE, small_f, MUTED, s)
        uw = sum(small_f.getlength(c) for c in URL) + s * (len(URL) - 1)
        tracked(draw, (w - m - uw, h - 60 * s), URL, small_f, INK, s)

    # Hairline frame so the light card holds its edge on GitHub's dark theme too.
    draw.rectangle([0, 0, w - 1, h - 1], outline=RULE, width=2 * s)
    return img.resize((spec["w"], spec["h"]), Image.LANCZOS)


SPECS = [
    {
        "file": "banner.png",
        "layout": "row",
        "w": 1920,
        "h": 480,
        "margin": 112,
        "sizes": {"eyebrow": 20, "name": 96, "claim": 32, "small": 20},
        "spiral": (1560, 210, 15),
        "pulse_index": 57,
    },
    {
        "file": "og.png",
        "layout": "stack",
        "w": 1200,
        "h": 630,
        "margin": 80,
        "sizes": {"eyebrow": 17, "name": 84, "claim": 28, "small": 20},
        "spiral": (1010, 250, 13),
        "dot": 0.9,
        "pulse_index": 57,
    },
]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--font-dir", help="folder holding Geist-*.ttf and GeistMono-*.ttf")
    parser.add_argument("--out-dir", help="defaults to <repo>/assets")
    args = parser.parse_args()

    fonts = find_fonts(args.font_dir)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = args.out_dir or os.path.join(root, "assets")
    os.makedirs(out_dir, exist_ok=True)
    for spec in SPECS:
        image = render(spec, fonts)
        path = os.path.join(out_dir, spec["file"])
        image.save(path, optimize=True)
        print(f"  {spec['file']:12} {image.size[0]}x{image.size[1]}  {os.path.getsize(path) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
