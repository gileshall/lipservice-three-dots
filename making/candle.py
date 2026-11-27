# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The candle: what the film's own code makes of the candle shot before and after the painter.

The candle is not painted burning down. It is painted once, tall and clean; once more with every
run of wax it will ever carry; and the wall behind it is painted once with no candle. The film
then lowers the top, grows each run downward in its turn, and moves the flame's light with the flame.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .measures import CANDLE_AT, COLUMN, RIM, SHAFT, TOP, WALL
from .steps import at

BURNED = 104                                      # how far it burns: to a stub in the socket
SM = lambda a, b, t: 0.0 if t <= a else 1.0 if t >= b else (lambda u: u * u * (3 - 2 * u))((t - a) / (b - a))
x0, y0, x1, y1 = CANDLE_AT
cx0, cx1 = COLUMN[0] - x0, COLUMN[1] - x0


def burned(t):
    """How many rows the candle has lost by t seconds into the film."""
    return BURNED * (0.45 * SM(2, 22, t) + 0.40 * SM(22, 27.5, t) + 0.15 * SM(27.5, 29.5, t))


def part(file):
    """The candle's part of a candle shot."""
    return np.asarray(Image.open(file).convert("RGB").crop(CANDLE_AT), np.float32)


def no_candle(tall):
    """The candle's part of the shot with the candle taken out above the rim: each row filled across from the wall at its two sides."""
    out = tall.copy()
    u = ((np.arange(cx0, cx1) - cx0) / (cx1 - cx0))[None, :, None]
    left = tall[:RIM - 4, cx0 - 6:cx0 - 1].mean(axis=1, keepdims=True); right = tall[:RIM - 4, cx1 + 1:cx1 + 6].mean(axis=1, keepdims=True)
    out[:RIM - 4, cx0:cx1] = left * (1 - u) + right * u
    return out


def soft(m, r):
    return Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)).convert("RGB")


def wall_start(path):
    """The candle shot with the candle and its flame gone and the wall filled across: a start for the painter's empty candlestick."""
    src = Image.open(at("shot_candle.png")).convert("RGB")
    plain = np.asarray(src, np.float32).copy()
    plain[y0:y1, x0:x1] = no_candle(part(at("shot_candle.png")))
    a, b = WALL
    u = ((np.arange(a, b) - a) / float(b - a))[None, :, None]
    plain[:RIM - 2, a:b] = plain[:RIM - 2, a - 6:a].mean(axis=1, keepdims=True) * (1 - u) + plain[:RIM - 2, b:b + 6].mean(axis=1, keepdims=True) * u
    Image.fromarray(plain.astype(np.uint8)).save(path)


def wall_mask(path):
    W, H = Image.open(at("shot_candle.png")).size
    yy, xx = np.mgrid[0:H, 0:W]
    soft(((xx > 578) & (xx < 678) & (yy > 6) & (yy < RIM + 2)).astype(np.float32), 4).save(path)


def runs(path):
    """Every run of wax the candle will ever carry, each drawn as a shape on the full candle, with where it starts,
    when it is born and how long it gets. One painting gives them all their surface; the film grows them one by one."""
    tall = part(at("shot_candle.png"))
    rng = np.random.default_rng(8)
    CH, CW = tall.shape[:2]; Z = 4
    L, R = SHAFT[0] - x0, SHAFT[1] - x0; MID = (L + R) / 2

    def run(x, y, length, wide, side):
        im = Image.new("L", (CW * Z, CH * Z), 0); dr = ImageDraw.Draw(im)
        drift = rng.uniform(0, 5) * side; ph = rng.uniform(0, 6); n = max(2, int(length))
        for j in range(n + 1):
            yy_ = y + j; xx_ = x + drift * j / 100.0 + 1.2 * np.sin(j / 9.0 + ph)
            w = wide * (0.7 + 0.3 * j / n) / 2
            dr.ellipse([(xx_ - w) * Z, (yy_ - w) * Z, (xx_ + w) * Z, (yy_ + w) * Z], fill=255)
        w = wide * 0.72                                                # the bead at its foot
        dr.ellipse([(xx_ - w) * Z, (yy_ - w * 0.9) * Z, (xx_ + w) * Z, (yy_ + w * 1.3) * Z], fill=255)
        return np.asarray(im.resize((CW, CH), Image.LANCZOS), np.uint8)

    def heap(cx, cy, a, b):
        im = Image.new("L", (CW * Z, CH * Z), 0); dr = ImageDraw.Draw(im)
        dr.ellipse([(cx - a) * Z, (cy - b) * Z, (cx + a) * Z, (cy + b) * Z], fill=255)
        return np.asarray(im.resize((CW, CH), Image.LANCZOS), np.uint8)

    mattes, start, born, long = [], [], [], []
    t = 2.5
    while t < 29.0:                                                    # a run leaves the top's edge every little while, more often and further out as it goes on
        u = t / 29.0; top = TOP + burned(t)
        side = rng.choice([-1, 1]); edge = L if side < 0 else R
        x = edge + side * rng.uniform(-8, 1 + 13 * u)
        length = min(rng.uniform(20, 55 + 70 * u), RIM + 6 + 34 * u - top)
        y = top + 3 + rng.uniform(0, 3)
        mattes.append(run(x, y, length, rng.uniform(5, 8.5), side)); start.append(y); born.append(t); long.append(length)
        t += rng.uniform(0.5, 1.5) * (1.25 - 0.6 * u)
    t = 11.0
    while t < 29.5:                                                    # wax gathers on the socket, and some of it runs off the rim
        u = (t - 11.0) / 18.5
        cx = MID + rng.uniform(-1, 1) * (24 + 16 * u); cy = RIM - 2 + rng.uniform(0, 3 + 9 * u); b = rng.uniform(4, 7)
        mattes.append(heap(cx, cy, rng.uniform(7, 12), b)); start.append(cy - b); born.append(t); long.append(2 * b)
        if rng.uniform() < 0.45 and abs(cx - MID) > 18:
            ln = rng.uniform(6, 8 + 22 * u)
            mattes.append(run(cx + rng.uniform(-4, 4), cy, ln, rng.uniform(4, 6.5), 1 if cx > MID else -1)); start.append(cy); born.append(t + 0.6); long.append(ln)
        t += rng.uniform(0.6, 1.4)
    with open(path, "wb") as f:
        np.savez_compressed(f, mattes=np.stack(mattes), start=np.array(start), born=np.array(born), long=np.array(long))


def all_runs():
    return (np.load(at("candle/runs.npz"))["mattes"].max(axis=0).astype(np.float32) / 255)[..., None]


def wax_start(path):
    """The candle shot with every run laid on in the candle's own colour: flat shapes for the painter to turn into wax."""
    tall = part(at("shot_candle.png")); na = all_runs()
    mid = int((SHAFT[0] + SHAFT[1]) / 2 - x0)
    row = tall[:, mid - 8:mid + 8].mean(axis=1); row[RIM - 6:] = row[RIM - 6]
    shot = np.asarray(Image.open(at("shot_candle.png")).convert("RGB"), np.float32).copy()
    shot[y0:y1, x0:x1] = tall * (1 - na) + np.clip(row * 1.08, 0, 255)[:, None, :] * na
    Image.fromarray(shot.astype(np.uint8)).save(path)


def wax_mask(path):
    W, H = Image.open(at("shot_candle.png")).size
    m = np.zeros((H, W), np.uint8)
    m[y0:y1, x0:x1] = np.asarray(Image.fromarray((all_runs()[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7)))
    Image.fromarray(m).filter(ImageFilter.GaussianBlur(1.5)).convert("RGB").save(path)
