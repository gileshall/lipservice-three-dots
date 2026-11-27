# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The opening: an envelope of the paper the letter is written on, the title lettered on it as an illuminated page, sealed with wax.

Nothing in it is painted for the purpose. The paper is the film's own sheet, laid flat; the lettering is type; the seal is a
height worked out by code (a disc of wax, a stamp pressed into it) and lit from the candle's side. Everything is drawn at
twice its size and brought down, so no edge is stepped.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
from . import light
from .measures import QUAD
from .steps import ROOT, at
from .view import H, SM, W

FONT = os.path.join(ROOT, "assets", "fonts", "Quintessential-Regular.ttf")
LIPS = os.path.join(ROOT, "assets", "lips.png")                   # Lip Service's mark: the seal's stamp
Z = 2
EW, EH = 1040 * Z, 660 * Z                                        # the envelope, drawn large
INK, RED, BLUE, GOLD = (32, 24, 18), (150, 30, 24), (32, 46, 112), (128, 86, 20)
TURN = (3.0, -2.0)                                                # the envelope's tilt in degrees, at the start and the end of its time
GROW = (0.80, 0.94)                                               # and its size on the table
SIZE = 0.88                                                       # the title lettering, against the size it was first drawn at


def face(size):
    return ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.BASIC)    # one way of setting type on every machine


def paper():
    """The sheet the film writes on, seen from straight above: its own painted paper, the edges trimmed off."""
    w, h = 1250, 780
    q = QUAD
    flat = Image.open(at("sheet.png")).convert("RGB").transform((w, h), Image.QUAD, (*q[0], *q[3], *q[2], *q[1]), Image.BICUBIC)
    return flat.crop((int(w * 0.07), int(h * 0.10), int(w * 0.93), int(h * 0.88)))


def body():
    """The envelope's back: three flaps of the one paper, the top one folded down to a point, each catching the light a little differently."""
    base = np.asarray(paper().resize((EW, EH), Image.LANCZOS), np.float32)
    m = base.mean(axis=(0, 1))
    base = m + (base - m) * 0.45                                   # its broad patches eased, so it reads as one sheet
    yy, xx = np.mgrid[0:EH, 0:EW].astype(np.float32)
    tip = (EW / 2, EH * 0.60)
    u = np.abs(xx - EW / 2) / (EW / 2)
    top = yy < tip[1] * (1 - u)
    bottom = yy > EH - EH * 0.47 * (1 - u)
    img = base * np.where(top, 1.03, np.where(bottom, 0.985, 0.955))[..., None]
    under = yy - tip[1] * (1 - u)                                  # how far below the top flap's edge: it casts a soft shadow there
    img = img * (1 - 0.22 * (np.clip(1 - under / (14 * Z), 0, 1) * (under > 0))[..., None])
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.line([(0, 0), tip, (EW, 0)], fill=(176, 154, 118), width=2 * Z)
    d.line([(0, EH), (EW / 2, EH - EH * 0.47), (EW, EH)], fill=(190, 170, 136), width=1 * Z)
    return im, tip


def lettering(d, cx, top, ink=None):
    Z = globals()['Z'] * SIZE
    """The title as one block, centred: a red initial with two lines beside it, then the last word across."""
    T, L1, L2, L3 = face(round(200 * Z)), face(round(74 * Z)), face(round(48 * Z)), face(round(76 * Z))
    tb = d.textbbox((0, 0), "T", font=T, anchor="ls"); a = d.textbbox((0, 0), "hree Dots,", font=L1, anchor="ls"); b = d.textbbox((0, 0), "or, the Art of", font=L2, anchor="ls")
    gap = 6 * Z
    x0 = cx - ((tb[2] - tb[0]) + gap + max(a[2] - a[0], b[2] - b[0])) / 2
    foot = top + (tb[3] - tb[1]) * 0.82
    d.text((x0 - tb[0], foot), "T", font=T, fill=ink or RED, anchor="ls")
    xt = x0 + (tb[2] - tb[0]) + gap
    d.text((xt - a[0], foot - (tb[3] - tb[1]) * 0.42), "hree Dots,", font=L1, fill=ink or INK, anchor="ls")
    d.text((xt - b[0], foot - 4 * Z), "or, the Art of", font=L2, fill=ink or INK, anchor="ls")
    d.text((cx, foot + 78 * Z), "Conuersation", font=L3, fill=ink or BLUE, anchor="ms")       # u for v, as a printer of 1600 set it


def seal(size):
    """Wax: a raised, uneven disc with a stamp pressed into it. Its height is worked out first, and the light comes from the height."""
    r = np.random.default_rng(7)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) - size / 2
    ang = np.arctan2(yy, xx); rad = np.hypot(xx, yy)
    R = size * 0.40 * (1 + sum(r.uniform(0.012, 0.03) * np.sin(k * ang + r.uniform(0, 6.3)) for k in (2, 3, 5, 7)))    # not quite round
    inside = np.clip((R - rad) / (1.5 * Z), 0, 1)
    h = np.clip((R - rad) / (size * 0.07), 0, 1) ** 0.6            # the wax rises from its edge to a flat top
    ring = np.exp(-((rad - size * 0.29) / (size * 0.02)) ** 2) * 0.18      # the stamp's rim, pressed up
    press = np.clip((size * 0.27 - rad) / (size * 0.01), 0, 1) * 0.22      # inside it, pressed down
    lips = Image.open(LIPS).getchannel("A")
    lips = np.asarray(lips.resize((int(size * 0.42), int(size * 0.42 * lips.height / lips.width)), Image.LANCZOS), np.float32) / 255
    mark = np.zeros((size, size), np.float32)
    oy, ox = (size - lips.shape[0]) // 2, (size - lips.shape[1]) // 2; mark[oy:oy + lips.shape[0], ox:ox + lips.shape[1]] = lips
    h = h + ring - press + ndimage.gaussian_filter(mark, 1.2 * Z) * 0.34   # and the lips, standing up out of the pressed ground
    h = ndimage.gaussian_filter(h, 0.8 * Z) * (size * 0.06)
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)    # which way each point of the wax faces
    lamp = np.array([0.45, -0.55, 0.70]); lamp /= np.linalg.norm(lamp)
    dull = np.clip(n @ lamp, 0, 1)
    half = lamp + np.array([0, 0, 1.0]); half /= np.linalg.norm(half)
    shine = np.clip(n @ half, 0, 1) ** 40
    col = np.array([152, 18, 28], np.float32) * (0.30 + 0.85 * dull[..., None]) + 255 * 0.45 * shine[..., None]
    col = col * (0.85 + 0.15 * np.clip(h / h.max(), 0, 1))[..., None]
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), inside * 255]).astype(np.uint8), "RGBA")


def envelope():
    im, tip = body(); d = ImageDraw.Draw(im)
    trial = Image.new("L", im.size, 0); lettering(ImageDraw.Draw(trial), EW / 2, 0, 255)
    ink = np.asarray(trial) > 0; rows = np.nonzero(ink.any(axis=1))[0]
    reach = np.array([np.abs(np.nonzero(ink[y])[0] - EW / 2).max() for y in rows])       # how far each row of the lettering reaches from the middle
    room = (tip[1] * (1 - reach / (EW / 2)) - rows).min()          # the least there is between the lettering and the flap's sloping edges
    lettering(d, EW / 2, (room - rows[0]) / 2)                     # set so that it stands as clear of the top edge as of those: centred in the triangle
    d.text((EW / 2, 520 * Z), "An ayre for foure voyces", font=face(36 * Z), fill=GOLD, anchor="ms")
    d.text((EW / 2, 612 * Z), "Lip Service  •  lipservice.dev", font=face(23 * Z), fill=INK, anchor="ms")
    size = 200 * Z; s = seal(size)
    shadow = s.getchannel("A").filter(ImageFilter.GaussianBlur(6 * Z)).point(lambda v: int(v * 0.55))
    im.paste((40, 22, 12), (int(tip[0] - size / 2 + 5 * Z), int(tip[1] - size / 2 + 8 * Z)), shadow)
    im.paste(s, (int(tip[0] - size / 2), int(tip[1] - size / 2)), s)
    return im


class Opening:
    """The envelope on a table. `table` is the film's own view of the table by the sheet; it is put out of focus and dimmed."""

    def __init__(self, table):
        table = table.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.55))
        self.table = table.resize((W * Z, H * Z), Image.LANCZOS)
        self.envelope = envelope()

    def placed(self, angle, scale):
        big = self.table.copy()
        h = int(640 * scale * Z); w = int(self.envelope.width * h / self.envelope.height)
        p = self.envelope.resize((w, h), Image.LANCZOS).convert("RGBA").rotate(angle, Image.BICUBIC, expand=True)
        shadow = p.getchannel("A").filter(ImageFilter.GaussianBlur(16 * Z)).point(lambda v: int(v * 0.7))
        x, y = (big.width - p.width) // 2, (big.height - p.height) // 2
        big.paste((0, 0, 0), (x + 10 * Z, y + 16 * Z), shadow); big.paste(p, (x, y), p)
        return big.resize((W, H), Image.LANCZOS)

    def at(self, t, long):
        """The opening at t seconds of its `long`: the envelope turns a little and comes closer, and is still moving when the film takes over."""
        v = min(max(t / long, 0.0), 1.0)
        e = 0.5 * v + 0.5 * v * v                                  # it eases in and does not settle
        im = self.placed(TURN[0] + (TURN[1] - TURN[0]) * e, GROW[0] + (GROW[1] - GROW[0]) * e)
        k = 1 + 0.06 * SM(0, long, t)                              # the camera closes in as well
        w, h = W / k, H / k
        im = im.crop(((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2)).resize((W, H), Image.LANCZOS)
        return candlelit(im)


def candlelit(im, cx=0.62, cy=0.42, strength=0.55):
    """A warm pool of light, falling off to the corners; then the film's lens."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = (1 - strength) + strength / (1 + (((xx / W - cx) * 1.6) ** 2 + (yy / H - cy) ** 2) / 0.18)
    return light.lens(light.picture(light.pixels(im) * g[..., None] * np.array([1.0, 0.93, 0.80])), 0)
