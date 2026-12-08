"""Wealth Math v2 'cinematic' renderer: clean, minimal, glowing line-art like the viral refs.

Rendered at 2x then downsampled (smooth edges), with bloom, soft spotlight beams, film grain,
3D-shaded bust figures, line-art props, ONE persistent world per video (elements can `span`
several scenes), slow continuous camera push, word-by-word captions with dim preview, and SFX.

Usage: python3 -I wm/story2.py <spec.json> <voice_dir> <out.mp4> [--preview <dir>]
Spec format: CINEMATIC_SPEC.md
"""
import sys, os, re, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render as R  # noqa: E402
import story as S1  # noqa: E402  (caption parsing / timing / censor helpers)

W, H, FPS = 1080, 1920, 30
SS = 2                      # supersample factor
CW, CH = W * SS, H * SS
FLOOR = 1400
WHITE, GREY, DIM = (240, 240, 240), (125, 125, 130), (70, 70, 76)
INTER = '/usr/share/fonts/opentype/inter/InterDisplay-{}.otf'
SERIF_IT = S1.SERIF_IT
_fc = {}


def F(size, w='Bold'):
    size = max(int(size), 4)
    k = (size, w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(SERIF_IT if w == 'serif' else INTER.format(w), size)
    return _fc[k]


clamp, eo, eback, prog = S1.clamp, S1.eo, S1.eback, S1.prog


def ss(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def A(c, a):
    return tuple(c) + (int(255 * clamp(a)),)


# ---------------- camera ----------------
class Cam:
    z, cx, cy = 1.0, W / 2, 1150


def X(x):
    return (Cam.cx + (x - Cam.cx) * Cam.z) * SS


def Y(y):
    return (Cam.cy + (y - Cam.cy) * Cam.z) * SS


def L(v):           # length in world units -> canvas px
    return v * Cam.z * SS


# ---------------- static layers ----------------
def _bg():
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    r = np.hypot((xx - W / 8) / (W / 8), (yy - H / 5.5) / (H / 3.2))
    v = 6 + 16 * np.clip(1 - r, 0, 1) ** 2
    im = Image.fromarray(np.stack([v, v, v * 1.05], -1).clip(0, 255).astype(np.uint8), 'RGB')
    return im.resize((CW, CH), Image.BICUBIC)


def _beam(w_top=140, w_bot=480, h=1500, a=20):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    d.polygon([(W / 2 - w_top / 2, 0), (W / 2 + w_top / 2, 0), (W / 2 + w_bot / 2, h), (W / 2 - w_bot / 2, h)], fill=a)
    d.ellipse([W / 2 - w_bot / 2, h - 40, W / 2 + w_bot / 2, h + 40], fill=int(a * 1.2))
    im = im.filter(ImageFilter.GaussianBlur(40))
    return im.resize((CW, CH), Image.BICUBIC)


def _vig():
    yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
    r = np.hypot((xx - W / 4) / (W / 4), (yy - H / 4) / (H / 4))
    a = (np.clip((r - 0.6) / 0.8, 0, 1) ** 1.6 * 210).astype(np.uint8)
    v = np.zeros((H // 2, W // 2, 4), np.uint8)
    v[..., 3] = a
    return Image.fromarray(v, 'RGBA').resize((W, H), Image.BICUBIC)


def _grain(seed):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 5, (H // 2, W // 2)).astype(np.float32)
    return Image.fromarray((n + 128).clip(0, 255).astype(np.uint8), 'L').resize((W, H), Image.NEAREST)


def _glow(size, peak):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    a = (np.clip(1 - r, 0, 1) ** 2.2 * peak).astype(np.uint8)
    im = np.zeros((size, size, 4), np.uint8)
    im[..., :3] = 255
    im[..., 3] = a
    return Image.fromarray(im, 'RGBA')


BG = BEAM = VIG = None
GRAINS = []
GLOW = _glow(600, 110)


def init_static():
    global BG, BEAM, VIG, GRAINS
    if BG is None:
        BG, BEAM, VIG = _bg(), _beam(), _vig()
        GRAINS = [_grain(s) for s in range(6)]


# ---------------- primitives (world coords, drawn on 2x canvas) ----------------
def glow_at(img, x, y, size=300, a=1.0):
    s = max(int(L(size) * 2), 8)
    g = GLOW.resize((s, s), Image.BILINEAR)
    if a < 1:
        arr = np.array(g)
        arr[..., 3] = (arr[..., 3] * a).astype(np.uint8)
        g = Image.fromarray(arr)
    img.paste(g.convert('RGB'), (int(X(x) - s / 2), int(Y(y) - s / 2)), g)


def beam_at(img, x, a=1.0, floor=FLOOR):
    b = BEAM if a >= 1 else BEAM.point(lambda v: int(v * a))
    img.paste((255, 255, 255), (int(X(x) - CW / 2), 0), b) if int(X(x) - CW / 2) == 0 else img.paste(Image.new('RGB', b.size, (255, 255, 255)), (int(X(x) - CW / 2), 0), b)


def floor_line(d, y=FLOOR, a=1.0):
    x = 30
    while x < W - 30:
        fade = min(1, (x - 30) / 260, (W - 30 - x) / 260)
        d.line([(X(x), Y(y)), (X(x + 14), Y(y))], fill=A(WHITE, 0.32 * a * fade), width=max(int(L(2)), 2))
        x += 26


def bust(img, d, x, y, s=1.0, kind='you', a=1.0, point=None, prop=None):
    """Rounded bust figure standing on y. kind: you (bright, glowing) / dim (filled grey) / hollow (outline)."""
    if a <= 0:
        return
    hr, bw, bh = 27 * s, 104 * s, 82 * s
    hy = y - bh - 14 * s - hr
    if kind == 'you':
        glow_at(img, x, y - 70 * s, 330 * s, a)
        d.ellipse([X(x - 80 * s), Y(y - 10 * s), X(x + 80 * s), Y(y + 10 * s)], fill=A(WHITE, 0.10 * a))
        fill, out = A((238, 238, 238), a), None
    elif kind == 'dim':
        fill, out = A((105, 105, 110), a), None
    else:
        fill, out = A((10, 10, 12), a), A((150, 150, 155), a)
    box = [X(x - bw / 2), Y(y - bh), X(x + bw / 2), Y(y)]
    d.rounded_rectangle(box, radius=int(L(46 * s)), fill=fill, outline=out, width=max(int(L(3)), 2),
                        corners=(True, True, False, False))
    d.ellipse([X(x - hr), Y(hy - hr), X(x + hr), Y(hy + hr)], fill=fill, outline=out, width=max(int(L(3)), 2))
    if kind == 'you':   # soft shading: darker lower body
        d.rounded_rectangle([X(x - bw / 2), Y(y - bh * 0.45), X(x + bw / 2), Y(y)], radius=int(L(10)),
                            fill=A((200, 200, 204), 0.55 * a), corners=(False, False, False, False))
    if point:
        sx = x + (bw / 2 - 12 * s) * (1 if point == 'right' else -1)
        ex = sx + 70 * s * (1 if point == 'right' else -1)
        d.line([(X(sx), Y(y - bh + 30 * s)), (X(ex), Y(y - bh + 18 * s))], fill=fill, width=int(L(24 * s)))
        d.ellipse([X(ex - 12 * s), Y(y - bh + 6 * s), X(ex + 12 * s), Y(y - bh + 30 * s)], fill=fill)
    if prop == 'cap':
        cy = hy - hr + 2 * s
        d.polygon([(X(x - 46 * s), Y(cy)), (X(x), Y(cy - 16 * s)), (X(x + 46 * s), Y(cy)), (X(x), Y(cy + 14 * s))],
                  fill=A((235, 235, 235), a), outline=A((20, 20, 20), a))
    elif prop == 'crown':
        cy = hy - hr - 6 * s
        pts = [(x - 26 * s, cy), (x - 26 * s, cy - 26 * s), (x - 12 * s, cy - 12 * s), (x, cy - 32 * s),
               (x + 12 * s, cy - 12 * s), (x + 26 * s, cy - 26 * s), (x + 26 * s, cy)]
        d.polygon([(X(px), Y(py)) for px, py in pts], fill=A(WHITE, a))


def pill(d, x, y, text, a=1.0, size=28, invert=False):
    f = F(L(size) / Cam.z * 1.0 * SS / SS * Cam.z, 'Bold') if False else F(size * SS, 'Bold')
    s = ' '.join(text.upper()) if len(text) < 22 else text.upper()
    w = f.getlength(s) / SS + 48
    bg, fg = ((240, 240, 240), (12, 12, 12)) if not invert else ((12, 12, 12), (240, 240, 240))
    d.rounded_rectangle([X(x - w / 2), Y(y - 25), X(x + w / 2), Y(y + 25)], radius=int(L(25)), fill=A(bg, a),
                        outline=A((240, 240, 240), a), width=2)
    d.text((X(x), Y(y + 1)), s, font=F(size * SS * Cam.z, 'Bold'), fill=A(fg, a), anchor='mm')


def label(d, x, y, text, a=1.0, size=26, color=GREY, spaced=True):
    s = ' '.join(text.upper()) if spaced else text
    d.text((X(x), Y(y)), s, font=F(size * SS * Cam.z, 'SemiBold'), fill=A(color, a), anchor='mm')


def big_text(d, x, y, text, a=1.0, size=120, w='Black', color=WHITE):
    d.text((X(x), Y(y)), text, font=F(size * SS * Cam.z, w), fill=A(color, a), anchor='mm')


def LW(v=4):
    return max(int(L(v)), 2)


# ---------------- icons (line art) ----------------
def icon(img, d, name, x, y, s=1.0, a=1.0, t=0.0, text=''):
    c = A(WHITE, a)
    lw = LW(4)
    if name == 'clock':
        r = 70 * s
        glow_at(img, x, y, 260 * s, 0.5 * a)
        d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], fill=A((8, 8, 10), a), outline=c, width=LW(5))
        for k in range(12):
            an = k / 12 * 2 * math.pi
            d.line([(X(x + 0.82 * r * math.sin(an)), Y(y - 0.82 * r * math.cos(an))),
                    (X(x + 0.92 * r * math.sin(an)), Y(y - 0.92 * r * math.cos(an)))], fill=c, width=LW(3))
        ah = t * 0.8
        d.line([(X(x), Y(y)), (X(x + 0.45 * r * math.sin(ah / 12)), Y(y - 0.45 * r * math.cos(ah / 12)))], fill=c, width=LW(6))
        d.line([(X(x), Y(y)), (X(x + 0.7 * r * math.sin(ah)), Y(y - 0.7 * r * math.cos(ah)))], fill=c, width=LW(4))
    elif name == 'box':
        w_, dp = 190 * s, 55 * s
        x0, y0 = x - w_ / 2, y - w_
        d.rectangle([X(x0), Y(y0), X(x0 + w_), Y(y)], fill=A((6, 6, 8), a), outline=c, width=LW(5))
        d.polygon([(X(x0), Y(y0)), (X(x0 + dp), Y(y0 - dp)), (X(x0 + w_ + dp), Y(y0 - dp)), (X(x0 + w_), Y(y0))], outline=c, width=LW(3))
        d.polygon([(X(x0 + w_), Y(y0)), (X(x0 + w_ + dp), Y(y0 - dp)), (X(x0 + w_ + dp), Y(y - dp)), (X(x0 + w_), Y(y))], outline=c, width=LW(3))
        if text:
            d.text((X(x), Y(y0 + 52 * s)), text, font=F(54 * s * SS * Cam.z, 'Black'), fill=c, anchor='mm')
    elif name == 'bill':
        w_, h_ = 300 * s, 140 * s
        ang = math.sin(t * 1.3) * 0.08 - 0.1
        cs, sn = math.cos(ang), math.sin(ang)
        pts = [(x + cs * dx - sn * dy, y + sn * dx + cs * dy) for dx, dy in ((-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2, h_ / 2), (-w_ / 2, h_ / 2))]
        glow_at(img, x, y, 420 * s, 0.4 * a)
        d.polygon([(X(px), Y(py)) for px, py in pts], fill=A((225, 225, 222), a), outline=A((40, 40, 40), a))
        d.ellipse([X(x - 40 * s), Y(y - 40 * s), X(x + 40 * s), Y(y + 40 * s)], outline=A((40, 40, 40), a), width=LW(4))
        d.text((X(x), Y(y)), '$', font=F(54 * s * SS * Cam.z, 'Black'), fill=A((40, 40, 40), a), anchor='mm')
    elif name == 'coin':
        r = 38 * s
        d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], fill=A((200, 200, 200), a), outline=c, width=LW(3))
        d.text((X(x), Y(y)), '$', font=F(40 * s * SS * Cam.z, 'Black'), fill=A((30, 30, 30), a), anchor='mm')
    elif name == 'gauge':
        r = 90 * s
        d.arc([X(x - r), Y(y - r), X(x + r), Y(y + r)], 200, 340, fill=c, width=LW(6))
        for k in range(7):
            an = math.radians(200 + k * 140 / 6)
            d.line([(X(x + 0.78 * r * math.cos(an)), Y(y + 0.78 * r * math.sin(an))), (X(x + 0.92 * r * math.cos(an)), Y(y + 0.92 * r * math.sin(an)))], fill=c, width=LW(3))
        val = clamp(float(text or 0.8))
        an = math.radians(200 + 140 * val * eo(t / 1.2))
        d.line([(X(x), Y(y)), (X(x + 0.75 * r * math.cos(an)), Y(y + 0.75 * r * math.sin(an)))], fill=c, width=LW(6))
    elif name == 'magnifier':
        r = 55 * s
        d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], outline=c, width=LW(7))
        d.line([(X(x + 0.7 * r), Y(y + 0.7 * r)), (X(x + 1.6 * r), Y(y + 1.6 * r))], fill=c, width=LW(12))
    elif name == 'laptop':
        w_, h_ = 200 * s, 125 * s
        d.rounded_rectangle([X(x - w_ / 2), Y(y - h_), X(x + w_ / 2), Y(y)], radius=int(L(8)), fill=A((8, 8, 10), a), outline=c, width=LW(4))
        for k in range(3):
            d.line([(X(x - w_ / 2 + 30 * s), Y(y - h_ + 35 * s + k * 26 * s)), (X(x + w_ / 2 - (30 + 40 * k) * s), Y(y - h_ + 35 * s + k * 26 * s))], fill=A(WHITE, 0.6 * a), width=LW(3))
        d.polygon([(X(x - w_ / 2 - 20 * s), Y(y + 18 * s)), (X(x + w_ / 2 + 20 * s), Y(y + 18 * s)), (X(x + w_ / 2), Y(y)), (X(x - w_ / 2), Y(y))], outline=c, width=LW(4))
    elif name == 'phone':
        w_, h_ = 110 * s, 200 * s
        d.rounded_rectangle([X(x - w_ / 2), Y(y - h_ / 2), X(x + w_ / 2), Y(y + h_ / 2)], radius=int(L(18 * s)), fill=A((8, 8, 10), a), outline=c, width=LW(4))
        d.rounded_rectangle([X(x - 18 * s), Y(y - h_ / 2 + 10 * s), X(x + 18 * s), Y(y - h_ / 2 + 18 * s)], radius=int(L(4)), fill=c)
        if text:
            d.text((X(x), Y(y)), text, font=F(30 * s * SS * Cam.z, 'Black'), fill=c, anchor='mm')
    elif name == 'house':
        w_, h_ = 180 * s, 120 * s
        d.rectangle([X(x - w_ / 2), Y(y - h_), X(x + w_ / 2), Y(y)], fill=A((8, 8, 10), a), outline=c, width=LW(4))
        d.polygon([(X(x - w_ / 2 - 20 * s), Y(y - h_)), (X(x), Y(y - h_ - 90 * s)), (X(x + w_ / 2 + 20 * s), Y(y - h_))], outline=c, width=LW(4))
        d.rectangle([X(x - 22 * s), Y(y - 60 * s), X(x + 22 * s), Y(y)], outline=c, width=LW(3))
    elif name == 'car':
        w_ = 260 * s
        d.line([(X(x - w_ / 2), Y(y - 30 * s)), (X(x - w_ / 2), Y(y - 60 * s)), (X(x - w_ / 4), Y(y - 70 * s)), (X(x - w_ / 6), Y(y - 110 * s)),
                (X(x + w_ / 5), Y(y - 110 * s)), (X(x + w_ / 3), Y(y - 70 * s)), (X(x + w_ / 2), Y(y - 60 * s)), (X(x + w_ / 2), Y(y - 30 * s))], fill=c, width=LW(4), joint='curve')
        for wx in (-w_ / 3.2, w_ / 3.2):
            d.ellipse([X(x + wx - 28 * s), Y(y - 58 * s), X(x + wx + 28 * s), Y(y - 2 * s)], fill=A((8, 8, 10), a), outline=c, width=LW(4))
        d.line([(X(x - w_ / 2), Y(y - 30 * s)), (X(x + w_ / 2), Y(y - 30 * s))], fill=c, width=LW(3))
    elif name == 'trophy':
        d.arc([X(x - 60 * s), Y(y - 150 * s), X(x + 60 * s), Y(y - 30 * s)], 0, 180, fill=c, width=LW(5))
        d.line([(X(x - 60 * s), Y(y - 90 * s)), (X(x + 60 * s), Y(y - 90 * s))], fill=c, width=LW(5))
        d.line([(X(x), Y(y - 30 * s)), (X(x), Y(y - 5 * s))], fill=c, width=LW(5))
        d.rectangle([X(x - 40 * s), Y(y - 8 * s), X(x + 40 * s), Y(y + 6 * s)], outline=c, width=LW(4))
    elif name == 'lock':
        d.arc([X(x - 40 * s), Y(y - 110 * s), X(x + 40 * s), Y(y - 30 * s)], 180, 360, fill=c, width=LW(6))
        d.rounded_rectangle([X(x - 60 * s), Y(y - 70 * s), X(x + 60 * s), Y(y + 20 * s)], radius=int(L(10)), fill=A((8, 8, 10), a), outline=c, width=LW(5))
    elif name in ('check', 'cross'):
        r = 46 * s
        d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], outline=c, width=LW(4))
        if name == 'check':
            d.line([(X(x - 20 * s), Y(y)), (X(x - 5 * s), Y(y + 16 * s)), (X(x + 22 * s), Y(y - 16 * s))], fill=c, width=LW(7), joint='curve')
        else:
            d.line([(X(x - 18 * s), Y(y - 18 * s)), (X(x + 18 * s), Y(y + 18 * s))], fill=c, width=LW(7))
            d.line([(X(x + 18 * s), Y(y - 18 * s)), (X(x - 18 * s), Y(y + 18 * s))], fill=c, width=LW(7))
    elif name == 'store':
        w_, h_ = 300 * s, 150 * s
        d.rectangle([X(x - w_ / 2), Y(y - h_), X(x + w_ / 2), Y(y)], fill=A((8, 8, 10), a), outline=c, width=LW(4))
        for k in range(6):
            d.line([(X(x - w_ / 2 + k * w_ / 6), Y(y - h_)), (X(x - w_ / 2 + (k + 0.5) * w_ / 6), Y(y - h_ + 30 * s))], fill=c, width=LW(3))
        d.rectangle([X(x - 30 * s), Y(y - 80 * s), X(x + 30 * s), Y(y)], outline=c, width=LW(3))
        if text:
            f = F(34 * s * SS * Cam.z, 'Black')
            tw = f.getlength(text) / SS / Cam.z + 36
            d.rectangle([X(x - tw / 2), Y(y - h_ - 70 * s), X(x + tw / 2), Y(y - h_ - 20 * s)], fill=A((8, 8, 10), a), outline=c, width=LW(4))
            d.text((X(x), Y(y - h_ - 45 * s)), text.upper(), font=f, fill=c, anchor='mm')
    if text and name not in ('box', 'phone', 'gauge', 'store'):
        label(d, x, y + 95 * s if name not in ('bill',) else y + 105 * s, text, a)


# ---------------- elements ----------------
def curve_pts(kind, x0, x1, yb, h, n=120):
    pts = []
    for q in range(n + 1):
        u = q / n
        if kind == 'peak':
            yv = (u / 0.42) ** 1.6 if u < 0.42 else math.exp(-((u - 0.42) / 0.33) ** 2) * 0.82 + 0.18 * (1 - (u - 0.42) / 0.58)
        elif kind == 'exp':
            yv = (math.exp(3.4 * u) - 1) / (math.exp(3.4) - 1)
        elif kind == 'flat':
            yv = 0.25 + 0.03 * math.sin(u * 9)
        elif kind == 'bell':
            yv = math.exp(-((u - 0.5) ** 2) / 0.025)
        elif kind == 'steps':
            yv = (math.floor(u * 6) + min((u * 6) % 1 * 3, 1)) / 6
        elif kind == 'zigzag_up':
            yv = 0.15 + 0.75 * u + 0.06 * math.sin(u * 28)
        else:
            yv = u
        pts.append((x0 + (x1 - x0) * u, yb - h * yv))
    return pts


ICON_NAMES = {'clock', 'box', 'bill', 'coin', 'gauge', 'magnifier', 'laptop', 'phone', 'house', 'car', 'trophy',
              'lock', 'check', 'cross', 'store'}


def draw_el(img, d, e, t, sc_dur):
    """t = seconds since the element's scene started (continues across spanned scenes)."""
    k = e['type']
    at = e.get('at', 0)
    p = eo(prog(t, at, 0.45))
    if p <= 0 and k not in ('curve',):
        return
    if k == 'you' or k == 'figure':
        x, y = e.get('x', W / 2), e.get('y', FLOOR)
        if 'to' in e:
            mp = ss(prog(t, e.get('move_at', at + 0.3), e.get('move_dur', 2.0)))
            x = x + (e['to'][0] - x) * mp
            y = y + (e['to'][1] - y) * mp
        kind = 'you' if k == 'you' else e.get('style', 'hollow')
        bust(img, d, x, y + (1 - p) * 20, e.get('scale', 1.25 if k == 'you' else 1.0), kind, p * e.get('alpha', 1.0),
             e.get('point'), e.get('prop'))
        if e.get('label'):
            label(d, x, y + 42, e['label'], p)
        if e.get('beam') and k == 'you':
            pass
    elif k == 'crowd':
        n, x0, x1 = e.get('n', 7), e.get('x0', 120), e.get('x1', 960)
        y = e.get('y', FLOOR)
        hi = e.get('highlight')
        for q in range(n):
            pq = eo(prog(t, at + q * e.get('stagger', 0.06), 0.4))
            x = x0 + (x1 - x0) * (q / max(n - 1, 1))
            if q == hi:
                bust(img, d, x, y, e.get('scale', 0.75) * 1.15, 'you', pq)
            else:
                bust(img, d, x, y, e.get('scale', 0.75), e.get('style', 'dim'), pq * 0.9)
    elif k == 'people_grid':
        cols, rows = e.get('cols', 8), e.get('rows', 7)
        x0, y0, gap = e.get('x', 160), e.get('y', 760), e.get('gap', 95)
        hi = e.get('highlight', -1)
        for q in range(cols * rows):
            pq = eo(prog(t, at + q * e.get('stagger', 0.012), 0.3))
            if pq <= 0:
                continue
            gx, gy = x0 + (q % cols) * gap, y0 + (q // cols) * gap * 1.05
            bust(img, d, gx, gy, 0.42 * (1.15 if q == hi else 1), 'you' if q == hi else 'dim', pq * (1 if q == hi else 0.7))
    elif k == 'curve':
        x0, x1, yb, h = e.get('x0', 90), e.get('x1', 990), e.get('y', 1330), e.get('h', 640)
        pts = curve_pts(e.get('kind', 'peak'), x0, x1, yb, h)
        dp = ss(prog(t, at, e.get('draw_dur', 1.6)))
        nshow = max(int(len(pts) * dp), 2)
        if dp > 0:
            seg = [(X(px), Y(py)) for px, py in pts[:nshow]]
            d.line(seg, fill=A(WHITE, 0.92), width=LW(e.get('width', 5)), joint='curve')
            if e.get('dots'):
                for q in range(0, nshow, 12):
                    px, py = pts[q]
                    d.ellipse([X(px - 5), Y(py - 5), X(px + 5), Y(py + 5)], fill=A(WHITE, 0.8))
        if e.get('axis', True):
            d.line([(X(x0), Y(yb + 30)), (X(x1), Y(yb + 30))], fill=A(WHITE, 0.15), width=LW(2))
            for q in range(16):
                xx = x0 + (x1 - x0) * q / 15
                d.line([(X(xx), Y(yb + 24)), (X(xx), Y(yb + 36))], fill=A(WHITE, 0.2), width=LW(2))
        r = e.get('rider')
        if r and dp >= 0.98:
            u0, u1 = r.get('from', r.get('u', 0.42)), r.get('to', r.get('u', 0.42))
            mu = u0 + (u1 - u0) * ss(prog(t, r.get('at', at + 1.6), r.get('dur', 2.0)))
            idx = min(int(mu * (len(pts) - 1)), len(pts) - 1)
            bust(img, d, pts[idx][0], pts[idx][1] - 4, r.get('scale', 0.9), 'you', 1, None, r.get('prop'))
        for f_ in e.get('followers', []):
            fp = eo(prog(t, f_.get('at', at), 0.4))
            idx = min(int(f_['u'] * (len(pts) - 1)), len(pts) - 1)
            bust(img, d, pts[idx][0], pts[idx][1] - 4, f_.get('scale', 0.75), f_.get('style', 'hollow'), fp, None, f_.get('prop'))
    elif k == 'counter':
        x, y = e.get('x', W / 2), e.get('y', 800)
        v0, v1 = e.get('from', e.get('value')), e.get('value')
        if isinstance(v1, (int, float)):
            cp = ss(prog(t, at, e.get('count_dur', 1.4)))
            val = v0 + (v1 - v0) * cp
            s = e.get('prefix', '') + (f'{val:,.0f}' if (abs(v1) >= 1000 or e.get('comma')) else f'{val:.0f}') + e.get('suffix', '')
        else:
            s = str(v1)
        label(d, x, y - e.get('size', 110) * 0.72, e.get('label', ''), p, 26)
        big_text(d, x, y, s, p, e.get('size', 110))
    elif k == 'pill':
        pill(d, e.get('x', W / 2), e.get('y', 760), e['text'], p, e.get('size', 26), e.get('invert', False))
    elif k == 'label':
        label(d, e.get('x', W / 2), e.get('y', 760), e['text'], p, e.get('size', 26))
    elif k == 'big':
        big_text(d, e.get('x', W / 2), e.get('y', 820), e['text'], p, e.get('size', 120))
        if e.get('sub'):
            label(d, e.get('x', W / 2), e.get('y', 820) - e.get('size', 120) * 0.7, e['sub'], p)
    elif k == 'prop' or (k == 'icon' and e['name'] not in ICON_NAMES):
        # topic props from wm/props.py (50+ line-art objects) with meme entrances: pop/drop/slide/shake/spin/float
        x, y = e.get('x', W / 2), e.get('y', 1000)
        size = e.get('size', 180 * e.get('scale', 1.0) if k == 'icon' else 240)
        S1.draw_prop(img, e['name'], X(x), Y(y), L(size), t, at, e.get('anim', 'pop'), 1.0, None, None, e.get('glow', False))
        d = ImageDraw.Draw(img, 'RGBA')
        if e.get('label') or e.get('text'):
            label(d, x, y + size * 0.62, e.get('label') or e.get('text'), p, 26, WHITE)
        if e.get('cross_at') is not None and t >= e['cross_at']:
            cp = eo(prog(t, e['cross_at'], 0.3))
            r = size * 0.55
            d.line([(X(x - r), Y(y - r)), (X(x - r + 2 * r * cp), Y(y - r + 2 * r * cp))], fill=A(WHITE, 1), width=LW(8))
            if cp > 0.4:
                c2 = (cp - 0.4) / 0.6
                d.line([(X(x + r), Y(y - r)), (X(x + r - 2 * r * c2), Y(y - r + 2 * r * c2))], fill=A(WHITE, 1), width=LW(8))
    elif k == 'props':
        items = e['items']
        gap = e.get('gap', min(300, 900 / max(len(items), 1)))
        size = e.get('size', min(200, gap * 0.8))
        x0 = W / 2 - gap * (len(items) - 1) / 2
        for q_, it in enumerate(items):
            it = it if isinstance(it, dict) else {'name': it}
            sub = dict(it, type='prop', x=x0 + q_ * gap, y=e.get('y', 1050), size=size, at=at + q_ * e.get('stagger', 0.5),
                       anim=it.get('anim', e.get('anim', 'pop')))
            draw_el(img, d, sub, t, sc_dur)
            d = ImageDraw.Draw(img, 'RGBA')
    elif k == 'icon':
        sc_ = e.get('scale', 1.0) * (0.85 + 0.15 * eback(prog(t, at, 0.4)))
        icon(img, d, e['name'], e.get('x', W / 2), e.get('y', 1000), sc_, p, t - at, e.get('text', ''))
        if e.get('cross_at') is not None and t >= e['cross_at']:
            cp = eo(prog(t, e['cross_at'], 0.3))
            r = 90 * e.get('scale', 1.0)
            x, y = e.get('x', W / 2), e.get('y', 1000)
            d.line([(X(x - r), Y(y - r)), (X(x - r + 2 * r * cp), Y(y - r + 2 * r * cp))], fill=A(WHITE, 1), width=LW(8))
    elif k == 'hours_grid':
        cols, rows = e.get('cols', 20), e.get('rows', 14)
        x0, y0, cell = e.get('x', 190), e.get('y', 700), e.get('cell', 35)
        fill_n = int(cols * rows * ss(prog(t, at, e.get('dur', 2.0))) * e.get('fill', 1.0))
        for q in range(cols * rows):
            cx0, cy0 = x0 + (q % cols) * cell, y0 + (q // cols) * cell
            on = q < fill_n
            d.rectangle([X(cx0), Y(cy0), X(cx0 + cell - 6), Y(cy0 + cell - 6)], fill=A(WHITE, (0.85 if on else 0.08) * p))
        if e.get('caption'):
            label(d, x0 + cols * cell / 2, y0 + rows * cell + 40, e['caption'], p)
    elif k == 'bars':
        y = e.get('y', 900)
        for q, it in enumerate(e['items']):
            pq = eo(prog(t, at + q * 0.5, 0.4))
            yy = y + q * 130
            label(d, 160, yy - 40, it['label'], pq, 26, GREY)
            segs = it.get('segments', 24)
            filled = int(segs * it.get('fill', 0.1) * ss(prog(t, at + q * 0.5, 1.2)))
            for s_ in range(segs):
                sx = 140 + s_ * 26
                d.rectangle([X(sx), Y(yy - 12), X(sx + 20), Y(yy + 12)], fill=A(WHITE, (0.9 if s_ < filled else 0.12) * pq))
    elif k == 'split':
        y = e.get('y', 1150)
        dx = 30
        while dx < W - 30:
            d.line([(X(dx), Y(y)), (X(dx + 10), Y(y))], fill=A(WHITE, 0.2 * p), width=LW(2))
            dx += 22
        label(d, 200, y - 320, e.get('top', ''), p)
        label(d, 200, y + 60, e.get('bottom', ''), p)
    elif k == 'vs':
        big_text(d, e.get('x', W / 2), e.get('y', 1000), e.get('text', 'VS'), p, 70, 'Black', GREY)
    elif k == 'line':
        x0, y0, x1, y1 = e['from'][0], e['from'][1], e['to'][0], e['to'][1]
        lp = ss(prog(t, at, e.get('dur', 0.8)))
        d.line([(X(x0), Y(y0)), (X(x0 + (x1 - x0) * lp), Y(y0 + (y1 - y0) * lp))], fill=A(WHITE, 0.6 * p), width=LW(3))


# ---------------- captions ----------------
CAP_TOP = 300
CAP_STY = {'norm': ('Bold', 58), 'big': ('Black', 96), 'ital': ('serif', 72)}


def layout(words, idxs):
    lines, cur, curw = [], [], 0
    sp = F(58).getlength(' ')
    for i in idxs:
        w, s = words[i]
        f = F(CAP_STY[s][1], CAP_STY[s][0])
        ww = f.getlength(w.upper() if s == 'big' else w)
        if cur and curw + sp + ww > 900:
            lines.append((cur, curw))
            cur, curw = [], 0
        cur.append((i, s, ww))
        curw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append((cur, curw))
    pos, y = {}, CAP_TOP
    for items, lw in lines:
        asc = max(F(CAP_STY[s][1], CAP_STY[s][0]).getmetrics()[0] for _, s, _ in items)
        y += asc
        x = (W - lw) / 2
        for i, s, ww in items:
            pos[i] = (x, y, s)
            x += ww + sp
        y += 20
    return pos


def draw_captions(d, sc, t):
    words, pages, times, lays = sc['_words'], sc['_pages'], sc['_times'], sc['_layouts']
    for pi, idxs in enumerate(pages):
        p0 = times[idxs[0]]
        p1 = times[pages[pi + 1][0]] if pi + 1 < len(pages) else 1e9
        if t < p0 - 0.35 or t > p1 + 0.25:
            continue
        fo = 1 - prog(t, p1, 0.22)
        for i in idxs:
            on = eo(prog(t, times[i], 0.22))
            pre = 0.16 * eo(prog(t, times[i] - 0.35, 0.2))      # dim preview of the upcoming word
            a = max(on, pre) * fo
            if a <= 0:
                continue
            x, y, s = lays[pi][i]
            w = words[i][0].upper() if s == 'big' else words[i][0]
            col = WHITE if on > 0.05 else (150, 150, 150)
            d.text((x * SS, (y + (1 - on) * 10) * SS), w, font=F(CAP_STY[s][1] * SS, CAP_STY[s][0]),
                   fill=A(col, a), anchor='ls')


# ---------------- frame ----------------
def frame(spec, scenes, i, t, T, total):
    sc = scenes[i]
    init_static()
    Cam.z = 1.0 + spec.get('push', 0.07) * (T / max(total, 1))
    Cam.cx = W / 2 + 18 * math.sin(T * 0.13)
    img = BG.copy()
    for bx in sc.get('_beams', []):
        beam_at(img, bx)
    d = ImageDraw.Draw(img, 'RGBA')
    if sc.get('_floor', True):
        floor_line(d)
    for e, i0 in sc['_active']:
        tl = t + (scenes[i]['_start'] - scenes[i0]['_start'])
        draw_el(img, d, e, tl, sc['_dur'])
        d = ImageDraw.Draw(img, 'RGBA')
    draw_captions(d, sc, t)
    # bloom
    small = img.convert('RGB').resize((CW // 8, CH // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
    out = img.convert('RGB').resize((W, H), Image.LANCZOS)
    bl = small.resize((W, H), Image.BILINEAR)
    out = Image.fromarray(np.minimum(np.asarray(out, np.uint16) + (np.asarray(bl, np.uint16) * spec.get('bloom', 0.6)).astype(np.uint16), 255).astype(np.uint8))
    out = out.convert('RGBA')
    out.alpha_composite(VIG)
    od = ImageDraw.Draw(out, 'RGBA')
    od.text((W / 2, 205), '@wealthmath.daily', font=F(28, 'Medium'), fill=(255, 255, 255, 38), anchor='mm')
    out = out.convert('RGB')
    g = GRAINS[int(T * FPS // 3) % len(GRAINS)]
    arr = np.asarray(out, np.int16) + (np.asarray(g, np.int16)[..., None] - 128)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def prepare(spec, vdir):
    scenes = spec['scenes']
    t0 = 0.0
    for i, sc in enumerate(scenes):
        wav = f'{vdir}/l{i}.wav'
        sc['_i'] = i
        sc['_dur'] = round(max(R.dur(wav) + spec.get('gap', 0.55), 2.6) * FPS) / FPS
        sc['_start'] = t0
        t0 += sc['_dur']
        s0, s1 = S1.speech_span(wav)
        words = S1.parse_caption(S1.censor(S1.EMOJI.sub('', sc.get('caption', sc['line']))))
        sc['_words'] = words
        sc['_pages'] = S1.paginate(words)
        sc['_times'] = S1.word_times(words, 0.15 + s0, 0.15 + s1)
        sc['_layouts'] = [layout(words, p) for p in sc['_pages']]
        sc['_beams'] = sc.get('beams', spec.get('beams', [W / 2]))
        sc['_floor'] = sc.get('floor', spec.get('floor', True))
    for i, sc in enumerate(scenes):
        act = []
        for j in range(i + 1):
            for e in scenes[j].get('elements', []):
                span = e.get('span', 1)
                if span == 'all' or j <= i < j + span:
                    act.append((e, j))
        sc['_active'] = act
    return scenes, t0


def sfx_events(scenes):
    ev = []
    for i, sc in enumerate(scenes):
        s0 = sc['_start']
        if i > 0:
            ev.append((s0 - 0.1, 'whoosh', 0.35))
        for wi, (w, st) in enumerate(sc['_words']):
            if st == 'big' and (wi == 0 or sc['_words'][wi - 1][1] != 'big'):
                ev.append((s0 + sc['_times'][wi], 'boom', 0.55))
        for a_, kind_ in sc.get('sfx', []):
            ev.append((s0 + a_, kind_, 0.5))
        for e in sc.get('elements', []):
            at, k = s0 + e.get('at', 0), e['type']
            if e.get('sfx'):
                ev.append((at, e['sfx'], 0.5))
                continue
            if k == 'prop' or (k == 'icon' and e.get('name') not in ICON_NAMES):
                ev.append((at, 'vzyee', 0.45))
                if e.get('cross_at') is not None:
                    ev.append((s0 + e['cross_at'], 'record', 0.45))
                continue
            if k == 'props':
                for q, it in enumerate(e['items']):
                    ev.append((at + q * e.get('stagger', 0.5), 'vzyee' if q == 0 else 'swish', 0.4))
                    if isinstance(it, dict) and it.get('cross_at') is not None:
                        ev.append((s0 + it['cross_at'], 'record', 0.4))
                continue
            txt = str(e.get('text', '')) + str(e.get('value', '')) + str(e.get('prefix', ''))
            if k in ('pill', 'label', 'icon', 'figure', 'you', 'big'):
                ev.append((at, 'ching' if '$' in txt or e.get('name') in ('bill', 'coin') else 'pop', 0.35))
            elif k == 'counter':
                cd, q = e.get('count_dur', 1.4), 0.0
                while q < cd and isinstance(e.get('value'), (int, float)):
                    ev.append((at + q, 'tick', 0.18))
                    q += 0.08
                if e.get('prefix') == '$':
                    ev.append((at + cd, 'ching', 0.4))
            elif k == 'curve':
                ev.append((at, 'riser', 0.3))
            elif k in ('crowd', 'people_grid', 'hours_grid', 'bars'):
                ev.append((at, 'riser', 0.22))
            if e.get('cross_at') is not None:
                ev.append((s0 + e['cross_at'], 'record', 0.4))
    return ev


def render(spec_path, vdir, out_path, preview_dir=None):
    spec = json.load(open(spec_path))
    scenes, total = prepare(spec, vdir)
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        thumbs = []
        for i, sc in enumerate(scenes):
            for frac in (0.5, 0.97):
                t = sc['_dur'] * frac
                thumbs.append(frame(spec, scenes, i, t, sc['_start'] + t, total).resize((270, 480)))
        cols = 6
        m = Image.new('RGB', (280 * cols, 490 * ((len(thumbs) + cols - 1) // cols)), (60, 60, 60))
        for q, im in enumerate(thumbs):
            m.paste(im, ((q % cols) * 280, (q // cols) * 490))
        m.save(f'{preview_dir}/montage.png')
        print('preview', round(total, 1))
        return
    work = out_path + '.work'
    os.makedirs(work, exist_ok=True)
    files, prev_last = [], None
    for i, sc in enumerate(scenes):
        tmp, fin = f'{work}/tmp_s{i}.mp4', f'{work}/s{i}.mp4'
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '26',
                              '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        nfr = int(round(sc['_dur'] * FPS))
        last = None
        for k in range(nfr):
            t = k / FPS
            im = frame(spec, scenes, i, t, sc['_start'] + t, total)
            if prev_last is not None and t < 0.3:          # crossfade from previous scene
                im = Image.blend(prev_last, im, ss(t / 0.3))
            p.stdin.write(im.tobytes())
            last = im
        p.stdin.close()
        if p.wait() != 0:
            sys.exit(f'scene {i} failed')
        os.rename(tmp, fin)
        files.append(os.path.abspath(fin))
        prev_last = last
    import sfx as SFX
    SFX.build(sfx_events(scenes), total, f'{work}/sfx.wav')
    spec['_sfx'] = f'{work}/sfx.wav'
    spec.setdefault('sfx_volume', 0.3)
    starts = [sc['_start'] for sc in scenes]
    R.mix_and_mux(spec, vdir, starts, total, files, work, out_path)


if __name__ == '__main__':
    a = sys.argv[1:]
    pv = a[a.index('--preview') + 1] if '--preview' in a else None
    render(a[0], a[1], a[2], pv)
