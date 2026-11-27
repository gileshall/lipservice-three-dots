// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (C) 2026 Giles Hall

/* A fixed canvas for libmypaint that can be read back, and the few calls the film needs. */
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <mypaint-brush.h>
#include <mypaint-tiled-surface.h>

typedef struct {
    MyPaintTiledSurface parent;
    int w, h, tw, th;
    uint16_t *tiles, *spare;
} Canvas;

static size_t tile_len(void) { return (size_t)MYPAINT_TILE_SIZE * MYPAINT_TILE_SIZE * 4; }

static void req_start(MyPaintTiledSurface *s, MyPaintTileRequest *r) {
    Canvas *c = (Canvas *)s;
    if (r->tx < 0 || r->ty < 0 || r->tx >= c->tw || r->ty >= c->th) {
        memset(c->spare, 0, tile_len() * sizeof(uint16_t));
        r->buffer = c->spare;
    } else {
        r->buffer = c->tiles + ((size_t)r->ty * c->tw + r->tx) * tile_len();
    }
}
static void req_end(MyPaintTiledSurface *s, MyPaintTileRequest *r) { (void)s; (void)r; }

Canvas *canvas_new(int w, int h) {
    Canvas *c = calloc(1, sizeof(Canvas));
    mypaint_tiled_surface_init(&c->parent, req_start, req_end);
    c->w = w; c->h = h;
    c->tw = (w + MYPAINT_TILE_SIZE - 1) / MYPAINT_TILE_SIZE; c->th = (h + MYPAINT_TILE_SIZE - 1) / MYPAINT_TILE_SIZE;
    c->tiles = calloc((size_t)c->tw * c->th * tile_len(), sizeof(uint16_t));
    c->spare = calloc(tile_len(), sizeof(uint16_t));
    return c;
}

/* straight RGBA, 8 bit, w*h*4 */
void canvas_read(Canvas *c, uint8_t *out) {
    const int T = MYPAINT_TILE_SIZE;
    for (int y = 0; y < c->h; y++)
        for (int x = 0; x < c->w; x++) {
            const uint16_t *p = c->tiles + ((size_t)(y / T) * c->tw + x / T) * tile_len() + ((size_t)(y % T) * T + x % T) * 4;
            uint32_t a = p[3];
            uint8_t *o = out + ((size_t)y * c->w + x) * 4;
            for (int k = 0; k < 3; k++) { uint32_t v = a ? (uint32_t)p[k] * 255 / a : 0; o[k] = v > 255 ? 255 : v; }
            uint32_t av = a * 255 / (1 << 15); o[3] = av > 255 ? 255 : av;
        }
}

MyPaintBrush *brush_load(const char *json) {
    MyPaintBrush *b = mypaint_brush_new();
    mypaint_brush_from_defaults(b);
    if (!mypaint_brush_from_string(b, json)) { mypaint_brush_unref(b); return NULL; }
    return b;
}

void brush_set(MyPaintBrush *b, int id, float v) { mypaint_brush_set_base_value(b, (MyPaintBrushSetting)id, v); }
void brush_lift(MyPaintBrush *b) { mypaint_brush_reset(b); mypaint_brush_new_stroke(b); }

/* n samples of x, y, pressure, xtilt, ytilt, dtime */
void brush_draw(MyPaintBrush *b, Canvas *c, const float *s, int n) {
    MyPaintSurface *surf = (MyPaintSurface *)c;
    for (int i = 0; i < n; i++, s += 6) {
        mypaint_surface_begin_atomic(surf);
        mypaint_brush_stroke_to(b, surf, s[0], s[1], s[2], s[3], s[4], (double)s[5]);
        MyPaintRectangle roi;
        mypaint_surface_end_atomic(surf, &roi);
    }
}
