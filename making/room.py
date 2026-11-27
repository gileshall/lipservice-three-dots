# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The room's pictures that the film's own code makes: the starts and masks the painter is given, and what is taken from its answers."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion, binary_fill_holes, binary_opening, gaussian_filter as blur
from .measures import BOWL, BOX, BRIM, NEW_SHEET, OLD_SHEET, QUAD, SHOT
from .steps import at


def crop(path, shot):
    """A part of the room at a close shot's size, for the painter to sharpen."""
    x, y, w = BOX[shot]
    room = Image.open(at("room.png")).convert("RGB")
    room.crop((x, y, x + w, y + round(w * SHOT[1] / SHOT[0]))).resize(SHOT, Image.LANCZOS).save(path)


def wine_mask(path):
    """White where the wine is: the bowl of the glass, from its brim down."""
    cx, cy, a, b = BOWL
    y, x = np.mgrid[0:SHOT[1], 0:SHOT[0]]
    wine = (y >= BRIM) & (np.abs(x - cx) <= a) & ((y <= cy) | (((x - cx) / a) ** 2 + ((y - cy) / b) ** 2 <= 1))
    Image.fromarray((wine * 255).astype(np.uint8)).convert("RGB").save(path)


def sheet_mask(path):
    m = Image.new("RGB", SHOT, 0)
    ImageDraw.Draw(m).polygon(OLD_SHEET, fill=(255, 255, 255))
    m.save(path)


def sheet_start(path):
    """The paper shot with its creased sheet taken away and a flat one laid down: plain shapes for the painter to work over.
    The table under the old sheet is filled across from the wood at its two ends; the new sheet is one plane lit from the right."""
    im = Image.open(at("shot_paper.png")).convert("RGB"); px = np.asarray(im, np.float32)
    H, W = px.shape[:2]
    rng = np.random.default_rng(11)
    am = Image.new("L", im.size, 0); ImageDraw.Draw(am).polygon(OLD_SHEET, fill=255); area = np.asarray(am) > 0
    table = px.copy()
    for y in range(322, 586):
        xs = np.nonzero(area[y])[0]
        if xs.size:
            a, b = xs[0], xs[-1]
            l = px[y, max(a - 16, 0):a - 2].mean(axis=0); r = px[y, b + 3:b + 17].mean(axis=0)
            u = np.linspace(0, 1, b - a + 1)[:, None]
            table[y, a:b + 1] = l * (1 - u) + r * u
    streak = blur(rng.normal(0, 1, (H, W)).astype(np.float32), (1.2, 22)) * 6          # the wood's grain
    table = table * (1 + 0.06 * streak[..., None] * area[..., None])
    soft = blur(area.astype(np.float32), 5)[..., None]
    table = px * (1 - soft) + table * soft
    big = Image.new("L", (W * 3, H * 3), 0); ImageDraw.Draw(big).polygon([(x * 3, y * 3) for x, y in NEW_SHEET], fill=255)
    s = np.asarray(big.resize(im.size, Image.LANCZOS), np.float32) / 255
    shadow = blur(np.roll(np.roll(s, 7, axis=0), -9, axis=1), 7) * 0.55
    xx = np.linspace(0, 1, W)[None, :, None]
    tone = np.array([196, 165, 116], np.float32) * (1 - xx) + np.array([232, 205, 154], np.float32) * xx
    mottle = blur(rng.normal(0, 1, (H, W)).astype(np.float32), 30) * 30; strokes = blur(rng.normal(0, 1, (H, W)).astype(np.float32), (1.5, 14)) * 5
    tone = tone * (1 + 0.03 * mottle[..., None] + 0.025 * strokes[..., None])
    start = table * (1 - shadow[..., None] * (1 - s[..., None]))
    start = start * (1 - s[..., None]) + tone * s[..., None]
    Image.fromarray(np.clip(start, 0, 255).astype(np.uint8)).save(path)


def evened(path):
    """The painted flat sheet with its light evened: the same brushwork on one even fall of light.
    The painter leaves one half of a sheet a little lighter than the other, which reads as a fold."""
    im = Image.open(at("sheet_painted.png")).convert("RGB"); px = np.asarray(im, np.float32)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon([(x + (705 - x) * -0.04, y + (446 - y) * -0.1) for x, y in QUAD], fill=255)
    paper = (np.asarray(m) > 0) & (px.mean(axis=2) > 118)
    paper = binary_erosion(binary_fill_holes(binary_opening(paper, iterations=2)), iterations=4)
    hard = paper.astype(np.float32); soft = blur(hard, 3)[..., None]
    den = blur(hard, 45) + 1e-4
    low = np.dstack([blur(px[..., c] * hard, 45) / den for c in range(3)])            # the sheet's broad tone
    yy, xx = np.nonzero(paper)
    A = np.c_[xx, yy, np.ones_like(xx)]
    iy, ix = np.indices(px.shape[:2])
    every = np.c_[ix.ravel(), iy.ravel(), np.ones(ix.size)]
    plane = np.dstack([(every @ np.linalg.lstsq(A, low[yy, xx, c], rcond=None)[0]).reshape(px.shape[:2]) for c in range(3)])
    out = px * (1 - soft) + (px - low + plane) * soft
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(path)
