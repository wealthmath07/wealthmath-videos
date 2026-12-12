"""Wealth Math STUDIO renderer (v3) — rebuilt from measured reference analysis (see DESIGN_SYSTEM.md).

Key ideas (all from the 7 reference videos):
  * ONE continuous animation: scenes never hard-cut. Elements with the same `id` in consecutive scenes
    MORPH (position/size/alpha/value tween); others fade out/in over ~0.4 s. 0-3 scene cuts per ref measured.
  * Near-black stage (p5 luminance 1-4 /255) with soft spotlight cones + haze, floor pools, grain, vignette,
    and bloom on everything bright (refs: every white object glows).
  * Characters are vector silhouettes with gradient fill: `suit` (hush.run), `bust` (motivxmab/lockd),
    `pill` (gearoriginality), `stick` (staircase). Lit / dim / blue states. 10-20 % of frame height.
  * Typography tokens: pill labels (Archivo Black, letter-spaced), letter-spaced titles, big numbers,
    and 3 caption systems: `bold` (uppercase Montserrat ExtraBold, inverted highlight boxes),
    `top` (small uppercase, blue highlight word), `soft` (sentence case, blurred upcoming words).
  * Visual events sync to narration: any `at` can be "w:<index>" or "w:<word>" (time that word is spoken).
  * Canvas 16:9 (1920x1080, recommended: 5 of 7 refs are landscape) or 9:16 (1080x1920).

Usage: python3 -I wm/studio.py <spec.json> <voice_dir|-> <out.mp4> [--preview dir] [--frames t1,t2,..]
"""
import sys, os, json, math, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FPS, SS = 30, 2
W = H = U = 0           # set by setup()

# ------------------------------------------------------------------ tokens (DESIGN_SYSTEM.md)
BG_RGB = (5, 5, 7)
WHITE = (246, 246, 246)
DIM = (92, 92, 98)
GHOST = (60, 60, 66)
BLUE = (128, 236, 252)          # measured motivxmab figure core (143,242,251)
BLUE_DEEP = (40, 130, 235)      # its glow / roof
RED = (255, 92, 92)
GREEN = (60, 220, 140)

FONT_FILES = {
    'archivo': '/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf',
    'mont': '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf',
    'inter': '/usr/share/fonts/opentype/inter/InterDisplay-{}.otf',
    'serif': None,
}
_fc = {}


def font(kind, size, weight='Bold'):
    size = max(int(size), 4)
    k = (kind, size, weight)
    if k in _fc:
        return _fc[k]
    if kind == 'mont':
        f = ImageFont.truetype(FONT_FILES['mont'], size)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    elif kind == 'archivo':
        f = ImageFont.truetype(FONT_FILES['archivo'], size)
    elif kind == 'serif':
        import story as S1
        f = ImageFont.truetype(S1.SERIF_IT, size)
    else:
        f = ImageFont.truetype(FONT_FILES['inter'].format(weight), size)
    _fc[k] = f
    return f


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def ease(t):                    # easeInOutCubic: refs move with smooth accel/decel, no bounce
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def eout(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def prog(t, a, d):
    return clamp((t - a) / d) if d > 0 else (1.0 if t >= a else 0.0)


def A(c, a):
    return (int(c[0]), int(c[1]), int(c[2]), int(255 * clamp(a)))


def mix(c1, c2, u):
    return tuple(c1[i] + (c2[i] - c1[i]) * u for i in range(3))


def setup(aspect):
    global W, H, U
    W, H = (1920, 1080) if aspect == '16:9' else (1080, 1920)
    U = min(W, H) / 1080.0


# ------------------------------------------------------------------ camera
class Cam:
    z, cx, cy = 1.0, 0.0, 0.0


def X(x):
    return (Cam.cx + (x - Cam.cx) * Cam.z) * SS


def Y(y):
    return (Cam.cy + (y - Cam.cy) * Cam.z) * SS


def L(v):
    return v * Cam.z * SS


def lw(v):
    return max(int(round(L(v))), 1)


# ------------------------------------------------------------------ static layers / lighting
_cache = {}


def bg_base(spec):
    k = ('bg', W, H, json.dumps(spec.get('ambient', {})))
    if k in _cache:
        return _cache[k]
    am = spec.get('ambient', {})
    h4, w4 = H // 4, W // 4
    yy, xx = np.mgrid[0:h4, 0:w4].astype(np.float32)
    cx, cy = am.get('x', W / 2) / 4, am.get('y', H * 0.45) / 4
    r = np.hypot((xx - cx) / (w4 * 0.7), (yy - cy) / (h4 * 0.7))
    v = am.get('level', 9.0) * np.clip(1 - r, 0, 1) ** 1.8
    arr = np.stack([BG_RGB[0] + v, BG_RGB[1] + v, BG_RGB[2] + v * 1.1], -1)
    out = np.asarray(Image.fromarray(arr.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    _cache[k] = out
    return out


def cone_mask(x, w0, w1, y0, y1, soft):
    """Soft spotlight: trapezoid with smooth edges + wide haze + floor pool. Returns float32 HxW (0..~1)."""
    k = ('cone', W, H, round(x), round(w0), round(w1), round(y0), round(y1), round(soft))
    if k in _cache:
        return _cache[k]
    s = 4
    h4, w4 = H // s, W // s
    yy, xx = np.mgrid[0:h4, 0:w4].astype(np.float32)
    yy, xx = yy * s, xx * s
    u = np.clip((yy - y0) / max(y1 - y0, 1), 0, 1)
    hw = (w0 + (w1 - w0) * u) / 2
    dist = np.abs(xx - x) - hw
    edge = 1 / (1 + np.exp(dist / max(soft, 1)))                     # soft edge (logistic)
    haze = np.exp(-np.maximum(dist, 0) / (soft * 9)) * 0.22            # light scattering outside the beam
    vert = (0.55 + 0.45 * u) * (yy <= y1 + 6) * (yy >= y0 - 2)
    beam = (edge * 0.9 + haze) * vert
    core = np.exp(-(np.abs(xx - x) / (hw + 1)) ** 2 * 1.2) * 0.18 * vert  # brighter center
    pool = np.exp(-(((xx - x) / (w1 * 0.55)) ** 2 + ((yy - y1) / (18 * U)) ** 2)) * 0.75
    m = np.clip(beam + core + pool, 0, 1.5).astype(np.float32)
    m = np.asarray(Image.fromarray((m * 160).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 160
    _cache[k] = m
    return m


def glow_mask(x, y, r):
    k = ('glow', W, H, round(x / 4), round(y / 4), round(r / 4))
    if k in _cache:
        return _cache[k]
    s = 4
    yy, xx = np.mgrid[0:H // s, 0:W // s].astype(np.float32)
    m = np.exp(-(((xx * s - x) ** 2 + (yy * s - y) ** 2) / (r * r)))
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
    _cache[k] = m
    return m


def vignette():
    k = ('vig', W, H)
    if k not in _cache:
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        r = np.hypot((xx - W / 8) / (W / 8), (yy - H / 8) / (H / 8))
        v = 1 - np.clip((r - 0.55) / 0.9, 0, 1) ** 1.5 * 0.75
        _cache[k] = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)[..., None] / 255
    return _cache[k]


def grain(i):
    k = ('grain', W, H, i % 4)
    if k not in _cache:
        rng = np.random.default_rng(i % 4)
        n = rng.normal(0, 3.2, (H // 2, W // 2)).astype(np.float32)
        _cache[k] = np.asarray(Image.fromarray((n + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.NEAREST), np.float32)[..., None] - 128
    return _cache[k]


def dust(t, seed=7, n=60):
    """motivxmab: soft out-of-focus particles + tiny stars drifting slowly."""
    rng = np.random.default_rng(seed)
    pts = []
    for q in range(n):
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.choice([1.2, 1.5, 1.5, 2, 2, 12, 18]) * U
        a = rng.uniform(0.025, 0.06) if r > 5 else rng.uniform(0.2, 0.5)
        vx, vy = rng.uniform(-6, 6), rng.uniform(-4, 2)
        pts.append(((x0 + vx * t) % W, (y0 + vy * t) % H, r, a))
    return pts


# ------------------------------------------------------------------ characters
def _sil_mask(kind, h, pose):
    """Return (mask L image at SS scale, anchor_x, anchor_y=feet) for a character silhouette of height h."""
    hs = h * SS * Cam.z
    pad = int(hs * 0.9)
    wimg, himg = int(hs * 1.6) + pad, int(hs * 1.5) + pad
    m = Image.new('L', (wimg, himg), 0)
    d = ImageDraw.Draw(m)
    ax, ay = wimg / 2, himg - pad / 3
    arms = []
    if kind == 'suit':          # hush.run: measured head r .16h, body .66h, shoulders .54h -> hem .62h
        r, bh, bwt, bwb = 0.16 * hs, 0.64 * hs, 0.54 * hs, 0.62 * hs
        top = ay - bh
        d.polygon([(ax - bwt / 2, top + 0.16 * hs), (ax + bwt / 2, top + 0.16 * hs), (ax + bwb / 2, ay), (ax - bwb / 2, ay)], fill=255)
        d.rounded_rectangle([ax - bwt / 2, top, ax + bwt / 2, top + 0.4 * hs], radius=int(0.17 * hs), fill=255)
        hy = top - 0.025 * hs - r
        d.ellipse([ax - r, hy - r, ax + r, hy + r], fill=255)
        sh_y, sh_dx, arm_l, arm_w = top + 0.07 * hs, bwt / 2 - 0.04 * hs, 0.52 * hs, 0.075 * hs
    elif kind == 'bust':        # motivxmab / lockd: head r .19h, tombstone body .58h x .62h
        r, bh, bw = 0.19 * hs, 0.58 * hs, 0.62 * hs
        top = ay - bh
        d.rounded_rectangle([ax - bw / 2, top, ax + bw / 2, ay], radius=int(0.3 * hs), fill=255, corners=(True, True, False, False))
        hy = top - 0.045 * hs - r
        d.ellipse([ax - r, hy - r, ax + r, hy + r], fill=255)
        sh_y, sh_dx, arm_l, arm_w = top + 0.12 * hs, bw / 2 - 0.05 * hs, 0.42 * hs, 0.1 * hs
    else:                       # pill (gearoriginality): small head, narrow body with round top
        r, bh, bw = 0.17 * hs, 0.62 * hs, 0.48 * hs
        top = ay - bh
        d.rounded_rectangle([ax - bw / 2, top, ax + bw / 2, ay], radius=int(bw / 2), fill=255, corners=(True, True, False, False))
        hy = top - 0.06 * hs - r
        d.ellipse([ax - r, hy - r, ax + r, hy + r], fill=255)
        sh_y, sh_dx, arm_l, arm_w = top + 0.12 * hs, bw / 2 - 0.04 * hs, 0.36 * hs, 0.09 * hs
    for side in ('l', 'r'):
        ang = pose.get('arm_' + side)
        if ang is None:
            continue
        sgn = -1 if side == 'l' else 1
        a = math.radians(ang)          # 0 = down, 90 = horizontal outward, 160 = up
        sx, sy = ax + sgn * sh_dx, sh_y
        ex, ey = sx + sgn * arm_l * math.sin(a), sy + arm_l * math.cos(a)
        d.line([(sx, sy), (ex, ey)], fill=255, width=int(arm_w))
        d.ellipse([ex - arm_w / 2, ey - arm_w / 2, ex + arm_w / 2, ey + arm_w / 2], fill=255)
        d.ellipse([sx - arm_w / 2, sy - arm_w / 2, sx + arm_w / 2, sy + arm_w / 2], fill=255)
    tie = None
    if kind == 'suit' and pose.get('tie', True):
        tie = (ax, top + 0.02 * hs, 0.05 * hs, 0.32 * hs)
    return m, ax, ay, tie, (hy, r)


def figure(img, x, y, h, kind='suit', state='lit', alpha=1.0, pose=None, prop=None):
    if alpha <= 0.01:
        return
    pose = pose or {}
    m, ax, ay, tie, (hy, hr) = _sil_mask(kind, h, pose)
    wimg, himg = m.size
    if state == 'blue':
        c_top, c_bot = BLUE, (70, 180, 240)
    elif state == 'dim':
        c_top, c_bot = (118, 118, 124), (82, 82, 88)
    elif state == 'ghost':
        c_top, c_bot = (70, 70, 76), (52, 52, 58)
    elif state == 'outline':
        c_top = c_bot = None
    else:                               # lit: bright top -> slightly grey hem (measured 249 -> ~205)
        c_top, c_bot = (252, 252, 252), (214, 214, 218)
    if c_top is None:
        edge = m.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(3))
        m = edge
        c_top = c_bot = (170, 170, 176)
    g = np.linspace(0, 1, himg, dtype=np.float32)[:, None, None]
    g = np.clip((g - 0.25) / 0.75, 0, 1)
    col = (np.array(c_top, np.float32) * (1 - g) + np.array(c_bot, np.float32) * g)
    col = np.broadcast_to(col, (himg, wimg, 3)).astype(np.uint8)
    tile = Image.fromarray(col, 'RGB')
    if tie is not None and state in ('lit', 'dim', 'blue'):
        td = ImageDraw.Draw(tile)
        tx, ty, tw, tl = tie
        td.polygon([(tx - tw / 2, ty), (tx + tw / 2, ty), (tx + tw * 0.45, ty + tl * 0.85), (tx, ty + tl), (tx - tw * 0.45, ty + tl * 0.85)], fill=(16, 16, 18))
    mm = m if alpha >= 0.99 else m.point(lambda v: int(v * alpha))
    ox, oy = int(X(x) - ax), int(Y(y) - ay)
    if state in ('lit', 'blue'):        # soft halo around luminous figures (measured ~0.6x figure height)
        gs = 6
        sm = m.resize((max(wimg // gs, 1), max(himg // gs, 1)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(float(h * SS * Cam.z * 0.09 / gs)))
        gm = sm.resize((wimg, himg), Image.BILINEAR).point(lambda v: int(min(255, v * (0.75 if state == 'blue' else 0.45) * alpha)))
        gcol = (60, 150, 255) if state == 'blue' else (255, 255, 255)
        img.paste(gcol, (ox, oy, ox + wimg, oy + himg), gm)
    img.paste(tile, (ox, oy), mm)
    if prop == 'crown':
        d = ImageDraw.Draw(img, 'RGBA')
        cy = oy + hy - hr * 1.05
        cx = X(x)
        s = hr * 0.9
        pts = [(cx - s, cy), (cx - s, cy - s * 0.9), (cx - s * 0.45, cy - s * 0.4), (cx, cy - s * 1.1), (cx + s * 0.45, cy - s * 0.4), (cx + s, cy - s * 0.9), (cx + s, cy)]
        d.polygon(pts, fill=A(WHITE, alpha))
    elif prop == 'cap':
        d = ImageDraw.Draw(img, 'RGBA')
        cx, cy, s = X(x), oy + hy - hr * 0.8, hr * 1.5
        d.polygon([(cx - s, cy), (cx, cy - s * 0.35), (cx + s, cy), (cx, cy + s * 0.3)], fill=A(WHITE, alpha), outline=A((20, 20, 20), alpha))
        d.line([(cx + s * 0.7, cy + 2), (cx + s * 0.7, cy + s * 0.6)], fill=A(WHITE, alpha), width=max(2, int(s * 0.08)))


def stick(d, x, y, h, pose='stand', alpha=1.0, t=0.0, color=WHITE, flip=False):
    """Articulated stick figure (staircase ref): round caps, filled head, limb lengths from ref."""
    c, w = A(color, alpha), lw(h * 0.045)
    leg, body, arm, hr = 0.38 * h, 0.34 * h, 0.3 * h, 0.1 * h
    fx = -1 if flip else 1
    poses = {'stand': (-14, 14, -7, 7, 0), 'point': (-14, 92, -7, 7, 0), 'cheer': (-150, 150, -10, 10, 0),
             'think': (-14, 150, -7, 7, 0), 'sad': (-6, 6, -4, 4, 10), 'shrug': (-110, 110, -7, 7, 0)}
    if pose in ('walk', 'run', 'climb'):
        amp = 36 if pose == 'run' else 22
        ph = math.sin(t * (11 if pose == 'run' else 7))
        aL, aR, lL, lR, lean = -amp * ph, amp * ph, amp * ph, -amp * ph, (12 if pose == 'run' else 4)
    else:
        aL, aR, lL, lR, lean = poses.get(pose, poses['stand'])
    hip = (x, y - leg)
    neck = (x + fx * math.sin(math.radians(lean)) * body, hip[1] - body)
    def limb(px, py, ang, ln):
        r = math.radians(fx * ang)
        return px + ln * math.sin(r), py + ln * math.cos(r)
    segs = []
    for ang in (lL, lR):
        segs.append((hip, limb(hip[0], hip[1], ang, leg)))
    segs.append((hip, neck))
    sh = (neck[0], neck[1] + 0.06 * h)
    for ang in (aL, aR):
        segs.append((sh, limb(sh[0], sh[1], ang, arm)))
    for (a0, a1) in segs:
        d.line([(X(a0[0]), Y(a0[1])), (X(a1[0]), Y(min(a1[1], y)))], fill=c, width=w)
        for p in (a0, a1):
            d.ellipse([X(p[0]) - w / 2, Y(min(p[1], y)) - w / 2, X(p[0]) + w / 2, Y(min(p[1], y)) + w / 2], fill=c)
    hx, hy = neck[0], neck[1] - hr - 0.02 * h
    d.ellipse([X(hx - hr), Y(hy - hr), X(hx + hr), Y(hy + hr)], fill=c)


# ------------------------------------------------------------------ text components
def spaced(text, f, track):
    return sum(f.getlength(ch) for ch in text) + track * (len(text) - 1)


def draw_spaced(d, cx, cy, text, f, fill, track, anchor_x='center'):
    tw = spaced(text, f, track)
    x = cx - tw / 2 if anchor_x == 'center' else cx
    for ch in text:
        d.text((x, cy), ch, font=f, fill=fill, anchor='lm')
        x += f.getlength(ch) + track
    return tw


def pill(d, x, y, text, alpha=1.0, size=22, invert=False, glow=True):
    """hush.run label: white capsule, black Archivo Black, +8 % tracking."""
    f = font('archivo', size * U * SS * Cam.z)
    tr = 0.08 * size * U * SS * Cam.z
    tw = spaced(text.upper(), f, tr)
    padx, hh = 0.95 * size * U * SS * Cam.z, 1.05 * size * U * SS * Cam.z
    bg, fg = (WHITE, (12, 12, 12)) if not invert else ((10, 10, 12), WHITE)
    d.rounded_rectangle([X(x) - tw / 2 - padx, Y(y) - hh, X(x) + tw / 2 + padx, Y(y) + hh], radius=int(hh), fill=A(bg, alpha),
                        outline=A(WHITE, alpha), width=max(2, int(1.5 * U * SS)))
    draw_spaced(d, X(x), Y(y) + 1, text.upper(), f, A(fg, alpha), tr)


def title(d, x, y, text, alpha=1.0, size=30, color=WHITE, track=0.2, kind='archivo'):
    f = font(kind, size * U * SS * Cam.z, 'ExtraBold')
    draw_spaced(d, X(x), Y(y), text.upper(), f, A(color, alpha), track * size * U * SS * Cam.z)


def bignum(d, x, y, text, alpha=1.0, size=96, color=WHITE, kind='archivo'):
    d.text((X(x), Y(y)), text, font=font(kind, size * U * SS * Cam.z, 'ExtraBold'), fill=A(color, alpha), anchor='mm')


# ------------------------------------------------------------------ objects
def card(d, x, y, w, h, alpha=1.0, active=True, dashed=False, radius=18):
    a_line = alpha * (0.9 if active else 0.28)
    box = [X(x - w / 2), Y(y - h / 2), X(x + w / 2), Y(y + h / 2)]
    d.rounded_rectangle(box, radius=int(L(radius * U)), fill=A((9, 9, 11), alpha * 0.92))
    if dashed:
        _dashed_rrect(d, box, int(L(radius * U)), A(WHITE, a_line * 0.8), lw(2 * U))
    else:
        d.rounded_rectangle(box, radius=int(L(radius * U)), outline=A(WHITE, a_line), width=lw(2.5 * U))


def _dashed_rrect(d, box, r, fill, width, dash=14, gap=10):
    x0, y0, x1, y1 = box
    def seg(ax, ay, bx, by):
        ln = math.hypot(bx - ax, by - ay)
        q = 0
        while q < ln:
            u0, u1 = q / ln, min(q + dash * SS / 2, ln) / ln
            d.line([(ax + (bx - ax) * u0, ay + (by - ay) * u0), (ax + (bx - ax) * u1, ay + (by - ay) * u1)], fill=fill, width=width)
            q += (dash + gap) * SS / 2
    seg(x0 + r, y0, x1 - r, y0); seg(x0 + r, y1, x1 - r, y1); seg(x0, y0 + r, x0, y1 - r); seg(x1, y0 + r, x1, y1 - r)
    for (cx, cy, a0) in ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90)):
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 90, fill=fill, width=width)


def dashed_line(d, pts, fill, width, dash=10, gap=9):
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ln = math.hypot(bx - ax, by - ay)
        q = 0
        while q < ln:
            u0, u1 = q / ln, min(q + dash, ln) / ln
            d.line([(X(ax + (bx - ax) * u0), Y(ay + (by - ay) * u0)), (X(ax + (bx - ax) * u1), Y(ay + (by - ay) * u1))], fill=fill, width=width)
            q += dash + gap


def clock(d, x, y, r, alpha, t, speed=1.0):
    c = A(WHITE, alpha)
    d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], fill=A((6, 6, 8), alpha), outline=c, width=lw(2.4 * U))
    for k in range(12):
        an = k / 12 * 2 * math.pi
        r0 = 0.82 if k % 3 else 0.74
        d.line([(X(x + r0 * r * math.sin(an)), Y(y - r0 * r * math.cos(an))), (X(x + 0.92 * r * math.sin(an)), Y(y - 0.92 * r * math.cos(an)))], fill=c, width=lw(1.8 * U))
    am = t * speed * 2.2
    d.line([(X(x), Y(y)), (X(x + 0.5 * r * math.sin(am / 12 + 2)), Y(y - 0.5 * r * math.cos(am / 12 + 2)))], fill=c, width=lw(3.2 * U))
    d.line([(X(x), Y(y)), (X(x + 0.72 * r * math.sin(am)), Y(y - 0.72 * r * math.cos(am)))], fill=c, width=lw(2.2 * U))
    d.ellipse([X(x) - lw(3 * U), Y(y) - lw(3 * U), X(x) + lw(3 * U), Y(y) + lw(3 * U)], fill=c)


def scale_obj(d, x, y, s, alpha, tilt, left='', right=''):
    """Balance scale (hush.run). tilt -1..1 (positive = right side down)."""
    c = A(WHITE, alpha)
    d.line([(X(x), Y(y)), (X(x), Y(y - 330 * s))], fill=c, width=lw(3 * U))
    d.line([(X(x - 70 * s), Y(y)), (X(x + 70 * s), Y(y))], fill=c, width=lw(4 * U))
    ang = tilt * 0.22
    bx, by = 260 * s * math.cos(ang), 260 * s * math.sin(ang)
    lx, ly, rx, ry = x - bx, y - 330 * s - by, x + bx, y - 330 * s + by
    d.line([(X(lx), Y(ly)), (X(rx), Y(ry))], fill=c, width=lw(3 * U))
    d.ellipse([X(x) - lw(6 * U), Y(y - 330 * s) - lw(6 * U), X(x) + lw(6 * U), Y(y - 330 * s) + lw(6 * U)], fill=c)
    for (px, py, lab) in ((lx, ly, left), (rx, ry, right)):
        d.line([(X(px), Y(py)), (X(px - 70 * s), Y(py + 120 * s))], fill=A(WHITE, alpha * 0.8), width=lw(1.5 * U))
        d.line([(X(px), Y(py)), (X(px + 70 * s), Y(py + 120 * s))], fill=A(WHITE, alpha * 0.8), width=lw(1.5 * U))
        d.line([(X(px - 85 * s), Y(py + 120 * s)), (X(px + 85 * s), Y(py + 120 * s))], fill=c, width=lw(3 * U))
        if lab:
            title(d, px, py + 160 * s, lab, alpha * 0.85, 17, (200, 200, 205), 0.14)


def shop(d, x, y, w, alpha, roof=BLUE_DEEP, label='SHOP'):
    h = w * 0.72
    c = A(WHITE, alpha * 0.9)
    d.rectangle([X(x - w / 2), Y(y - h), X(x + w / 2), Y(y)], fill=A((8, 8, 10), alpha), outline=c, width=lw(2.5 * U))
    rp = [(X(x - w / 2 - w * 0.07), Y(y - h)), (X(x - w / 2 + w * 0.05), Y(y - h - w * 0.2)), (X(x + w / 2 - w * 0.05), Y(y - h - w * 0.2)), (X(x + w / 2 + w * 0.07), Y(y - h))]
    d.polygon(rp, fill=A(roof, alpha))
    title(d, x, y - h - w * 0.1, label, alpha, 17, (230, 245, 255), 0.18, 'mont')
    d.rectangle([X(x - w * 0.42), Y(y - h * 0.78), X(x - w * 0.02), Y(y - h * 0.38)], fill=A((150, 150, 156), alpha * 0.85))
    d.rectangle([X(x + w * 0.12), Y(y - h * 0.62), X(x + w * 0.38), Y(y)], outline=c, width=lw(2 * U))


def watch(d, x, y, s, alpha, t):
    c = A(WHITE, alpha)
    d.rounded_rectangle([X(x - 22 * s), Y(y - 120 * s), X(x + 22 * s), Y(y + 120 * s)], radius=int(L(10 * s)), outline=c, width=lw(2.5 * U))
    clock(d, x, y, 55 * s, alpha, t, 1.6)


def flag(d, x, y, alpha, label='DESTINATION'):
    c = A(WHITE, alpha)
    d.line([(X(x), Y(y)), (X(x), Y(y - 46 * U))], fill=c, width=lw(2.4 * U))
    d.polygon([(X(x), Y(y - 46 * U)), (X(x + 30 * U), Y(y - 38 * U)), (X(x), Y(y - 28 * U))], fill=c)
    if label:
        title(d, x, y + 22 * U, label, alpha * 0.7, 11, (190, 190, 196), 0.2, 'mont')


def xbox(d, x, y, w, h, alpha, crossed=1.0, label=''):
    box = [X(x - w / 2), Y(y - h / 2), X(x + w / 2), Y(y + h / 2)]
    d.rounded_rectangle(box, radius=int(L(10 * U)), fill=A((8, 8, 10), alpha), outline=A(WHITE, alpha * 0.9), width=lw(2.2 * U))
    if label:
        title(d, x, y, label, alpha * 0.7, 15, (210, 210, 215), 0.16, 'mont')
    if crossed > 0:
        for (ax, ay, bx, by) in ((x - w * 0.42, y - h * 0.36, x + w * 0.42, y + h * 0.36), (x - w * 0.42, y + h * 0.36, x + w * 0.42, y - h * 0.36)):
            ex, ey = ax + (bx - ax) * crossed, ay + (by - ay) * crossed
            d.line([(X(ax), Y(ay)), (X(ex), Y(ey))], fill=A(WHITE, alpha), width=lw(2.4 * U))


def dot(d, x, y, r, alpha, rings=True):
    for k in range(6):          # luminous halo (GPS ref dot glows ~3x its radius)
        rr = r * (1.4 + k * 0.45)
        d.ellipse([X(x - rr), Y(y - rr), X(x + rr), Y(y + rr)], fill=A(WHITE, alpha * 0.05))
    if rings:
        d.ellipse([X(x - r * 2.6), Y(y - r * 2.6), X(x + r * 2.6), Y(y + r * 2.6)], outline=A(WHITE, alpha * 0.25), width=lw(1.5 * U))
    d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], fill=A(WHITE, alpha))


def curve_pts(kind, x0, x1, yb, h, n=160):
    out = []
    for q in range(n + 1):
        u = q / n
        if kind == 'peak':          # lockd.in: steep rise, sharp peak at 0.33, long concave fall
            v = (u / 0.33) ** 1.7 if u <= 0.33 else math.exp(-((u - 0.33) / 0.42) ** 1.3 * 1.6)
        elif kind == 'exp':
            v = (math.exp(3.2 * u) - 1) / (math.exp(3.2) - 1)
        elif kind == 'steps_up':
            v = 0.1 + 0.85 * u + 0.05 * math.sin(u * 30)
        else:
            v = u
        out.append((x0 + (x1 - x0) * u, yb - h * v))
    return out


# ------------------------------------------------------------------ element drawing
def draw_el(img, d, e, t, a):
    """e: resolved props (dict); t: seconds since element appeared (for internal motion); a: appearance 0..1."""
    k = e['type']
    al = a * e.get('alpha', 1.0)
    if al <= 0.005 and k != 'light':
        return
    if k == 'figure':
        pose = {kk[5:]: v for kk, v in e.items() if kk.startswith('pose_')}
        pose = {('arm_' + kk if kk in ('l', 'r') else kk): v for kk, v in pose.items()}
        figure(img, e['x'], e['y'] + (1 - eout(a)) * 14 * U, e.get('h', 180) * U, e.get('kind', 'suit'), e.get('state', 'lit'), al, pose, e.get('prop'))
    elif k == 'stick':
        stick(d, e['x'], e['y'], e.get('h', 200) * U, e.get('pose', 'stand'), al, t, flip=e.get('flip', False))
    elif k == 'pill':
        pill(d, e['x'], e['y'], e['text'], al, e.get('size', 22), e.get('invert', False))
    elif k == 'title':
        title(d, e['x'], e['y'], e['text'], al, e.get('size', 30), tuple(e.get('color', WHITE)), e.get('track', 0.2), e.get('font', 'archivo'))
    elif k == 'number':
        v0, v1 = e.get('from', e.get('value')), e.get('value')
        if isinstance(v1, (int, float)):
            cp = ease(prog(t, e.get('count_at', 0), e.get('count_dur', 1.2)))
            v = v0 + (v1 - v0) * cp
            dec = e.get('decimals', 0)
            s = e.get('prefix', '') + f'{v:,.{dec}f}' + e.get('suffix', '')
        else:
            s = str(v1)
        bignum(d, e['x'], e['y'], s, al, e.get('size', 96), tuple(e.get('color', WHITE)), e.get('font', 'archivo'))
        if e.get('label'):
            title(d, e['x'], e['y'] - e.get('size', 96) * 0.72 * U, e['label'], al * 0.8, 15, (190, 190, 196), 0.22, 'mont')
    elif k == 'card':
        card(d, e['x'], e['y'], e['w'] * U, e['h'] * U, al, e.get('active', True), e.get('dashed', False))
    elif k == 'clock':
        clock(d, e['x'], e['y'], e.get('r', 40) * U, al, t, e.get('speed', 1.0))
    elif k == 'scale':
        scale_obj(d, e['x'], e['y'], e.get('s', 1.0) * U, al, e.get('tilt', 0.0), e.get('left', ''), e.get('right', ''))
    elif k == 'shop':
        shop(d, e['x'], e['y'], e.get('w', 230) * U, al, tuple(e.get('roof', BLUE_DEEP)), e.get('label', 'SHOP'))
    elif k == 'watch':
        watch(d, e['x'], e['y'], e.get('s', 1.0) * U, al, t)
    elif k == 'flag':
        flag(d, e['x'], e['y'], al, e.get('label', 'DESTINATION'))
    elif k == 'xbox':
        xbox(d, e['x'], e['y'], e.get('w', 150) * U, e.get('h', 56) * U, al, e.get('crossed', 1.0), e.get('label', ''))
    elif k == 'bar':           # glowing ceiling bar (hush.run)
        x, y, w = e['x'], e['y'], e.get('w', 1000) * U
        th = e.get('th', 14) * U
        d.rounded_rectangle([X(x - w / 2), Y(y - th / 2), X(x + w / 2), Y(y + th / 2)], radius=int(L(th / 2)), fill=A(WHITE, al))
    elif k == 'line':          # polyline, solid or dashed, optional draw-on (`draw` 0..1)
        pts = e['pts']
        dp = e.get('draw', 1.0)
        if dp < 1:
            pts = _partial(pts, dp)
        if len(pts) >= 2:
            col = A(tuple(e.get('color', WHITE)), al * e.get('opacity', 1.0))
            if e.get('dashed'):
                dashed_line(d, pts, col, lw(e.get('w', 2) * U), e.get('dash', 10) * U, e.get('gap', 9) * U)
            else:
                d.line([(X(px), Y(py)) for px, py in pts], fill=col, width=lw(e.get('w', 3.5) * U), joint='curve')
    elif k == 'dot':
        dot(d, e['x'], e['y'], e.get('r', 12) * U, al, e.get('rings', True))
    elif k == 'curve':
        pts = curve_pts(e.get('kind', 'peak'), e['x0'], e['x1'], e['y'], e['h'])
        pts = _partial(pts, e.get('draw', 1.0))
        if len(pts) > 1:
            d.line([(X(px), Y(py)) for px, py in pts], fill=A(WHITE, al), width=lw(e.get('w', 4) * U), joint='curve')
    elif k == 'spiral':
        n = int(e.get('turns', 3.5) * 120 * e.get('draw', 1.0))
        R = e.get('r', 260) * U
        pts = []
        for q in range(n):
            u = q / (e.get('turns', 3.5) * 120)
            an = u * e.get('turns', 3.5) * 2 * math.pi + t * e.get('spin', 0)
            rr = R * u
            pts.append((X(e['x'] + rr * math.cos(an)), Y(e['y'] + rr * math.sin(an) * 0.98)))
        if len(pts) > 1:
            d.line(pts, fill=A(WHITE, al * 0.9), width=lw(2.6 * U))
    elif k == 'grid':          # framed grid panel (gearoriginality)
        x, y, w, h = e['x'], e['y'], e['w'] * U, e['h'] * U
        d.rounded_rectangle([X(x - w / 2), Y(y - h / 2), X(x + w / 2), Y(y + h / 2)], radius=int(L(10 * U)), outline=A(WHITE, al * 0.85), width=lw(2.2 * U))
        n = e.get('n', 12)
        for q in range(1, n):
            gx = x - w / 2 + w * q / n
            gy = y - h / 2 + h * q / n
            d.line([(X(gx), Y(y - h / 2)), (X(gx), Y(y + h / 2))], fill=A(WHITE, al * 0.07), width=lw(1 * U))
            d.line([(X(x - w / 2), Y(gy)), (X(x + w / 2), Y(gy))], fill=A(WHITE, al * 0.07), width=lw(1 * U))
    elif k == 'hero':          # big inline headline, **word** = inverted white box (gearoriginality "KEEP [DRIVING]")
        size = e.get('size', 96) * U * SS * Cam.z
        f = font('mont', size, 'ExtraBold')
        tr = 0.05 * size
        toks = parse_cap(e['text'])
        widths = [spaced(w.upper(), f, tr) + (0.5 * size if m == 'hi' else 0) for w, m in toks]
        sp = f.getlength(' ') + tr
        tot = sum(widths) + sp * (len(toks) - 1)
        x = X(e['x']) - tot / 2
        y = Y(e['y'])
        for (w, m), ww in zip(toks, widths):
            if m == 'hi':
                d.rounded_rectangle([x, y - 0.62 * size, x + ww, y + 0.6 * size], radius=int(0.14 * size), fill=A(tuple(e.get('box', WHITE)), al))
                draw_spaced(d, x + 0.25 * size, y, w.upper(), f, A((10, 10, 12), al), tr, 'left')
            else:
                draw_spaced(d, x, y, w.upper(), f, A(WHITE, al), tr, 'left')
            x += ww + sp
    elif k == 'house':
        x, y, w = e['x'], e['y'], e.get('w', 170) * U
        h = w * 0.62
        c = A(WHITE, al)
        d.rectangle([X(x - w / 2), Y(y - h), X(x + w / 2), Y(y)], fill=A((8, 8, 10), al), outline=c, width=lw(2.5 * U))
        d.line([(X(x - w / 2 - w * 0.12), Y(y - h)), (X(x), Y(y - h - w * 0.5)), (X(x + w / 2 + w * 0.12), Y(y - h))], fill=c, width=lw(2.8 * U), joint='curve')
        d.rectangle([X(x - w * 0.12), Y(y - h * 0.55), X(x + w * 0.12), Y(y)], outline=c, width=lw(2 * U))
        if e.get('lit', 0) > 0:
            d.rectangle([X(x + w * 0.2), Y(y - h * 0.72), X(x + w * 0.4), Y(y - h * 0.42)], fill=A((255, 236, 190), al * e['lit']))
    elif k == 'arrow':
        (x0, y0), (x1, y1) = e['from'], e['to']
        dp = e.get('draw', 1.0)
        ex, ey = x0 + (x1 - x0) * dp, y0 + (y1 - y0) * dp
        c = A(WHITE, al * e.get('opacity', 1.0))
        d.line([(X(x0), Y(y0)), (X(ex), Y(ey))], fill=c, width=lw(e.get('w', 3) * U))
        if dp > 0.95:
            an = math.atan2(y1 - y0, x1 - x0)
            for da in (2.55, -2.55):
                d.line([(X(ex), Y(ey)), (X(ex + 22 * U * math.cos(an + da)), Y(ey + 22 * U * math.sin(an + da)))], fill=c, width=lw(e.get('w', 3) * U))
    elif k == 'strings':       # puppet strings from the top (hush.run "invisible trap")
        for sx in e['xs']:
            d.line([(X(sx), Y(e.get('y0', 0))), (X(sx), Y(e['y1']))], fill=A(WHITE, al * 0.35), width=lw(1.4 * U))


def _partial(pts, dp):
    if dp >= 1:
        return pts
    segl = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    tot = sum(segl) * clamp(dp)
    out, acc = [pts[0]], 0
    for (a, b), sl in zip(zip(pts, pts[1:]), segl):
        if acc + sl >= tot:
            u = (tot - acc) / sl if sl else 0
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
            return out
        out.append(b)
        acc += sl
    return out


# ------------------------------------------------------------------ captions
CAP_STYLES = {
    # gearoriginality: uppercase heavy, +6 % tracking, highlighted words in white boxes with black text
    'bold': dict(kind='mont', weight='ExtraBold', size=46, track=0.06, upper=True),
    # motivxmab: small uppercase line at top, blue key word
    'top': dict(kind='mont', weight='Bold', size=34, track=0.04, upper=True),
    # lockd.in: sentence case semibold, upcoming words blurred
    'soft': dict(kind='inter', weight='SemiBold', size=50, track=0.0, upper=False),
}


def parse_cap(text):
    """**word** = highlight (box / blue / bold), *word* = italic serif (soft style). Returns [(word, mark)]."""
    out = []
    for tok in re.findall(r'\*\*[^*]+\*\*|\*[^*]+\*|\S+', text):
        if tok.startswith('**'):
            out += [(w, 'hi') for w in tok[2:-2].split()]
        elif tok.startswith('*'):
            out += [(w, 'it') for w in tok[1:-1].split()]
        else:
            out.append((tok, ''))
    return out


def word_times(words, s0, s1):
    wts = [len(re.sub(r'[^\w$%]', '', w)) + 2.2 for w, _ in words]
    tot = sum(wts)
    ts, acc = [], s0
    for wt in wts:
        ts.append(acc)
        acc += (s1 - s0) * wt / tot
    return ts


def align_times(cap_words, tw, offset):
    """Map caption words onto transcript word timings by relative character position (captions may use digits
    where the voice says words, so exact matching is impossible; position along the sentence is robust)."""
    def norm(w):
        return re.sub(r'[^\w$%]', '', w)
    if len(tw) == len(cap_words):          # same word count: use the exact start of each spoken word
        return [offset + w.get('start_ms', 0) / 1000 for w in tw]
    tl = [max(len(norm(w.get('text', w.get('word', '')))), 1) + 1 for w in tw]
    tot = sum(tl)
    tf, acc = [], 0
    for l in tl:
        tf.append(acc / tot)
        acc += l
    cl = [max(len(norm(w)), 1) + 1 for w, _ in cap_words]
    ctot = sum(cl)
    out, acc = [], 0
    for l in cl:
        f = acc / ctot
        j = max(k for k in range(len(tf)) if tf[k] <= f + 1e-9)
        nxt = tf[j + 1] if j + 1 < len(tf) else 1.0
        w0 = tw[j]
        s_ = w0.get('start_ms', w0.get('start', 0) * 1000) / 1000
        e_ = w0.get('end_ms', w0.get('end', 0) * 1000) / 1000
        u = (f - tf[j]) / max(nxt - tf[j], 1e-6)
        out.append(offset + s_ + (e_ - s_) * u)
        acc += l
    return out


def paginate(words, max_chars):
    pages, cur, n = [], [], 0
    for i, (w, _) in enumerate(words):
        if cur and (n + len(w) > max_chars or words[cur[-1]][0][-1:] in '.?!'):
            pages.append(cur)
            cur, n = [], 0
        cur.append(i)
        n += len(w) + 1
    if cur:
        pages.append(cur)
    return pages


def draw_captions(img, d, sc, t, style, pos):
    words, times, pages = sc['_words'], sc['_times'], sc['_pages']
    st = CAP_STYLES[style]
    size = st['size'] * U * SS
    f = font(st['kind'], size, st['weight'])
    fit = font('serif', size * 1.08)
    tr = st['track'] * size
    sp = f.getlength(' ') + tr
    maxw = (W * (0.62 if W > H else 0.84)) * SS
    blur_layer = None
    for pi, idxs in enumerate(pages):
        p0 = times[idxs[0]]
        p1 = times[pages[pi + 1][0]] if pi + 1 < len(pages) else 1e9
        last = pi + 1 == len(pages)
        if t < p0 - (0.25 if pi == 0 else 0.0) or t > p1:
            continue
        fo = 1.0 if last else 1 - prog(t, p1 - 0.12, 0.12)
        # layout lines
        items = []
        for i in idxs:
            w, mk = words[i]
            s = w.upper() if st['upper'] else w
            ff = fit if (mk == 'it' and style == 'soft') else f
            ww = spaced(s, ff, tr) if tr else ff.getlength(s)
            items.append((i, s, mk, ff, ww))
        lines, cur, cw = [], [], 0
        for it in items:
            extra = it[4] + (sp if cur else 0) + (0.5 * size if it[2] == 'hi' and style == 'bold' else 0)
            if cur and cw + extra > maxw:
                lines.append((cur, cw))
                cur, cw = [], 0
                extra = it[4] + (0.5 * size if it[2] == 'hi' and style == 'bold' else 0)
            cur.append(it)
            cw += extra
        if cur:
            lines.append((cur, cw))
        lh = size * 1.32
        y0 = pos * SS - (len(lines) - 1) * lh / 2 if style != 'top' else pos * SS
        for li, (its, cw) in enumerate(lines):
            x = (W * SS - cw) / 2
            y = y0 + li * lh
            for (i, s, mk, ff, ww) in its:
                on = prog(t, times[i], 0.16)
                bw = ww + (0.5 * size if mk == 'hi' and style == 'bold' else 0)
                if style == 'soft' and on < 1:
                    if blur_layer is None:
                        blur_layer = Image.new('L', (W, H), 0)
                        bd = ImageDraw.Draw(blur_layer)
                    bd.text(((x) / SS, y / SS), s, font=font(st['kind'], size / SS, st['weight']) if ff is f else font('serif', size / SS * 1.08), fill=int(110 * (1 - on) * fo), anchor='lm')
                if on > 0:
                    a = eout(on) * fo
                    col = WHITE
                    if style == 'bold' and mk == 'hi':
                        pad = 0.22 * size
                        d.rounded_rectangle([x, y - 0.62 * size, x + bw, y + 0.6 * size], radius=int(0.16 * size), fill=A(WHITE, a))
                        draw_spaced(d, x + pad, y, s, ff, A((10, 10, 12), a), tr, 'left')
                    else:
                        if style == 'top' and mk == 'hi':
                            col = (90, 170, 255)
                        if style == 'bold' and on < 1:
                            col = (150, 150, 155)
                        yy = y + (1 - eout(on)) * 0.18 * size
                        if tr:
                            draw_spaced(d, x, yy, s, ff, A(col, a), tr, 'left')
                        else:
                            d.text((x, yy), s, font=ff, fill=A(col, a), anchor='lm')
                x += bw + sp
    if blur_layer is not None:
        m = blur_layer.filter(ImageFilter.GaussianBlur(4)).resize((W * SS, H * SS), Image.BILINEAR)
        img.paste((210, 210, 214), (0, 0), m)


# ------------------------------------------------------------------ timeline / morphing
NUMERIC_SKIP = {'type', 'id', 'text', 'kind', 'state', 'label', 'prefix', 'suffix', 'pts', 'xs', 'font', 'left', 'right', 'pose', 'prop', 'color', 'roof', 'keys'}


def resolve_at(v, sc):
    if isinstance(v, str) and v.startswith('w:'):
        key = v[2:]
        words = sc['_words']
        if key.lstrip('-').isdigit():
            i = int(key)
        else:
            nk = re.sub(r'[^\w$%]', '', key).lower()
            i = next((j for j, (w, _) in enumerate(words) if re.sub(r'[^\w$%]', '', w).lower() == nk), None)
            if i is None:
                i = next((j for j, (w, _) in enumerate(words) if re.sub(r'[^\w$%]', '', w).lower().startswith(nk[:4])), 0)
        return sc['_times'][max(0, min(i, len(words) - 1))]
    return float(v or 0)


def lerp_props(p0, p1, u):
    out = dict(p1)
    for k, v in p1.items():
        if k in NUMERIC_SKIP:
            continue
        v0 = p0.get(k)
        if isinstance(v, (int, float)) and isinstance(v0, (int, float)) and not isinstance(v, bool):
            out[k] = v0 + (v - v0) * u
    if p0.get('state') != p1.get('state') and u < 0.5:
        out['state'] = p0.get('state')
    return out


def element_state(e, sc, t):
    """Apply in-scene keyframes: e['keys'] = [{at, dur, ...props}] (eased)."""
    p = dict(e)
    for kf in e.get('keys', []):
        a = resolve_at(kf.get('at', 0), sc)
        u = ease(prog(t, a, kf.get('dur', 0.8)))
        if u <= 0:
            continue
        tgt = {k: v for k, v in kf.items() if k not in ('at', 'dur')}
        p = lerp_props(p, {**p, **tgt}, u)
        if u >= 1:
            p.update({k: v for k, v in tgt.items() if not isinstance(v, (int, float)) or isinstance(v, bool)})
    return p


def scene_elements(scenes, i, t):
    """Yield (props, appear_alpha, local_t) for scene i at time t, handling morphs from scene i-1."""
    sc = scenes[i]
    prev = scenes[i - 1] if i > 0 else None
    MORPH = sc.get('morph', 0.6)
    cur_ids = {e['id'] for e in sc.get('elements', []) if 'id' in e}
    out = []
    if prev is not None and t < 0.45:          # fade out what doesn't continue
        for e in prev.get('elements', []):
            if e.get('id') in cur_ids:
                continue
            pe = element_state(e, prev, prev['_dur'])
            out.append((pe, (1 - ease(t / 0.45)), prev['_dur'] + t))
    for e in sc.get('elements', []):
        pe = element_state(e, sc, t)
        pid = e.get('id')
        p_prev = None
        if prev is not None and pid:
            p_prev = next((x for x in prev.get('elements', []) if x.get('id') == pid), None)
        if p_prev is not None:
            u = ease(prog(t, 0, MORPH))
            pe = lerp_props(element_state(p_prev, prev, prev['_dur']), pe, u)
            out.append((pe, 1.0, t))
            continue
        a0 = resolve_at(e.get('at', 0), sc)
        fade = e.get('fade', 0.4)
        # cold open (growth rule 12/12): in a scene with "cold_open": true, anything due in the first second is already
        # fully on screen at frame 0 (half of viewers swipe within 3 s; a dark frame that fades in loses them)
        if sc.get('cold_open') and isinstance(e.get('at', 0), (int, float)) and a0 <= 1.0 and not e.get('keep_reveal'):
            a0, fade = 0.0, 0.001
            if e['type'] in ('line', 'curve', 'spiral', 'arrow') and 'draw' not in e:
                pe['draw'] = 1.0
                out.append((pe, 1.0, t))
                continue
        ap = prog(t, a0, fade)
        if e.get('until') is not None:
            ap *= 1 - prog(t, resolve_at(e['until'], sc), 0.35)
        # line-type reveal draws on instead of fading
        if e['type'] in ('line', 'curve', 'spiral', 'arrow') and 'draw' not in e.get('keys_fixed', {}) and e.get('reveal', 'draw') == 'draw' and 'draw' not in e:
            pe['draw'] = ease(prog(t, a0, e.get('draw_dur', 1.0)))
            ap = 1.0 if t >= a0 else 0.0
        out.append((pe, ap, t - a0))
    return out


# ------------------------------------------------------------------ frame
def frame(spec, scenes, i, t, T, total):
    sc = scenes[i]
    prev = scenes[i - 1] if i > 0 else None
    # camera: ease from previous scene's camera
    c1 = {**spec.get('camera', {}), **sc.get('camera', {})}
    c0 = {**spec.get('camera', {}), **(prev.get('camera', {}) if prev else {})}
    u = ease(prog(t, 0, sc.get('cam_dur', 1.2)))
    z = c0.get('zoom', 1.0) + (c1.get('zoom', 1.0) - c0.get('zoom', 1.0)) * u
    Cam.z = z * (1 + spec.get('drift', 0.025) * T / max(total, 1))
    Cam.cx = c0.get('x', W / 2) + (c1.get('x', W / 2) - c0.get('x', W / 2)) * u
    Cam.cy = c0.get('y', H / 2) + (c1.get('y', H / 2) - c0.get('y', H / 2)) * u
    # lighting (float, final resolution)
    base = bg_base(spec).copy()
    lights1 = sc.get('lights', spec.get('lights', []))
    lights0 = (prev.get('lights', spec.get('lights', [])) if prev else [])
    lu = ease(prog(t, 0, 0.8))
    def add_lights(ls, k):
        nonlocal base
        for lt in ls:
            if k <= 0:
                continue
            inten = lt.get('i', 1.0) * k
            if lt.get('type', 'cone') == 'cone':
                m = cone_mask((Cam.cx + (lt['x'] - Cam.cx) * Cam.z), lt.get('w0', 150) * U * Cam.z, lt.get('w1', 420) * U * Cam.z,
                              lt.get('y0', 0), (Cam.cy + (lt.get('y1', H * 0.82) - Cam.cy) * Cam.z), lt.get('soft', 7) * U)
                base += m[..., None] * (46 * inten)
            else:
                m = glow_mask(Cam.cx + (lt['x'] - Cam.cx) * Cam.z, Cam.cy + (lt['y'] - Cam.cy) * Cam.z, lt.get('r', 300) * U * Cam.z)
                col = np.array(lt.get('color', (255, 255, 255)), np.float32) / 255
                base += m[..., None] * (40 * inten) * col
    if prev is not None and lu < 1:
        add_lights(lights0, 1 - lu)
        add_lights(lights1, lu)
    else:
        add_lights(lights1, 1.0)
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8)).resize((W * SS, H * SS), Image.BILINEAR)
    d = ImageDraw.Draw(img, 'RGBA')
    # dust / floor
    fl = sc.get('floor', spec.get('floor'))
    if spec.get('dust'):
        for (px, py, r, a) in dust(T):
            rr = r * SS
            d.ellipse([px * SS - rr, py * SS - rr, px * SS + rr, py * SS + rr], fill=A((200, 205, 215), a))
    if fl:
        fy = fl.get('y', H * 0.82)
        if fl.get('kind') == 'perspective':      # motivxmab: lines fanning from a vanishing point
            vx, vy = W / 2, fy - 260 * U
            for q in range(-9, 10):
                ex = W / 2 + q * W * 0.16
                d.line([(X(vx + (ex - vx) * 0.38), Y(fy)), (X(ex), Y(H + 60))], fill=A(WHITE, 0.07), width=lw(1.4 * U))
        else:                                     # hush.run dashed floor line
            dashed_line(d, [(-50, fy), (W + 50, fy)], A(WHITE, fl.get('a', 0.28)), lw(1.6 * U), 8 * U, 7 * U)
    # elements (order = list order; morph-ins drawn in their own list order)
    for (pe, ap, lt_) in scene_elements(scenes, i, t):
        draw_el(img, d, pe, lt_, ap)
        d = ImageDraw.Draw(img, 'RGBA')
    cs = spec.get('captions', {'style': 'bold'})
    style = sc.get('cap_style', cs.get('style', 'bold'))
    cpos = cs.get('y', H * (0.86 if W > H else 0.2)) if style != 'top' else cs.get('y_top', H * 0.1)
    if sc.get('caption') is not False:
        draw_captions(img, d, sc, t, style, cpos)
    # watermark (Alfonso: keep faint)
    if spec.get('watermark', True):
        d.text((W * SS - 40 * U * SS, H * SS - 34 * U * SS), '@wealthmath.daily', font=font('mont', 20 * U * SS, 'SemiBold'), fill=(255, 255, 255, 46), anchor='rs')
    # downsample, bloom, vignette, grain
    out = img.resize((W, H), Image.LANCZOS)
    arr = np.asarray(out, np.float32)
    small = out.resize((W // 6, H // 6), Image.BILINEAR)
    sa = np.asarray(small, np.float32)
    sa = np.clip(sa - 150, 0, 255) * 1.6
    b1 = np.asarray(Image.fromarray(sa.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(float(2.2 * U))).resize((W, H), Image.BILINEAR), np.float32)
    b2 = np.asarray(Image.fromarray(sa.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(float(7 * U))).resize((W, H), Image.BILINEAR), np.float32)
    arr = arr + b1 * spec.get('bloom', 0.55) + b2 * spec.get('bloom_wide', 0.35)
    arr = arr * vignette() + grain(int(T * FPS))
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------ prepare / render
def wav_dur(p):
    import wave
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


def prepare(spec, vdir):
    setup(spec.get('aspect', '16:9'))
    scenes = spec['scenes']
    t0 = 0.0
    import story as S1
    for i, sc in enumerate(scenes):
        wav = f'{vdir}/l{i}.wav' if vdir and vdir != '-' else None
        if wav and os.path.exists(wav):
            sc['_wav'] = wav
            s0, s1 = S1.speech_span(wav)
            dur = wav_dur(wav) + spec.get('gap', 0.3)
        else:
            dur = sc.get('dur', 4.0)
            s0, s1 = 0.15, dur - 0.6
        sc['_dur'] = round(max(dur, sc.get('min_dur', 2.0)) * FPS) / FPS
        sc['_start'] = t0
        t0 += sc['_dur']
        txt = sc.get('caption', sc.get('line', ''))
        sc['_words'] = parse_cap(txt) if txt else []
        sc['_times'] = word_times(sc['_words'], 0.12 + s0, 0.12 + s1) if sc['_words'] else []
        wj = f'{vdir}/l{i}.json' if vdir and vdir != '-' else None
        if wj and os.path.exists(wj) and sc['_words']:      # REAL word timestamps from Speko transcription
            tw = json.load(open(wj))
            tw = tw.get('words', tw) if isinstance(tw, dict) else tw
            if tw:
                sc['_times'] = align_times(sc['_words'], tw, 0.15)
        cs = spec.get('captions', {'style': 'bold'})
        style = sc.get('cap_style', cs.get('style', 'bold'))
        sc['_pages'] = paginate(sc['_words'], {'bold': 26, 'top': 40, 'soft': 44}[style]) if sc['_words'] else []
    return scenes, t0


def render(spec_path, vdir, out_path, preview=None, frames_at=None):
    spec = json.load(open(spec_path))
    scenes, total = prepare(spec, vdir)
    if frames_at is not None:
        os.makedirs(preview, exist_ok=True)
        for T in frames_at:
            i = max(j for j, sc in enumerate(scenes) if sc['_start'] <= T)
            frame(spec, scenes, i, T - scenes[i]['_start'], T, total).save(f'{preview}/f_{T:05.2f}.png')
        return
    if preview:
        os.makedirs(preview, exist_ok=True)
        thumbs = []
        for i, sc in enumerate(scenes):
            for fr in (0.15, 0.55, 0.95):
                t = sc['_dur'] * fr
                thumbs.append(frame(spec, scenes, i, t, sc['_start'] + t, total))
        tw = 480
        th = int(tw * H / W)
        cols = 3
        m = Image.new('RGB', (cols * (tw + 8), ((len(thumbs) + cols - 1) // cols) * (th + 8)), (70, 70, 70))
        for q, im in enumerate(thumbs):
            m.paste(im.resize((tw, th)), ((q % cols) * (tw + 8), (q // cols) * (th + 8)))
        m.save(f'{preview}/montage.png')
        print('preview', round(total, 2))
        return
    work = out_path + '.work'
    os.makedirs(work, exist_ok=True)
    tmp = f'{work}/video_tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(spec.get('crf', 26)), '-pix_fmt', 'yuv420p', tmp],
                         stdin=subprocess.PIPE)
    n = int(round(total * FPS))
    for fno in range(n):
        T = fno / FPS
        i = max(j for j, sc in enumerate(scenes) if sc['_start'] <= T + 1e-6)
        p.stdin.write(frame(spec, scenes, i, T - scenes[i]['_start'], T, total).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit('encode failed')
    import sfx as SFX
    ev = []
    for i, sc in enumerate(scenes):
        s0 = sc['_start']
        if i > 0:
            ev.append((s0 - 0.08, 'whoosh', 0.28))
        for e in sc.get('elements', []):
            if e.get('id') and i > 0 and any(x.get('id') == e['id'] for x in scenes[i - 1].get('elements', [])):
                continue
            at = s0 + resolve_at(e.get('at', 0), sc)
            k = e['type']
            if k in ('pill', 'figure', 'title', 'hero', 'house', 'shop', 'xbox', 'flag'):
                ev.append((at, 'pop', 0.3))
            elif k == 'number':
                ca, cd = at + e.get('count_at', 0), e.get('count_dur', 1.2)
                q = 0.0
                while q < cd:
                    ev.append((ca + q, 'tick', 0.15))
                    q += 0.07
                ev.append((ca + cd, 'ching' if '$' in e.get('prefix', '') else 'ding', 0.35))
            elif k in ('line', 'curve', 'spiral', 'arrow'):
                ev.append((at, 'riser', 0.18))
            elif k in ('card', 'clock', 'scale'):
                ev.append((at, 'whoosh', 0.2))
            for kf in e.get('keys', []):
                ev.append((s0 + resolve_at(kf.get('at', 0), sc), 'whoosh', 0.18))
    ev = list(dict.fromkeys((round(a, 2), b, c) for a, b, c in ev))   # same sound at the same instant plays once
    SFX.build(ev, total, f'{work}/sfx.wav')
    spec['_sfx'] = f'{work}/sfx.wav'
    spec.setdefault('sfx_volume', 0.35)
    has_voice = any('_wav' in sc for sc in scenes)
    if has_voice or spec.get('beat'):
        import render as R
        files = [os.path.abspath(tmp)]
        starts = [sc['_start'] for sc in scenes]
        if has_voice:
            R.mix_and_mux(spec, vdir, starts, total, files, work, out_path)
            return
    os.replace(tmp, out_path)


if __name__ == '__main__':
    a = sys.argv[1:]
    pv = a[a.index('--preview') + 1] if '--preview' in a else None
    fa = [float(x) for x in a[a.index('--frames') + 1].split(',')] if '--frames' in a else None
    render(a[0], a[1], a[2], pv, fa)
