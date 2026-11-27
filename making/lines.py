# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""A pen drawing as the strokes that made it. thin() pares the ink to lines one pixel wide; paths() follows them; joined() makes one stroke of two that run on."""
import numpy as np
from scipy import ndimage


def thin(m):
    """Zhang and Suen's thinning."""
    m = m.astype(np.uint8).copy()
    def nb(a):
        p = np.pad(a, 1)
        return [p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:], p[2:, 2:], p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2], p[:-2, :-2]]   # P2..P9
    while True:
        changed = False
        for step in (0, 1):
            P = nb(m); B = sum(P)
            A = sum(((P[i] == 0) & (P[(i + 1) % 8] == 1)) for i in range(8))
            if step == 0:
                c = (P[0] * P[2] * P[4] == 0) & (P[2] * P[4] * P[6] == 0)
            else:
                c = (P[0] * P[2] * P[6] == 0) & (P[0] * P[4] * P[6] == 0)
            kill = (m == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if kill.any():
                m[kill] = 0; changed = True
        if not changed:
            return m.astype(bool)


def paths(sk, least=6):
    """The skeleton's lines as lists of (x, y), each from an end or a meeting of lines to the next."""
    sk = sk.copy(); h, w = sk.shape
    p = np.pad(sk.astype(np.int8), 1)
    ring = [p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:], p[2:, 2:], p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2], p[:-2, :-2]]
    cross = sum(((ring[i] == 0) & (ring[(i + 1) % 8] == 1)) for i in range(8))      # how many separate lines leave the pixel
    node = sk & (cross != 2)
    todo = sk.copy()
    steps = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    out = []
    def walk(y, x, py, px):
        line = [(px, py), (x, y)]
        while True:
            todo[y, x] = False
            if node[y, x]:
                return line
            for dy, dx in steps:
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and sk[yy, xx] and (yy, xx) != (py, px) and (todo[yy, xx] or (node[yy, xx] and (xx, yy) != line[0])):
                    py, px, y, x = y, x, yy, xx
                    line.append((x, y)); break
            else:
                return line
    for y, x in zip(*np.nonzero(node)):
        for dy, dx in steps:
            yy, xx = y + dy, x + dx
            if 0 <= yy < h and 0 <= xx < w and sk[yy, xx] and todo[yy, xx] and not node[yy, xx]:
                out.append(walk(yy, xx, y, x))
    for y, x in zip(*np.nonzero(todo & ~node)):          # closed rings with no end
        if todo[y, x]:
            todo[y, x] = False
            for dy, dx in steps:
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and todo[yy, xx]:
                    out.append(walk(yy, xx, y, x)); break
    return [p for p in out if len(p) >= least]


def joined(ps, reach=3.0, turn=0.9):
    """Paths whose ends meet and run on in the same direction, made one stroke."""
    ps = [list(p) for p in ps]
    def heading(p, end):
        q = p[-8:] if end else p[:8][::-1]
        v = np.array(q[-1], float) - np.array(q[0], float); n = np.hypot(*v)
        return v / n if n else v
    while True:
        ends = [(p[0], i, 0) for i, p in enumerate(ps)] + [(p[-1], i, 1) for i, p in enumerate(ps)]
        pts = np.array([e[0] for e in ends], float)
        order = np.argsort(pts[:, 0]); best = None
        for a in range(len(order)):
            ia = order[a]
            for b in range(a + 1, len(order)):
                ib = order[b]
                if pts[ib, 0] - pts[ia, 0] > reach: break
                if ends[ia][1] == ends[ib][1] or abs(pts[ib, 1] - pts[ia, 1]) > reach: continue
                ha = heading(ps[ends[ia][1]], ends[ia][2]); hb = heading(ps[ends[ib][1]], ends[ib][2])
                straight = -float(ha @ hb)                      # two ends facing each other
                if straight > turn and (best is None or straight > best[0]):
                    best = (straight, ia, ib)
        if best is None:
            return ps
        _, ia, ib = best
        (_, i, ei), (_, j, ej) = ends[ia], ends[ib]
        a = ps[i] if ei else ps[i][::-1]; b = ps[j][::-1] if ej else ps[j]
        new = a + b
        ps = [p for k, p in enumerate(ps) if k not in (i, j)] + [new]
