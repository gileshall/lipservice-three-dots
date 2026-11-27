# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The closing card: who sang it, and where to find how it was made. Lip Service's own paper, ink, red and type."""
import os
from PIL import Image, ImageDraw, ImageFont
from .steps import ROOT
from .view import H, W

FONT = os.path.join(ROOT, "assets", "fonts", "Outfit.ttf")
LOCKUP = os.path.join(ROOT, "assets", "lockup.png")
PAPER, INK, RED = (0xF6, 0xF4, 0xEF), (0x1D, 0x1F, 0x20), (0xDC, 0x2A, 0x6C)
SITE = "lipservice.dev"
REPOSITORY = "github.com/gileshall/lipservice-three-dots"
QR = True                                         # the repository's address as a code, for a viewer at a television, who cannot click


def face(size, weight):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.BASIC); f.set_variation_by_name(weight); return f


def code(address, size):
    """The address as a QR code in the card's own ink. It holds the address itself: no shortener, nothing that counts who scans."""
    import qrcode
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data("https://" + address); q.make()
    m = q.get_matrix(); cell = size // len(m)
    im = Image.new("RGB", (cell * len(m), cell * len(m)), PAPER); d = ImageDraw.Draw(im)
    for y, row in enumerate(m):
        for x, on in enumerate(row):
            if on:
                d.rectangle([x * cell, y * cell, (x + 1) * cell - 1, (y + 1) * cell - 1], fill=INK)
    return im


def card():
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    lock = Image.open(LOCKUP); lock = lock.resize((520, round(lock.height * 520 / lock.width)), Image.LANCZOS)
    im.paste(lock, (110, 150), lock)
    y = 150 + lock.height + 56
    for words, f, colour, gap in (("Sung by Lip Service", face(40, "SemiBold"), INK, 10), (SITE, face(34, "Medium"), RED, 44),
                                  ("How it was made", face(26, "Regular"), INK, 10), (REPOSITORY, face(30, "Medium"), RED, 0)):
        b = d.textbbox((0, 0), words, font=f); d.text((112, y - b[1]), words, font=f, fill=colour); y += b[3] - b[1] + gap
    faint = tuple(int(p * 0.45 + i * 0.55) for p, i in zip(PAPER, INK))
    d.text((112, 640), "Paintings Krea 2. Portraits Wan 2.2 S2V. ComfyUI.", font=face(19, "Regular"), fill=faint)
    if QR:
        c = code(REPOSITORY, 190)
        im.paste(c, (760, y - c.height))                          # its foot on the address's own line
    return im
