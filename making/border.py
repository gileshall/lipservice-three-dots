# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The border round the sheet: painted twice by the model, drawn by a pen.

The model paints a border as line art over a plain ruled guide; the lines are traced back into
strokes; and the film has a pen draw those strokes in time with the music. The model then colours
its own line art, and what it added becomes a tint the film soaks in under the drawn lines.
"""
import json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from . import lines, pen
from .steps import at

SIZE = (1600, 1008)                               # the border as painted
CW, CH = SIZE[0] * 2, SIZE[1] * 2                 # the pen's canvas: the painted border's pixels, doubled
OUTER, INNER = (18, 18, 1582, 990), (142, 146, 1458, 862)
BRUSH = "classic/pen.myb"
NIB = {"radius_logarithmic": 1.75, "color_v": 0.0, "color_s": 0.0}
SPEED = 2600.0                                    # canvas pixels a second, the pen's pace


def guide(path):
    """Two ruled rectangles and a wavy line between them: where the border is to go."""
    W, H = SIZE
    PAPER, INK = (243, 236, 220), (25, 20, 16)
    g = Image.new("RGB", SIZE, PAPER); d = ImageDraw.Draw(g)
    for r in (OUTER, INNER):
        d.rectangle(r, outline=INK, width=4)
    mid = [((INNER[0] + OUTER[0]) / 2, (INNER[1] + OUTER[1]) / 2), ((INNER[2] + OUTER[2]) / 2, (INNER[1] + OUTER[1]) / 2),
           ((INNER[2] + OUTER[2]) / 2, (INNER[3] + OUTER[3]) / 2), ((INNER[0] + OUTER[0]) / 2, (INNER[3] + OUTER[3]) / 2)]
    for p0, p1 in zip(mid, mid[1:] + mid[:1]):
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); n = int(L / 8); waves = round(L / 170)
        nx, ny = -(p1[1] - p0[1]) / L, (p1[0] - p0[0]) / L
        pts = []
        for i in range(n + 1):
            u = i / n; s = 34 * math.sin(u * waves * 2 * math.pi)
            pts.append((p0[0] + (p1[0] - p0[0]) * u + nx * s, p0[1] + (p1[1] - p0[1]) * u + ny * s))
        d.line(pts, fill=INK, width=3)
        for i in range(5, n, 10):
            x, y = pts[i]; d.ellipse([x - 14, y - 9, x + 14, y + 9], outline=INK, width=2)
    g.save(path)


def band(path):
    """White between the two rules: where the painter may work."""
    m = Image.new("L", SIZE, 0); d = ImageDraw.Draw(m)
    d.rectangle([OUTER[0] - 10, OUTER[1] - 10, OUTER[2] + 10, OUTER[3] + 10], fill=255)
    d.rectangle([INNER[0] + 10, INNER[1] + 10, INNER[2] - 10, INNER[3] - 10], fill=0)
    m.save(path)


def strokes(path):
    """The painted line art as pen strokes: the ink found, pared to lines a pixel wide, and followed.
    Long straight paths are the ruled lines; the rest are joined where two run on into each other."""
    im = Image.open(at("border/lines.png")).convert("RGB")
    lum = np.asarray(im.resize((CW, CH), Image.LANCZOS), np.float32).mean(axis=2)
    paper = ndimage.gaussian_filter(ndimage.maximum_filter(lum, 31), 15)
    den = np.clip((paper - lum - 18) / (paper * 0.6), 0, 1).astype(np.float16).astype(np.float32)
    found = lines.paths(lines.thin(ndimage.binary_closing(den > 0.3, iterations=1)), least=3)
    rules, rest = [], []
    for p in found:
        a = np.array(p, np.float32); c = a[-1] - a[0]; L = np.hypot(*c)
        straight = L > 250 and np.abs((a - a[0])[:, 0] * c[1] / L - (a - a[0])[:, 1] * c[0] / L).max() < 9
        (rules if straight else rest).append(p)
    rest = lines.joined(rest, reach=4.0, turn=0.8)
    plain = lambda ps: [[[int(x), int(y)] for x, y in p] for p in ps]
    json.dump({"rules": plain(rules), "rest": plain(rest)}, open(path, "w"))


def tint(path):
    """The paint alone: what the coloured border has that the bare paper of the line art has not. 200 is bare paper."""
    col = np.asarray(Image.open(at("border/colour.png")).convert("RGB").resize((CW, CH), Image.LANCZOS), np.float32)
    line = np.asarray(Image.open(at("border/lines.png")).convert("RGB").resize((CW, CH), Image.LANCZOS), np.float32)
    paper = np.percentile(line.reshape(-1, 3), 95, axis=0)
    t = np.clip(col / paper, 0, 1.15)
    painted = ndimage.gaussian_filter(np.clip((np.abs(col - paper).max(axis=2) - 14) / 30, 0, 1), 1.5)      # where there is paint at all
    t = 1 + (t - 1) * painted[..., None]
    with open(path, "wb") as f:
        np.save(f, (t * 200).astype(np.uint8))


def stages():
    """The strokes in three orders of detail: the rules; then the long flowing lines; then everything small."""
    src = json.load(open(at("border/strokes.json")))
    rules, rest = src["rules"], src["rest"]
    rest.sort(key=len, reverse=True)
    total = sum(len(p) for p in rest); run = 0; long, small = [], []
    for p in rest:
        (long if run < total * 0.5 else small).append(p); run += len(p)
    return [rules, long, small]


def side(p):
    """Which side of the sheet a path lies on and how far along it (0..1), going round from the top left."""
    x, y = np.mean(p, axis=0)
    d = [y, CW - x, CH - y, x]; k = int(np.argmin(d))
    return k, [x / CW, y / CH, 1 - x / CW, 1 - y / CH][k]


def stroke(p):
    """A traced path as a hand draws it: rows of time, x, y, pressure."""
    a = pen.resample(p, 1.0)
    if len(a) > 12:
        a = np.stack([ndimage.gaussian_filter1d(a[:, 0], 2.5, mode="nearest"), ndimage.gaussian_filter1d(a[:, 1], 2.5, mode="nearest")], 1)
    n = len(a); L = max(n - 1, 1)
    secs = L / SPEED + 0.02
    m = max(3, int(secs * 480))
    u = np.linspace(0, 1, m); e = u * u * (3 - 2 * u) * 0.5 + u * 0.5
    x = np.interp(e * L, np.arange(n), a[:, 0]); y = np.interp(e * L, np.arange(n), a[:, 1])
    pr = 0.75 * np.clip(u / 0.08, 0.3, 1) * np.clip((1 - u) / 0.08, 0.3, 1)
    return np.stack([u * secs, x, y, pr], 1)


class Border:
    """The border being drawn: a hand to each side of the sheet, each working along its side."""
    def __init__(self, spans):
        """spans: for each stage, the seconds (from, to) in which it is drawn."""
        self.events = []                                  # (when it starts, its samples)
        for paths, (t0, t1) in zip(stages(), spans):
            for p in paths:
                k, u = side(p)
                s = stroke(p if (p[0][0] - p[-1][0], p[0][1] - p[-1][1])[k % 2] * (1 if k in (0, 1) else -1) <= 0 else p[::-1])
                self.events.append((t0 + (t1 - t0 - s[-1, 0]) * u, s))
        self.events.sort(key=lambda e: e[0])
        self.pen = None

    def at(self, T):
        """The canvas's ink (8 bit) at T. Asked in rising order it only draws what is new."""
        if self.pen is None or T < self.last:
            self.pen = pen.Pen(CW, CH, BRUSH, **NIB); self.done = [0] * len(self.events); self.last = -1e9; self.shot = None
        if T == self.last and self.shot is not None:
            return self.shot
        moved = False
        for i, (at_, s) in enumerate(self.events):
            if at_ > T: break
            j = self.done[i]
            if j >= len(s): continue
            k = int(np.searchsorted(s[:, 0], T - at_, side="right"))
            if k > j:
                self.pen.lift()
                x, y = s[max(j - 1, 0), 1:3]
                self.pen.draw([[x, y, 0.0, 0, 0, 0.05]] + [[r[1], r[2], r[3], 0, 0, 1 / 480] for r in s[max(j - 1, 0):k]])
                self.done[i] = k; moved = True
        if moved or self.shot is None:
            self.shot = self.pen.read()[..., 3].copy()
        self.last = T
        return self.shot
