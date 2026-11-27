# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The letter K: written by a pen along strokes typed by hand.

The model was asked for a capital K in fifteen hands of writing; the Elizabethan secretary hand
was chosen. A painted letter cannot be written, so its four strokes were read off it with a grid
and typed in below, in the order a pen would make them. The film writes them with a broad nib.
"""
import numpy as np
from PIL import Image
from . import pen

# the strokes in the order written, as paths through the painted letter (its own pixels, 1024 x 1024)
STROKES = [
    [(398, 428), (385, 462), (345, 482), (300, 462), (282, 415), (300, 365), (345, 330), (400, 317), (455, 328), (500, 338), (530, 322), (548, 300)],   # the head: from its curl, round and over to the top
    [(545, 302), (520, 345), (492, 400), (470, 455), (455, 510), (440, 565), (420, 620), (395, 668), (360, 692), (325, 690), (290, 672), (250, 678), (202, 708)],  # the stem, down into the foot
    [(815, 288), (770, 312), (715, 320), (668, 338), (628, 378), (585, 420), (545, 462), (505, 502), (465, 538)],                                       # the arm, in from the upper right to the stem
    [(478, 512), (505, 508), (530, 520), (548, 560), (565, 610), (592, 655), (625, 695), (655, 706), (692, 690), (732, 662)],                           # the leg, out to its tail
]
SECONDS = [0.50, 0.60, 0.32, 0.36]; LIFT = 0.10   # how long the pen takes over each, and how long it is off the paper between
X0, Y0, X1, Y1 = 150, 240, 870, 770               # the part of the painted letter's picture the pen works in
CENTRE = (509, 503)                               # the letter's middle, set on the sheet's middle
BRUSH = "classic/calligraphy.myb"
NIB = {"radius_logarithmic": 3.9, "elliptical_dab_angle": 155.0, "color_v": 0.0, "color_s": 0.0}
Z = 2                                             # the ink is kept at twice the sheet's plane
SP = (1000 * Z, 625 * Z)
SCALE = 0.86 * Z
FPS = 24


def script(press=0.85):
    """All the pen's samples with the time each falls and which stroke it belongs to; and how long the writing takes."""
    rows = []; t0 = 0.0
    for k, path in enumerate(STROKES):
        for t, x, y, p in pen.hand([((x - X0) * 2.0, (y - Y0) * 2.0) for x, y in path], SECONDS[k], press=press):
            rows.append((t0 + t, k, x, y, p))
        t0 += SECONDS[k] + LIFT
    return np.array(rows, np.float32), t0 - LIFT


def write(times):
    """The pen's canvas at each of the times given."""
    nib = pen.Pen(int((X1 - X0) * 2.0), int((Y1 - Y0) * 2.0), BRUSH, **NIB)
    rows, _ = script()
    out = []; i = 0; last_k = -1; last_t = 0.0
    for T in times:
        while i < len(rows) and rows[i][0] <= T:
            t, k, x, y, p = rows[i]
            if k != last_k:
                nib.lift(); nib.draw([[x, y, 0.0, 0, 0, 0.1]]); last_k = k; last_t = t       # the pen comes down at the stroke's start
            nib.draw([[x, y, p, 0, 0, max(1e-3, t - last_t)]]); last_t = t; i += 1
        out.append(nib.read())
    return out


def frames(span):
    """Ink on the sheet's plane at each film frame of the writing, which takes span seconds."""
    _, total = script()
    n = int(round(span * FPS)) + 1
    shots = write([total * i / (n - 1) for i in range(n)])
    size = (round((X1 - X0) * SCALE), round((Y1 - Y0) * SCALE))
    to = (round(SP[0] / 2 + (X0 - CENTRE[0]) * SCALE), round(SP[1] / 2 + (Y0 - CENTRE[1]) * SCALE))
    out = np.zeros((n, SP[1], SP[0]), np.uint8)
    for i, a in enumerate(shots):
        out[i, to[1]:to[1] + size[1], to[0]:to[0] + size[0]] = np.asarray(Image.fromarray(a[..., 3]).resize(size, Image.LANCZOS))
    return out


class Writing:
    """The K being written, over span seconds."""
    def __init__(self, span):
        self.span = span; self.f = frames(span)

    def ink(self, t):
        """How much ink and how wet, t seconds after the pen first touches."""
        i = int(min(max(round(t * FPS), 0), len(self.f) - 1))       # the canvas as it stood at that frame: no blending between
        den = self.f[i] / 255.0
        back = self.f[min(len(self.f) - 1, int((t - 0.45) * FPS))] / 255.0 if t > 0.45 else 0.0      # what was already down a moment ago is no longer wet
        wet = np.clip(den - back, 0, 1) * (1.0 if t < self.span + 0.45 else 0.0)
        return den, wet


def blot_start(path):
    """The sheet from straight above with the pen's K on it: what the painter is asked to spatter."""
    from . import view
    den, _ = Writing(2.0).ink(10.0)                # the finished letter, dry
    ink = Image.fromarray((den * 255).astype(np.uint8))
    view.lay_ink(view.window(view.picture(), view.ABOVE), view.ABOVE, ink, Image.new("L", ink.size, 0)).save(path)


def blot_mask(path):
    """White over the middle of the sheet, clear of its edges."""
    from PIL import ImageDraw, ImageFilter
    from . import view
    m = Image.new("L", (view.W, view.H), 0); cx, cy = view.W / 2, view.H / 2; u = view.UNIT
    ImageDraw.Draw(m).rectangle([cx - view.SP[0] * 0.40 * u, cy - view.SP[1] * 0.44 * u, cx + view.SP[0] * 0.40 * u, cy + view.SP[1] * 0.44 * u], fill=255)
    m.filter(ImageFilter.GaussianBlur(8)).save(path)


def blots(path):
    """The painted ink alone, as a matte: darker than the paper round it, with real ink in it. The film keeps only the small marks."""
    from scipy.ndimage import gaussian_filter, maximum_filter
    from .steps import at
    lum = np.asarray(Image.open(at("letter/spattered.png")).convert("RGB"), np.float32).mean(axis=2)
    bg = gaussian_filter(maximum_filter(lum, 41), 20)
    a = np.clip((bg - lum - 14) / (bg * 0.55), 0, 1)
    a = a * (np.asarray(Image.open(at("letter/blot_mask.png")), np.float32) / 255 > 0.98)
    a = np.where(maximum_filter(a, 9) > 0.6, a, 0)
    Image.fromarray((a * 255).astype(np.uint8)).save(path)
