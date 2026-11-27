# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""Pictures that explain the film: what a mask covers, where the camera looks, what the light does, when things happen.
None of them is in the film. They are drawn for the notebook, from the same numbers the film uses."""
import json, wave
import numpy as np
from PIL import Image, ImageDraw
from . import card, light, song
from .measures import CANDLE_AT, GLASS_AT, PORTRAIT
from .steps import at

INK, PAPER, RED, BLUE, GREY = (29, 31, 32), (246, 244, 239), (220, 42, 108), (40, 90, 170), (150, 150, 146)
VOICES = ["soprano", "alto", "tenor", "bass"]


def words(size=20, weight="Regular"):
    return card.face(size, weight)


def masked(picture, mask):
    """A picture with a mask laid over it in red: the painter may change only what is red."""
    im = Image.open(at(picture)).convert("RGB")
    m = Image.open(at(mask)).convert("L").resize(im.size)
    red = Image.new("RGB", im.size, RED)
    return Image.composite(Image.blend(im, red, 0.6), im, m)


def sound(file):
    with wave.open(file) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()).mean(axis=1), w.getframerate()


def wave_row(d, x, rate, t0, t1, box, colour):
    """A sound's outline between t0 and t1 seconds, drawn in a box."""
    x0, y0, x1, y1 = box; mid = (y0 + y1) / 2
    for px in range(x0, x1):
        a = int((t0 + (t1 - t0) * (px - x0) / (x1 - x0)) * rate); b = int((t0 + (t1 - t0) * (px + 1 - x0) / (x1 - x0)) * rate)
        peak = float(np.abs(x[a:max(b, a + 1)]).max()) if a < len(x) else 0.0
        h = min(peak, 1.0) * (y1 - y0) / 2 * 0.94
        d.line([px, mid - h, px, mid + h], fill=colour)


def sung(t0=0.0, t1=11.4):
    """The four voices, each alone, with the score's own times laid over them: a line at every syllable's beat, and the breaths.
    The lines were worked out from the score before any sound existed. The sound starts on them."""
    Wd, left, row = 1800, 110, 120
    im = Image.new("RGB", (Wd, 70 + row * 4 + 30), PAPER); d = ImageDraw.Draw(im)
    X = lambda t: left + (t - t0) / (t1 - t0) * (Wd - left - 20)
    told = json.load(open(at("song/timing.json")))
    for v, name in enumerate(VOICES):
        y = 70 + row * v
        x, rate = sound(at(f"song/{name}.wav"))
        for start, long in told["parts"][v]["breaths"]:
            a, b = start / told["rate"], (start + long) / told["rate"]
            if t0 <= a <= t1:
                d.rectangle([X(a), y + 4, X(b), y + row - 4], fill=(214, 226, 240))
        wave_row(d, x * 2.2, rate, t0, t1, (left, y, Wd - 20, y + row), INK)
        d.text((12, y + row / 2 - 12), name, font=words(20, "Medium"), fill=INK)
        for start, long, word in song.syllables(v):
            if t0 <= start <= t1:
                d.line([X(start), y + 2, X(start), y + row - 2], fill=RED, width=1)
    seen, free = None, 0
    for start, long, word in song.syllables(0):                    # the words once, over the soprano
        if t0 <= start <= t1 and X(start) >= free:
            said = word if word != seen else "-"
            d.text((X(start) + 3, 38), said, font=words(19), fill=RED); seen = word; free = X(start) + 9 + d.textlength(said, font=words(19))
    d.text((left, 8), "red: each syllable's beat, from the score     blue: a breath, as Lip Service reports it", font=words(18), fill=GREY)
    for s in range(int(t0), int(t1) + 1):
        d.text((X(s) - 4, 70 + row * 4 + 4), f"{s}s", font=words(16), fill=GREY)
    return im


def cameras():
    """The room's picture with every shot's window on it: where it starts (thin) and where it ends (thick), numbered in order."""
    from . import film
    k = 1800 / film.BIG.width
    im = film.room(4.0).resize((1800, round(film.BIG.height * k)), Image.LANCZOS); d = ImageDraw.Draw(im)
    colours = [(255, 210, 90), (120, 220, 255), (255, 140, 160), (160, 255, 160), (255, 170, 80), (200, 170, 255), (255, 255, 255), (255, 120, 120)]
    for i, (s, a, b, _) in enumerate(film.SHOTS):
        for v, width in ((a, 1), (b, 4)):
            q = [(x * k, y * k) for x, y in film.quad(v)]
            d.line(q + [q[0]], fill=colours[i], width=width)
        q = film.quad(b)
        d.text((q[0][0] * k + 8, q[0][1] * k + 4), str(i + 1), font=words(30, "SemiBold"), fill=colours[i])
    return im


def strip(make, times, label="%.0f s"):
    """One thing at several moments, side by side."""
    tiles = [make(t) for t in times]
    h = 400; tiles = [im.resize((round(im.width * h / im.height), h), Image.LANCZOS) for im in tiles]
    out = Image.new("RGB", (sum(im.width + 8 for im in tiles) - 8, h + 34), PAPER); d = ImageDraw.Draw(out); x = 0
    for im, t in zip(tiles, times):
        out.paste(im, (x, 34)); d.text((x + 4, 5), label % t, font=words(20), fill=INK); x += im.width + 8
    return out


def candle(times=(0, 12, 22, 27, 30, 31.5, 34)):
    """The candle's part of its shot through the film: one painting of a tall candle, burned by code."""
    from . import film
    return strip(lambda t: Image.fromarray(film.candle_at(t).astype(np.uint8)), times)


def wine(times=(0, 7, 13, 19, 25, 31)):
    """The glass through the film: two paintings, full and empty, and a surface that code moves between them."""
    from . import film
    def glass(t):
        piece, _, _ = film.glass(t); return piece
    return strip(glass, times)


def lips(v=0, t0=0.3, n=9):
    """One singer on the first syllables of the song, a frame at the middle of each, the syllable written over it."""
    from . import film
    syl = song.syllables(v)[:n]
    tiles = [(film.singers(s + l / 2).crop((v * PORTRAIT[0], 60, (v + 1) * PORTRAIT[0], 520)), w, s) for s, l, w in syl]
    out = Image.new("RGB", (sum(t[0].width + 6 for t in tiles) - 6, tiles[0][0].height + 60), PAPER); d = ImageDraw.Draw(out); x = 0
    for im, w, s in tiles:
        out.paste(im, (x, 60)); d.text((x + 6, 4), w, font=words(26, "Medium"), fill=RED); d.text((x + 6, 34), "%.2f s" % s, font=words(17), fill=GREY); x += im.width + 6
    return out


def lighting(t=4.0):
    """The room as painted; the flame's light by itself; the room with that light on it."""
    from . import film
    im = film.BIG.copy(); film.view.hang(im, film.sung(t))
    small = lambda p: p.resize((p.width // 4, p.height // 4), Image.LANCZOS)
    return small(im), small(light.light_map(im.size, t)), small(light.lit(im, t, 1))


def faces(t=9.0):
    """The singers as the model gave them, and as paint on canvas lit from the right."""
    from . import film
    a = film.singers(t)
    return a, light.canvas(a)


def schedule():
    """The whole film on one line of time: the song's sound, its eight lines, what happens in the room, and where the camera is.
    Every mark is placed from a beat of the score."""
    from . import film
    Wd, left = 1800, 20
    end = film.END
    X = lambda t: left + t / end * (Wd - 2 * left)
    im = Image.new("RGB", (Wd, 520), PAPER); d = ImageDraw.Draw(im)
    x, rate = sound(at("song/mix.wav"))
    wave_row(d, x * 2.0, rate, 0, end, (left, 60, Wd - left, 170), INK)
    for n, (line, *_) in enumerate(song.LINES):                    # the eight lines, at their beats
        t = film.T(film.LINE(n))
        d.line([X(t), 40, X(t), 175], fill=RED)
        d.text((X(t) + 4, 38), line.replace("-", "")[:19], font=words(13), fill=RED)
    d.text((left, 6), "the song: each line begins on the beat the score gives it (eight beats a line, 92 beats a minute)", font=words(18), fill=GREY)
    # the room
    y = 205
    d.text((left, y - 22), "the room", font=words(18, "Medium"), fill=INK)
    events = [("envelope", 0, film.OPEN + film.MELT), ("dots come", film.BLOOM, film.QUIVER[0]), ("tremble", *film.QUIVER), ("go", *film.GONE),
              ("come", film.COME, film.GO[0]), ("go", *film.GO), ("pen: the K", *film.KAY), ("the border is drawn", *film.ARP), ("card", film.CARD[0], end),
              ("candle burns", 2, 29.5), ("out", *film.SNUFF), ("dark", film.DARK[0], film.RELIT[1]), ("wine drunk", 7, 19), ("drunk", 24.5, 31)]
    rows = [0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 1, 1, 2, 2]
    for (name, a, b), r in zip(events, rows):
        yy = y + r * 34
        d.rectangle([X(a), yy, max(X(b), X(a) + 3), yy + 26], fill=(226, 222, 212), outline=INK)
        if d.textlength(name, font=words(15)) + 6 < max(X(b) - X(a), 30):
            d.text((X(a) + 4, yy + 3), name, font=words(15), fill=INK)
    for i, t in enumerate(film.ENTER):                             # the coda's four entries: a panel slides in on each
        d.line([X(t), y - 4, X(t), y + 30], fill=BLUE, width=2)
    d.text((X(film.ENTER[3]) + 6, y + 3), "a voice enters, a panel with it", font=words(15), fill=BLUE)
    # the camera
    y = 340
    d.text((left, y - 22), "the camera", font=words(18, "Medium"), fill=INK)
    names = ["glass to sheet", "singers", "sheet", "glass", "flame through wine", "sheet", "room, then singers", "down to the sheet; the K; four panels"]
    for i, (s, _, _, fade) in enumerate(film.SHOTS):
        e = film.SHOTS[i + 1][0] if i + 1 < len(film.SHOTS) else film.CARD[1]
        d.rectangle([X(s), y + (i % 2) * 34, X(e), y + (i % 2) * 34 + 26], fill=(214, 226, 240), outline=INK)
        d.text((X(s) + 4, y + (i % 2) * 34 + 3), f"{i + 1} {names[i]}", font=words(15), fill=INK)
    for s in range(0, int(end) + 1, 5):
        d.line([X(s), 440, X(s), 448], fill=GREY); d.text((X(s) - 6, 452), f"{s}s", font=words(16), fill=GREY)
        d.text((X(s) - 14, 478), "beat %.0f" % (s * song.BPM / 60), font=words(13), fill=GREY)
    return im
