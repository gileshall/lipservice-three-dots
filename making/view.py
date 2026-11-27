# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The room as one large picture, and the camera as windows on it.

The film has one picture: the room, with each close shot matted back into its place at twice the
size. Every view is a four-cornered window on that picture, so nothing moves against anything
else, and a camera move is the window's corners moving. The sheet of paper lies in the picture at
an angle; its own flat plane is worked out here, so that ink can be laid on it and so that the
camera can look straight down on it.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import letter
from .measures import BOX, CANVAS, QUAD, SHOT
from .steps import at

W, H, FPS, S = 1280, 720, 24, 2                   # S: the picture is the room at twice its size
SM = lambda a, b, t: 0.0 if t <= a else 1.0 if t >= b else (lambda u: u * u * (3 - 2 * u))((t - a) / (b - a))    # an eased 0 to 1 between a and b
SCREEN = [(0, 0), (W, 0), (W, H), (0, H)]
SP = (1000, 625)                                  # the sheet's own plane, where ink is drawn


def solve(frm, to):
    """PIL's eight numbers for the perspective that takes each point of frm to the point of to."""
    A, b = [], []
    for (x, y), (u, v) in zip(frm, to):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; b += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(b, float))


def through(c, x, y):
    d = c[6] * x + c[7] * y + 1
    return (c[0] * x + c[1] * y + c[2]) / d, (c[3] * x + c[4] * y + c[5]) / d


def in_room(shot, x, y):
    """A point of a close shot, in the room."""
    bx, by, bw = BOX[shot]; k = bw / SHOT[0]
    return bx + x * k, by + y * k


def feather(size, edge):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rectangle([edge, edge, size[0] - edge - 1, size[1] - edge - 1], fill=255)
    return m.filter(ImageFilter.GaussianBlur(edge / 2))


def close(shot, file):
    """A close shot at the picture's scale, with where it goes."""
    bx, by, bw = BOX[shot]
    im = Image.open(file).convert("RGB")
    size = (round(bw * S), round(bw * S * SHOT[1] / SHOT[0]))
    return im.resize(size, Image.LANCZOS), (bx * S, by * S)


def canvas_at():
    """Where the painting's canvas lies in the picture: x, y, width, height."""
    x, y, w, h = CANVAS
    (x0, y0), (x1, y1) = in_room("painting", x, y), in_room("painting", x + w, y + h)
    return round(x0 * S), round(y0 * S), round((x1 - x0) * S), round((y1 - y0) * S)


def hang(big, im):
    """A picture put on the painting's canvas, its edges under the frame's shadow."""
    x, y, w, h = canvas_at()
    big.paste(im.resize((w, h), Image.LANCZOS), (x, y), feather((w, h), 5))


def picture():
    """The room at twice its size, each close shot matted in, the four portraits hung in the frame."""
    room = Image.open(at("room.png")).convert("RGB")
    big = room.resize((room.width * S, room.height * S), Image.LANCZOS)
    for shot, file, crop in (("paper", "sheet.png", None), ("candle", "shot_candle.png", (330, 0, 1408, 800)),
                             ("painting", "shot_painting.png", (0, 0, 1350, 800)), ("glass", "shot_glass.png", None)):
        im, (ox, oy) = close(shot, at(file))
        if crop:   # keep clear of a neighbour's shot
            k = im.width / SHOT[0]
            box = tuple(round(c * k) for c in crop)
            im = im.crop(box); ox += box[0]; oy += box[1]
        big.paste(im, (ox, oy), feather(im.size, 24))
    hang(big, Image.open(at("portraits.png")).convert("RGB"))
    return big


def placed(shot, box, arr):
    """A part of a close shot as the picture has it: the piece, where it goes, its matte."""
    bx, by, bw = BOX[shot]; k = bw * S / SHOT[0]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    size = (round((box[2] - box[0]) * k), round((box[3] - box[1]) * k))
    return im.resize(size, Image.LANCZOS), (round(bx * S + box[0] * k), round(by * S + box[1] * k)), feather(size, 8)


# the sheet's plane
SHEET = [tuple(c * S for c in in_room("paper", x, y)) for x, y in QUAD]                # the sheet's corners in the picture
PLANE = solve([(0, 0), (SP[0], 0), SP, (0, SP[1])], SHEET)                              # the sheet's plane to the picture
bx0, by0 = int(min(p[0] for p in SHEET)) - 4, int(min(p[1] for p in SHEET)) - 4
bx1, by1 = int(max(p[0] for p in SHEET)) + 4, int(max(p[1] for p in SHEET)) + 4
LAY = solve([(x - bx0, y - by0) for x, y in SHEET], [(0, 0), (SP[0], 0), SP, (0, SP[1])])   # a patch of the picture back to the plane
# straight above the sheet: the plane's rectangle with a margin, 16:9
vh = SP[1] * 1.22; vw = vh * W / H
ABOVE = [through(PLANE, x, y) for x, y in ((SP[0] / 2 - vw / 2, SP[1] / 2 - vh / 2), (SP[0] / 2 + vw / 2, SP[1] / 2 - vh / 2),
                                            (SP[0] / 2 + vw / 2, SP[1] / 2 + vh / 2), (SP[0] / 2 - vw / 2, SP[1] / 2 + vh / 2))]
UNIT = H / vh                                                      # the plane's scale in the view from straight above
# the pen's work is kept finer than the picture, and laid on in the view itself
HI = (SP[0] * letter.Z, SP[1] * letter.Z)
TO_HI = np.array(list(solve(SHEET, [(0, 0), (HI[0], 0), HI, (0, HI[1])])) + [1.0]).reshape(3, 3)      # the picture to the fine plane


def to_plane(im, resample=Image.LANCZOS):
    """A picture made in the view from straight above, as the sheet's plane has it."""
    box = (W / 2 - SP[0] / 2 * UNIT, H / 2 - SP[1] / 2 * UNIT, W / 2 + SP[0] / 2 * UNIT, H / 2 + SP[1] / 2 * UNIT)
    return im.resize(SP, resample, box=box)


def window(im, q):
    """What a view with corners q in the picture sees."""
    return im.transform((W, H), Image.PERSPECTIVE, solve(SCREEN, q).tolist(), Image.BICUBIC)


def lay_ink(out, q, ink, wet, tint=None):
    """Ink on the fine plane (how much, how wet, and paint under it) put into a view whose corners in the picture are q."""
    Hm = TO_HI @ np.array(list(solve(SCREEN, q)) + [1.0]).reshape(3, 3)
    co = (Hm / Hm[2, 2]).reshape(-1)[:8].tolist()
    A = np.asarray(ink.transform((W, H), Image.PERSPECTIVE, co, Image.BICUBIC), np.float32)[..., None] / 255
    Wt = np.asarray(wet.transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR), np.float32)[..., None] / 255
    px = np.asarray(out, np.float32)
    if tint is not None:
        px = px * (np.asarray(tint.transform((W, H), Image.PERSPECTIVE, co, Image.BICUBIC, fillcolor=(200, 200, 200)), np.float32) / 200)
    col = np.array([27, 20, 15], np.float32) * (1 - 0.4 * Wt)      # wet ink is blacker
    px = px * (1 - A) + col * A
    return Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
