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
    elif name == 'credit_card':
        w_, h_ = 250 * s, 155 * s
        d.rounded_rectangle([X(x - w_ / 2), Y(y - h_ / 2), X(x + w_ / 2), Y(y + h_ / 2)], radius=int(L(16 * s)), fill=A((8, 8, 10), a), outline=c, width=LW(4))
        d.rectangle([X(x - w_ / 2), Y(y - h_ / 2 + 30 * s), X(x + w_ / 2), Y(y - h_ / 2 + 55 * s)], fill=c)
        d.rounded_rectangle([X(x - w_ / 2 + 25 * s), Y(y + 5 * s), X(x - w_ / 2 + 70 * s), Y(y + 38 * s)], radius=int(L(5)), outline=c, width=LW(3))
    elif name == 'bank':
        w_ = 260 * s
        d.polygon([(X(x - w_ / 2 - 15 * s), Y(y - 170 * s)), (X(x), Y(y - 240 * s)), (X(x + w_ / 2 + 15 * s), Y(y - 170 * s))], outline=c, width=LW(4))
        for k in range(5):
            cx_ = x - w_ / 2 + 25 * s + k * (w_ - 50 * s) / 4
            d.line([(X(cx_), Y(y - 160 * s)), (X(cx_), Y(y - 20 * s))], fill=c, width=LW(8))
        d.line([(X(x - w_ / 2 - 15 * s), Y(y)), (X(x + w_ / 2 + 15 * s), Y(y))], fill=c, width=LW(6))
        d.text((X(x), Y(y - 195 * s)), '$', font=F(40 * s * SS * Cam.z, 'Black'), fill=c, anchor='mm')
    elif name == 'scale':
        tilt = float(text or 0) if text and text.replace('-', '').replace('.', '').isdigit() else 0.0
        d.line([(X(x), Y(y)), (X(x), Y(y - 200 * s))], fill=c, width=LW(5))
        d.line([(X(x - 80 * s), Y(y)), (X(x + 80 * s), Y(y))], fill=c, width=LW(5))
        dy = 40 * s * tilt
        lx, ly, rx, ry = x - 140 * s, y - 200 * s + dy, x + 140 * s, y - 200 * s - dy
        d.line([(X(lx), Y(ly)), (X(rx), Y(ry))], fill=c, width=LW(5))
        for px, py in ((lx, ly), (rx, ry)):
            d.line([(X(px), Y(py)), (X(px - 40 * s), Y(py + 70 * s))], fill=c, width=LW(2))
            d.line([(X(px), Y(py)), (X(px + 40 * s), Y(py + 70 * s))], fill=c, width=LW(2))
            d.arc([X(px - 50 * s), Y(py + 40 * s), X(px + 50 * s), Y(py + 100 * s)], 0, 180, fill=c, width=LW(4))
    elif name == 'calendar':
        w_, h_ = 230 * s, 210 * s
        d.rounded_rectangle([X(x - w_ / 2), Y(y - h_ / 2), X(x + w_ / 2), Y(y + h_ / 2)], radius=int(L(14 * s)), fill=A((8, 8, 10), a), outline=c, width=LW(4))
        d.rectangle([X(x - w_ / 2), Y(y - h_ / 2), X(x + w_ / 2), Y(y - h_ / 2 + 45 * s)], fill=c)
        filled = int(float(text or 0) * 20 * eo(t / 1.5)) if text else 0
        for q in range(20):
            cx_, cy_ = x - w_ / 2 + 28 * s + (q % 5) * 43 * s, y - h_ / 2 + 72 * s + (q // 5) * 34 * s
            if q < filled:
                d.line([(X(cx_ - 9 * s), Y(cy_)), (X(cx_ - 2 * s), Y(cy_ + 8 * s)), (X(cx_ + 11 * s), Y(cy_ - 9 * s))], fill=c, width=LW(4))
            else:
                d.ellipse([X(cx_ - 4 * s), Y(cy_ - 4 * s), X(cx_ + 4 * s), Y(cy_ + 4 * s)], fill=A(WHITE, 0.35 * a))
    elif name == 'funnel':
        d.polygon([(X(x - 160 * s), Y(y - 220 * s)), (X(x + 160 * s), Y(y - 220 * s)), (X(x + 30 * s), Y(y - 70 * s)),
                   (X(x + 30 * s), Y(y)), (X(x - 30 * s), Y(y)), (X(x - 30 * s), Y(y - 70 * s))], outline=c, width=LW(4))
    elif name == 'ladder':
        h_ = 420 * s
        for sx in (-55, 55):
            d.line([(X(x + sx * s), Y(y)), (X(x + sx * s), Y(y - h_))], fill=c, width=LW(5))
        for q in range(8):
            yy = y - 30 * s - q * (h_ - 40 * s) / 7
            d.line([(X(x - 55 * s), Y(yy)), (X(x + 55 * s), Y(yy))], fill=c, width=LW(4))
        d.line([(X(x + 55 * s), Y(y - h_)), (X(x + 55 * s), Y(y - h_ - 90 * s))], fill=c, width=LW(4))
        d.polygon([(X(x + 55 * s), Y(y - h_ - 90 * s)), (X(x + 125 * s), Y(y - h_ - 70 * s)), (X(x + 55 * s), Y(y - h_ - 50 * s))], fill=c)
    elif name == 'star':
        pts = []
        for q in range(10):
            r = (70 if q % 2 == 0 else 30) * s
            an = -math.pi / 2 + q * math.pi / 5
            pts.append((X(x + r * math.cos(an)), Y(y + r * math.sin(an))))
        glow_at(img, x, y, 260 * s, 0.5 * a)
        d.polygon(pts, fill=c)
    elif name == 'doc':
        w_, h_ = 150 * s, 195 * s
        d.polygon([(X(x - w_ / 2), Y(y - h_ / 2)), (X(x + w_ / 2 - 35 * s), Y(y - h_ / 2)), (X(x + w_ / 2), Y(y - h_ / 2 + 35 * s)),
                   (X(x + w_ / 2), Y(y + h_ / 2)), (X(x - w_ / 2), Y(y + h_ / 2))], fill=A((8, 8, 10), a), outline=c, width=LW(4))
        for q in range(4):
            d.line([(X(x - w_ / 2 + 25 * s), Y(y - 30 * s + q * 30 * s)), (X(x + w_ / 2 - 25 * s - (q == 3) * 40 * s), Y(y - 30 * s + q * 30 * s))], fill=A(WHITE, 0.7 * a), width=LW(3))
    elif name == 'dumbbell':
        d.line([(X(x - 90 * s), Y(y)), (X(x + 90 * s), Y(y))], fill=c, width=LW(10))
        for sx in (-1, 1):
            d.rounded_rectangle([X(x + sx * 90 * s - 22 * s), Y(y - 55 * s), X(x + sx * 90 * s + 22 * s), Y(y + 55 * s)], radius=int(L(8)), fill=c)
    elif name == 'briefcase':
        d.rounded_rectangle([X(x - 120 * s), Y(y - 140 * s), X(x + 120 * s), Y(y)], radius=int(L(14 * s)), fill=A((8, 8, 10), a), outline=c, width=LW(4))
        d.rounded_rectangle([X(x - 40 * s), Y(y - 175 * s), X(x + 40 * s), Y(y - 140 * s)], radius=int(L(8)), outline=c, width=LW(4))
        d.line([(X(x - 120 * s), Y(y - 85 * s)), (X(x + 120 * s), Y(y - 85 * s))], fill=c, width=LW(3))
    elif name == 'couch':
        d.rounded_rectangle([X(x - 160 * s), Y(y - 110 * s), X(x + 160 * s), Y(y - 30 * s)], radius=int(L(20 * s)), fill=A((8, 8, 10), a), outline=c, width=LW(4))
        d.rounded_rectangle([X(x - 190 * s), Y(y - 80 * s), X(x - 140 * s), Y(y - 10 * s)], radius=int(L(14 * s)), outline=c, width=LW(4))
        d.rounded_rectangle([X(x + 140 * s), Y(y - 80 * s), X(x + 190 * s), Y(y - 10 * s)], radius=int(L(14 * s)), outline=c, width=LW(4))
        d.line([(X(x - 130 * s), Y(y - 30 * s)), (X(x - 130 * s), Y(y))], fill=c, width=LW(4))
        d.line([(X(x + 130 * s), Y(y - 30 * s)), (X(x + 130 * s), Y(y))], fill=c, width=LW(4))
    elif name == 'gears':
        for gx, gy, gr, sp in ((x - 50 * s, y, 70 * s, 1), (x + 55 * s, y - 60 * s, 48 * s, -1.5)):
            d.ellipse([X(gx - gr * 0.75), Y(gy - gr * 0.75), X(gx + gr * 0.75), Y(gy + gr * 0.75)], outline=c, width=LW(5))
            d.ellipse([X(gx - gr * 0.25), Y(gy - gr * 0.25), X(gx + gr * 0.25), Y(gy + gr * 0.25)], outline=c, width=LW(4))
            for q in range(8):
                an = q * math.pi / 4 + t * sp
                d.line([(X(gx + gr * 0.75 * math.cos(an)), Y(gy + gr * 0.75 * math.sin(an))), (X(gx + gr * math.cos(an)), Y(gy + gr * math.sin(an)))], fill=c, width=LW(9))
    if text and name not in ('box', 'phone', 'gauge', 'store', 'scale', 'calendar'):
        label(d, x, y + 95 * s if name not in ('bill',) else y + 105 * s, text, a)



# ---------------- v2.1 library: stick figures, worlds, props, free drawing ----------------
def _limb(x, y, ang, ln):
    r = math.radians(ang)
    return x + ln * math.sin(r), y + ln * math.cos(r)


POSES = {   # angles in degrees from straight down: (armL, armR, legL, legR, lean)
    'stand': (-18, 18, -8, 8, 0), 'point': (-18, 95, -8, 8, 0), 'cheer': (-150, 150, -12, 12, 0),
    'think': (-18, 160, -8, 8, 0), 'sad': (-8, 8, -5, 5, 8), 'shrug': (-120, 120, -8, 8, 0),
}


def stick(img, d, x, y, s=1.0, pose='stand', a=1.0, t=0.0, glow=False, color=WHITE, flip=False):
    if a <= 0:
        return
    if glow:
        glow_at(img, x, y - 60 * s, 260 * s, 0.7 * a)
    c, lw = A(color, a), LW(4 * s)
    leg, body, arm, hr = 40 * s, 46 * s, 34 * s, 13 * s
    fx = -1 if flip else 1
    if pose == 'lying':
        d.line([(X(x - 50 * s), Y(y - 6 * s)), (X(x + 40 * s), Y(y - 6 * s))], fill=c, width=lw)
        d.ellipse([X(x + 40 * s), Y(y - 20 * s), X(x + 66 * s), Y(y + 6 * s)], outline=c, width=lw)
        return
    if pose in ('walk', 'run', 'climb'):
        amp = 38 if pose == 'run' else 24
        ph = math.sin(t * (11 if pose == 'run' else 7))
        aL, aR, lL, lR, lean = -amp * ph, amp * ph, amp * ph, -amp * ph, (14 if pose == 'run' else 5)
        if pose == 'climb':
            lL, lR = -35 * max(ph, 0) - 5, -35 * max(-ph, 0) - 5
    else:
        aL, aR, lL, lR, lean = POSES.get(pose, POSES['stand'])
    hip = (x, y - leg)
    neck = (x + fx * math.sin(math.radians(lean)) * body, hip[1] - body * math.cos(math.radians(lean)))
    for ang in (lL, lR):
        ex, ey = _limb(hip[0], hip[1], fx * ang, leg)
        d.line([(X(hip[0]), Y(hip[1])), (X(ex), Y(min(ey, y)))], fill=c, width=lw)
    d.line([(X(hip[0]), Y(hip[1])), (X(neck[0]), Y(neck[1]))], fill=c, width=lw)
    sh = (neck[0] + (hip[0] - neck[0]) * 0.12, neck[1] + (hip[1] - neck[1]) * 0.12)
    for ang in (aL, aR):
        ex, ey = _limb(sh[0], sh[1], fx * ang, arm)
        d.line([(X(sh[0]), Y(sh[1])), (X(ex), Y(ey))], fill=c, width=lw)
    hx, hy = neck[0] + fx * math.sin(math.radians(lean)) * hr, neck[1] - hr - 2 * s
    d.ellipse([X(hx - hr), Y(hy - hr), X(hx + hr), Y(hy + hr)], outline=c, width=lw,
              fill=A((8, 8, 10), a) if not glow else A(color, a))
    if pose == 'cheer':   # little rays
        for k in range(5):
            an = math.radians(-60 + k * 30)
            d.line([(X(hx + 30 * s * math.sin(an)), Y(hy - 30 * s * math.cos(an))),
                    (X(hx + 44 * s * math.sin(an)), Y(hy - 44 * s * math.cos(an)))], fill=c, width=LW(3))


def stairs_geom(e):
    n, sw, sh = e.get('steps', 14), e.get('step_w', 48), e.get('step_h', 34)
    x0, y0 = e.get('x', 150), e.get('y', 1450)
    return n, sw, sh, x0, y0


def stair_pos(e, k):
    """k = 0: floor before the stairs; k = 1..n: standing on step k; k = n + 1: on the landing."""
    n, sw, sh, x0, y0 = stairs_geom(e)
    k = clamp(k, 0, n + 1)
    def at(j):
        if j <= 0:
            return x0 + 30, y0
        if j > n:
            return x0 + 70 + n * sw + 28, y0 - n * sh
        return x0 + 70 + (j - 0.5) * sw, y0 - j * sh
    j0 = int(k)
    fr = k - j0
    ax, ay = at(j0)
    bx, by = at(j0 + 1)
    return ax + (bx - ax) * fr, (ay if fr < 0.5 else by)


SCENE_STARTS, SCENE_DURS = [], []


def draw_stairs(img, d, e, t, p):
    n, sw, sh, x0, y0 = stairs_geom(e)
    c = A(WHITE, 0.9 * p)
    dp = ss(prog(t, e.get('at', 0), e.get('draw_dur', 1.2)))
    pts = [(x0, y0), (x0 + 70, y0)]
    for k in range(n):
        xx, yy = x0 + 70 + k * sw, y0 - k * sh
        pts += [(xx, yy - sh), (xx + sw, yy - sh)]
    top = pts[-1]
    pts.append((top[0] + e.get('landing', 140), top[1]))
    m = max(2, int(len(pts) * dp))
    d.line([(X(px), Y(py)) for px, py in pts[:m]], fill=c, width=LW(3))
    if dp >= 1:     # underside + base box
        d.line([(X(x0), Y(y0 + 24)), (X(x0 + 70), Y(y0 + 24)), (X(top[0]), Y(top[1] + 24)),
                (X(top[0] + e.get('landing', 140)), Y(top[1] + 24)), (X(top[0] + e.get('landing', 140)), Y(top[1]))], fill=c, width=LW(3))
        d.line([(X(x0), Y(y0)), (X(x0), Y(y0 + 24))], fill=c, width=LW(3))
        if e.get('house', True):
            hx = top[0] + e.get('landing', 140) * 0.72
            hp = eo(prog(t, e.get('house_at', e.get('at', 0) + 1.2), 0.5))
            if hp > 0:
                icon(img, d, 'house', hx, top[1], 0.42, hp)
                if e.get('house_glow'):
                    for k in range(5):
                        an = math.radians(-50 + k * 25)
                        d.line([(X(hx + 70 * math.sin(an)), Y(top[1] - 95 - 70 * math.cos(an))),
                                (X(hx + 95 * math.sin(an)), Y(top[1] - 95 - 95 * math.cos(an)))], fill=A(WHITE, hp), width=LW(3))
        for f_ in e.get('figures', []):
            off = SCENE_STARTS[f_['scene']] - e.get('_t0', 0) if 'scene' in f_ else 0
            if 'scene' in f_ and f_.get('only', True) and not (off <= t < off + SCENE_DURS[f_['scene']] + 0.01):
                continue
            t_save, t = t, t - off
            fp = eo(prog(t, f_.get('at', 0), 0.4)) if not ('scene' in f_ and f_.get('at', 0) == 0) else 1.0
            k0, k1 = f_.get('from', f_.get('step', 0)), f_.get('to', f_.get('step', 0))
            mp = clamp((t - f_.get('move_at', f_.get('at', 0))) / max(f_.get('dur', 3.0), 0.01))
            k = k0 + (k1 - k0) * mp
            fx, fy = stair_pos(e, k)
            moving = 0 < mp < 1 and k1 != k0
            pose = f_.get('pose', 'walk' if moving else 'stand')
            if not moving and pose in ('walk', 'run', 'climb'):
                pose = 'stand'
            stick(img, d, fx + f_.get('dx', 0), fy, f_.get('scale', 0.85), pose, fp * f_.get('alpha', 1), t,
                  f_.get('glow', False))
            t = t_save
        if e.get('trail'):
            tr = e['trail']
            k = tr['from'] + (tr['to'] - tr['from']) * clamp((t - tr.get('at', 0)) / tr.get('dur', 3.0))
            a0, a1 = stair_pos(e, tr['from']), stair_pos(e, k)
            d.line([(X(a0[0]), Y(a0[1] + 40)), (X(a1[0]), Y(a1[1] + 40))], fill=A(WHITE, 0.8), width=LW(3))
            d.ellipse([X(a1[0] - 6), Y(a1[1] + 34), X(a1[0] + 6), Y(a1[1] + 46)], fill=A(WHITE, 1))


def bubble(d, x, y, text, a=1.0, kind='speech', size=24):
    c = A(WHITE, a)
    if kind == 'thought':
        r = e_r = 80
        for dx, dy, rr in ((0, 0, 1), (-60, 10, 0.75), (60, 10, 0.75), (-30, -40, 0.7), (30, -40, 0.7)):
            d.ellipse([X(x + dx - r * rr), Y(y + dy - r * rr * 0.8), X(x + dx + r * rr), Y(y + dy + r * rr * 0.8)],
                      fill=A((8, 8, 10), a), outline=c, width=LW(3))
        for k, rr in enumerate((12, 8)):
            d.ellipse([X(x - 40 - k * 30 - rr), Y(y + 90 + k * 30 - rr), X(x - 40 - k * 30 + rr), Y(y + 90 + k * 30 + rr)], outline=c, width=LW(3))
        if text:
            d.text((X(x), Y(y)), text, font=F(size * SS * Cam.z, 'Bold'), fill=c, anchor='mm')
        return
    txt = text if text else '...'
    f = F(size * SS * Cam.z, 'Bold')
    w = max(f.getlength(txt) / SS / Cam.z + 34, 60)
    d.rounded_rectangle([X(x - w / 2), Y(y - 28), X(x + w / 2), Y(y + 28)], radius=int(L(18)),
                        fill=A((8, 8, 10), a), outline=c, width=LW(3))
    d.polygon([(X(x - 12), Y(y + 27)), (X(x + 6), Y(y + 27)), (X(x - 14), Y(y + 46))], fill=A((8, 8, 10), a), outline=c)
    d.text((X(x), Y(y + 1)), txt.upper() if len(txt) < 14 else txt, font=f, fill=c, anchor='mm')


def bulb(img, d, x, y, s, a, on=True):
    if on:
        glow_at(img, x, y, 220 * s, 0.8 * a)
    c = A(WHITE, a)
    d.ellipse([X(x - 34 * s), Y(y - 40 * s), X(x + 34 * s), Y(y + 28 * s)], outline=c, width=LW(4), fill=A((40, 40, 40) if not on else (235, 235, 235), a * (0.9 if on else 0.6)))
    for k in range(3):
        d.line([(X(x - 16 * s), Y(y + 34 * s + k * 9 * s)), (X(x + 16 * s), Y(y + 34 * s + k * 9 * s))], fill=c, width=LW(4))


def flame(img, d, x, y, s, a, t):
    glow_at(img, x, y - 70 * s, 400 * s, 0.9 * a)
    fl = 1 + 0.07 * math.sin(t * 13) + 0.04 * math.sin(t * 7.3)
    sway = 6 * s * math.sin(t * 5)
    pts = []
    for q in range(48):
        u = q / 48 * 2 * math.pi
        px = x + 46 * s * math.sin(u) * abs(math.sin(u / 2)) ** 0.9 + sway * (1 + math.cos(u)) / 2
        py = y - 70 * s - 75 * s * fl * math.cos(u) * (1.0 if math.cos(u) > 0 else 0.55)
        pts.append((X(px), Y(py)))
    d.polygon(pts, fill=A(WHITE, a))
    d.ellipse([X(x - 90 * s), Y(y - 12 * s), X(x + 90 * s), Y(y + 12 * s)], outline=A(WHITE, 0.6 * a), width=LW(3))


def draw_shapes(img, d, e, t):
    """Free drawing so EVERY scene can illustrate exactly what is said. Each shape: {"s": kind, ...,
    "at": sec, "dur": draw-on secs}. kinds: line, arrow, dashed, rect, rrect, circle, dcircle (dashed circle),
    poly, text, label, dot, glow."""
    for sh in e['shapes']:
        at = sh.get('at', e.get('at', 0))
        p = eo(prog(t, at, sh.get('dur', 0.4)))
        if p <= 0:
            continue
        a = sh.get('alpha', 1.0)
        c = A(sh.get('color', WHITE), a * (1 if sh['s'] in ('line', 'arrow', 'dashed') else p))
        k = sh['s']
        w = LW(sh.get('w', 4))
        fill = A((8, 8, 10), a * p) if sh.get('fill') == 'black' else (A(WHITE, a * p) if sh.get('fill') == 'white' else None)
        if k in ('line', 'arrow', 'dashed'):
            (x0, y0), (x1, y1) = sh['from'], sh['to']
            ex, ey = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
            if k == 'dashed':
                ln = math.hypot(ex - x0, ey - y0)
                q = 0
                while q < ln:
                    u0, u1 = q / max(ln, 1), min(q + 12, ln) / max(ln, 1)
                    d.line([(X(x0 + (ex - x0) * u0), Y(y0 + (ey - y0) * u0)), (X(x0 + (ex - x0) * u1), Y(y0 + (ey - y0) * u1))], fill=c, width=w)
                    q += 24
            else:
                d.line([(X(x0), Y(y0)), (X(ex), Y(ey))], fill=c, width=w)
            if k == 'arrow' and p > 0.9:
                an = math.atan2(y1 - y0, x1 - x0)
                for da in (2.6, -2.6):
                    d.line([(X(ex), Y(ey)), (X(ex + 22 * math.cos(an + da)), Y(ey + 22 * math.sin(an + da)))], fill=c, width=w)
        elif k in ('rect', 'rrect'):
            x0, y0, x1, y1 = sh['box']
            if k == 'rect':
                d.rectangle([X(x0), Y(y0), X(x1), Y(y1)], outline=c, width=w, fill=fill)
            else:
                d.rounded_rectangle([X(x0), Y(y0), X(x1), Y(y1)], radius=int(L(sh.get('r', 16))), outline=c, width=w, fill=fill)
        elif k in ('circle', 'dcircle'):
            x, y, r = sh['xy'][0], sh['xy'][1], sh.get('r', 50)
            if k == 'circle':
                d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], outline=c, width=w, fill=fill)
            else:
                for q in range(0, 360, 20):
                    d.arc([X(x - r), Y(y - r), X(x + r), Y(y + r)], q, q + 10, fill=c, width=LW(3))
        elif k == 'poly':
            pts = [(X(px), Y(py)) for px, py in sh['pts']]
            if sh.get('closed', True):
                d.polygon(pts, outline=c, fill=fill, width=w)
            else:
                m = max(2, int(len(pts) * p))
                d.line(pts[:m], fill=c, width=w, joint='curve')
        elif k == 'text':
            big_text(d, sh['xy'][0], sh['xy'][1], sh['text'], p * a, sh.get('size', 60), sh.get('weight', 'Bold'))
        elif k == 'label':
            label(d, sh['xy'][0], sh['xy'][1], sh['text'], p * a, sh.get('size', 24))
        elif k == 'dot':
            x, y, r = sh['xy'][0], sh['xy'][1], sh.get('r', 8)
            d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], fill=c)
        elif k == 'glow':
            glow_at(img, sh['xy'][0], sh['xy'][1], sh.get('r', 200), p * a)


def draw_extra(img, d, e, t, p):
    k = e['type']
    if k == 'stick':
        x, y = e.get('x', W / 2), e.get('y', FLOOR)
        pose = e.get('pose', 'stand')
        if 'to' in e:
            mp = clamp((t - e.get('move_at', e.get('at', 0) + 0.3)) / e.get('move_dur', 2.0))
            x, y = x + (e['to'][0] - x) * mp, y + (e['to'][1] - y) * mp
            if 0 < mp < 1 and pose == 'stand':
                pose = 'walk'
        stick(img, d, x, y, e.get('scale', 1.4), pose, p * e.get('alpha', 1), t, e.get('glow', False),
              flip=e.get('flip', False))
        if e.get('label'):
            label(d, x, y + 34, e['label'], p, 22)
    elif k == 'sticks':      # a row of stick figures (the crowd that "just stands")
        for q in range(e.get('n', 3)):
            pq = eo(prog(t, e.get('at', 0) + q * 0.08, 0.3))
            stick(img, d, e.get('x', 200) + q * e.get('gap', 46), e.get('y', FLOOR), e.get('scale', 0.7),
                  e.get('pose', 'stand'), pq * e.get('alpha', 0.8), t)
    elif k == 'stairs':
        draw_stairs(img, d, e, t, p)
    elif k == 'bubble':
        bubble(d, e.get('x', W / 2), e.get('y', 1100), e.get('text', ''), p, e.get('kind', 'speech'), e.get('size', 24))
    elif k == 'bulb':
        on = t >= e.get('on_at', e.get('at', 0))
        bulb(img, d, e.get('x', W / 2), e.get('y', 1100), e.get('scale', 1.0), p, on)
    elif k == 'flame':
        flame(img, d, e.get('x', W / 2), e.get('y', 1350), e.get('scale', 1.0), p, t)
    elif k == 'card':
        x, y, sc_ = e.get('x', W / 2), e.get('y', 1000), e.get('scale', 1.0) * (0.8 + 0.2 * eback(prog(t, e.get('at', 0), 0.45)))
        w_, h_ = 210 * sc_, 240 * sc_
        glow_at(img, x, y, 420 * sc_, 0.5 * p)
        d.rounded_rectangle([X(x - w_ / 2), Y(y - h_ / 2), X(x + w_ / 2), Y(y + h_ / 2)], radius=int(L(22 * sc_)), fill=A((238, 238, 238), p))
        d.text((X(x), Y(y)), str(e.get('text', '1')), font=F(150 * sc_ * SS * Cam.z, 'Black'), fill=A((12, 12, 12), p), anchor='mm')
        if e.get('caption'):
            label(d, x, y + h_ / 2 + 50, e['caption'], p, 22)
    elif k == 'blocks':
        n, x, y = e.get('n', 5), e.get('x', 700), e.get('y', FLOOR)
        for q in range(n):
            pq = eo(prog(t, e.get('at', 0) + q * e.get('every', 0.5), 0.3))
            if pq <= 0:
                continue
            yy = y - q * 46 - (1 - pq) * 60
            d.rounded_rectangle([X(x - 70), Y(yy - 40), X(x + 70), Y(yy)], radius=int(L(6)), fill=A((235, 235, 235), pq))
        if e.get('label'):
            label(d, x, y + 34, e['label'], p, 22)
    elif k == 'divider':
        x = e.get('x', W / 2)
        y0, y1 = e.get('y0', 700), e.get('y1', 1440)
        yy = y0
        while yy < y0 + (y1 - y0) * ss(prog(t, e.get('at', 0), 0.6)):
            d.line([(X(x), Y(yy)), (X(x), Y(yy + 10))], fill=A(WHITE, 0.35), width=LW(2))
            yy += 22
    elif k == 'orbit':      # dashed option circles with icons in them (some crossed out)
        for q, it in enumerate(e['items']):
            pq = eo(prog(t, e.get('at', 0) + q * 0.35, 0.35))
            if pq <= 0:
                continue
            x, y, r = it['x'], it['y'], it.get('r', 62)
            for a_ in range(0, 360, 20):
                d.arc([X(x - r), Y(y - r), X(x + r), Y(y + r)], a_, a_ + 10, fill=A(WHITE, 0.5 * pq), width=LW(2))
            if it.get('icon'):
                icon(img, d, it['icon'], x, y + (20 if it['icon'] in ('house', 'laptop', 'car', 'trophy', 'store') else 0), it.get('scale', 0.45), pq)
            if it.get('label'):
                label(d, x, y + r + 26, it['label'], pq, 20)
            if it.get('cross_at') is not None and t >= it['cross_at']:
                icon(img, d, 'cross', x + r * 0.7, y + r * 0.7, 0.4, 1)
    elif k == 'zigzag':
        x0, y0, x1, y1 = e.get('x0', 380), e.get('y0', 1250), e.get('x1', 980), e.get('y1', 700)
        n = e.get('n', 9)
        pts = []
        for q in range(n + 1):
            u = q / n
            pts.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + (28 if q % 2 else -10)))
        dp = ss(prog(t, e.get('at', 0), e.get('draw_dur', 1.6)))
        m = max(2, int(len(pts) * dp))
        dash = e.get('dashed', False)
        for q in range(m - 1):
            if dash:
                for u in (0, 0.5):
                    a0 = (pts[q][0] + (pts[q + 1][0] - pts[q][0]) * u, pts[q][1] + (pts[q + 1][1] - pts[q][1]) * u)
                    a1 = (pts[q][0] + (pts[q + 1][0] - pts[q][0]) * (u + 0.3), pts[q][1] + (pts[q + 1][1] - pts[q][1]) * (u + 0.3))
                    d.line([(X(a0[0]), Y(a0[1])), (X(a1[0]), Y(a1[1]))], fill=A(WHITE, 0.85), width=LW(3))
            else:
                d.line([(X(pts[q][0]), Y(pts[q][1])), (X(pts[q + 1][0]), Y(pts[q + 1][1]))], fill=A(WHITE, 0.9), width=LW(4))
            if e.get('dots', True):
                d.ellipse([X(pts[q][0] - 7), Y(pts[q][1] - 7), X(pts[q][0] + 7), Y(pts[q][1] + 7)], fill=A(WHITE, 0.9))
    elif k == 'shapes':
        draw_shapes(img, d, e, t)
    elif k == 'money_rain':
        rng = np.random.default_rng(e.get('seed', 4))
        for q in range(e.get('n', 14)):
            x = rng.uniform(80, 1000)
            sp = rng.uniform(140, 260)
            y = 600 + ((t - e.get('at', 0)) * sp + rng.uniform(0, 900)) % 900
            icon(img, d, 'bill', x, y, 0.28, 0.75 * p, t + q)
    elif k == 'person_box':     # the "you inside the box" ending shot
        x, y = e.get('x', W / 2), e.get('y', 1420)
        icon(img, d, 'box', x, y, e.get('scale', 1.6), p)
        bust(img, d, x, y - 30, 1.0, 'you', p)


EXTRA_TYPES = {'stick', 'sticks', 'stairs', 'bubble', 'bulb', 'flame', 'card', 'blocks', 'divider', 'orbit',
               'zigzag', 'shapes', 'money_rain', 'person_box'}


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
    if k in EXTRA_TYPES:
        draw_extra(img, d, e, t, p)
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
            dec = e.get('decimals', 0)
            s = e.get('prefix', '') + (f'{val:,.{dec}f}' if (abs(v1) >= 1000 or e.get('comma')) else f'{val:.{dec}f}') + e.get('suffix', '')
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
            d.text((X(140), Y(yy - 40)), ' '.join(it['label'].upper()), font=F(24 * SS * Cam.z, 'SemiBold'), fill=A(GREY, pq), anchor='lm')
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
CAP_STY = {'norm': ('SemiBold', 56), 'big': ('ExtraBold', 74), 'ital': ('serif', 68)}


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


def draw_captions(img, d, sc, t):
    words, pages, times, lays = sc['_words'], sc['_pages'], sc['_times'], sc['_layouts']
    blur_layer = None
    for pi, idxs in enumerate(pages):
        p0 = times[idxs[0]]
        p1 = times[pages[pi + 1][0]] if pi + 1 < len(pages) else 1e9
        first = pi == 0
        if t < (p0 - 0.3 if first else p0 - 0.02) or t > p1:
            continue
        fo = 1 - prog(t, p1 - 0.14, 0.14) if pi + 1 < len(pages) else 1.0
        pin = eo(prog(t, p0 - 0.3, 0.3)) if first else eo(prog(t, p0 - 0.02, 0.15))
        for i in idxs:
            x, y, s = lays[pi][i]
            w = words[i][0].upper() if s == 'big' else words[i][0]
            on = eo(prog(t, times[i], 0.25))
            if on < 1:      # not spoken yet: soft blurred ghost of the word (like the refs)
                if blur_layer is None:
                    blur_layer = Image.new('L', (W, 760), 0)
                    bd = ImageDraw.Draw(blur_layer)
                bd.text((x, y), w, font=F(CAP_STY[s][1], CAP_STY[s][0]), fill=int(120 * (1 - on) * fo * pin), anchor='ls')
            if on > 0:
                d.text((x * SS, (y + (1 - on) * 8) * SS), w, font=F(CAP_STY[s][1] * SS, CAP_STY[s][0]),
                       fill=A(WHITE, on * fo), anchor='ls')
    if blur_layer is not None:
        m = blur_layer.filter(ImageFilter.GaussianBlur(5)).resize((CW, 760 * SS), Image.BILINEAR)
        img.paste((215, 215, 215), (0, 0, CW, 760 * SS), m)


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
    draw_captions(img, d, sc, t)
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
    SCENE_STARTS[:] = [sc['_start'] for sc in scenes]
    SCENE_DURS[:] = [sc['_dur'] for sc in scenes]
    for j, sc in enumerate(scenes):
        for e in sc.get('elements', []):
            e['_t0'] = sc['_start']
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
            if k in ('pill', 'label', 'icon', 'figure', 'you', 'big', 'stick', 'bubble', 'card', 'bulb', 'person_box'):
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
            elif k in ('crowd', 'people_grid', 'hours_grid', 'bars', 'stairs', 'zigzag', 'orbit', 'blocks', 'flame'):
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
