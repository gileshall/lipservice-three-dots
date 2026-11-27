# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The film: every frame drawn from the room's picture, in time with the song.

scene(t) is the room through the camera at t seconds of the song. What changes in the room is matted
into the picture at its own place (the wine's level, the candle, the singers' portraits, the ink on
the sheet), the candle's light is put on it, and then the camera's window for that moment is taken
from it. frame(t) is the film: the envelope that opens it, the scene, and the card that closes it.
Nothing here is generated: the painter's pictures and the singers' clips are made before, and this
arranges them.
"""
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from . import border, candle, card, letter, light, title, view
from .candle import burned, BURNED
from .measures import BORDER_AT, BOWL, CANDLE_AT, CAP, COLUMN, EDGES, FACES, GLASS_AT, PORTRAIT, RIM, SHAFT, TOP, WALL
from .song import BPM
from .steps import at
from .view import ABOVE, FPS, H, HI, S, SCREEN, SM, SP, W, solve

T = lambda beat: beat * 60 / BPM                  # a beat of the song, in seconds
LINE = lambda n: 0.5 + 8 * n                      # the beat line n begins on

# ---- the song's events, in seconds
BLOOM = T(LINE(2))                                # "three dots arose": the typing bubble comes
QUIVER = (T(LINE(3) + 0.5), T(LINE(3) + 4.5)); GONE = (T(LINE(3) + 4.5), T(LINE(3) + 7))     # "that trembled once and were not there"
COME = T(LINE(5) + 2.5); GO = (T(LINE(5) + 6.5), T(LINE(5) + 7.5))                             # "ellipses come, ellipses go"
KAY = (T(LINE(7) + 2.5), T(LINE(7) + 5.5))        # "the letter kay": the pen writes it
ENTER = [T(64.5), T(68.5), T(70.5), T(72.5)]      # the coda: soprano, alto, tenor, bass, each voice's "the"
ARP = (T(64.5), T(81))                            # from the first of those entries to the last chord: the border is drawn
CARD = (T(87) - 0.3, T(87) + 0.9)                 # the sheet dissolves to the closing card
END = CARD[1] + 6.0                               # the card is held; the last chord rings under it
SNUFF = (31.0, 31.3)                              # the candle goes out
CYCLE = T(2)                                      # the typing bubble's dots go round once in two beats

# ---- the camera
# shots: start, the view at its start and at its end (x, y in the room, zoom: 1 shows the room's whole height), seconds of dissolve in
OPEN, MELT = 3.0, 1.2                             # the envelope alone; then it dissolves into the first shot, which is already moving
SHOTS = [(3.0, (690, 590, 2.4), (1172, 650, 2.6), 0),            # the full glass, along the table to the sheet
         (8.4, (960, 251, 1.9), (1210, 251, 1.9), 0.9),          # the singers
         (13.2, (1172, 640, 2.4), (1172, 655, 3.2), 0.9),        # the sheet: the dots tremble and go
         (20.6, (700, 590, 2.6), (690, 580, 2.9), 0.9),          # the glass, half
         (22.2, (1470, 500, 1.6), (1530, 510, 1.75), 2.6),       # the long dissolve: the flame seen through the wine; the candle burns down
         (26.6, (1172, 650, 2.8), (1172, 655, 3.2), 0.9),        # the sheet: they come and go
         (31.6, (1090, 432, 1.0), (1083, 251, 1.9), 0.9),        # the whole room, glass empty and candle out; in on the singers
         (36.7, (1083, 251, 1.9), ABOVE, 0)]                     # down from them onto the sheet; the K; it stays under the split screens to the end
CRANE = {7: (36.7, 39.0)}                         # when a shot that changes view makes its move
DARK = (SHOTS[6][0], SHOTS[6][0] + SHOTS[6][3])   # the room loses the candle's light across the dissolve to the burned-out candle, where nobody sees it go
RELIT = CRANE[7]                                  # and has it again as the camera comes down to the sheet: someone has lit another, out of sight
PW = 320                                          # the ending's split screen: a column's width; the K keeps the middle
TALL, HALF, SLIDE = 2.6, 4.3, 0.8                 # a panel's zoom at full height and at half; seconds a panel takes to move
BACK = 1.42                                       # how far the last view draws back for the split screen

BIG = view.picture()
MW, MH = BIG.width / S, BIG.height / S

# ---- the singers
SING_FPS = 16


def singing():
    """Each singer's clip as frames on disk, in the painting's order."""
    out = []
    for i in range(4):
        clip = at("sing/sing_%d.mp4" % (i + 1)); raw = clip[:-4] + ".rgb"
        if not os.path.exists(raw) or os.path.getmtime(raw) < os.path.getmtime(clip):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgb24", raw], check=True)
        m = np.memmap(raw, np.uint8, "r")
        out.append(m.reshape(-1, PORTRAIT[1], PORTRAIT[0], 3))
    return out


SING = singing()
PORTRAITS = Image.open(at("portraits.png")).convert("RGB")


def singers(t):
    """The four singers at t, as the model gave them, each in their own quarter. The clips are 16 frames a second and the film 24:
    each film frame takes the clip's frame for its own moment, so a mouth is never more than a sixteenth of a second from its note."""
    im = PORTRAITS.copy()
    for i, clip in enumerate(SING):
        n = min(max(int(t * SING_FPS + 1e-6), 0), len(clip) - 1)
        im.paste(Image.fromarray(clip[n]), (i * PORTRAIT[0], 0))
    return im


def sung(t):
    """The painting's canvas at t: the singers as paint on canvas, lit from the candle's side."""
    return light.canvas(singers(t))


# ---- the wine
LEVELS = [(262, 0.0), (262, 7.0), (350, 19.0), (350, 24.5), (472, 31.0)]   # the wine's surface (a row of the glass shot) at each time: drunk between visits


def part(file, box):
    return np.asarray(Image.open(at(file)).convert("RGB").crop(box), np.float32)


G_FULL = part("shot_glass.png", GLASS_AT)
G_EMPTY = part("glass_empty.png", GLASS_AT)
gy, gx = np.mgrid[GLASS_AT[1]:GLASS_AT[3], GLASS_AT[0]:GLASS_AT[2]]
bcx, bcy, ba, bb = BOWL
IN_BOWL = (gy >= 246) & (np.abs(gx - bcx) <= ba - 5) & ((gy <= bcy) | (((gx - bcx) / (ba - 5)) ** 2 + ((gy - bcy) / (bb - 5)) ** 2 <= 1))


def level(t):
    for (y0, t0), (y1, t1) in zip(LEVELS, LEVELS[1:]):
        if t <= t1:
            return y0 + (y1 - y0) * SM(t0, t1, t)
    return LEVELS[-1][0]


def glass(t):
    """The glass shot's wine at t: the same glass, the full one's wine below the surface and the empty one's glass above it."""
    y = level(t)
    hw = (ba - 6) * (math.sqrt(max(0.0, 1 - ((y - bcy) / (bb - 6)) ** 2)) if y > bcy else 1.0)
    if hw < 6:
        return view.placed("glass", GLASS_AT, np.where(IN_BOWL[..., None], G_EMPTY, G_FULL))
    k = 15 * hw / ba
    arc = k * np.sqrt(np.clip(1 - ((gx - bcx) / hw) ** 2, 0, 1))
    wine = IN_BOWL & (np.abs(gx - bcx) <= hw) & (gy >= y - arc)
    top = wine & (gy <= y + arc)                                  # the surface, seen a little from above
    out = np.where(IN_BOWL[..., None], G_EMPTY, G_FULL)
    out = np.where(wine[..., None], G_FULL, out)
    lit = np.array([104, 26, 20], np.float32)
    out = np.where(top[..., None], out * 0.35 + lit * 0.65, out)
    return view.placed("glass", GLASS_AT, out)


# ---- the candle
x0 = CANDLE_AT[0]
cx0, cx1 = COLUMN[0] - x0, COLUMN[1] - x0
cyy, cxx = np.mgrid[0:CANDLE_AT[3] - CANDLE_AT[1], 0:CANDLE_AT[2] - CANDLE_AT[0]]
mid_x = (cx0 + cx1) / 2
C_TALL = candle.part(at("shot_candle.png"))                       # the candle as first painted: tall, clean, lit
_plain = candle.no_candle(C_TALL)


def wax_matte():
    """How solid the candle and its flame are at each point: where the shot differs from the wall filled across."""
    a = np.clip((np.abs(C_TALL - _plain).max(axis=2) - 14) / 30, 0, 1)
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
    l, r = SHAFT[0] - x0, SHAFT[1] - x0                            # the shaft is wax all the way across, dark as its foot is
    side = np.clip((np.arange(a.shape[1]) - l + 3) / 3, 0, 1) * np.clip((r + 3 - np.arange(a.shape[1])) / 3, 0, 1)
    a[TOP + 4:RIM] = np.maximum(a[TOP + 4:RIM], side[None, :])
    a[RIM:] = 0
    return a[..., None]


def behind():
    """The wall behind the candle: the painted empty candlestick's brushwork, toned as the wall filled across."""
    plate = candle.part(at("candle/wall.png"))
    a, b = WALL[0] - x0, WALL[1] - x0
    band = np.clip((cxx - a + 6) / 6, 0, 1) * np.clip((b + 6 - cxx) / 6, 0, 1) * np.clip((RIM - 22 - cyy) / 8, 0, 1)
    fill = _plain.copy(); u = np.linspace(0, 1, b - a)[None, :, None]
    fill[:RIM - 2, a:b] = _plain[:RIM - 2, a - 6:a].mean(axis=1, keepdims=True) * (1 - u) + _plain[:RIM - 2, b:b + 6].mean(axis=1, keepdims=True) * u
    tone = np.stack([ndimage.gaussian_filter(fill[..., c], 9) - ndimage.gaussian_filter(plate[..., c], 9) for c in range(3)], -1)
    return fill * (1 - band[..., None]) + np.clip(plate + tone, 0, 255) * band[..., None]


def unlit():
    """The same with the candle's light off the wall: the wall beside it laid over, wide soft edges."""
    im = Image.open(at("shot_candle.png")).convert("RGB")
    x0_, y0_, x1_, y1_ = CANDLE_AT
    w = x1_ - x0_
    beside = np.asarray(im.crop((x1_ + 8, y0_, x1_ + 8 + w, y1_)), np.float32)[:, ::-1]
    a = np.clip((RIM - 10 - cyy) / 30, 0, 1) * np.clip(cxx / 45, 0, 1) * np.clip((w - 1 - cxx) / 45, 0, 1)
    return C_PLAIN * (1 - a[..., None]) + beside * a[..., None]


C_SOLID = wax_matte()
C_PLAIN = behind()
C_DARK = unlit()
FLAME = ((COLUMN[0] + COLUMN[1]) / 2 - x0, 92)                    # the flame's middle in this part of the shot
WARM = np.array([255, 165, 70], np.float32)
COLD = np.array([0.60, 0.59, 0.57], np.float32)                   # the room's light on the wax once the flame is out
W2 = candle.part(at("candle/wax.png"))                            # every run of wax, painted on the full candle
_runs = np.load(at("candle/runs.npz"))
RUNS = _runs["mattes"].astype(np.float32) / 255; RUN_AT = _runs["start"]; RUN_BORN = _runs["born"]; RUN_LONG = _runs["long"]


def profile(im, weight):
    """How bright im is at each height where weight is, per colour, smoothed: the flame's light down the candle."""
    w = weight[..., None]
    n = w.sum(axis=1); p = (im * w).sum(axis=1) / np.maximum(n, 1e-3)
    ok = n[:, 0] > 2.0; rows = np.arange(len(p))
    p = np.stack([np.interp(rows, rows[ok], p[ok, c]) for c in range(3)], 1)
    p[RIM - 4:] = p[RIM - 4]
    return np.maximum(ndimage.gaussian_filter1d(p, 7, axis=0, mode="nearest"), 4.0)


_core = np.clip((cxx - (610 - x0)) / 3, 0, 1) * np.clip(((645 - x0) - cxx) / 3, 0, 1) * (cyy > TOP + 6) * (cyy < RIM - 2)
P_CANDLE = profile(C_TALL, _core)
P_WAX = profile(W2, RUNS.max(axis=0) * (cyy > TOP + 6))


def relit(p, d):
    """What to multiply each height by when the flame stands d lower: the light it would have had that far under the flame."""
    rows = np.arange(len(p)); frm = np.clip(rows - d, TOP + 6, len(p) - 1)
    return np.clip(p[frm] / p, 0.6, 2.7)[:, None, :]


def smoke(t, wx, wy):
    """The wisp after the flame: a thread from the wick's tip that climbs, wanders, spreads and thins away."""
    u = t - SNUFF[1] + 0.1
    if u <= 0 or u > 11:
        return None
    h = np.clip(wy - cyy, 0, None)                                 # height above the wick
    born = u - h / 95.0                                             # when that smoke left the wick
    x = wx + h * 0.10 + (3 + h * 0.085) * np.sin(h / 23.0 - u * 1.9) * np.clip(h / 30, 0, 1) + (h * 0.05) * np.sin(h / 61.0 + u * 0.8 + 1.3)
    wide = 1.3 + h * 0.050
    a = np.exp(-((cxx - x) / wide) ** 2) * (1.6 / wide + 0.25)
    a *= 0.75 + 0.25 * np.sin(h / 9.0 - u * 6.0)                    # it comes off in puffs
    a *= (born > 0) * np.clip(born / 0.25, 0, 1) * (cyy <= wy)
    a *= np.clip(1 - born / 7.5, 0, 1) ** 1.5 * np.clip(1 - h / 240.0, 0, 1) ** 0.7       # the wick gives less; the wisp thins as it climbs
    return np.clip(a, 0, 0.8)


def candle_at(t):
    """The candle's part of its shot at t. Wax runs down it from the top as it burns; the flame and the top go down by what has burned.
    Then the flame goes out: the stub cold, its wick, and smoke."""
    d = int(round(burned(t))); u = d / BURNED
    lit = 1 - SM(*SNUFF, t)
    out = C_DARK + (C_PLAIN - C_DARK) * (1 - u)                     # the wall: less of the flame's light as the flame sinks
    glow = 0.30 * u * lit * np.exp(-((cxx - FLAME[0]) ** 2 + (cyy - FLAME[1] - d) ** 2) / 62.0 ** 2)
    out = out + WARM * glow[..., None] * (out / 255 + 0.25)
    age = t - RUN_BORN                                              # each run grows down from where it left the top, slowing as it cools
    grown = (RUN_LONG + 12.0) * (1 - np.exp(-np.clip(age, 0, None) / 1.5))
    r = np.zeros(cyy.shape, np.float32)
    for i in np.nonzero(age > 0)[0]:
        r = np.maximum(r, RUNS[i] * np.clip((RUN_AT[i] + grown[i] - cyy) / 4.0, 0, 1))
    cold = COLD + (1 - COLD) * lit
    src = C_TALL * relit(P_CANDLE, d) * (1 - r[..., None]) + W2 * relit(P_WAX, d) * r[..., None]     # the clean candle, and the painted wax where a run has grown
    src = src * cold
    src = np.where(src > 200, 200 + 55 * (1 - np.exp(-(src - 200) / 55.0)), src)       # the brightest wax rolls off, it does not burn out
    solid = np.maximum(C_SOLID[..., 0], r * (cyy > TOP + 4))
    cut_at = TOP + CAP
    core = np.clip((cxx - (SHAFT[0] - x0) + 2) / 3, 0, 1) * np.clip(((SHAFT[1] - x0) + 2 - cxx) / 3, 0, 1)    # the candle's own width
    a = solid * np.clip((cyy - (TOP + d) - 6 * (1 - core)) / 5, 0, 1) * (cyy < RIM)     # the runs stand a little below the top's edge, rounded off
    a = a[..., None]
    out = out * (1 - a) + np.clip(src, 0, 255) * a
    a = (r * (cyy >= RIM))[RIM:, :, None]                          # the wax on and over the socket
    out[RIM:] = C_TALL[RIM:] * (1 - a) + np.clip(src[RIM:], 0, 255) * a
    # the flame and the candle's top, moved down: the top melts into the shaft under it
    a = C_SOLID[:cut_at, :, 0].copy(); a[:TOP - 1] *= lit
    a[TOP - 1:] *= np.clip((cut_at - np.arange(TOP - 1, cut_at)) / float(CAP), 0, 1)[:, None]
    a = a[..., None]
    top = C_TALL[:cut_at].copy(); top[TOP - 1:] = C_TALL[TOP - 1:cut_at] * cold
    out[d:cut_at + d] = out[d:cut_at + d] * (1 - a) + np.clip(top, 0, 255) * a
    if lit < 1:
        wx, wy = mid_x + 1.0, TOP + d - 8.0                         # the wick's tip
        wick = np.exp(-((cxx - (mid_x + (TOP + d - cyy) * 0.12)) / 1.5) ** 2) * (cyy >= wy) * (cyy <= TOP + d + 1) * (1 - lit)
        out = out * (1 - wick[..., None]) + np.array([24, 18, 14], np.float32) * wick[..., None]
        ember = np.exp(-((cxx - wx) ** 2 + (cyy - wy) ** 2) / 2.2 ** 2) * (1 - lit) * (1 - SM(SNUFF[1], SNUFF[1] + 3.5, t))
        out = out + np.array([255, 120, 40], np.float32) * ember[..., None]
        sm = smoke(t, wx, wy - 1)
        if sm is not None:
            out = out + (np.array([198, 196, 190], np.float32) - out) * sm[..., None]
    return np.clip(out, 0, 255)


# ---- the sheet: the typing bubble, then the pen
def spring(t, start):
    """A pop: nothing, a little over, then its size."""
    u = (t - start) / 0.38
    return 0.0 if u <= 0 else 1.0 if u >= 1 else 1 - math.exp(-6 * u) * math.cos(9 * u)


def bubble(t):
    """The phone's typing bubble, in ink on the sheet's plane: a grey bubble with its two-circle tail and three dots that darken one after another."""
    on = spring(t, BLOOM) * (1 - SM(*GONE, t)) if t < COME - 0.5 else spring(t, COME) * (1 - SM(*GO, t))
    if on <= 0.01 or t >= KAY[0]:
        return None
    start = BLOOM if t < COME - 0.5 else COME
    q = SM(QUIVER[0], QUIVER[0] + 0.3, t) * (1 - SM(QUIVER[1], QUIVER[1] + 0.2, t))
    cx, cy = SP[0] / 2, SP[1] / 2                                   # it does not shake: its trembling is the dots going round
    tall = 2.6                                                       # the sheet lies at an angle: drawn taller, it is seen as the phone shows it
    bw, bh = 150 * on, 62 * on * tall                                # half the bubble's width and height
    im = Image.new("RGBA", SP, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    grey = (112, 108, 102, 150)
    d.rounded_rectangle([cx - bw, cy - bh, cx + bw, cy + bh], radius=min(bw, bh / tall * 1.0) if bh / tall < bw else bw, fill=grey)
    d.ellipse([cx - bw - 6 * on, cy + bh - 34 * on * tall, cx - bw + 38 * on, cy + bh + 6 * on * tall], fill=grey)
    d.ellipse([cx - bw - 34 * on, cy + bh + 2 * on * tall, cx - bw - 12 * on, cy + bh + 13 * on * tall], fill=grey)
    for i in range(3):
        ph = ((t - start) / CYCLE - i * 0.16) % 1.0
        pulse = 0.5 - 0.5 * math.cos(2 * math.pi * min(ph / 0.42, 1.0))      # each dot darkens and swells in turn, then rests
        r = 19 * on * (1 + (0.14 + 0.24 * q) * pulse)             # on 'trembled' the wave through the dots runs deeper
        x = cx + (i - 1) * 78 * on
        d.ellipse([x - r, cy - r * tall, x + r, cy + r * tall], fill=(38, 30, 26, int(95 - 35 * q + (150 + 35 * q) * pulse)))
    return im.filter(ImageFilter.GaussianBlur(0.8))


def blots():
    """The painted blots, each by itself, largest first, on the fine plane."""
    a = np.asarray(view.to_plane(Image.open(at("letter/blots.png")).convert("L")), np.float32) / 255
    lab, n = ndimage.label(a > 0.3)
    size = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
    out = [(sz, ndimage.binary_dilation(lab == i, iterations=3) * a) for i, sz in enumerate(size, 1) if 12 <= sz < 2500]     # the small marks: not the letter
    return [np.asarray(Image.fromarray((b[1] * 255).astype(np.uint8)).resize(HI, Image.LANCZOS), np.float32) / 255 for b in sorted(out, key=lambda b: -b[0])]


BLOTS = blots()
WRITING = letter.Writing(KAY[1] - KAY[0])
# the border: three orders of detail in one flow, each beginning before the last ends; then its colour
_d = ARP[1] - ARP[0]
SPANS = [(ARP[0], ARP[0] + 0.32 * _d), (ARP[0] + 0.14 * _d, ARP[0] + 0.72 * _d), (ARP[0] + 0.42 * _d, ARP[1])]
PAINT = (ARP[0] + 0.5 * _d, ARP[1] + 1.6)
BORDER = border.Border(SPANS)
# the border's canvas on the fine plane: where it lay in the view from straight above
fb = [round(((BORDER_AT[k] - (W, H)[k % 2] / 2) / view.UNIT + SP[k % 2] / 2) * letter.Z) for k in range(4)]


def on_hi(a):
    out = Image.new(a.mode, HI, 0 if a.mode == "L" else (200, 200, 200))
    out.paste(a.resize((fb[2] - fb[0], fb[3] - fb[1]), Image.LANCZOS), (fb[0], fb[1]))
    return out


TINT = on_hi(Image.fromarray(np.load(at("border/tint.npy")), "RGB"))        # the paint: 200 is bare paper
rng = np.random.default_rng(3)
soak = ndimage.gaussian_filter(rng.standard_normal((HI[1] // 8, HI[0] // 8)).astype(np.float32), 5)
soak = np.asarray(Image.fromarray((soak - soak.min()) / (soak.max() - soak.min())).resize(HI, Image.BICUBIC), np.float32)
hy, hx = np.mgrid[0:HI[1], 0:HI[0]]
ROUND_HI = ((np.arctan2((hy - HI[1] / 2) / HI[1], (hx - HI[0] / 2) / HI[0]) + 3 * math.pi / 4) % (2 * math.pi)) / (2 * math.pi)
ARRIVE = (0.65 * ROUND_HI + 0.35 * soak).astype(np.float32)        # when the colour reaches each place: round the border, in patches


def written(t):
    """What the pen has put on the sheet by t, on the fine plane: the ink, how wet it is, and the paint under it (or None)."""
    a, wet = WRITING.ink(t - KAY[0])
    for i, blot in enumerate(BLOTS):                               # the pen lifts from the tail: a blot falls there, then two flecks
        start = KAY[1] + 0.05 + 0.16 * i
        grow = SM(start, start + 0.22, t)
        if grow > 0:
            a = np.maximum(a, np.clip(blot * 3 * grow - (1 - grow) * 1.2, 0, 1) * np.clip(blot * 1.5, 0, 1))
            wet = np.maximum(wet, (blot > 0.2) * (1 - SM(start, start + 1.0, t)))
    a = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); wet = Image.fromarray((np.clip(wet, 0, 1) * 255).astype(np.uint8))
    tint = None
    if t >= ARP[0]:
        b = on_hi(Image.fromarray(BORDER.at(t)))
        a = Image.fromarray(np.maximum(np.asarray(a), (np.asarray(b) * 0.92).astype(np.uint8)))
        p = SM(PAINT[0], PAINT[1], t)
        if p > 0:
            k = np.clip((p * 1.15 - ARRIVE) / 0.15, 0, 1)[..., None]
            tint = Image.fromarray((200 + (np.asarray(TINT, np.float32) - 200) * k).astype(np.uint8), "RGB")
    return a, wet, tint


# ---- a frame
def flame(t):
    """How much of a candle's light the room has at t: all of it, none after the candle has burned out, all of it again for the K."""
    return 1 - SM(*DARK, t) + SM(*RELIT, t)


def room(t):
    """The picture as it stands at t, by the light it has then."""
    im = BIG.copy()
    view.hang(im, sung(t))
    for piece, to, matte in (glass(t), view.placed("candle", CANDLE_AT, candle_at(t))):
        im.paste(piece, to, matte)
    layer = bubble(t)
    if layer is not None:
        lay = layer.transform((view.bx1 - view.bx0, view.by1 - view.by0), Image.PERSPECTIVE, view.LAY.tolist(), Image.BICUBIC)
        im.paste(lay, (view.bx0, view.by0), lay)
    return light.lit(im, 0 if t > DARK[1] else t, flame(t))    # the candle out of sight is a fresh one: its flame stands where the first one's did


def quad(v, aspect=W / H):
    """A view's corners in the picture."""
    if v is ABOVE:
        return ABOVE
    x, y, z = v
    h = MH / z; w = h * aspect
    x = min(max(x, w / 2), MW - w / 2); y = min(max(y, h / 2), MH - h / 2)
    return [((x - w / 2) * S, (y - h / 2) * S), ((x + w / 2) * S, (y - h / 2) * S), ((x + w / 2) * S, (y + h / 2) * S), ((x - w / 2) * S, (y + h / 2) * S)]


def drawn_back(q, t):
    u = SM(ENTER[0] - 0.4, ENTER[0] + SLIDE + 0.6, t)
    if u <= 0:
        return q
    cx = sum(p[0] for p in q) / 4; cy = sum(p[1] for p in q) / 4; k = 1 + (BACK - 1) * u
    return [(cx + (p[0] - cx) * k, cy + (p[1] - cy) * k) for p in q]


def corners(i, t):
    """The corners in the picture of what shot i sees at t."""
    s, a, b, _ = SHOTS[i]
    e = SHOTS[i + 1][0] + SHOTS[i + 1][3] if i + 1 < len(SHOTS) else END
    u = SM(*CRANE[i], t) if i in CRANE else (lambda v: 0.5 * v + 0.5 * v * v * (3 - 2 * v))(min(1.0, (t - s) / (e - s)))   # a move eases in and out
    q = [(p[0] + (r[0] - p[0]) * u, p[1] + (r[1] - p[1]) * u) for p, r in zip(quad(a), quad(b))]
    return drawn_back(q, t) if i == len(SHOTS) - 1 else q


def upright(im, out, q):
    """The wall and the table's front stand upright: each keeps its shape and meets the table top along its edge.
    Only the table top lies flat, so only it takes the perspective of a view from above."""
    G = np.linalg.inv(np.array(list(solve(SCREEN, q)) + [1.0]).reshape(3, 3))            # the picture to the screen
    def to(x, y):
        v = G @ (x, y, 1.0); return v[0] / v[2], v[1] / v[2]
    for edge, above in ((EDGES[0], True), (EDGES[1], False)):
        (X1, Y), (X2, _) = to(1000.0, edge), to(3000.0, edge)
        k = 2000.0 / (X2 - X1)                                     # picture pixels to a screen pixel along the edge
        row = int(math.ceil(Y)) if above else int(math.floor(Y))
        if (above and row <= 0) or (not above and row >= H):
            continue
        flat = im.transform((W, H), Image.AFFINE, (k, 0, 1000.0 - k * X1, 0, k, edge - k * Y), Image.BICUBIC)
        box = (0, 0, W, min(row, H)) if above else (0, max(row, 0), W, H)
        out.paste(flat.crop(box), box[:2])


def see(im, i, t):
    q = corners(i, t)
    out = view.window(im, q)
    upright(im, out, q)
    if i == len(SHOTS) - 1 and t >= KAY[0]:
        out = view.lay_ink(out, q, *written(t))
    return out


def panels(im, out, t):
    """The ending's split screen: a panel a voice, each in on its entry. Soprano and tenor in the left column, alto and bass in the right."""
    if t < ENTER[0]:
        return
    d = ImageDraw.Draw(out)
    for col, (top, low) in enumerate(((0, 2), (1, 3))):
        slide = SM(ENTER[top], ENTER[top] + SLIDE, t)          # the column comes in from its side
        split = SM(ENTER[low], ENTER[low] + SLIDE, t)          # then splits for its second voice
        if slide <= 0:
            continue
        x = round(-PW + PW * slide) if col == 0 else round(W - PW * slide)
        for who, y0, y1 in ((top, 0, H - (H // 2) * split), (low, H - (H // 2) * split, H)):
            y0, y1 = round(y0), round(y1)
            if y1 - y0 < 2:
                continue
            ph = y1 - y0
            if who == top:
                q = quad((FACES[who][0], FACES[who][1], TALL + (HALF - TALL) * split), PW / ph)
            else:               # the rising panel shows its singer whole from the start: fixed zoom, only its window grows
                h = MH / HALF * ph / (H / 2); w = MH / HALF * PW / (H / 2)
                cx, cy = FACES[who]; top_y = cy - MH / HALF / 2
                q = [((cx - w / 2) * S, top_y * S), ((cx + w / 2) * S, top_y * S), ((cx + w / 2) * S, (top_y + h) * S), ((cx - w / 2) * S, (top_y + h) * S)]
            pane = im.transform((PW, ph), Image.PERSPECTIVE, solve([(0, 0), (PW, 0), (PW, ph), (0, ph)], q).tolist(), Image.BICUBIC)
            out.paste(pane, (x, y0))
            d.rectangle([x, y0, x + PW - 1, y1 - 1], outline=(18, 12, 8), width=3)


def scene(t):
    """The room through the camera at t seconds of the song."""
    im = room(t)
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t)
    out = see(im, i, t)
    fade = SHOTS[i][3]
    if i and fade and t < SHOTS[i][0] + fade:
        out = Image.blend(see(im, i - 1, t), out, SM(SHOTS[i][0], SHOTS[i][0] + fade, t))
    panels(im, out, t)
    dim = 0.9 + 0.1 * flame(t)                                    # with no candle the whole picture is a little darker
    return light.lens(out.point(lambda v: v * dim), int(t * FPS))


OPENING = title.Opening(view.window(BIG, quad((1172, 680, 3.6))))    # the envelope lies on the table by the sheet
CLOSING = card.card()


def frame(t):
    """The film at t seconds. The song starts with it: the envelope is over the first line."""
    if t < OPEN:
        return OPENING.at(t, OPEN + MELT)
    out = scene(t)
    if t < OPEN + MELT:
        out = Image.blend(OPENING.at(t, OPEN + MELT), out, SM(OPEN, OPEN + MELT, t))
    if t > CARD[0]:
        out = Image.blend(out, CLOSING, SM(*CARD, t))
    return out


def render(path, seconds=END):
    """The film's first seconds (all of it by default) with the song, as an mp4. The colour is marked as what it is (BT.709, video range),
    so that every player shows the same picture."""
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", at("song/mix.wav"),
                           "-filter_complex", "[1:a]apad[a]", "-map", "0:v", "-map", "[a]", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                           "-c:a", "aac", "-b:a", "192k", "-t", "%.3f" % seconds, path], stdin=subprocess.PIPE)
    for n in range(int(seconds * FPS)):
        ff.stdin.write(frame(n / FPS).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg failed")


def stills(path, times):
    """Small frames at the given times, side by side four to a row: a look at the film without playing it."""
    tiles = [frame(t).resize((480, 270), Image.LANCZOS) for t in times]
    sheet = Image.new("RGB", (480 * 4, 270 * ((len(times) + 3) // 4)))
    for k, im in enumerate(tiles):
        sheet.paste(im, ((k % 4) * 480, (k // 4) * 270))
    sheet.save(path)


def still(path, t):
    """One frame, full size."""
    frame(t).save(path, quality=95)
