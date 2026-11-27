# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The candle as the room's light, the paint on the portraits, and the lens.

The paintings come from the model evenly and dimly lit. Brightening them all over looks washed out,
because a candle does not light a room all over. So the flame's light is worked out from where the
flame stands: the wall is a plane behind it and the table a plane under it, and each point of them
gets the light a small flame would give it (Lambert's cosine over the square of the distance). All
of it is done in linear light, as light adds, and brought back to the screen's curve after.
"""
import math
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
from .candle import burned
from .measures import BOX, CANDLE_AT, COLUMN, PORTRAIT, SHOT
from .view import H, S, W

# ---- the room, in room pixels
BACK = 635.0                                      # the table's back edge, where it meets the wall
FORE = 3.0                                        # the table top is seen foreshortened: a row of the picture is this many rows of table
OUT, UP = 150.0, 110.0                            # the flame stands this far out from the wall, and this far above the table
REACH = 700.0                                     # where the flame's light has fallen to half
AMBIENT, FLAME = 0.97, 1.5                        # the room as painted, and what the flame adds where it is strongest
WARM = np.array([1.0, 0.80, 0.55])                # a candle's colour
Q = 4                                             # the light is worked out on a grid this much coarser than the picture: it has no fine detail


def to_linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def to_screen(a):
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - 0.055)


def brightness(x):
    return x @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def knee(x, at, keep):
    """Above `at`, eased down, so the brightest things round off instead of burning out. `keep` is how much of what is above is kept in the end."""
    over = np.maximum(x - at, 0)
    return np.where(x > at, at + over * (keep + (1 - keep) * np.exp(-over / (1 - at))), x)


def pixels(im):
    return to_linear(np.asarray(im, np.float32) / 255)


def picture(x):
    return Image.fromarray((np.clip(to_screen(x), 0, 1) * 255).astype(np.uint8))


def flame_at(t):
    """Where the flame is in the room at t: it sinks as the candle burns."""
    k = BOX["candle"][2] / SHOT[0]
    return BOX["candle"][0] + (COLUMN[0] + COLUMN[1]) / 2 * k, BOX["candle"][1] + (92 + burned(t)) * k


def falloff(size, fx, fy):
    """The flame's light on every point of the wall and the table, on the coarse grid."""
    yy, xx = (np.mgrid[0:size[1] // Q, 0:size[0] // Q] + 0.5) * Q / S
    table = yy > BACK
    out = np.where(table, (yy - BACK) * FORE - OUT, OUT)            # from the flame to the point: out from the wall,
    up = np.where(table, UP, yy - fy)                               # up and down,
    d2 = (xx - fx) ** 2 + up ** 2 + out ** 2                        # and along it
    facing = np.where(table, UP, OUT) / np.sqrt(d2)                 # Lambert: how squarely the light meets the surface
    return facing / (1 + d2 / REACH ** 2)


_strongest = {}


def lit(im, t, on):
    """The room's picture with the flame's light on it. `on` is 1 with a flame burning, 0 with none; `t` places the flame."""
    if im.size not in _strongest:
        _strongest[im.size] = falloff(im.size, *flame_at(0)).max()
    m = zoom(falloff(im.size, *flame_at(t)) / _strongest[im.size], Q, order=1)[:im.height, :im.width]
    return picture(knee(pixels(im) * (AMBIENT + FLAME * on * m[..., None] * WARM), 0.7, 0.3))


def light_map(size, t):
    """The same light by itself, as a picture: white where the flame is strongest."""
    m = falloff(size, *flame_at(t)); m = zoom(m / m.max(), Q, order=1)
    return Image.fromarray((np.clip(m[..., None] * WARM, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


# ---- the portraits' canvas
# The model paints faces smooth, pale and evenly lit: porcelain. They are given a side to be lit from (the flame is to their
# right), their whites are brought down, their shadows warmed, their detail drawn out, and a canvas put under the paint.
CW, CH = PORTRAIT[0] * 4, PORTRAIT[1]
_y, _x = np.mgrid[0:CH, 0:CW].astype(np.float32)
_across = (_x % PORTRAIT[0]) / PORTRAIT[0]                         # across each oval: 0 at its left, 1 at its right
OVAL = np.clip((1 - np.sqrt(((_x % PORTRAIT[0] - 192) / 160) ** 2 + ((_y - 320) / 280) ** 2)) / 0.12, 0, 1)   # inside each oval, soft at its rim
SHADE = 1 + (2 ** (-0.75 + 1.0 / (1 + np.exp(-(_across - 0.5) * 9))) - 1) * OVAL     # three quarters of a stop down on the far side, a quarter up on the near
_grain = np.random.default_rng(5).standard_normal((CH, CW)).astype(np.float32)
WEAVE = np.sin(_x * 2 * math.pi / 2.6) * np.sin(_y * 2 * math.pi / 2.6) * 0.5 + gaussian_filter(_grain, (0.6, 2.5)) * 0.6    # threads, and their unevenness
WEAVE = (WEAVE - gaussian_filter(WEAVE, 6)) / WEAVE.std()


def canvas(im):
    """The four portraits as paint on canvas, lit from the candle's side."""
    x = pixels(im) * SHADE[..., None]
    l = brightness(x)
    x = x * (knee(l, 0.30, 0.55) / np.maximum(l, 1e-5))[..., None]              # faces and ruffs down about half a stop at their brightest
    dark = np.clip(1 - brightness(x) / 0.25, 0, 1)[..., None]
    x = x * (1 + dark * np.array([0.04, 0.0, -0.04]))                           # shadows a little warmer
    s = np.clip(to_screen(x), 0, 1)
    l = brightness(s)
    s = s + 0.3 * (l - gaussian_filter(l, 10))[..., None]                       # local contrast: the brushwork stands out
    w = (0.5 + 0.08 * WEAVE)[..., None]                                         # the weave, as a soft light over the paint
    s = np.where(s < 0.5, 2 * s * w + s * s * (1 - 2 * w), 2 * s * (1 - w) + np.sqrt(np.clip(s, 0, 1)) * (2 * w - 1))
    return Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8))


# ---- the lens and the stock
_vy, _vx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = np.cos(np.arctan(np.sqrt(((_vx - W / 2) * 0.85) ** 2 + (_vy - H / 2) ** 2) / 1688.0)) ** 4   # a lens passes less light off its axis: cos to the fourth
VIGNETTE = (VIGNETTE / VIGNETTE.max())[..., None]


def lens(im, n):
    """A finished frame as a lens and film would give it: darker toward the corners, and grain. n is the frame's number: each has its own grain."""
    s = np.clip(to_screen(pixels(im) * VIGNETTE), 0, 1)
    g = gaussian_filter(np.random.default_rng(n).standard_normal((H, W, 3)).astype(np.float32), (0.45, 0.45, 0))
    g = g[..., :1] * 0.85 + g * 0.15                                            # mostly grey, a little colour
    l = brightness(s)[..., None]
    s = s + g * 0.025 * np.where(l < 0.5, 0.6 + 0.8 * l, 1.4 - 0.7 * l) / g.std()   # strongest in the middle tones
    return Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8))
