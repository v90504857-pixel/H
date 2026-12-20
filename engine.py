#!/usr/bin/env python3
"""
MAP-SHORT ENGINE  (generic, topic-free)
720x1280 vertical map-explainer renderer: satellite-style terrain, tilting/rotating camera,
route line, hexagon icons, pop-in labels, captions synced to a voiceover, globe finale.

Everything topic-specific lives in story.py (phrases, camera, route, events, finale).

  python prep_texture.py                 # once
  python render.py                       # full render (all CPU cores) -> output/video.mp4
  python render.py --end 10              # quick preview of the first 10 s
  python render.py --test 2 5 8          # contact sheet of single frames -> output/test.png
  python render.py --range 0 120         # frames 0..119 only -> output/part.mp4
"""
import json, math, os, re, subprocess, sys, argparse
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import story as S


def cfg(name, default):
    return getattr(S, name, default)


W, H, FPS = cfg("WIDTH", 720), cfg("HEIGHT", 1280), cfg("FPS", 30)
F = 1400.0                      # perspective focal length (px)
D = 1400.0                      # camera distance (px)  -> perspective strength
KD = math.pi / 180
AUDIO = os.path.join(HERE, "assets", cfg("AUDIO_FILE", "voiceover.mp3"))
FONT = os.path.join(HERE, "assets", "Montserrat.ttf")
UNROLL_CUT = cfg("UNROLL_CUT", -180.0)      # longitudes below this get +360 (use -30 to put the Americas east of Asia)
VIDEO_END = cfg("VIDEO_END", 20.0)
CAP = dict(size=42, y=1060, hl=(255, 214, 64), stroke=5)
CAP.update(cfg("CAPTION", {}))
AVATAR_CAP = cfg("AVATAR_CAP", (170, 40, 40))
ROUTE_COL = {"w": ((255, 232, 20), (196, 150, 0)), "s": ((150, 235, 255), (40, 150, 220)), "f": ((255, 255, 255), (110, 120, 150))}
ROUTE_COL.update(cfg("ROUTE_COLORS", {}))

DARK = None  # set below


def C(r, g, b):
    return (b, g, r)


DARK = np.array(C(7, 20, 38), np.float32)
_fc = {}   # font cache

# ------------------------------------------------------------------ terrain textures
TEX = [cv2.cvtColor(np.load(os.path.join(HERE, "tex", f"L{k}.npy")), cv2.COLOR_RGB2BGR) for k in range(6)]
XS = np.tile(np.arange(W, dtype=np.float32) - W / 2, (H, 1))
YS = np.tile((H / 2 - np.arange(H, dtype=np.float32))[:, None], (1, W))


def sh(lon):
    """Unroll longitudes so a journey crossing the date line is one continuous strip."""
    return lon + 360 if lon < UNROLL_CUT else lon


def G(lon, lat):
    """lon/lat -> ground coordinates (x = longitude, y = Mercator y in degrees)."""
    return np.array([sh(lon), float(ym(lat))])



# ------------------------------------------------------------------ core helpers (projection, terrain, icons, text)
def ym(lat):
    lat = np.clip(lat, -85, 85)
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))


def yinv(y):
    return np.degrees(2 * np.arctan(np.exp(np.radians(y))) - np.pi / 2)


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def route_upto(f):
    f = min(max(f, 0.0), 1.0)
    i = int(np.searchsorted(ROUTE_CUM, f))
    if i <= 0:
        return ROUTE[:1]
    a, b = ROUTE_CUM[i - 1], ROUTE_CUM[i]
    u = 0 if b == a else (f - a) / (b - a)
    tip = ROUTE[i - 1] + (ROUTE[i] - ROUTE[i - 1]) * u
    return np.vstack([ROUTE[:i], tip])


def route_slice(f0, f1):
    pa, pb = route_upto(f0), route_upto(f1)
    i0 = len(pa) - 1
    return np.vstack([pa[-1:], ROUTE[i0 + 1:len(pb) - 1] if len(pb) - 1 > i0 + 1 else np.zeros((0, 2)), pb[-1:]])


def clip_runs(g, cam, zn=140.0):
    """Project a polyline and clip it against the camera near plane (no mirrored lines)."""
    g = np.asarray(g, dtype=np.float64)
    sp, Z = forward(g, cam)
    runs, cur = [], []
    for i in range(len(g)):
        ok = Z[i] >= zn
        if i > 0:
            ok0 = Z[i - 1] >= zn
            if ok != ok0:
                u = (zn - Z[i - 1]) / (Z[i] - Z[i - 1])
                gc = g[i - 1] + (g[i] - g[i - 1]) * u
                pc = forward(gc, cam)[0]
                if ok0:
                    cur.append(pc); runs.append(np.array(cur)); cur = []
                else:
                    cur = [pc]
        if ok:
            cur.append(sp[i])
    if len(cur) > 1:
        runs.append(np.array(cur))
    out = []
    for r in runs:
        r = np.clip(np.nan_to_num(r, nan=0.0, posinf=1e5, neginf=-1e5), -1e5, 1e5)
        if len(r) > 1:
            out.append(np.round(r * 16).astype(np.int32))
    return out


def forward(g, cam):
    cx, cy, s, th, ph = cam
    g = np.asarray(g, dtype=np.float64)
    u0 = (g[..., 0] - cx) * s
    v0 = (g[..., 1] - cy) * s
    u = u0 * math.cos(th) + v0 * math.sin(th)
    v = -u0 * math.sin(th) + v0 * math.cos(th)
    Z = D + v * math.sin(ph)
    X = W / 2 + F * u / Z
    Y = H / 2 - F * v * math.cos(ph) / Z
    return np.stack([X, Y], -1), Z


def inverse_maps(cam):
    cx, cy, s, th, ph = cam
    sp, cp = math.sin(ph), math.cos(ph)
    den = F * cp - YS * sp
    valid = den > 1e-3
    den = np.where(valid, den, 1e-3)
    v = YS * D / den
    Z = D + v * sp
    u = XS * Z / F
    u0 = u * math.cos(th) - v * math.sin(th)
    v0 = u * math.sin(th) + v * math.cos(th)
    return (cx + u0 / s).astype(np.float32), (cy + v0 / s).astype(np.float32), Z.astype(np.float32), valid


def sample_tex(gx, gy, s):
    lat = np.clip(yinv(gy.astype(np.float64)), -89.9, 89.9).astype(np.float32)
    col0 = ((gx + 180.0) / 360.0 * 10800.0) % 10800.0
    row0 = (90.0 - lat) / 180.0 * 5400.0
    kf = float(np.clip(math.log2(30.0 / (s * 0.8)), 0, 5))
    k0 = int(math.floor(kf)); w = kf - k0

    def level(k):
        sc = 1.0 / (2 ** k)
        return cv2.remap(TEX[k], (col0 * sc).astype(np.float32), (row0 * sc).astype(np.float32),
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    a = level(k0)
    if w > 0.02 and k0 < 5:
        a = cv2.addWeighted(a, 1 - w, level(k0 + 1), w, 0)
    return a


def base_image(cam):
    gx, gy, Z, valid = inverse_maps(cam)
    img = sample_tex(gx, gy, cam[2])
    haze = np.clip((Z - D) / (D * 1.6), 0, 0.30)[..., None]
    img = (img.astype(np.float32) * (1 - haze) + np.array(C(70, 110, 140), np.float32) * haze).astype(np.uint8)
    pn = np.clip((gy - float(ym(82.0))) / (float(ym(88.0)) - float(ym(82.0))), 0, 1)
    ps = np.clip((float(ym(-82.0)) - gy) / (float(ym(88.0)) - float(ym(82.0))), 0, 1)
    pf = np.maximum(pn, ps)
    pf = (pf * pf * (3 - 2 * pf))[..., None]
    img = (img.astype(np.float32) * (1 - pf) + DARK * pf).astype(np.uint8)
    return np.where(valid[..., None], img, DARK.astype(np.uint8))


def font(size, weight="Bold"):
    k = (int(max(size, 6)), weight)
    if k not in _fc:
        f = ImageFont.truetype(FONT, k[0])
        f.set_variation_by_name(weight)
        _fc[k] = f
    return _fc[k]


def tw(draw, s, f):
    return draw.textlength(s, font=f)


def tag(pil, text, cx, cy, size=64, rot=0.0, mode="white", alpha=1.0, pop=1.0, weight="Black"):
    """Pop-in text label (white / red box / yellow / blue pill), rotated, centred on (cx, cy)."""
    if alpha <= 0.01 or pop <= 0.02:
        return
    f = font(size * pop, weight)
    tmp = ImageDraw.Draw(pil)
    w = tw(tmp, text, f)
    hh = size * pop * 1.3
    pad = 26
    layer = Image.new("RGBA", (int(w + 2 * pad + 24), int(hh + 2 * pad)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = pad + 12, pad + hh * 0.08
    if mode == "red":
        d.rectangle((pad, pad, pad + w + 24, pad + hh), fill=(214, 36, 46, 255))
        d.text((ox, oy), text, font=f, fill=(255, 255, 255, 255))
    elif mode == "blue":
        d.rounded_rectangle((pad, pad, pad + w + 24, pad + hh), int(hh * 0.28), fill=(24, 62, 170, 255), outline=(255, 255, 255, 255), width=3)
        d.text((ox, oy), text, font=f, fill=(255, 255, 255, 255))
    elif mode == "yellow":
        d.text((ox, oy), text, font=f, fill=(255, 214, 64, 255), stroke_width=max(4, int(size * 0.09)), stroke_fill=(6, 12, 24, 255))
    else:
        d.text((ox, oy), text, font=f, fill=(255, 255, 255, 255), stroke_width=max(4, int(size * 0.09)), stroke_fill=(6, 12, 24, 255))
    if rot:
        layer = layer.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
    pil.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def popf(t, t0, dur=0.28):
    """0..1 with a little overshoot."""
    k = min(max((t - t0) / dur, 0), 1)
    return smooth(k) * (1 + 0.16 * math.sin(math.pi * k)) if t >= t0 else 0.0


def vis(t, t0, t1, fade=0.35):
    """1 inside [t0,t1] with soft fade at the end."""
    if t < t0 or t > t1 + fade:
        return 0.0
    return 1.0 if t <= t1 else 1 - (t - t1) / fade


def _S(pts, k, cx, cy):
    return (np.array(pts, dtype=np.float64) * k + [cx, cy]).astype(np.int32)


def _rot(pts, deg):
    a = math.radians(deg)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    return np.array(pts, dtype=np.float64) @ R.T


def draw_icon(img, kind, cx, cy, k, col, bg):
    AA = cv2.LINE_AA
    if kind == "car":
        cv2.fillPoly(img, [_S([[-52, 12], [-52, -6], [-34, -10], [-20, -34], [22, -34], [38, -10], [54, -4], [54, 12]], k, cx, cy)], col, AA)
        for dx in (-30, 30):
            cv2.circle(img, (int(cx + dx * k), int(cy + 14 * k)), max(3, int(11 * k)), bg, -1, AA)
            cv2.circle(img, (int(cx + dx * k), int(cy + 14 * k)), max(3, int(11 * k)), col, max(1, int(3 * k)), AA)
    elif kind == "tank":
        cv2.fillPoly(img, [_S([[-58, 6], [58, 6], [48, 36], [-48, 36]], k, cx, cy)], col, AA)
        for dx in (-34, -12, 12, 34):
            cv2.circle(img, (int(cx + dx * k), int(cy + 22 * k)), max(2, int(6 * k)), bg, -1, AA)
        cv2.fillPoly(img, [_S([[-28, 6], [-18, -20], [22, -20], [32, 6]], k, cx, cy)], col, AA)
        cv2.rectangle(img, (int(cx + 24 * k), int(cy - 15 * k)), (int(cx + 68 * k), int(cy - 8 * k)), col, -1, AA)
    elif kind == "plane":
        body = [[-60, 0], [-40, -8], [40, -8], [62, 0], [40, 8], [-40, 8]]
        wing = np.array([[-6, -6], [-26, -54], [-10, -54], [22, -6]])
        tail = np.array([[-46, -6], [-62, -28], [-50, -28], [-30, -6]])
        for q in (body, wing, wing * [1, -1], tail, tail * [1, -1]):
            cv2.fillPoly(img, [_S(q, k, cx, cy)], col, AA)
    elif kind in ("ship", "boat"):
        for q in ([[-58, 4], [58, 4], [40, 30], [-40, 30]], [[-30, 4], [-30, -16], [26, -16], [26, 4]], [[-8, -16], [-8, -34], [14, -34], [14, -16]]):
            cv2.fillPoly(img, [_S(q, k, cx, cy)], col, AA)
        cv2.rectangle(img, (int(cx - 3 * k), int(cy - 52 * k)), (int(cx + 3 * k), int(cy - 34 * k)), col, -1, AA)
    elif kind == "skull":
        cv2.circle(img, (int(cx), int(cy - 8 * k)), int(30 * k), col, -1, AA)
        cv2.rectangle(img, (int(cx - 17 * k), int(cy + 14 * k)), (int(cx + 17 * k), int(cy + 36 * k)), col, -1, AA)
        for dx in (-12, 12):
            cv2.circle(img, (int(cx + dx * k), int(cy - 8 * k)), int(8.5 * k), bg, -1, AA)
        cv2.fillPoly(img, [_S([[0, 2], [-5, 12], [5, 12]], k, cx, cy)], bg, AA)
        for dx in (-8, 0, 8):
            cv2.line(img, (int(cx + dx * k), int(cy + 20 * k)), (int(cx + dx * k), int(cy + 34 * k)), bg, max(1, int(2.5 * k)), AA)
    elif kind == "rifle":
        pieces = [[[-58, -5], [20, -5], [20, 3], [-58, 3]], [[18, -9], [58, -2], [58, 16], [42, 16], [30, 6], [18, 6]],
                  [[-12, 3], [0, 3], [-5, 26], [-17, 26]], [[-50, -11], [-43, -11], [-43, -5], [-50, -5]]]
        for q in pieces:
            cv2.fillPoly(img, [_S(_rot(q, -22), k, cx, cy)], col, AA)
    elif kind == "hat":
        cv2.ellipse(img, (int(cx), int(cy - 20 * k)), (int(38 * k), int(8 * k)), 0, 0, 360, col, -1, AA)
        cv2.fillPoly(img, [_S([[-18, -22], [-14, -46], [14, -46], [18, -22]], k, cx, cy)], col, AA)
        cv2.circle(img, (int(cx), int(cy - 4 * k)), int(17 * k), col, -1, AA)
        cv2.rectangle(img, (int(cx - 17 * k), int(cy - 10 * k)), (int(cx + 17 * k), int(cy - 3 * k)), bg, -1, AA)
        cv2.fillPoly(img, [_S([[-36, 44], [-28, 16], [28, 16], [36, 44]], k, cx, cy)], col, AA)
    elif kind == "fist":
        cv2.rectangle(img, (int(cx - 26 * k), int(cy - 8 * k)), (int(cx + 26 * k), int(cy + 36 * k)), col, -1, AA)
        for i in range(4):
            x0 = cx - 26 * k + i * 13.2 * k
            cv2.rectangle(img, (int(x0), int(cy - 36 * k)), (int(x0 + 11.5 * k), int(cy - 6 * k)), col, -1, AA)
        cv2.fillPoly(img, [_S([[-26, 2], [-42, -6], [-46, 12], [-26, 24]], k, cx, cy)], col, AA)
        for i in range(1, 4):
            x0 = cx - 26 * k + i * 13.2 * k - 0.8 * k
            cv2.line(img, (int(x0), int(cy - 30 * k)), (int(x0), int(cy - 6 * k)), bg, max(1, int(2 * k)), AA)
    elif kind == "jail":
        cv2.rectangle(img, (int(cx - 32 * k), int(cy - 40 * k)), (int(cx + 32 * k), int(cy + 40 * k)), col, max(2, int(6 * k)), AA)
        for dx in (-19, -6.5, 6.5, 19):
            cv2.line(img, (int(cx + dx * k), int(cy - 40 * k)), (int(cx + dx * k), int(cy + 40 * k)), col, max(2, int(5 * k)), AA)
    elif kind == "passport":
        cv2.rectangle(img, (int(cx - 28 * k), int(cy - 40 * k)), (int(cx + 28 * k), int(cy + 40 * k)), col, -1, AA)
        cv2.circle(img, (int(cx), int(cy - 8 * k)), int(14 * k), bg, max(1, int(3 * k)), AA)
        cv2.line(img, (int(cx - 14 * k), int(cy - 8 * k)), (int(cx + 14 * k), int(cy - 8 * k)), bg, max(1, int(2.5 * k)), AA)
        cv2.line(img, (int(cx - 16 * k), int(cy + 20 * k)), (int(cx + 16 * k), int(cy + 20 * k)), bg, max(1, int(3 * k)), AA)
        cv2.line(img, (int(cx - 16 * k), int(cy + 28 * k)), (int(cx + 10 * k), int(cy + 28 * k)), bg, max(1, int(3 * k)), AA)
    elif kind == "virus":
        cv2.circle(img, (int(cx), int(cy)), int(20 * k), col, -1, AA)
        for a in range(0, 360, 36):
            x1, y1 = cx + 20 * k * math.cos(math.radians(a)), cy + 20 * k * math.sin(math.radians(a))
            x2, y2 = cx + 34 * k * math.cos(math.radians(a)), cy + 34 * k * math.sin(math.radians(a))
            cv2.line(img, (int(x1), int(y1)), (int(x2), int(y2)), col, max(2, int(5 * k)), AA)
            cv2.circle(img, (int(x2), int(y2)), max(2, int(5 * k)), col, -1, AA)
        for dx, dy in ((-7, -6), (6, -2), (-2, 8)):
            cv2.circle(img, (int(cx + dx * k), int(cy + dy * k)), int(4 * k), bg, -1, AA)
    elif kind == "check":
        cv2.polylines(img, [_S([[-26, 2], [-8, 22], [28, -20]], k, cx, cy)], False, col, max(3, int(12 * k)), AA)
    elif kind == "house":
        cv2.rectangle(img, (int(cx - 28 * k), int(cy - 4 * k)), (int(cx + 28 * k), int(cy + 36 * k)), col, -1, AA)
        cv2.fillPoly(img, [_S([[-38, -2], [0, -40], [38, -2]], k, cx, cy)], col, AA)
        cv2.rectangle(img, (int(cx - 7 * k), int(cy + 12 * k)), (int(cx + 7 * k), int(cy + 36 * k)), bg, -1, AA)
    elif kind == "loop":
        for a0 in (200, 20):
            cv2.ellipse(img, (int(cx), int(cy)), (int(30 * k), int(30 * k)), 0, a0, a0 + 125, col, max(3, int(8 * k)), AA)
            a = math.radians(a0 + 125)
            px, py = cx + 30 * k * math.cos(a), cy + 30 * k * math.sin(a)
            tx, ty = -math.sin(a), math.cos(a)
            nx, ny = math.cos(a), math.sin(a)
            tri = np.array([[px + tx * 14 * k, py + ty * 14 * k], [px + nx * 11 * k, py + ny * 11 * k], [px - nx * 11 * k, py - ny * 11 * k]], np.int32)
            cv2.fillPoly(img, [tri], col, AA)
    elif kind == "swimmer":
        cv2.circle(img, (int(cx + 14 * k), int(cy - 14 * k)), int(11 * k), col, -1, AA)
        cv2.line(img, (int(cx + 8 * k), int(cy - 4 * k)), (int(cx - 22 * k), int(cy - 20 * k)), col, max(2, int(7 * k)), AA)
        cv2.line(img, (int(cx + 8 * k), int(cy - 4 * k)), (int(cx + 30 * k), int(cy + 4 * k)), col, max(2, int(7 * k)), AA)
        for oy in (14, 28):
            xs = np.linspace(-40, 40, 20)
            pts = np.stack([cx + xs * k, cy + (oy + 4 * np.sin(xs / 8)) * k], 1).astype(np.int32)
            cv2.polylines(img, [pts], False, col, max(2, int(4 * k)), AA)


def hexi(img, kind, x, y, r, fill=(210, 36, 46), slash=0.0, glow=True, alpha=1.0):
    """Hexagon badge with a white icon (world-anchored size is chosen by the caller)."""
    if r < 4 or alpha <= 0.01:
        return
    ov = img.copy()
    fcol = C(*fill)
    ang = np.radians(np.arange(6) * 60 + 30)
    pts = np.stack([x + r * np.cos(ang), y + r * np.sin(ang)], 1).astype(np.int32)
    if glow:
        g = np.zeros_like(img)
        cv2.fillPoly(g, [pts], fcol, cv2.LINE_AA)
        g = cv2.GaussianBlur(g, (0, 0), max(6, r * 0.22))
        ov = np.clip(ov.astype(np.int16) + g.astype(np.int16) * 0.8, 0, 255).astype(np.uint8)
    cv2.fillPoly(ov, [pts], fcol, cv2.LINE_AA)
    cv2.polylines(ov, [pts], True, C(255, 245, 245), max(3, int(r * 0.06)), cv2.LINE_AA)
    draw_icon(ov, kind, x, y, r / 100.0, C(255, 255, 255), fcol)
    if slash > 0:
        d = r * 0.78 * slash
        cv2.line(ov, (int(x - d), int(y + d)), (int(x + d), int(y - d)), C(255, 255, 255), max(5, int(r * 0.12)), cv2.LINE_AA)
        cv2.line(ov, (int(x - d), int(y + d)), (int(x + d), int(y - d)), C(30, 30, 40), max(2, int(r * 0.04)), cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, img, 1 - alpha, 0, img)


def head(img, x, y, r, cap=(170, 40, 40)):
    cv2.circle(img, (int(x), int(y + 0.05 * r)), int(0.58 * r), C(238, 196, 156), -1, cv2.LINE_AA)
    cv2.ellipse(img, (int(x), int(y - 0.02 * r)), (int(0.6 * r), int(0.55 * r)), 0, 180, 360, C(*cap), -1, cv2.LINE_AA)
    cv2.rectangle(img, (int(x + 0.1 * r), int(y - 0.12 * r)), (int(x + 0.78 * r), int(y - 0.02 * r)), C(*cap), -1, cv2.LINE_AA)
    cv2.circle(img, (int(x + 0.25 * r), int(y + 0.1 * r)), max(2, int(0.07 * r)), C(20, 20, 24), -1, cv2.LINE_AA)
    cv2.ellipse(img, (int(x + 0.2 * r), int(y + 0.3 * r)), (int(0.16 * r), int(0.1 * r)), 0, 10, 170, C(120, 50, 40), max(1, int(0.04 * r)), cv2.LINE_AA)


def badge(img, x, y, r, shape="circle", alpha=1.0, rot=0.0, cap=(170, 40, 40)):
    if r < 3:
        return
    ov = img.copy()
    cv2.ellipse(ov, (int(x), int(y + r + 4)), (int(r * 0.8), int(r * 0.22)), 0, 0, 360, C(8, 14, 20), -1, cv2.LINE_AA)
    if shape == "hex":
        ang = np.radians(np.arange(6) * 60 + 30 + rot)
        pts = np.stack([x + r * np.cos(ang), y + r * np.sin(ang)], 1).astype(np.int32)
        cv2.fillPoly(ov, [pts], C(26, 38, 70), cv2.LINE_AA)
        cv2.polylines(ov, [pts], True, C(255, 255, 255), max(5, int(r * 0.05)), cv2.LINE_AA)
        mr = r * 0.8
    else:
        cv2.circle(ov, (int(x), int(y)), int(r), C(26, 38, 70), -1, cv2.LINE_AA)
        cv2.circle(ov, (int(x), int(y)), int(r), C(255, 255, 255), max(4, int(r * 0.07)), cv2.LINE_AA)
        mr = r * 0.9
    head(ov, x, y + 0.08 * r, mr, cap)
    cv2.addWeighted(ov, alpha, img, 1 - alpha, 0, img)


def pulse(img, x, y, t, col=(230, 50, 60), r0=14, r1=44, w=3):
    k = (t * 1.3) % 1
    ov = img.copy()
    cv2.circle(ov, (int(x), int(y)), int(r0 + (r1 - r0) * k), C(*col), w, cv2.LINE_AA)
    a = (1 - k) * 0.9
    cv2.addWeighted(ov, a, img, 1 - a, 0, img)


def pin(img, x, y, t):
    pulse(img, x, y, t)
    cv2.circle(img, (int(x), int(y)), 11, C(230, 50, 60), -1, cv2.LINE_AA)
    cv2.circle(img, (int(x), int(y)), 11, C(255, 255, 255), 3, cv2.LINE_AA)


def cam_speed(t):
    a, b = camera(max(t - 0.017, 0)), camera(t + 0.017)
    d_pos = math.hypot((b[0] - a[0]) * b[2], (b[1] - a[1]) * b[2])
    d_zoom = abs(math.log(b[2] / a[2])) * 380
    d_rot = abs(b[3] - a[3]) * 360 + abs(b[4] - a[4]) * 260
    return d_pos + d_zoom + d_rot


def render_mb(t):
    if t < HOOK_BLUR:
        offs = [-0.0167, -0.008, 0.0, 0.008, 0.0167]
    else:
        sp = cam_speed(t)
        if sp > 55:
            offs = [-0.016, -0.008, 0.0, 0.008, 0.016]
        elif sp > 22:
            offs = [-0.012, 0.0, 0.012]
        else:
            return render(t)
    acc = None
    for o in offs:
        fr = render(max(0.0, t + o)).astype(np.float32)
        acc = fr if acc is None else acc + fr
    return (acc / len(offs)).astype(np.uint8)


def render_chunk(a, b, out):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(render_mb(i / FPS).tobytes())
    p.stdin.close(); p.wait()


# ------------------------------------------------------------------ route (from story.WAYPOINTS)
WPS = list(S.WAYPOINTS)           # (name, lon, lat, mode)  mode = how you ARRIVE: 'w' walk/line, 's' alt style 1 (cyan), 'f' alt style 2 (white)


def build_route():
    P = np.array([G(lon, lat) for _, lon, lat, _ in WPS])
    mode = [m for *_, m in WPS]
    n = len(P)
    pts, idx = [], []
    for i in range(n - 1):
        idx.append(len(pts))
        a, b = P[i], P[i + 1]
        L = float(np.hypot(*(b - a)))
        if mode[i + 1] in ("s", "f"):
            for t in np.linspace(0, 1, 30, endpoint=False):
                pts.append(a + (b - a) * t)
            continue
        d0 = (P[i + 1] - P[i - 1]) if (i > 0 and mode[i] == "w") else (b - a)
        d1 = (P[i + 2] - P[i]) if (i + 2 < n and mode[i + 2] == "w") else (b - a)
        d0 = d0 / (np.hypot(*d0) + 1e-9) * L
        d1 = d1 / (np.hypot(*d1) + 1e-9) * L
        steps = int(np.clip(L * 2, 6, 40))
        for t in np.linspace(0, 1, steps, endpoint=False):
            h00 = 2 * t**3 - 3 * t**2 + 1; h10 = t**3 - 2 * t**2 + t
            h01 = -2 * t**3 + 3 * t**2; h11 = t**3 - t**2
            pts.append(h00 * a + h10 * d0 + h01 * b + h11 * d1)
    idx.append(len(pts))
    pts.append(P[-1])
    R = np.array(pts)
    seg = np.hypot(np.diff(R[:, 0]), np.diff(R[:, 1]))
    cum = np.concatenate([[0], np.cumsum(seg)])
    cum = cum / cum[-1]
    return R, cum, np.array(idx), P


ROUTE, ROUTE_CUM, WP_IDX, WP_G = build_route()
WP_F = ROUTE_CUM[WP_IDX]
ALT = [(float(WP_F[i]), float(WP_F[i + 1]), WPS[i + 1][3]) for i in range(len(WPS) - 1) if WPS[i + 1][3] in ("s", "f")]
HOME_LL = (WPS[-1][1], WPS[-1][2])


def wp_frac(x):
    x = min(max(x, 0.0), len(WPS) - 1.0001)
    i = int(x)
    return float(WP_F[i] + (WP_F[i + 1] - WP_F[i]) * (x - i))


def wp_index(name):
    for i, w in enumerate(WPS):
        if w[0] == name:
            return i
    raise KeyError(name)


SCHEDULE = list(S.ROUTE_SCHEDULE)    # (time, waypoint index [float] or waypoint name)
SCHEDULE = [(t, float(wp_index(w)) if isinstance(w, str) else float(w)) for t, w in SCHEDULE]


def sched(t):
    if t <= SCHEDULE[0][0]:
        return SCHEDULE[0][1]
    for (t0, w0), (t1, w1) in zip(SCHEDULE[:-1], SCHEDULE[1:]):
        if t1 == t0:
            continue
        if t0 <= t < t1:
            return w0 if w0 == w1 else w0 + (w1 - w0) * smooth((t - t0) / (t1 - t0))
    return SCHEDULE[-1][1]


def route_frac(t):
    return wp_frac(sched(t))


# ------------------------------------------------------------------ phrases / captions / time references
def _words():
    out = []
    for pi, (text, t0, t1, hl) in enumerate(S.PHRASES):
        ws = text.split()
        wts = [len(w) + 1 + (3 if w[-1] in ",." else 0) for w in ws]
        tot = float(sum(wts)); acc = 0.0; row = []
        for w, x in zip(ws, wts):
            row.append((w, t0 + (t1 - t0) * acc / tot, t0 + (t1 - t0) * (acc + x) / tot)); acc += x
        out.append(row)
    return out


WORDS = _words()


def key(w):
    return w.strip(",.!?").lower()


def RT(x, default=None):
    """Resolve a time reference.  number | 'p3' (phrase 3 start) | 'p3e' (end) | 'w3:visa' (word start) | 'w3:visa:e' | add '+0.4' / '-0.2'."""
    if x is None:
        return default
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip()
    off = 0.0
    m = re.search(r"([+-]\d+(\.\d+)?)$", s)
    if m and not re.fullmatch(r"p\d+e?", s):
        off = float(m.group(1)); s = s[:m.start()]
    m = re.fullmatch(r"p(\d+)(e?)", s)
    if m:
        pi = int(m.group(1)); ph = S.PHRASES[pi]
        return (ph[2] if m.group(2) else ph[1]) + off
    m = re.fullmatch(r"w(\d+):([^:]+)(:e)?", s)
    if m:
        pi = int(m.group(1)); w = m.group(2).lower()
        for ww, a, b in WORDS[pi]:
            if key(ww) == w:
                return (b if m.group(3) else a) + off
        raise KeyError(f"word '{w}' not in phrase {pi}")
    return float(s) + off


def build_chunks():
    chunks = []
    for pi, (text, t0, t1, hl) in enumerate(S.PHRASES):
        groups, cur = [], []
        for item in WORDS[pi]:
            if cur and (len(" ".join([c[0] for c in cur] + [item[0]])) > 22 or len(cur) >= 4):
                groups.append(cur); cur = []
            cur.append(item)
        if cur:
            groups.append(cur)
        for gi, g in enumerate(groups):
            a = g[0][1]
            b = groups[gi + 1][0][1] if gi + 1 < len(groups) else t1 + 0.12
            chunks.append((a, b, [x[0] for x in g], {h.lower() for h in hl}))
    return chunks


CHUNKS = build_chunks()

# ------------------------------------------------------------------ camera
KEYS = [(RT(c[0]), sh(c[1]), float(ym(c[2])), c[3], c[4] * KD, c[5] * KD) for c in S.CAMERA]
KEYS.sort(key=lambda k: k[0])
HOOK_EASE = cfg("HOOK_EASE", True)      # first camera segment eases OUT (fast start, soft landing)


def camera(t):
    for i in range(len(KEYS) - 1):
        a, b = KEYS[i], KEYS[i + 1]
        if a[0] <= t <= b[0]:
            u0 = (t - a[0]) / max(b[0] - a[0], 1e-6)
            u = 1 - (1 - min(max(u0, 0), 1)) ** 3 if (i == 0 and HOOK_EASE) else smooth(u0)
            lerp = lambda p, q: p + (q - p) * u
            return (lerp(a[1], b[1]), lerp(a[2], b[2]),
                    math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * u),
                    lerp(a[4], b[4]), lerp(a[5], b[5]))
    k = KEYS[-1] if t > KEYS[-1][0] else KEYS[0]
    return (k[1], k[2], k[3], k[4], k[5])




# ------------------------------------------------------------------ route drawing + walker avatar
def draw_route(img, cam, t):
    f = route_frac(t)
    if f <= 0:
        return None
    part = route_upto(f)
    tip = forward(part[-1:], cam)[0][0]
    hidden = any(RT(a) <= t < RT(b) for a, b in cfg("ROUTE_HIDE", []))
    if hidden:
        return tip
    wpx = float(np.clip(cam[2] * 0.7 + 3, 5, 16)) * cfg("ROUTE_WIDTH", 1.0)
    runs = clip_runs(part, cam)
    col, edge = ROUTE_COL["w"]
    for p in runs:
        cv2.polylines(img, [p + np.array([0, 32], np.int32)], False, C(10, 20, 20), int(wpx + 4), cv2.LINE_AA, 4)
    for p in runs:
        cv2.polylines(img, [p], False, C(*edge), int(wpx + 3), cv2.LINE_AA, 4)
    for p in runs:
        cv2.polylines(img, [p], False, C(*col), int(wpx), cv2.LINE_AA, 4)
    for a_, b_, m_ in ALT:
        if f > a_:
            seg = route_slice(a_, min(b_, f))
            if len(seg) > 1:
                c2, e2 = ROUTE_COL[m_]
                for q in clip_runs(seg, cam):
                    cv2.polylines(img, [q], False, C(*e2), int(wpx + 3), cv2.LINE_AA, 4)
                    cv2.polylines(img, [q], False, C(*c2), int(wpx), cv2.LINE_AA, 4)
    return tip


def draw_walker(img, cam, t, tip):
    Wk = cfg("WALKER", None)
    if not Wk or tip is None:
        return
    t0, t1 = RT(Wk.get("t0", 0.0)), RT(Wk.get("t1", 1e9))
    if not (t0 <= t <= t1):
        return
    if any(RT(a) <= t < RT(b) for a, b in Wk.get("hide", [])):
        return
    u = smooth((t - t0) / 0.4)
    br = float(np.clip(Wk.get("base", 40) * (cam[2] / Wk.get("ref", 14.0)) ** 0.5, 26, 58)) * u
    f = route_frac(t)
    for comp in Wk.get("companions", []):
        if RT(comp["t0"]) <= t <= RT(comp["t1"]):
            tip2 = forward(route_upto(max(f - comp.get("back", 0.0016), 0))[-1], cam)[0]
            badge(img, tip2[0] - 10, tip2[1] - br * 1.7 - 10, br * 0.85, "circle", 1.0, 0, cap=comp.get("cap", (40, 90, 170)))
    badge(img, tip[0], tip[1] - br * 1.7, br, "circle", 1.0, 0, cap=Wk.get("cap", AVATAR_CAP))


# ------------------------------------------------------------------ world features (countries, water bodies)
_country_cache = {}


def country_rings(name):
    if name in _country_cache:
        return _country_cache[name]
    d = json.load(open(os.path.join(HERE, "assets", "countries.geo.json")))
    rings = []
    for f in d["features"]:
        if f["properties"]["name"].lower() != name.lower():
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            r = np.array(poly[0], dtype=np.float64)
            lon = r[:, 0] + (360.0 if r[:, 0].mean() < UNROLL_CUT else 0.0)
            m2 = lon.mean()
            lon = np.where(lon - m2 > 180, lon - 360, lon)
            lon = np.where(lon - m2 < -180, lon + 360, lon)
            rings.append(np.stack([lon, ym(r[:, 1])], 1))
    _country_cache[name] = rings
    return rings


_water_cache = {}


def water_polys(bbox, thr=8, rmax=110, min_area=3000, all_bodies=False):
    """Outline of water bodies inside bbox=(lon0, lon1, lat0, lat1), detected from the terrain texture."""
    k = (tuple(bbox), thr, rmax, min_area, all_bodies)
    if k in _water_cache:
        return _water_cache[k]
    lon0, lon1, lat0, lat1 = bbox
    c0, c1 = int((lon0 + 180) / 360 * 10800), int((lon1 + 180) / 360 * 10800)
    r0, r1 = int((90 - lat1) / 180 * 5400), int((90 - lat0) / 180 * 5400)
    crop = TEX[0][r0:r1, c0:c1].astype(np.int16)
    mask = ((crop[..., 0] > crop[..., 2] + thr) & (crop[..., 2] < rmax)).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cs = [c for c in cs if cv2.contourArea(c) > min_area]
    cs.sort(key=cv2.contourArea, reverse=True)
    if not all_bodies:
        cs = cs[:1]
    out = []
    for c in cs:
        c = cv2.approxPolyDP(c, 1.5, True)[:, 0, :].astype(np.float64)
        lon = lon0 + c[:, 0] / max(c1 - c0, 1) * (lon1 - lon0)
        lat = lat1 - c[:, 1] / max(r1 - r0, 1) * (lat1 - lat0)
        out.append(np.stack([lon + (360 if lon.mean() < UNROLL_CUT else 0), ym(lat)], 1))
    _water_cache[k] = out
    return out


_rng = np.random.RandomState(7)
_n = cv2.GaussianBlur(_rng.rand(256, 256).astype(np.float32), (0, 0), 3)
NOISE = ((_n - _n.min()) / (_n.max() - _n.min())).astype(np.float32)
SNOW = _rng.rand(160, 3)
CRACKS = _rng.rand(70, 4)
STARS = _rng.rand(160, 3)


# ------------------------------------------------------------------ EVENTS (declared in story.py)
TIME_KEYS = ("t0", "t1", "t_change", "slash_t0", "pop_t0", "type_t0", "c0", "c1")


def _norm(ev):
    e = dict(ev)
    for k in TIME_KEYS:
        if k in e:
            e[k] = RT(e[k])
    if "t1" not in e:
        e["t1"] = e["t0"] + e.get("dur", 3.0)
    return e


EVENTS = [_norm(e) for e in S.EVENTS]


def anchor(a, cam, tip):
    """Anchor dict -> screen xy.  {'geo':(lon,lat)} | {'tip':True} | {'screen':(x,y)} + optional dx, dy (pixels)."""
    dx, dy = a.get("dx", 0), a.get("dy", 0)
    if "geo" in a:
        p, Z = forward(G(*a["geo"]), cam)
        if Z < 150:
            return None
    elif a.get("tip"):
        if tip is None:
            return None
        p = tip
    elif "screen" in a:
        p = np.array(a["screen"], float)
    else:
        return None
    return np.array([p[0] + dx, p[1] + dy])


def esize(ev, cam, k="r", default=50):
    r = ev.get(k, default)
    ref = ev.get("world")
    if ref:
        r = float(np.clip(r * (cam[2] / ref) ** ev.get("exp", 0.8), ev.get("rmin", 16), ev.get("rmax", 200)))
    return r


def fade_of(ev, t):
    return vis(t, ev["t0"], ev["t1"], ev.get("fade", 0.35))


def cv_icon(img, ev, cam, t, tip, ctx):
    a = fade_of(ev, t); p = anchor(ev, cam, tip)
    if p is None or a <= 0.01:
        return
    r = esize(ev, cam, "r", 60) * popf(t, ev["t0"], ev.get("pop", 0.28))
    if r < 4:
        return
    fill = ev.get("fill", (210, 36, 46))
    if "fill_to" in ev:
        k = smooth((t - ev.get("t_change", ev["t0"])) / 0.25)
        fill = tuple(int(x * (1 - k) + y * k) for x, y in zip(fill, ev["fill_to"]))
    sl = smooth((t - ev["slash_t0"]) / 0.22) if "slash_t0" in ev else 0.0
    bob = ev.get("bob", 0) * math.sin(t * 3 + ev.get("phase", 0))
    if ev.get("shape", "hex") == "circle":
        ov = img.copy()
        if ev.get("pulse", True):
            pulse(ov, p[0], p[1] + bob, t + ev.get("phase", 0), (255, 70, 70), r * 0.9, r * 2.2, 3)
        cv2.circle(ov, (int(p[0]), int(p[1] + bob)), int(r), C(*fill), -1, cv2.LINE_AA)
        cv2.circle(ov, (int(p[0]), int(p[1] + bob)), int(r), C(255, 235, 235), max(2, int(r * 0.08)), cv2.LINE_AA)
        draw_icon(ov, ev["kind"], p[0], p[1] + bob, r / 62.0, C(255, 255, 255), C(*fill))
        cv2.addWeighted(ov, a, img, 1 - a, 0, img)
    else:
        hexi(img, ev["kind"], p[0], p[1] + bob, r, fill, sl, glow=ev.get("glow", True), alpha=a)


def cv_badge(img, ev, cam, t, tip, ctx):
    a = fade_of(ev, t); p = anchor(ev, cam, tip)
    if p is None or a <= 0.01:
        return
    pt0 = ev.get("pop_t0", ev["t0"])
    k = min(max((t - pt0) / 0.4, 0), 1)
    pop = smooth((t - pt0) / ev.get("pop", 0.28)) * (1 + 0.14 * math.sin(math.pi * k))
    r = esize(ev, cam, "r", 50) * pop
    spin = ev.get("spin", 0.0) * (1 - smooth((t - ev["t0"]) / ev.get("spin_dur", 1.4)))
    badge(img, p[0], p[1], r, ev.get("shape", "hex"), a, spin, cap=ev.get("cap", AVATAR_CAP))


def cv_pin(img, ev, cam, t, tip, ctx):
    p = anchor(ev, cam, tip)
    if p is None or fade_of(ev, t) <= 0.01:
        return
    pin(img, p[0], p[1], t)


def _fill_poly(img, pts_screen, color, alpha, line=None, glow=True, width=4):
    p = np.round(pts_screen * 16).astype(np.int32)
    ov = img.copy()
    cv2.fillPoly(ov, [p], C(*color), cv2.LINE_AA, 4)
    cv2.addWeighted(ov, alpha, img, 1 - alpha, 0, img)
    if line is not None:
        if glow:
            gl = np.zeros_like(img)
            cv2.polylines(gl, [p], True, C(*line), 12, cv2.LINE_AA, 4)
            gl = cv2.GaussianBlur(gl, (0, 0), 9)
            img[:] = np.clip(img.astype(np.int16) + gl.astype(np.int16) * 1.1, 0, 255).astype(np.uint8)
        cv2.polylines(img, [p], True, C(*line), width, cv2.LINE_AA, 4)


def cv_poly(img, ev, cam, t, tip, ctx):
    a = fade_of(ev, t) * smooth((t - ev["t0"]) / ev.get("in", 0.5))
    if a <= 0.01:
        return
    pts = np.array([G(lo, la) for lo, la in ev["coords"]])
    _fill_poly(img, forward(pts, cam)[0], ev.get("color", (40, 190, 80)), ev.get("alpha", 0.30) * a, ev.get("line", (150, 255, 150)), ev.get("glow", True))


def cv_country(img, ev, cam, t, tip, ctx):
    a = fade_of(ev, t) * smooth((t - ev["t0"]) / ev.get("in", 0.5))
    if a <= 0.01:
        return
    ov = img.copy()
    for nm in ev["names"]:
        for ring in country_rings(nm):
            p = np.round(forward(ring, cam)[0] * 16).astype(np.int32)
            cv2.fillPoly(ov, [p], C(*ev.get("color", (220, 30, 40))), cv2.LINE_AA, 4)
    al = ev.get("alpha", 0.5) * a
    cv2.addWeighted(ov, al, img, 1 - al, 0, img)


def cv_water(img, ev, cam, t, tip, ctx):
    a = fade_of(ev, t) * smooth((t - ev["t0"]) / ev.get("in", 0.5))
    if a <= 0.01:
        return
    for poly in water_polys(ev["bbox"], ev.get("thr", 8), ev.get("rmax", 110), ev.get("min_area", 3000), ev.get("all", False)):
        _fill_poly(img, forward(poly, cam)[0], ev.get("color", (70, 220, 240)), ev.get("alpha", 0.42) * a, ev.get("line", (190, 250, 255)), False, 3)


def cv_frost(img, ev, cam, t, tip, ctx):
    a = fade_of(ev, t) * smooth((t - ev["t0"]) / ev.get("in", 1.0))
    if a <= 0.01:
        return
    lon, lat = ev["geo"]
    rx, ry = ev.get("rx", 4.5), ev.get("ry", 2.3)
    th = np.linspace(0, 2 * math.pi, 60)
    ring = np.stack([sh(lon) + rx * np.cos(th), float(ym(lat)) + ry / max(math.cos(math.radians(lat)), 0.2) * np.sin(th)], 1)
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(forward(ring, cam)[0] * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    m = cv2.GaussianBlur(m, (0, 0), 16).astype(np.float32) / 255.0
    water = ((img[..., 0].astype(np.int16) - img[..., 2].astype(np.int16)) > 6).astype(np.float32)
    water = cv2.GaussianBlur(water, (0, 0), 6)
    gx, gy, _, _ = inverse_maps(cam)
    nz = cv2.remap(NOISE, ((gx * 7) % 256).astype(np.float32), ((gy * 7) % 256).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    al = (m * np.maximum(water, 0.25) * (0.50 + 0.42 * nz) * a)[..., None]
    ice = np.array(C(226, 240, 250), np.float32) * (0.86 + 0.14 * nz[..., None])
    img[:] = (img.astype(np.float32) * (1 - al) + ice * al).astype(np.uint8)
    for x_, y_, x2, y2 in CRACKS:
        p0 = forward(G(lon - rx + x_ * 2 * rx, lat - ry + y_ * 2 * ry), cam)[0]
        p1 = p0 + np.array([(x2 - 0.5) * 70, (y2 - 0.5) * 36])
        cv2.line(img, tuple(np.round(p0).astype(int)), tuple(np.round(p1).astype(int)), C(170, 205, 230), 2, cv2.LINE_AA)
    if ev.get("snow", True):
        ov = img.copy()
        for x_, y_, r_ in SNOW:
            px = (x_ * W + t * (40 + 60 * r_)) % W
            py = (y_ * H + t * (110 + 120 * r_)) % H
            cv2.circle(ov, (int(px), int(py)), 1 + int(r_ * 3), (255, 255, 255), -1, cv2.LINE_AA)
        cv2.addWeighted(ov, 0.8 * a, img, 1 - 0.8 * a, 0, img)


def cv_arrow(img, ev, cam, t, tip, ctx):
    a_ = anchor(ev["a"], cam, tip); b_ = anchor(ev["b"], cam, tip)
    if a_ is None or b_ is None:
        return
    grow = ev.get("grow", 1.1)
    prog = smooth((t - ev["t0"]) / grow) * (1 - smooth((t - ev["t1"]) / 0.6))
    d = b_ - a_; L = float(np.hypot(*d))
    if L < 5 or prog <= 0.01:
        return
    dirv = d / L
    start = a_ + dirv * ev.get("gap", 0) + np.array([0, ev.get("lift", 0)])
    span = b_ - start; sl = max(float(np.hypot(*span)), 1.0)
    dirv = span / sl
    end = start + span * smooth((t - ev["t0"]) / grow)
    tot = float(np.hypot(*(end - start)))
    col = C(*ev.get("color", (255, 255, 255)))
    wid = ev.get("width", 5); dash, gap = ev.get("dash", (20, 32))[0], ev.get("dash", (20, 32))[1]
    pos = 0.0
    while pos < tot:
        q0 = start + dirv * pos; q1 = start + dirv * min(pos + dash, tot)
        cv2.line(img, tuple(np.round(q0).astype(int)), tuple(np.round(q1).astype(int)), col, wid, cv2.LINE_AA)
        pos += gap if ev.get("dashed", True) else dash
    perp = np.array([-dirv[1], dirv[0]])
    if prog > 0.15 and ev.get("head", True):
        tri = np.array([end + dirv * 6, end - dirv * 30 + perp * 17, end - dirv * 30 - perp * 17]).astype(np.int32)
        cv2.fillPoly(img, [tri], col, cv2.LINE_AA)
    ctx.setdefault("arrow_end", {})[id(ev)] = (end, smooth((t - ev["t0"]) / grow))


def cv_confetti(img, ev, cam, t, tip, ctx):
    p = anchor(ev, cam, tip)
    if p is None or not (ev["t0"] <= t < ev["t0"] + ev.get("dur", 1.5)):
        return
    k = t - ev["t0"]
    for i in range(ev.get("count", 70)):
        ang = i * 2.399; sp = 150 + (i * 37 % 160)
        x = p[0] + math.cos(ang) * sp * k * 1.4
        y = p[1] + math.sin(ang) * sp * k * 1.0 + 330 * k * k - 80
        col = [(255, 80, 80), (80, 220, 255), (255, 220, 70), (120, 240, 140), (255, 140, 220)][i % 5]
        cv2.rectangle(img, (int(x), int(y)), (int(x) + 8, int(y) + 5), C(*col), -1)


def pl_tag(pil, ev, cam, t, tip, ctx):
    a = fade_of(ev, t); p = anchor(ev, cam, tip)
    if p is None or a <= 0.01:
        return
    tag(pil, ev["text"], p[0], p[1], ev.get("size", 64), ev.get("rot", 0), ev.get("mode", "white"), a * smooth((t - ev["t0"]) / 0.2),
        popf(t, ev["t0"], ev.get("pop", 0.28)), ev.get("weight", "Black"))


def pl_counter(pil, ev, cam, t, tip, ctx):
    a = fade_of(ev, t); p = anchor(ev, cam, tip)
    if p is None or a <= 0.01:
        return
    c0, c1 = ev.get("c0", ev["t0"]), ev.get("c1", ev["t1"] - 0.5)
    k = min(max((t - c0) / max(c1 - c0, 1e-6), 0), 1)
    n = ev.get("n0", 1) + (ev["n1"] - ev.get("n0", 1)) * smooth(k)
    n = int(round(n))
    txt = ev.get("final_fmt", ev["fmt"]).format(n=n) if k >= 1 else ev["fmt"].format(n=n)
    tag(pil, txt, p[0], p[1], ev.get("size", 90), ev.get("rot", 0), ev.get("mode", "yellow") if k < 1 else ev.get("final_mode", "white"), a, 1.0, ev.get("weight", "Black"))


def pl_bubble(pil, ev, cam, t, tip, ctx):
    a = fade_of(ev, t); p = anchor(ev, cam, tip)
    if p is None or a <= 0.01:
        return
    lines = ev["lines"]; hl = ev.get("highlight")
    bw, bh = ev.get("w", 330), ev.get("h", 150)
    bx = int(max(14, min(W - bw - 14, p[0] - 70))); by = int(p[1] + ev.get("dy_box", -250))
    n_all = len("".join(lines))
    k = smooth((t - ev.get("type_t0", ev["t0"] + 0.15)) / ev.get("type_dur", 1.3))
    rem = int(n_all * k)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(layer)
    d2.rounded_rectangle((bx, by, bx + bw, by + bh), 34, fill=(255, 255, 255, 255))
    tx = int(min(max(p[0], bx + 40), bx + bw - 40))
    d2.polygon([(tx - 18, by + bh - 4), (tx + 22, by + bh - 4), (tx - 6, by + bh + 34)], fill=(255, 255, 255, 255))
    f = font(ev.get("size", 40), "ExtraBold")
    for li, line in enumerate(lines):
        shown = line[:max(0, rem)]; rem -= len(line)
        if shown:
            col = (224, 96, 20, 255) if (hl and li in hl) else (18, 24, 40, 255)
            d2.text((bx + (bw - tw(d2, line, f)) / 2, by + 24 + li * 58), shown, font=f, fill=col)
    layer.putalpha(layer.split()[3].point(lambda v: int(v * min(a, smooth((t - ev["t0"]) / 0.2)))))
    pil.alpha_composite(layer)


def pl_arrow_label(pil, ev, cam, t, tip, ctx):
    info = ctx.get("arrow_end", {}).get(id(ev))
    if info is None or not ev.get("label") or info[1] < 0.7:
        return
    e = info[0]
    d3 = ImageDraw.Draw(pil); f2 = font(ev.get("label_size", 34), "ExtraBold")
    w = tw(d3, ev["label"], f2)
    d3.text((min(max(e[0] - w / 2, 12), W - w - 12), e[1] - 70), ev["label"], font=f2, fill=(255, 255, 255), stroke_width=5, stroke_fill=(6, 12, 24))



_VIG = None


def cv_tint(img, ev, cam, t, tip, ctx):
    """Whole-frame colour grade: night / dawn.  mult=(r,g,b) multiplier, add=(r,g,b), vignette 0..1, fade_in seconds."""
    global _VIG
    a = fade_of(ev, t) * smooth((t - ev["t0"]) / ev.get("fade_in", 1.0))
    if a <= 0.01:
        return
    m = np.array(C(*ev.get("mult", (0.40, 0.52, 0.88))), np.float32)
    ad = np.array(C(*ev.get("add", (0, 0, 0))), np.float32)
    k = 1.0 - a + a * m
    out = img.astype(np.float32) * k + a * ad
    vg = ev.get("vignette", 0.0)
    if vg > 0:
        if _VIG is None:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
            _VIG = np.clip(r - 0.35, 0, 1.2)[:, :, None]
        out *= 1.0 - np.clip(_VIG * vg * a, 0, 0.85)
    img[:] = np.clip(out, 0, 255).astype(np.uint8)

CV_TYPES = dict(tint=cv_tint, icon=cv_icon, badge=cv_badge, pin=cv_pin, poly=cv_poly, country=cv_country, water=cv_water, frost=cv_frost, arrow=cv_arrow, confetti=cv_confetti)
PIL_TYPES = dict(tag=pl_tag, counter=pl_counter, bubble=pl_bubble, arrow=pl_arrow_label)
for _e in EVENTS:
    if _e["type"] not in CV_TYPES and _e["type"] not in PIL_TYPES:
        raise ValueError("unknown event type: " + str(_e["type"]))


# ------------------------------------------------------------------ globe finale (optional)
def render_globe(t, fin):
    t0 = RT(fin["t0"]); k = t - t0
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = np.array(C(3, 8, 20), np.uint8)
    for sx, sy, sr in STARS:
        a = 0.35 + 0.65 * abs(math.sin(t * 1.5 + sx * 20))
        cv2.circle(img, (int(sx * W), int(sy * H)), 1 + int(sr * 1.4), (int(210 * a),) * 3, -1, cv2.LINE_AA)
    cx, cy = W / 2, fin.get("cy", 700)
    R = fin.get("radius", 335) * (0.85 + 0.15 * smooth(k / 0.7))
    lon_a, lat_a, lon_b, lat_b = fin.get("spin", (-60, 10, 20, 40))
    sd = fin.get("spin_dur", 3.4)
    lon0 = lon_a + (lon_b - lon_a) * smooth(k / sd)
    lat0 = (lat_a + (lat_b - lat_a) * smooth(k / sd)) * KD
    x0, x1, y0, y1 = max(0, int(cx - R - 40)), min(W, int(cx + R + 40)), max(0, int(cy - R - 40)), min(H, int(cy + R + 40))
    glow = np.zeros_like(img)
    cv2.circle(glow, (int(cx), int(cy)), int(R * 1.03), C(70, 150, 255), -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(glow, (0, 0), 26)
    img = np.clip(img.astype(np.int16) + glow.astype(np.int16) * 0.65, 0, 255).astype(np.uint8)
    X = (np.arange(x0, x1, dtype=np.float32)[None, :] - cx) / R
    Y = (cy - np.arange(y0, y1, dtype=np.float32)[:, None]) / R
    X, Y = np.broadcast_arrays(X, Y)
    r2 = X ** 2 + Y ** 2
    Zs = np.sqrt(np.clip(1 - r2, 0, 1))
    lat = np.arcsin(np.clip(Zs * math.sin(lat0) + Y * math.cos(lat0), -1, 1))
    lon = np.radians(lon0) + np.arctan2(X, Zs * math.cos(lat0) - Y * math.sin(lat0))
    col = ((np.degrees(lon) + 180) / 360 * TEX[2].shape[1]) % TEX[2].shape[1]
    row = (90 - np.degrees(lat)) / 180 * TEX[2].shape[0]
    samp = cv2.remap(TEX[2], col.astype(np.float32), row.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    shade = (0.45 + 0.65 * Zs ** 0.55)[..., None]
    lit = np.clip(samp.astype(np.float32) * shade, 0, 255)
    rim = np.clip((Zs < 0.25) * (0.25 - Zs) * 4, 0, 1)[..., None]
    lit = lit * (1 - rim * 0.5) + np.array(C(90, 170, 255), np.float32) * rim * 0.5
    edge = np.clip((1 - np.sqrt(r2)) * R * 0.5, 0, 1)[..., None]
    patch = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = np.clip(patch * (1 - edge) + lit * edge, 0, 255).astype(np.uint8)

    def proj(lo, la):
        lo = np.radians(lo - lon0); la = np.radians(la)
        cosc = math.sin(lat0) * np.sin(la) + math.cos(lat0) * np.cos(la) * np.cos(lo)
        px = cx + R * np.cos(la) * np.sin(lo)
        py = cy - R * (math.cos(lat0) * np.sin(la) - math.sin(lat0) * np.cos(la) * np.cos(lo))
        return px, py, cosc

    lons = ROUTE[:, 0].copy(); lons = np.where(lons > 180, lons - 360, lons)
    lats = yinv(ROUTE[:, 1])
    f = smooth((k - 0.2) / fin.get("route_dur", 2.9)) if fin.get("route", True) else 1.0
    n = max(2, int(len(ROUTE) * f))
    px, py, cc = proj(lons[:n], lats[:n])
    run = []
    for x, y, c_ in zip(px, py, cc):
        if c_ > 0.03:
            run.append((x, y))
        else:
            if len(run) > 1:
                cv2.polylines(img, [np.round(np.array(run) * 16).astype(np.int32)], False, C(255, 232, 20), 5, cv2.LINE_AA, 4)
            run = []
    if len(run) > 1:
        cv2.polylines(img, [np.round(np.array(run) * 16).astype(np.int32)], False, C(255, 232, 20), 5, cv2.LINE_AA, 4)
    if fin.get("home_pin", True) and f > 0.97:
        hx, hy, hc = proj(*HOME_LL)
        if hc > 0.05:
            pin(img, hx, hy, t)
    return img


# ------------------------------------------------------------------ frame composition
def active(e, t):
    return e["t0"] <= t <= e["t1"] + e.get("fade", 0.35)


def render_world(t):
    cam = camera(t)
    img = base_image(cam)
    tip = draw_route(img, cam, t)
    draw_walker(img, cam, t, tip)
    ctx = {}
    for e in EVENTS:
        if e["type"] in CV_TYPES and active(e, t):
            CV_TYPES[e["type"]](img, e, cam, t, tip, ctx)
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert("RGBA")
    for e in EVENTS:
        if e["type"] in PIL_TYPES and active(e, t):
            PIL_TYPES[e["type"]](pil, e, cam, t, tip, ctx)
    return cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)


def finish(img, t, globe=False):
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert("RGBA")
    fin = cfg("FINALE", None)
    if globe and fin:
        t0 = RT(fin["t0"])
        for i, p in enumerate(fin.get("pills", [])):
            text, pt = p[0], RT(p[1])
            y = p[2] if len(p) > 2 else 150 + 82 * i
            if t >= pt:
                u = popf(t, pt)
                tag(pil, text, 360, y, 62, 0, "blue", min(u, 1.0), u, "ExtraBold")
    draw = ImageDraw.Draw(pil)
    for a, b, g, hl in CHUNKS:
        if a <= t < b:
            f = font(CAP["size"], "ExtraBold")
            sp = tw(draw, " ", f)
            ws = [tw(draw, w, f) for w in g]
            total = sum(ws) + sp * (len(g) - 1)
            x = (W - total) / 2; y = CAP["y"]
            for w, wd in zip(g, ws):
                col = CAP["hl"] if key(w) in hl else (255, 255, 255)
                draw.text((x, y), w, font=f, fill=col, stroke_width=CAP["stroke"], stroke_fill=(6, 12, 24))
                x += wd + sp
            break
    return cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)


def render(t):
    fin = cfg("FINALE", None)
    if fin:
        t0 = RT(fin["t0"])
        if t >= t0 - 0.21:
            g = render_globe(t, fin)
            if t < t0 + 0.24:
                base = render_world(t)
                a = smooth((t - (t0 - 0.21)) / 0.45)
                g = cv2.addWeighted(g, a, base, 1 - a, 0)
            return finish(g, t, globe=True)
    return finish(render_world(t), t)


HOOK_BLUR = cfg("HOOK_BLUR", 2.0)     # seconds of heavy motion blur at the very start


# ------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--test", type=float, nargs="*")
    ap.add_argument("--range", type=int, nargs=2)
    ap.add_argument("--end", type=float, default=None, help="render only the first N seconds")
    ap.add_argument("--out", default=os.path.join(HERE, "output", "video.mp4"))
    args = ap.parse_args()
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    total = int(math.ceil((args.end or VIDEO_END) * FPS))
    if args.test is not None:
        fr = [cv2.resize(render(t), (360, 640)) for t in args.test]
        rows = []
        for i in range(0, len(fr), 8):
            row = fr[i:i + 8]
            while len(row) < 8:
                row.append(np.zeros_like(fr[0]))
            rows.append(np.concatenate(row, 1))
        cv2.imwrite(os.path.join(HERE, "output", "test.png"), np.concatenate(rows, 0))
        print("wrote output/test.png")
        return
    if args.range:
        render_chunk(args.range[0], args.range[1], os.path.join(HERE, "output", "part.mp4"))
        return
    n = max(1, args.workers)
    edges = [int(round(total * i / n)) for i in range(n + 1)]
    parts, procs = [], []
    import multiprocessing as mp
    for i in range(n):
        out = os.path.join(HERE, "output", f"part_{i:02d}.mp4")
        parts.append(out)
        pr = mp.Process(target=render_chunk, args=(edges[i], edges[i + 1], out))
        pr.start(); procs.append(pr)
    for pr in procs:
        pr.join()
        if pr.exitcode != 0:
            sys.exit("a render worker failed")
    lst = os.path.join(HERE, "output", "parts.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst]
    if os.path.exists(AUDIO):
        cmd += ["-i", AUDIO, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", args.out]
    else:
        print("NOTE: assets/" + os.path.basename(AUDIO) + " not found -> silent video")
        cmd += ["-c:v", "copy", args.out]
    subprocess.check_call(cmd)
    for p in parts:
        os.remove(p)
    print("done ->", args.out)


if __name__ == "__main__":
    main()
