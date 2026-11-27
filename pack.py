# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""pack.py WORK OUT.tar: everything the film's steps have made, as one file, with each step's recipe beside it.

This is what `./run.sh --made` fetches. With it in place every painted and sung step is found already made, and only the film
itself is rendered: no ComfyUI and no card. Left out: the film and what is cut from it, which are made again, and the singers'
frames unpacked for speed. Prints the sha256 that made.json must carry."""
import hashlib, os, sys, tarfile

work, out = sys.argv[1], sys.argv[2]
made = os.path.join(work, "made")
LEFT_OUT = ("three_dots.mp4", "three_dots_youtube.mp4", "stills.png", "captions.srt")
names = sorted(os.path.relpath(os.path.join(d, f), made) for d, _, files in os.walk(made) for f in files)
names = [n for n in names if not n.endswith(".rgb") and not n.startswith(LEFT_OUT)]


def plain(info):
    info.uid = info.gid = 0; info.uname = info.gname = ""; info.mtime = 0; info.mode = 0o644
    return info


with tarfile.open(out, "w") as tar:                 # not compressed: pictures and clips already are
    for n in names:
        tar.add(os.path.join(made, n), arcname=n, filter=plain)
h = hashlib.sha256(open(out, "rb").read()).hexdigest()
print(len(names), "files,", os.path.getsize(out), "bytes")
print("sha256", h)
