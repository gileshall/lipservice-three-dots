# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""What a step of the film is: something made once, kept, and checked.

Every step writes one file under work/made. It is made again only when its recipe changes: the
graph or the numbers that make it, or any file it is made from. A painted picture is then held
against the picture the film was built on (approved/), because the film's measurements were
taken from those pictures: where the candle stands, where the sheet's corners are.
"""
import hashlib, json, os, shutil
import numpy as np
from PIL import Image
from . import comfy, graphs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.environ.get("THREE_DOTS_WORK", os.path.join(ROOT, "work"))
MADE = os.path.join(WORK, "made")
APPROVED = os.path.join(ROOT, "approved")
NEAR = 2.0          # a repainted picture may differ from the approved one by this much (mean, of 255, at a quarter size)


def at(name):
    return os.path.join(MADE, name)


def sha(file):
    h = hashlib.sha256()
    with open(file, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def step(name, recipe, needs, make):
    """Make made/NAME by make(path) unless it stands already, made by this recipe from these files."""
    path = at(name)
    said = json.dumps({"recipe": recipe, "needs": {n: sha(at(n)) for n in needs}}, sort_keys=True, default=str)
    if os.path.exists(path) and os.path.exists(path + ".recipe") and open(path + ".recipe").read() == said:
        print("kept  ", name)
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    make(path)
    with open(path + ".recipe", "w") as f:
        f.write(said)
    print("made  ", name)
    return path


def small(file):
    im = Image.open(file).convert("RGB")
    return np.asarray(im.resize((im.width // 4, im.height // 4), Image.BOX), np.float32)


def check(name):
    """Hold a made picture against the approved one. Stops the film if it is another picture."""
    want = os.path.join(APPROVED, name)
    far = float(np.abs(small(at(name)) - np.asarray(Image.open(want).convert("RGB"), np.float32)).mean())
    if far > NEAR:
        raise SystemExit(f"{name} is not the picture the film was measured on: it differs by {far:.2f} (the limit is {NEAR}). See the README, 'When a picture comes out different'.")
    print(f"       {name} is {far:.2f} from the approved picture")


def run(name, graph, needs):
    def make(path):
        shutil.copyfile(comfy.run(graph)["save"], path)
    return step(name, graph, needs, make)


def paint(name, prompt, size, seed):
    """A picture from words."""
    run(name, graphs.paint(prompt, size[0], size[1], seed, "three_dots/" + name[:-4]), [])
    check(name)
    return at(name)


def repaint(name, start, prompt, strength, seed, mask=None):
    """A picture already made, repainted (where the mask is white, if there is one)."""
    g = graphs.repaint(comfy.give(at(start), start), mask and comfy.give(at(mask), mask), prompt, strength, seed, "three_dots/" + name[:-4])
    run(name, g, [start] + ([mask] if mask else []))
    check(name)
    return at(name)


def sing(name, still, box, stem, prompt, frames):
    """A portrait that sings a voice."""
    g = graphs.sing(comfy.give(at(still), still), box, comfy.give(at(stem), stem), prompt, frames, "three_dots/" + name[:-4])
    return run(name, g, [still, stem])


def work(name, make, needs=(), **numbers):
    """A file made by the film's own code. make(path, **numbers)."""
    return step(name, {"by": make.__module__ + "." + make.__name__, **numbers}, list(needs), lambda path: make(path, **numbers))


def approve(name):
    """Take a made picture as the approved one. Run by hand, when a picture is meant to change."""
    os.makedirs(os.path.dirname(os.path.join(APPROVED, name)), exist_ok=True)
    Image.fromarray(small(at(name)).round().astype(np.uint8)).save(os.path.join(APPROVED, name))


def show(*pictures, tall=None):
    """In a notebook, pictures side by side at one height; at a terminal, nothing. A picture is a made file's name, or a picture itself."""
    try:
        get_ipython
    except NameError:
        return
    import io
    from IPython.display import Image as Shown, display
    ims = []
    for p in pictures:                                            # a name, a picture, or something that draws one or several when asked
        p = p() if callable(p) else p
        ims += [(Image.open(at(q)) if isinstance(q, str) else q).convert("RGB") for q in (p if isinstance(p, tuple) else (p,))]
    tall = tall or (420 if len(ims) > 1 else 560)
    ims = [im.resize((round(im.width * tall / im.height), tall), Image.LANCZOS) for im in ims]
    row = Image.new("RGB", (sum(im.width for im in ims) + 12 * (len(ims) - 1), tall), "white")
    x = 0
    for im in ims:
        row.paste(im, (x, 0)); x += im.width + 12
    data = io.BytesIO(); row.save(data, "JPEG", quality=88)
    display(Shown(data=data.getvalue()))


def listen(name, start=0.0, seconds=None):
    """In a notebook, a player for a made sound (all of it, or some seconds of it); at a terminal, nothing."""
    try:
        get_ipython
    except NameError:
        return
    import subprocess
    from IPython.display import Audio, display
    cut = ["-ss", str(start)] + (["-t", str(seconds)] if seconds else [])
    mp3 = subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", at(name), "-f", "mp3", "-b:a", "128k", "-"], check=True, capture_output=True).stdout
    display(Audio(mp3, embed=True))
