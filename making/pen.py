# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""A hand writing with a pen. hand() makes a stroke's samples as a hand would; Pen draws samples and reads the canvas.

The pen is libmypaint, the brush engine of the MyPaint painting program, with its stock brushes.
pen.c is the few calls the film needs of it, built here the first time it is wanted.
"""
import ctypes, os, re, subprocess
import numpy as np
from scipy import ndimage
from .steps import WORK


def config(*args):
    return subprocess.run(["pkg-config", *args], check=True, capture_output=True, text=True).stdout.split()


def built():
    """pen.c as a library beside the work."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pen.c")
    lib = os.path.join(WORK, "libpen.so")
    if not os.path.exists(lib) or os.path.getmtime(lib) < os.path.getmtime(src):
        os.makedirs(WORK, exist_ok=True)
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", lib, src, *config("--cflags", "--libs", "libmypaint")], check=True)
    return lib


LIB = ctypes.CDLL(built())
LIB.canvas_new.restype = ctypes.c_void_p; LIB.canvas_new.argtypes = [ctypes.c_int, ctypes.c_int]
LIB.canvas_read.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
LIB.brush_load.restype = ctypes.c_void_p; LIB.brush_load.argtypes = [ctypes.c_char_p]
LIB.brush_set.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_float]
LIB.brush_lift.argtypes = [ctypes.c_void_p]
LIB.brush_draw.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
BRUSHES = config("--variable=brushesdir", "mypaint-brushes-2.0")[0]


def settings():
    """Each brush setting's number, from the library's own header."""
    for d in config("--cflags-only-I", "libmypaint"):
        h = os.path.join(d[2:], "mypaint-brush-settings-gen.h")
        if os.path.exists(h):
            src = open(h).read()
            body = src[src.index("typedef enum {"):src.index("MYPAINT_BRUSH_SETTINGS_COUNT")]
            return {n.lower(): i for i, n in enumerate(re.findall(r"MYPAINT_BRUSH_SETTING_(\w+)", body))}
    raise FileNotFoundError("mypaint-brush-settings-gen.h")


SET = settings()


class Pen:
    def __init__(self, w, h, brush, **over):
        self.w, self.h = w, h
        self.canvas = LIB.canvas_new(w, h)
        text = open(os.path.join(BRUSHES, brush)).read().encode()
        self.brush = LIB.brush_load(text)
        if not self.brush:
            raise ValueError("brush did not load: " + brush)
        for k, v in over.items():
            LIB.brush_set(self.brush, SET[k], v)
        self.buf = np.zeros((h, w, 4), np.uint8)

    def lift(self):
        LIB.brush_lift(self.brush)

    def draw(self, samples):
        s = np.ascontiguousarray(samples, np.float32)
        if len(s):
            LIB.brush_draw(self.brush, self.canvas, s.ctypes.data, len(s))

    def read(self):
        LIB.canvas_read(self.canvas, self.buf.ctypes.data)
        return self.buf.copy()


def resample(path, step):
    p = np.array(path, np.float32)
    seg = np.hypot(*np.diff(p, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
    u = np.arange(0, s[-1], step)
    return np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)


def hand(path, seconds, rate=240, press=0.85):
    """One stroke as a hand makes it: the path rounded, slower where it bends and at its two ends, pressure coming on and easing off.
    Returns rows of time, x, y, pressure."""
    p = resample(path, 1.0)
    p = np.stack([ndimage.gaussian_filter1d(p[:, 0], 34, mode="nearest"), ndimage.gaussian_filter1d(p[:, 1], 34, mode="nearest")], 1)
    p = resample(p, 0.5)
    d = np.gradient(p, axis=0); ang = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    bend = np.abs(ndimage.gaussian_filter1d(np.gradient(ang), 12))
    n = len(p); pos = np.arange(n) / (n - 1)
    slow = 1 + 55 * bend + 2.2 * np.exp(-pos / 0.05) + 1.6 * np.exp(-(1 - pos) / 0.07)       # time spent at each point
    clock = np.concatenate([[0], np.cumsum(slow[:-1])]); clock = clock / clock[-1] * seconds
    t = np.arange(0, seconds, 1 / rate)
    x, y = np.interp(t, clock, p[:, 0]), np.interp(t, clock, p[:, 1])
    u = np.interp(t, clock, pos)
    pr = press * np.clip(u / 0.04, 0.15, 1) * np.clip((1 - u) / 0.06, 0.25, 1)
    return np.stack([t, x, y, pr], 1)
