"""Wealth Math 'story' style renderer: black & white, pictogram people, a glowing white 'you',
a tilted grid lane, and word-by-word captions synced to the voice.

Usage:
  python3 -I wm/story.py <spec.json> <voice_dir> <out.mp4> [--preview <dir>]

voice_dir holds l0.wav, l1.wav ... one per scene. See STORY_SPEC.md.
"""
import sys, os, re, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render as R  # noqa: E402  (shared audio mixing helpers)

W, H, FPS = 1080, 1920, 30
WHITE, GREY = (245, 245, 245), (120, 120, 124)
INTER = '/usr/share/fonts/opentype/inter/InterDisplay-{}.otf'
SERIF_IT = '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Italic.ttf'
WATERMARK = '@wealthmath.daily'
_fc = {}


def F(size, w='Bold'):
    size = max(int(size), 4)
    k = (size, w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(SERIF_IT if w == 'serif' else INTER.format(w), size)
    return _fc[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def eo(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def eback(t):
    t = clamp(t)
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def prog(t, s, d):
    return clamp((t - s) / d)


def RGBA(c, a):
    return tuple(c) + (int(255 * clamp(a)),)


# ---------------- captions ----------------
CAP_TOP, CAP_MAXW = 330, 920
STY = {'norm': ('Bold', 60), 'big': ('Black', 112), 'ital': ('serif', 80)}


def parse_caption(s):
    words = []
    for tok in re.findall(r'\*\*[^*]+\*\*|\*[^*]+\*|\S+', s):
        if tok.startswith('**'):
            words += [(w, 'big') for w in tok[2:-2].split()]
        elif tok.startswith('*'):
            words += [(w, 'ital') for w in tok[1:-1].split()]
        else:
            words.append((tok, 'norm'))
    # glue trailing punctuation-only tokens
    return words


def paginate(words):
    pages, cur = [], []
    for i, (w, s) in enumerate(words):
        cur.append(i)
        end = w[-1] in '.?!' if w else False
        if (end and len(cur) >= 4) or len(cur) >= 12:
            pages.append(cur)
            cur = []
    if cur:
        pages.append(cur)
    return pages


def layout(words, idxs, top=None):
    """Wrap a page of words into centered lines. Returns {idx: (x, baseline_y, font)}."""
    lines, cur, curw = [], [], 0
    sp = F(60).getlength(' ')
    for i in idxs:
        w, s = words[i]
        f = F(STY[s][1], STY[s][0])
        ww = f.getlength(w.upper() if s == 'big' else w)
        if cur and curw + sp + ww > CAP_MAXW:
            lines.append((cur, curw))
            cur, curw = [], 0
        cur.append((i, f, ww, s))
        curw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append((cur, curw))
    pos, y = {}, (top or CAP_TOP)
    for items, lw in lines:
        asc = max(it[1].getmetrics()[0] for it in items)
        y += asc
        x = (W - lw) / 2
        for i, f, ww, s in items:
            pos[i] = (x, y, f, s)
            x += ww + sp
        y += 22
    return pos


def speech_span(wav_path):
    sr, a = wavfile.read(wav_path)
    a = a.astype(np.float32)
    if a.ndim > 1:
        a = a.mean(axis=1)
    a /= (np.max(np.abs(a)) + 1e-9)
    env = np.convolve(np.abs(a), np.ones(441) / 441, mode='same')
    idx = np.where(env > 0.03)[0]
    if len(idx) == 0:
        return 0.0, len(a) / sr
    return idx[0] / sr, idx[-1] / sr


def word_times(words, start, end):
    wts = []
    for w, _ in words:
        x = len(w) + 1.5
        if w[-1:] in ',;:':
            x += 4
        if w[-1:] in '.?!':
            x += 7
        wts.append(x)
    tot = sum(wts)
    out, acc = [], 0
    for x in wts:
        out.append(start + (end - start) * acc / tot - 0.05)
        acc += x
    return out


def draw_captions_word(d, sc, t):
    words, times = sc['_words'], sc['_times']
    cur = None
    for i, ti in enumerate(times):
        if t >= ti:
            cur = i
    if cur is None:
        return
    nxt = times[cur + 1] if cur + 1 < len(times) else 1e9
    if t > nxt + 0.05 and cur + 1 >= len(times) and t > times[cur] + 1.2:
        return
    w, st = words[cur]
    w = w.upper().strip(',.')
    p = prog(t, times[cur], 0.12)
    size = 150 if len(w) <= 7 else max(90, int(150 * 7 / len(w)))
    f = F(size * (0.9 + 0.1 * eo(p)), 'Black')
    if st in ('big', 'ital'):   # inverted highlight box
        tw = f.getlength(w)
        d.rectangle([W / 2 - tw / 2 - 22, 430 - size * 0.62, W / 2 + tw / 2 + 22, 430 + size * 0.5], fill=RGBA(WHITE, 1))
        d.text((W / 2, 430), w, font=f, fill=(0, 0, 0, 255), anchor='mm')
    else:
        d.text((W / 2, 430), w, font=f, fill=RGBA(WHITE, 1), anchor='mm')


def draw_captions(d, sc, t):
    if sc.get('_mode') == 'word':
        return draw_captions_word(d, sc, t)
    words, pages, times, layouts = sc['_words'], sc['_pages'], sc['_times'], sc['_layouts']
    for pi, idxs in enumerate(pages):
        p_start = times[idxs[0]]
        p_end = times[pages[pi + 1][0]] if pi + 1 < len(pages) else 1e9
        if t < p_start - 0.1 or t > p_end + 0.3:
            continue
        fade_out = 1 - prog(t, p_end, 0.25)
        for i in idxs:
            a = eo(prog(t, times[i], 0.25)) * fade_out
            if a <= 0:
                continue
            x, y, f, s = layouts[pi][i]
            w = words[i][0].upper() if s == 'big' else words[i][0]
            rise = (1 - eo(prog(t, times[i], 0.3))) * 14
            if s == 'big':  # punch-in scale for BIG words
                p = prog(t, times[i], 0.35)
                k = max(eback(p), 0.2)
                fb = F(STY['big'][1] * k, 'Black')
                cx = x + f.getlength(w) / 2
                d.text((cx, y + rise), w, font=fb, fill=RGBA(WHITE, a), anchor='ms')
            else:
                d.text((x, y + rise), w, font=f, fill=RGBA(WHITE, a), anchor='ls')


# ---------------- figures & world ----------------
def _glow(size, peak, color=(255, 255, 255)):
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    a = (np.clip(1 - r, 0, 1) ** 2.4 * peak).astype(np.uint8)
    im = np.zeros((size, size, 4), np.uint8)
    im[..., :3] = color
    im[..., 3] = a
    return Image.fromarray(im, 'RGBA')


GLOW = _glow(420, 85)
ACCENTS = {'white': (245, 245, 245), 'blue': (90, 190, 255), 'gold': (255, 205, 90), 'green': (80, 230, 150)}
_GLOWS = {}


def glow_for(c):
    if c not in _GLOWS:
        _GLOWS[c] = _glow(420, 95, ACCENTS.get(c, WHITE))
    return _GLOWS[c]
VIG = R._vignette()


def person(d, x, y, s=1.0, color=WHITE, a=1.0):
    """Pictogram: head circle + rounded shoulders. (x, y) = feet center."""
    hr = 22 * s
    bw, bh = 74 * s, 60 * s
    d.rounded_rectangle([x - bw / 2, y - bh, x + bw / 2, y + 8 * s], radius=int(26 * s), fill=RGBA(color, a))
    d.ellipse([x - hr, y - bh - 10 * s - 2 * hr, x + hr, y - bh - 10 * s], fill=RGBA(color, a))


class Lane:
    def __init__(self, bx, by, ang_deg, half=210):
        a = math.radians(ang_deg)
        self.B = np.array([bx, by], float)
        self.d = np.array([math.sin(a), -math.cos(a)])   # forward (up the screen)
        self.n = np.array([self.d[1] * -1, self.d[0]])   # across
        self.n = np.array([math.cos(a), math.sin(a)])
        self.half = half

    def pt(self, u, v):
        p = self.B + self.d * v + self.n * u * self.half
        return float(p[0]), float(p[1])

    def draw(self, d, t, a=1.0, scroll=40.0, length=2600, z=None):
        col = RGBA(WHITE, 0.23 * a)
        for u in (-1, 1):
            d.line([z(*self.pt(u, -200)), z(*self.pt(u, length))], fill=col, width=2)
        for u in (-0.5, 0, 0.5):
            d.line([z(*self.pt(u, -200)), z(*self.pt(u, length))], fill=RGBA(WHITE, 0.10 * a), width=1)
        step = 72
        off = (t * scroll) % step
        v = -200 - off
        while v < length:
            d.line([z(*self.pt(-1, v)), z(*self.pt(1, v))], fill=RGBA(WHITE, 0.16 * a), width=2)
            v += step


def moon(d, T):
    cx, cy, r = W / 2, 960, 400
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(58, 58, 62, 255))
    rng = np.random.default_rng(3)
    for k in range(14):
        a, rr = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.02, 1)) * r * 0.82
        cr = rng.uniform(18, 60)
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        d.ellipse([x - cr, y - cr, x + cr, y + cr], outline=(40, 40, 44, 255), width=4)
    d.line([(0, 1380), (W, 1380)], fill=RGBA(WHITE, 0.7), width=3)
    for k in range(9):
        x0, y0, rw = rng.uniform(0, W), rng.uniform(1430, 1800), rng.uniform(120, 260)
        d.ellipse([x0 - rw, y0 - rw * 0.16, x0 + rw, y0 + rw * 0.16], outline=RGBA(WHITE, 0.22), width=2)


def stars(d, T):
    rng = np.random.default_rng(11)
    for k in range(60):
        x, y = rng.uniform(0, W), rng.uniform(250, 1350)
        a = 0.25 + 0.2 * math.sin(T * 2 + k)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=RGBA(WHITE, a))


def spotlight(img, x, floor_y, a=1.0):
    top_w, bot_w = 120, 420
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.polygon([(x - top_w / 2, 0), (x + top_w / 2, 0), (x + bot_w / 2, floor_y), (x - bot_w / 2, floor_y)],
               fill=(255, 255, 255, int(30 * a)))
    ld.ellipse([x - bot_w / 2, floor_y - 30, x + bot_w / 2, floor_y + 30], fill=(255, 255, 255, int(28 * a)))
    img.alpha_composite(layer)


def scene_rng(sc_i):
    return np.random.default_rng(1000 + sc_i)


def draw_world(img, d, sc, t, T):
    v = sc.get('visual', {'kind': 'solo'})
    kind = v.get('kind', 'solo')
    zoom = 1.0 + 0.04 * clamp(t / max(sc['_dur'], 0.1))
    cx, cy = W / 2, 1050

    def z(x, y):
        return cx + (x - cx) * zoom, cy + (y - cy) * zoom

    you_xy = None
    if v.get('stars') or v.get('moon'):
        stars(d, T)
    if v.get('moon'):
        moon(d, T)
    if kind in ('crowd', 'lane'):
        lane = Lane(v.get('lane_x', 250), 2050, v.get('lane_angle', 16))
        lane.draw(d, T, 1.0, scroll=v.get('scroll', 45), z=z)
        rng = scene_rng(sc['_i'])
        n = v.get('count', 9 if kind == 'crowd' else 0)
        you0 = lane.pt(0, 1000)
        pts, tries = [], 0
        while len(pts) < n and tries < 3000:
            tries += 1
            u, vv = rng.uniform(-0.85, 0.85), rng.uniform(700, 1300)
            x, y = lane.pt(u, vv)
            if math.hypot(x - you0[0], y - you0[1]) < 120:
                continue
            if all(math.hypot(x - a, y - b) > 105 for a, b, _, _ in pts):
                pts.append((x, y, u, vv))
        drift = v.get('crowd_drift', 0) * t * 60
        fade = 1 - (prog(t, v.get('crowd_fade_at', 1e9), 1.0) * 0.85)
        ahead = min(v.get('you_ahead', 0) * eo(t / max(sc['_dur'], 0.1)) * 420, 260)
        for x, y, u, vv in sorted(pts, key=lambda p: p[1]):
            x, y = z(*lane.pt(u, vv - drift))
            person(d, x, y, zoom * 1.1, GREY, 0.9 * fade)
        if v.get('you', True):
            you_xy = z(*lane.pt(0, 1000 + ahead))
            if v.get('trail'):
                d.line([z(*lane.pt(0, 1000 + ahead - 600)), you_xy], fill=RGBA(WHITE, 0.7), width=3)
    elif kind == 'fork':
        left = Lane(540, 2050, -14, 150)
        right = Lane(540, 2050, 14, 150)
        left.draw(d, T, 0.8, z=z)
        right.draw(d, T, 0.8, z=z)
        lab = v.get('labels', ['', ''])
        rng = scene_rng(sc['_i'])
        for k in range(v.get('count', 6)):
            u, vv = rng.uniform(-0.6, 0.6), 700 + k * 95
            x, y = z(*left.pt(u, vv))
            person(d, x, y, zoom * 0.85, GREY, 0.85)
        ahead = eo(t / max(sc['_dur'], 0.1)) * 180
        you_xy = z(*right.pt(0, 880 + ahead))
        for (lx, ly), txtl in ((z(*left.pt(0, 1400)), lab[0]), (z(*right.pt(0, 1400)), lab[1])):
            if txtl:
                pill(d, lx, ly, txtl, 1.0)
    elif kind == 'strings':
        labels = v.get('labels', [])
        ats = v.get('ats', [1.0 + 0.8 * k for k in range(len(labels))])
        shown = sum(1 for a in ats if t >= a)
        sink = sum(eo(prog(t, a, 0.5)) for a in ats) * 14
        you_xy = (cx, 1080 + sink)
        xs = np.linspace(190, 890, max(len(labels), 1)) if len(labels) > 1 else [cx]
        for k, (lab, a0) in enumerate(zip(labels, ats)):
            p = eo(prog(t, a0, 0.5))
            if p <= 0:
                continue
            nx, ny = xs[k], 1390 - (1 - p) * 120
            d.line([(you_xy[0], you_xy[1] + 4), (nx, ny - 18)], fill=RGBA(WHITE, 0.55 * p), width=2)
            d.ellipse([nx - 20, ny - 20, nx + 20, ny + 20], outline=RGBA(WHITE, 0.85 * p), width=4)
            d.text((nx, ny + 62), lab.upper(), font=F(34, 'Bold'), fill=RGBA((190, 190, 195), p), anchor='mm')
        _ = shown
    elif kind == 'stage':
        floor = v.get('floor_y', 1400)
        x = 0
        while x < W:
            d.line([(x, floor), (x + 18, floor)], fill=RGBA(WHITE, 0.45), width=3)
            x += 32
        yx = v.get('you_x', W / 2)
        if v.get('you', True) and v.get('spotlight', True):
            spotlight(img, yx, floor)
            d = ImageDraw.Draw(img)
        for g in v.get('groups', []):
            gp = eo(prog(t, g.get('at', 0), 0.5))
            if gp <= 0:
                continue
            n, gx = g.get('n', 3), g['x']
            sp = 120
            x0 = gx - sp * (n - 1) / 2
            if g.get('spotlight'):
                spotlight(img, gx, floor, gp)
                d = ImageDraw.Draw(img)
            lift = 0
            if g.get('platform'):
                lift = 50
                d.rounded_rectangle([x0 - 80, floor - 50, x0 + sp * (n - 1) + 80, floor], radius=8, outline=RGBA(WHITE, 0.8 * gp), width=4)
            col = WHITE if g.get('bright') else GREY
            for k in range(n):
                person(d, x0 + k * sp, floor - lift - 8, 1.2, col, gp * (1 if g.get('bright') else 0.85))
            if g.get('label'):
                pill(d, gx, floor - lift - 270, g['label'], gp)
        you_xy = (yx, floor - 8) if v.get('you', True) else None
        sc['_floor'] = floor
    else:  # solo
        you_xy = (v.get('you_x', cx), 1372 if v.get('moon') else 1110)
        if v.get('rings', not v.get('moon')):
            for k, r in enumerate((150, 230, 320)):
                rr = r * (1 + 0.03 * math.sin(T * 1.3 + k)) * zoom
                d.ellipse([cx - rr, 1060 - rr, cx + rr, 1060 + rr], outline=RGBA(WHITE, 0.10), width=2)
        if v.get('crowd_below'):
            for k in range(6):
                x = 220 + k * 128 + (60 if k >= 3 else 0)
                person(d, x, 1500, 0.7, GREY, 0.5)
    if v.get('moon'):
        pass
    if v.get('rain'):
        rng = np.random.default_rng(7)
        for k in range(70):
            x0 = rng.uniform(0, W)
            sp = rng.uniform(500, 900)
            y0 = (rng.uniform(0, H) + T * sp) % (H + 200) - 100
            d.line([(x0, y0), (x0, y0 + 46)], fill=RGBA(WHITE, 0.09), width=2)
    if you_xy and v.get('you', True):
        s = v.get('you_scale', 1.4 if kind in ('solo', 'strings', 'stage') else 1.2) * zoom
        acc = sc.get('_accent', 'white')
        img.alpha_composite(glow_for(acc), (int(you_xy[0] - 210), int(you_xy[1] - 40 * s - 210)))
        person(d, you_xy[0], you_xy[1], s, ACCENTS.get(acc, WHITE), 1.0)
        if v.get('you_label'):
            d.text((you_xy[0], you_xy[1] + 45), v['you_label'].upper(), font=F(26, 'SemiBold'), fill=RGBA(GREY, 1), anchor='mm')
    return you_xy


def pill(d, x, y, text, a, inverse=False):
    f = F(32, 'Bold')
    s = text.upper()
    w = f.getlength(s) + 44
    d.rounded_rectangle([x - w / 2, y - 27, x + w / 2, y + 27], radius=27,
                        fill=RGBA(WHITE if not inverse else (30, 30, 34), a))
    d.text((x, y + 1), s, font=f, fill=RGBA((10, 10, 10) if not inverse else WHITE, a), anchor='mm')


def sticker_img(text):
    f = F(64, 'Black')
    lines = text.upper().split('\n')
    tw = max(f.getlength(l) for l in lines)
    th = 76 * len(lines)
    im = Image.new('RGBA', (int(tw + 120), int(th + 100)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, tw + 100, th + 80], radius=14, fill=(0, 0, 0, 255), outline=(255, 255, 255, 255), width=6)
    for k, l in enumerate(lines):
        d.text(((tw + 120) / 2, 50 + 76 * k + 38), l, font=f, fill=(255, 255, 255, 255), anchor='mm')
    return im.rotate(6, resample=Image.BICUBIC, expand=True)


import props as PROPS  # noqa: E402

_prop_cache = {}


def _prop_img(name, size):
    k = (name, int(size))
    if k not in _prop_cache:
        pad = int(size * 0.3)
        im = Image.new('RGBA', (int(size) + 2 * pad, int(size) + 2 * pad), (0, 0, 0, 0))
        PROPS.draw(ImageDraw.Draw(im), name, im.width / 2, im.height / 2, size)
        _prop_cache[k] = im
    return _prop_cache[k]


def _comp(img, im, pos):
    if pos[0] >= img.width or pos[1] >= img.height or pos[0] + im.width <= 0 or pos[1] + im.height <= 0:
        return
    if img.mode == 'RGBA':
        img.alpha_composite(im, (max(pos[0], 0), max(pos[1], 0)), (max(-pos[0], 0), max(-pos[1], 0)))
    else:
        img.paste(im, pos, im)


def draw_prop(img, name, x, y, size, t, at, anim='pop', a=1.0, label=None, cross_at=None, glow=False):
    """One topic prop with a meme-style entrance. Returns nothing; composites onto img."""
    if name not in PROPS.ICONS:
        return
    q = prog(t, at, 0.45)
    if q <= 0:
        return
    sc, rot, dx, dy = 1.0, 0.0, 0.0, 0.0
    if anim == 'pop':
        sc = max(0.01, eback(q))
    elif anim == 'drop':
        b = q
        dy = -520 * (1 - b) ** 2 if b < 1 else 0
        if b >= 1:
            k2 = prog(t, at + 0.45, 0.35)
            dy = -40 * math.sin(math.pi * k2) * (1 - k2)
    elif anim == 'slide':
        dx = (1 - eo(q)) * (W * 0.8) * (1 if x > W / 2 else -1)
    elif anim == 'spin':
        sc = max(0.01, eo(q)); rot = (1 - eo(q)) * 360
    if anim == 'shake':
        sc = max(0.01, eback(q))
        rot += 9 * math.sin((t - at) * 34) * math.exp(-max(0, t - at - 0.3) * 2.2)
    if anim == 'float' or anim == 'pop':
        dy += 10 * math.sin((t - at) * 2.4)
    if glow:
        g = glow_for('white')
        _comp(img, g, (int(x + dx - g.width / 2), int(y + dy - g.height / 2)))
    im = _prop_img(name, size)
    if sc != 1.0 or rot:
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        if rot:
            im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 1 or q < 1:
        al = im.getchannel('A').point(lambda v: int(v * clamp(a) * clamp(q * 2.5)))
        im = im.copy(); im.putalpha(al)
    _comp(img, im, (int(x + dx - im.width / 2), int(y + dy - im.height / 2)))
    d = ImageDraw.Draw(img, 'RGBA')
    if label:
        d.text((x + dx, y + dy + size * 0.62), label.upper(), font=F(34, 'Bold'), fill=RGBA(WHITE, clamp(q * 2)), anchor='mm')
    if cross_at is not None:
        c = eo(prog(t, cross_at, 0.3))
        if c > 0:
            r = size * 0.55
            d.line([(x - r, y - r), (x - r + 2 * r * c, y - r + 2 * r * c)], fill=RGBA(WHITE, 1), width=14)
            if c > 0.4:
                c2 = (c - 0.4) / 0.6
                d.line([(x + r, y - r), (x + r - 2 * r * c2, y - r + 2 * r * c2)], fill=RGBA(WHITE, 1), width=14)



def draw_extras(img, d, sc, t, you_xy):
    for e in sc.get('extras', []):
        at = e.get('at', 0)
        p = eo(prog(t, at, 0.4))
        if p <= 0:
            continue
        k = e['type']
        if k == 'prop':
            x, y = e.get('x'), e.get('y')
            if x is None and you_xy:
                x, y = you_xy[0] + e.get('dx', 0), you_xy[1] + e.get('dy', -300)
            draw_prop(img, e['name'], x if x is not None else W / 2, y if y is not None else 1050, e.get('size', 240), t, at,
                      e.get('anim', 'pop'), 1.0, e.get('label'), e.get('cross_at'), e.get('glow', False))
            d = ImageDraw.Draw(img)
            continue
        if k == 'props':
            items = e['items']
            n_ = len(items)
            gap = e.get('gap', min(300, 900 / max(n_, 1)))
            size = e.get('size', min(200, gap * 0.8))
            x0 = W / 2 - gap * (n_ - 1) / 2
            for q_, it in enumerate(items):
                it = it if isinstance(it, dict) else {'name': it}
                draw_prop(img, it['name'], x0 + q_ * gap, e.get('y', 1050), size, t, at + q_ * e.get('stagger', 0.5),
                          it.get('anim', e.get('anim', 'pop')), 1.0, it.get('label'), it.get('cross_at'), it.get('glow', False))
            d = ImageDraw.Draw(img)
            continue
        if k == 'tag':
            x, y = e.get('x'), e.get('y')
            if x is None and you_xy:
                x, y = you_xy[0] + e.get('dx', 0), you_xy[1] + e.get('dy', -190)
            pill(d, x, y, e['text'], p, e.get('dark', False))
        elif k == 'counter':
            x, y = e.get('x', W / 2), e.get('y', 840)
            v0, v1 = e.get('from', e['value']), e['value']
            if isinstance(v1, (int, float)):
                cp = prog(t, at, e.get('count_dur', 1.5))
                cp = cp * cp * (3 - 2 * cp)
                val = v0 + (v1 - v0) * cp
                s = e.get('prefix', '') + (f'{val:,.0f}' if abs(v1) >= 1000 or e.get('comma') else f'{val:.0f}') + e.get('suffix', '')
            else:
                s = str(v1)
            d.text((x, y - 105), ' '.join(e.get('label', '').upper()), font=F(34, 'SemiBold'), fill=RGBA(GREY, p), anchor='mm')
            d.text((x, y), s, font=F(e.get('size', 150), 'Black'), fill=RGBA(WHITE, p), anchor='mm')
        elif k == 'bubble':
            x, y = e.get('x'), e.get('y')
            if x is None and you_xy:
                x, y = you_xy[0] + e.get('dx', 0), you_xy[1] + e.get('dy', -230)
            f = F(32, 'SemiBold')
            tw = f.getlength(e['text']) + 46
            yy = y + (1 - p) * 12
            d.rounded_rectangle([x - tw / 2, yy - 30, x + tw / 2, yy + 30], radius=30, fill=RGBA((15, 15, 18), p), outline=RGBA(WHITE, p), width=3)
            d.polygon([(x - 12, yy + 28), (x + 8, yy + 28), (x - 6, yy + 48)], fill=RGBA(WHITE, p))
            d.text((x, yy + 1), e['text'], font=f, fill=RGBA(WHITE, p), anchor='mm')
        elif k == 'box':
            x, y = e.get('x', W / 2), e.get('y', 900)
            f = F(e.get('size', 56), 'Black')
            lines = e['text'].upper().split('\n')
            tw = max(f.getlength(l) for l in lines) + 70
            th = len(lines) * e.get('size', 56) * 1.15 + 50
            sc2 = 0.85 + 0.15 * eo(p)
            d.rectangle([x - tw / 2 * sc2, y - th / 2 * sc2, x + tw / 2 * sc2, y + th / 2 * sc2], fill=RGBA((0, 0, 0), p), outline=RGBA(WHITE, p), width=5)
            for j, l in enumerate(lines):
                d.text((x, y - th / 2 + 25 + (j + 0.5) * e.get('size', 56) * 1.15), l, font=f, fill=RGBA(WHITE, p), anchor='mm')
        elif k == 'networth':
            x0, x1, yt, yb = 140, 940, e.get('top', 760), e.get('bottom', 1300)
            rate, years = e.get('rate', 0.07), e.get('years', 40)
            lump, monthly = e.get('lump', 0), e.get('monthly', 0)
            r = rate / 12
            fv = lambda yr: lump * (1 + r) ** (yr * 12) + (monthly * ((1 + r) ** (yr * 12) - 1) / r if monthly else 0)
            top = fv(years) * 1.05
            gp2 = prog(t, at, e.get('dur', 4.0))
            gp2 = gp2 * gp2 * (3 - 2 * gp2)
            yr = years * gp2
            d.rectangle([x0, yt, x1, yb], outline=RGBA(WHITE, 0.25 * p), width=2)
            for gy in np.linspace(yt, yb, 5)[1:-1]:
                d.line([(x0, gy), (x1, gy)], fill=RGBA(WHITE, 0.08 * p), width=1)
            n_ = max(int(yr * 6), 1)
            pts = [(x0 + (x1 - x0) * (yr * q / n_) / years, yb - (yb - yt) * fv(yr * q / n_) / top) for q in range(n_ + 1)]
            if len(pts) > 1:
                d.line(pts, fill=RGBA(WHITE, p), width=6, joint='curve')
            ex, ey = pts[-1]
            img.alpha_composite(GLOW.resize((200, 200)), (int(ex - 100), int(ey - 100)))
            d = ImageDraw.Draw(img)
            d.ellipse([ex - 12, ey - 12, ex + 12, ey + 12], fill=RGBA(WHITE, p))
            d.text((x0 + 10, yt - 125), ' '.join(e.get('label', 'Net worth').upper()), font=F(30, 'SemiBold'), fill=RGBA(GREY, p), anchor='ls')
            d.text((x0 + 10, yt - 20), f"${fv(yr):,.0f}", font=F(96, 'Black'), fill=RGBA(WHITE, p), anchor='ls')
            labs = e.get('labels', ['', ''])
            d.text((x0, yb + 40), labs[0].upper(), font=F(28, 'SemiBold'), fill=RGBA(GREY, p), anchor='lm')
            d.text((x1, yb + 40), labs[1].upper(), font=F(28, 'SemiBold'), fill=RGBA(GREY, p), anchor='rm')
        elif k == 'grid':
            gx, gy, gw, gh = e.get('x', 140), e.get('y', 720), e.get('w', 800), e.get('h', 560)
            n = int(e['n'])
            key = ('_gimg', n, gw, gh)
            if '_gimg' not in e:
                cols = max(1, int(math.ceil(math.sqrt(n * gw / gh))))
                rows = int(math.ceil(n / cols))
                cell = min(gw / cols, gh / rows)
                r = max(cell * 0.32, 1.2)
                g = Image.new('RGBA', (gw, gh), (0, 0, 0, 0))
                gd = ImageDraw.Draw(g)
                for q in range(n):
                    cx_, cy_ = (q % cols + 0.5) * cell, (q // cols + 0.5) * cell
                    gd.ellipse([cx_ - r, cy_ - r, cx_ + r, cy_ + r], fill=(235, 235, 235, 255))
                e['_gimg'], e['_grows'], e['_gcell'] = g, rows, cell
            g, rows, cell = e['_gimg'], e['_grows'], e['_gcell']
            fp = eo(prog(t, at, e.get('dur', 1.4)))
            hh = max(int(rows * cell * fp), 1)
            crop = g.crop((0, 0, g.width, min(hh, g.height)))
            img.alpha_composite(crop, (int(gx), int(gy)))
            d = ImageDraw.Draw(img)
            if e.get('label'):
                pill(d, W / 2, gy + rows * cell + 50, e['label'], p)
        elif k == 'cards':
            items = e['items']
            y = e.get('y', 980)
            nI = len(items)
            cw = 300 if nI <= 2 else 250
            gap = 120 if e.get('symbol') else 40
            tot = nI * cw + (nI - 1) * gap
            x0 = W / 2 - tot / 2
            for q, it in enumerate(items):
                pq = eo(prog(t, at + q * e.get('stagger', 0.8), 0.4))
                if pq <= 0:
                    continue
                cx_ = x0 + q * (cw + gap) + cw / 2
                hi = it.get('highlight')
                d.rounded_rectangle([cx_ - cw / 2, y - 170, cx_ + cw / 2, y + 170], radius=18,
                                    fill=RGBA((255, 255, 255) if hi else (18, 18, 20), pq), outline=RGBA(WHITE, pq), width=3)
                fg = (10, 10, 10) if hi else WHITE
                d.text((cx_, y - 105), it.get('label', '').upper(), font=F(28, 'Bold'), fill=RGBA(fg, pq), anchor='mm')
                v = str(it.get('value', ''))
                d.text((cx_, y + 5), v, font=F(min(84, int(84 * 7 / max(len(v), 7))), 'Black'), fill=RGBA(fg, pq), anchor='mm')
                if it.get('sub'):
                    d.text((cx_, y + 100), it['sub'].upper(), font=F(24, 'SemiBold'), fill=RGBA((120, 120, 124) if not hi else (60, 60, 60), pq), anchor='mm')
                if q < nI - 1 and e.get('symbol'):
                    ps = eo(prog(t, at + (q + 1) * e.get('stagger', 0.8) - 0.2, 0.3))
                    d.text((cx_ + cw / 2 + gap / 2, y), e['symbol'], font=F(90, 'Black'), fill=RGBA(WHITE, ps), anchor='mm')
        elif k == 'progress':
            y = e.get('y', 1000)
            x0, x1 = 160, 920
            fp = prog(t, at, e.get('dur', 2.0))
            fp = fp * fp * (3 - 2 * fp)
            val = e.get('from', 0) + (e.get('to', 100) - e.get('from', 0)) * fp
            d.text((W / 2, y - 95), ' '.join(e.get('label', 'Progress').upper()), font=F(30, 'SemiBold'), fill=RGBA(GREY, p), anchor='mm')
            d.text((W / 2, y - 40), f"{val:.0f}%", font=F(70, 'Black'), fill=RGBA(WHITE, p), anchor='mm')
            d.rounded_rectangle([x0, y + 10, x1, y + 50], radius=8, outline=RGBA(WHITE, p), width=3)
            if val > 0.5:
                d.rounded_rectangle([x0 + 6, y + 16, x0 + 6 + (x1 - x0 - 12) * val / 100, y + 44], radius=5, fill=RGBA(WHITE, p))
        elif k == 'timer':
            x, y, r = e.get('x', W / 2), e.get('y', 1000), e.get('r', 150)
            fp = eo(prog(t, at, e.get('dur', 1.5)))
            d.ellipse([x - r, y - r, x + r, y + r], outline=RGBA(WHITE, 0.2 * p), width=10)
            d.arc([x - r, y - r, x + r, y + r], -90, -90 + 360 * fp * e.get('fill', 1.0), fill=RGBA(WHITE, p), width=10)
            d.text((x, y - 10), e.get('text', ''), font=F(96, 'Black'), fill=RGBA(WHITE, p), anchor='mm')
            if e.get('sub'):
                d.text((x, y + 60), e['sub'].upper(), font=F(24, 'SemiBold'), fill=RGBA(GREY, p), anchor='mm')
        elif k == 'scale':
            x, y = e.get('x', W / 2), e.get('y', 1100)
            tilt = e.get('tilt', 0.6) * eo(prog(t, at + 0.4, 1.0))
            arm = 320
            dy = tilt * 90
            d.line([(x, y - 220), (x, y + 150)], fill=RGBA(WHITE, p), width=5)
            d.polygon([(x - 70, y + 150), (x + 70, y + 150), (x, y + 100)], outline=RGBA(WHITE, p), fill=RGBA((0, 0, 0), p))
            lx, ly, rx, ry = x - arm, y - 220 + dy, x + arm, y - 220 - dy
            d.line([(lx, ly), (rx, ry)], fill=RGBA(WHITE, p), width=5)
            for (px, py), lab in (((lx, ly), e.get('left', '')), ((rx, ry), e.get('right', ''))):
                d.line([(px, py), (px - 70, py + 130)], fill=RGBA(WHITE, 0.6 * p), width=2)
                d.line([(px, py), (px + 70, py + 130)], fill=RGBA(WHITE, 0.6 * p), width=2)
                d.arc([px - 90, py + 90, px + 90, py + 170], 0, 180, fill=RGBA(WHITE, p), width=5)
                d.text((px, py + 215), lab.upper(), font=F(30, 'Bold'), fill=RGBA(WHITE, p), anchor='mm')
        elif k == 'stairs':
            nS = e.get('n', 6)
            x0, base, sw, sh = e.get('x', 220), e.get('y', 1400), e.get('step_w', 100), e.get('step_h', 70)
            for q in range(nS):
                pq = eo(prog(t, at + q * e.get('stagger', 0.35), 0.3))
                if pq <= 0:
                    continue
                hgt = sh * (q + 1) * pq
                d.rectangle([x0 + q * sw, base - hgt, x0 + (q + 1) * sw - 8, base], outline=RGBA(WHITE, pq), width=4)
            if e.get('you', True):
                top = sum(1 for q in range(nS) if t >= at + q * e.get('stagger', 0.35) + 0.3)
                if top:
                    fx = x0 + (top - 0.5) * sw - 4
                    fy = base - sh * top
                    img.alpha_composite(GLOW, (int(fx - 210), int(fy - 260)))
                    d = ImageDraw.Draw(img)
                    person(d, fx, fy, 1.1, WHITE, 1.0)
        elif k == 'mark':
            x, y, sz = e.get('x', W / 2), e.get('y', 1000), e.get('size', 90)
            if e.get('kind', 'check') == 'check':
                d.line([(x - sz, y), (x - sz * 0.3, y + sz * 0.7 * p)], fill=RGBA(WHITE, p), width=14)
                if p > 0.5:
                    d.line([(x - sz * 0.3, y + sz * 0.7), (x - sz * 0.3 + sz * 1.4 * (p - 0.5) * 2, y + sz * 0.7 - sz * 1.6 * (p - 0.5) * 2)], fill=RGBA(WHITE, 1), width=14)
            else:
                d.line([(x - sz, y - sz), (x - sz + 2 * sz * p, y - sz + 2 * sz * p)], fill=RGBA(WHITE, 1), width=12)
                if p > 0.4:
                    q2 = (p - 0.4) / 0.6
                    d.line([(x + sz, y - sz), (x + sz - 2 * sz * q2, y - sz + 2 * sz * q2)], fill=RGBA(WHITE, 1), width=12)
        elif k == 'figure':
            x, y = e.get('x', 700), e.get('y', 1400)
            sc_ = e.get('scale', 1.2)
            if e.get('bright'):
                img.alpha_composite(glow_for(e.get('color', 'white')), (int(x - 210), int(y - 40 * sc_ - 210)))
                d = ImageDraw.Draw(img)
            col = ACCENTS.get(e.get('color', 'white'), WHITE) if e.get('bright') else GREY
            person(d, x, y + (1 - p) * 30, sc_, col, p * (1 if e.get('bright') else 0.8))
            if e.get('label'):
                d.text((x, y + 45), e['label'].upper(), font=F(26, 'SemiBold'), fill=RGBA(GREY, p), anchor='mm')
            if e.get('ghost'):
                person(d, x, y, sc_, WHITE, 0.25 * p)
        elif k == 'building':
            x, base = e.get('x', W / 2), e.get('y', 1400)
            nF = e.get('floors', 6)
            fw, fh = e.get('w', 340), e.get('floor_h', 70)
            built = 0
            for q in range(nF):
                pq = eo(prog(t, at + q * e.get('stagger', 0.4), 0.3))
                if pq <= 0:
                    break
                built = q + 1
                y1 = base - q * fh
                d.rectangle([x - fw / 2, y1 - fh * pq, x + fw / 2, y1], outline=RGBA(WHITE, pq), width=3)
                d.text((x - fw / 2 + 16, y1 - fh / 2), str(q + 1), font=F(20, 'SemiBold'), fill=RGBA(GREY, pq), anchor='lm')
            if built and e.get('sign'):
                top = base - built * fh
                f = F(34, 'Black')
                sw_ = f.getlength(e['sign'].upper()) + 40
                d.rectangle([x - sw_ / 2, top - 70, x + sw_ / 2, top - 20], outline=RGBA(WHITE, 1), width=4)
                d.text((x, top - 45), e['sign'].upper(), font=f, fill=RGBA(WHITE, 1), anchor='mm')
            if built and e.get('you', True):
                top = base - built * fh
                fx_, fy_ = (x - fw / 2 - 90, base) if e.get('sign') else (x, top)
                img.alpha_composite(glow_for(sc.get('_accent', 'white')), (int(fx_ - 210), int(fy_ - 260)))
                d = ImageDraw.Draw(img)
                person(d, fx_, fy_, 1.1, ACCENTS.get(sc.get('_accent', 'white'), WHITE), 1)
        elif k == 'network':
            cx_, cy_ = e.get('x', W / 2), e.get('y', 1050)
            nN = e.get('n', 24)
            rr = e.get('r', 360)
            for q in range(nN):
                pq = eo(prog(t, at + q * e.get('stagger', 0.06), 0.35))
                if pq <= 0:
                    continue
                ang = 2 * math.pi * q / nN + 0.3
                ex_, ey_ = cx_ + rr * math.cos(ang) * pq, cy_ + rr * 0.8 * math.sin(ang) * pq
                d.line([(cx_, cy_), (ex_, ey_)], fill=RGBA(WHITE, 0.35 * pq), width=2)
                d.rectangle([ex_ - 12, ey_ - 12, ex_ + 12, ey_ + 12], outline=RGBA(WHITE, pq), width=2)
                if e.get('node_label'):
                    d.text((ex_, ey_ + 1), e['node_label'], font=F(16, 'Bold'), fill=RGBA(WHITE, pq), anchor='mm')
            img.alpha_composite(GLOW.resize((260, 260)), (int(cx_ - 130), int(cy_ - 130)))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([cx_ - 50, cy_ - 50, cx_ + 50, cy_ + 50], radius=10, fill=RGBA((20, 20, 22), p), outline=RGBA(WHITE, p), width=4)
            d.text((cx_, cy_), e.get('center', '$'), font=F(48, 'Black'), fill=RGBA(WHITE, p), anchor='mm')
        elif k == 'calendar':
            nD = e.get('days', 30)
            cols = 7
            cell = 100
            gx0 = W / 2 - cols * cell / 2
            gy0 = e.get('y', 820)
            checked = e.get('checked', nD)
            if e.get('label'):
                d.text((W / 2, gy0 - 40), ' '.join(e['label'].upper()), font=F(28, 'SemiBold'), fill=RGBA(GREY, p), anchor='mm')
            for q in range(nD):
                cx0, cy0 = gx0 + (q % cols) * cell, gy0 + (q // cols) * cell
                d.rectangle([cx0 + 6, cy0 + 6, cx0 + cell - 6, cy0 + cell - 6], outline=RGBA(WHITE, 0.35 * p), width=2)
                d.text((cx0 + 16, cy0 + 18), str(q + 1), font=F(18, 'SemiBold'), fill=RGBA(GREY, p), anchor='lm')
                if q < checked:
                    pq = eo(prog(t, at + q * e.get('stagger', 0.08), 0.2))
                    if pq > 0:
                        m_ = cx0 + cell / 2
                        d.line([(m_ - 22, cy0 + 55), (m_ - 6, cy0 + 70 * min(pq * 1.4, 1) + 0)], fill=RGBA(WHITE, pq), width=6)
                        d.line([(m_ - 6, cy0 + 70), (m_ + 24, cy0 + 36)], fill=RGBA(WHITE, pq), width=6)
        elif k == 'curve':
            x0, x1, yb = 120, 960, e.get('y', 1300)
            hgt = e.get('h', 420)
            kind_ = e.get('kind', 'bell')
            fp = eo(prog(t, at, e.get('dur', 1.5)))
            pts = []
            N = 80
            for q in range(int(N * fp) + 1):
                u = q / N
                if kind_ == 'bell':
                    yv = math.exp(-((u - 0.5) ** 2) / 0.02)
                else:
                    yv = (math.exp(3.2 * u) - 1) / (math.exp(3.2) - 1)
                pts.append((x0 + (x1 - x0) * u, yb - hgt * yv))
            d.line([(x0, yb), (x1, yb)], fill=RGBA(WHITE, 0.4 * p), width=2)
            if len(pts) > 1:
                d.line(pts, fill=RGBA(WHITE, p), width=5, joint='curve')
            labs = e.get('labels', [])
            for q, lab in enumerate(labs):
                d.text((x0 + (x1 - x0) * (q + 0.5) / len(labs), yb + 40), lab.upper(), font=F(24, 'SemiBold'), fill=RGBA(GREY, p), anchor='mm')
            if e.get('marker') is not None and fp >= 1:
                u = e['marker']
                yv = math.exp(-((u - 0.5) ** 2) / 0.02) if kind_ == 'bell' else (math.exp(3.2 * u) - 1) / (math.exp(3.2) - 1)
                mx, my = x0 + (x1 - x0) * u, yb - hgt * yv
                person(d, mx, my - 4, 0.8, ACCENTS.get(sc.get('_accent', 'white'), WHITE), 1)
        elif k == 'sticker':
            pp = prog(t, at, 0.35)
            if pp <= 0:
                continue
            if '_img' not in e:
                e['_img'] = sticker_img(e['text'])
            im = e['_img']
            sc_ = max(eback(pp), 0.05) * e.get('scale', 1.0)
            im2 = im.resize((max(int(im.width * sc_), 1), max(int(im.height * sc_), 1)), Image.BICUBIC)
            if pp < 1:
                a = np.array(im2)
                a[..., 3] = (a[..., 3] * eo(pp * 2)).astype(np.uint8)
                im2 = Image.fromarray(a)
            y = e.get('y', 1000)
            img.alpha_composite(im2, (int(W / 2 - im2.width / 2), int(y - im2.height / 2)))


def money_particles(d, T, n=16):
    rng = np.random.default_rng(21)
    for k in range(n):
        x0, sp, ph = rng.uniform(60, W - 60), rng.uniform(60, 140), rng.uniform(0, 6.28)
        y = (rng.uniform(0, H) - T * sp) % (H + 200) + 450 - 200
        if y < 620:
            continue
        x = x0 + 30 * math.sin(T * 1.2 + ph)
        ang = math.sin(T * 1.5 + ph) * 0.6
        w_, h_ = 46, 24
        c, s_ = math.cos(ang), math.sin(ang)
        pts = [(x + c * dx - s_ * dy, y + s_ * dx + c * dy) for dx, dy in ((-w_, -h_), (w_, -h_), (w_, h_), (-w_, h_))]
        d.polygon(pts, outline=RGBA(WHITE, 0.35), fill=RGBA((10, 10, 10), 0.6))
        d.text((x, y), '$', font=F(24, 'Black'), fill=RGBA(WHITE, 0.45), anchor='mm')


def frame(sc, t, T):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    if sc.get('visual', {}).get('money'):
        money_particles(d, T)
    you = draw_world(img, d, sc, t, T)
    d = ImageDraw.Draw(img)
    draw_extras(img, d, sc, t, you)
    d = ImageDraw.Draw(img)
    if sc.get('title'):
        pt = eo(prog(t, 0.1, 0.4))
        f = F(28, 'Bold')
        s_ = ' '.join(sc['title'].upper())
        tw = f.getlength(s_) + 60
        d.rounded_rectangle([W / 2 - tw / 2, 670, W / 2 + tw / 2, 722], radius=26, outline=RGBA(WHITE, 0.8 * pt), fill=RGBA((0, 0, 0), 0.8 * pt), width=2)
        d.text((W / 2, 697), s_, font=f, fill=RGBA(WHITE, pt), anchor='mm')
    draw_captions(d, sc, t)
    d.text((W / 2, 205), WATERMARK, font=F(30, 'Medium'), fill=RGBA(WHITE, 0.22), anchor='mm')
    img.alpha_composite(VIG)
    out = img.convert('RGB')
    if t < 0.24 and sc['_i'] > 0:   # quick push-in transition from the previous scene
        q = eo(t / 0.24)
        z = 1.07 - 0.07 * q
        cw, ch = int(W / z), int(H / z)
        out = out.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
        out = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), out, 0.35 + 0.65 * q)
    if sc.get('_theme') == 'light':
        from PIL import ImageOps
        out = ImageOps.invert(out)
    return out


SWEARS = [(r'fuck', 'f*ck'), (r'shit', 'sh*t'), (r'bitch', 'b*tch'), (r'asshole', 'a**hole')]


def censor(txt):
    for pat, rep in SWEARS:
        txt = re.sub(pat, lambda m: rep.upper() if m.group(0).isupper() else (rep.capitalize() if m.group(0)[0].isupper() else rep), txt, flags=re.I)
    return txt


EMOJI = re.compile('[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F]')


def _clean(o):
    if isinstance(o, str):
        return censor(EMOJI.sub('', o).strip())
    if isinstance(o, list):
        return [_clean(x) for x in o]
    if isinstance(o, dict):
        return {k: (_clean(v) if k not in ('line',) else v) for k, v in o.items()}
    return o


def prepare(spec, vdir):
    spec['scenes'] = [_clean(sc) for sc in spec['scenes']]
    scenes = spec['scenes']
    for i, sc in enumerate(scenes):
        wav = f'{vdir}/l{i}.wav'
        sc['_i'] = i
        sc['_mode'] = sc.get('caption_mode', spec.get('caption_mode', 'lines'))
        sc['_theme'] = spec.get('theme', 'dark')
        sc['_accent'] = spec.get('accent', 'white')
        sc['_dur'] = round(max(R.dur(wav) + 0.6, 2.8) * FPS) / FPS
        s0, s1 = speech_span(wav)
        words = parse_caption(censor(sc.get('caption', sc['line'])))
        sc['_words'] = words
        sc['_pages'] = paginate(words)
        sc['_times'] = word_times(words, 0.15 + s0, 0.15 + s1)
        top = 1560 if sc.get('caption_pos', spec.get('caption_pos')) == 'bottom' else None
        sc['_layouts'] = [layout(words, p, top) for p in sc['_pages']]
    return scenes


def sfx_events(scenes, starts):
    ev = []
    for i, sc in enumerate(scenes):
        s0 = starts[i]
        if i > 0:
            ev.append((s0 - 0.12, 'whoosh', 0.55))
        for wi, (w, st) in enumerate(sc['_words']):
            if st == 'big' and (wi == 0 or sc['_words'][wi - 1][1] != 'big'):
                ev.append((s0 + sc['_times'][wi], 'boom', 0.7))
            elif sc['_mode'] == 'word' and wi % 3 == 0:
                ev.append((s0 + sc['_times'][wi], 'tick', 0.25))
        if '$' in sc.get('caption', sc['line']):
            pass
        for a_, kind_ in sc.get('sfx', []):
            ev.append((s0 + a_, kind_, 0.6))
        v = sc.get('visual', {})
        for a in v.get('ats', []):
            ev.append((s0 + a, 'pop', 0.5))
        for g in v.get('groups', []):
            ev.append((s0 + g.get('at', 0), 'pop', 0.45))
        for e in sc.get('extras', []):
            at = s0 + e.get('at', 0)
            k = e['type']
            if e.get('sfx'):
                ev.append((at, e['sfx'], 0.6))
                continue
            if k == 'prop':
                ev.append((at, 'vzyee', 0.55))
                if e.get('cross_at') is not None:
                    ev.append((s0 + e['cross_at'], 'record', 0.55))
                continue
            if k == 'props':
                for q in range(len(e['items'])):
                    it = e['items'][q]
                    ev.append((at + q * e.get('stagger', 0.5), 'vzyee' if q == 0 else 'swish', 0.5))
                    if isinstance(it, dict) and it.get('cross_at') is not None:
                        ev.append((s0 + it['cross_at'], 'record', 0.5))
                continue
            txt_ = str(e.get('text', '')) + str(e.get('value', '')) + str(e.get('prefix', ''))
            if k in ('tag', 'bubble', 'box', 'pill'):
                ev.append((at, 'ching' if '$' in txt_ else 'pop', 0.5))
            elif k == 'sticker':
                ev.append((at, 'boom', 0.6))
            elif k == 'counter':
                cd = e.get('count_dur', 1.5)
                q = 0.0
                while q < cd:
                    ev.append((at + q, 'tick', 0.22))
                    q += 0.09
                if e.get('prefix') == '$':
                    ev.append((at + cd, 'ching', 0.5))
            elif k == 'networth':
                ev.append((at, 'riser', 0.45))
                ev.append((at + e.get('dur', 4.0), 'ching', 0.6))
            elif k in ('grid', 'progress', 'timer'):
                ev.append((at, 'riser', 0.3))
                ev.append((at + e.get('dur', 1.5), 'ding' if k != 'grid' else 'pop', 0.45))
            elif k == 'cards':
                for q in range(len(e['items'])):
                    ev.append((at + q * e.get('stagger', 0.8), 'ching' if '$' in str(e['items'][q].get('value', '')) else 'pop', 0.5))
            elif k == 'stairs':
                for q in range(e.get('n', 6)):
                    ev.append((at + q * e.get('stagger', 0.35), 'pop', 0.35))
            elif k == 'mark':
                ev.append((at, 'ding' if e.get('kind', 'check') == 'check' else 'record', 0.5))
            elif k == 'scale':
                ev.append((at + 0.4, 'whoosh', 0.35))
            elif k == 'figure':
                ev.append((at, 'pop', 0.4))
            elif k == 'building':
                for q in range(e.get('floors', 6)):
                    ev.append((at + q * e.get('stagger', 0.4), 'pop', 0.35))
            elif k == 'network':
                ev.append((at, 'riser', 0.35))
                ev.append((at + e.get('n', 24) * e.get('stagger', 0.06), 'ching', 0.5))
            elif k == 'calendar':
                for q in range(min(e.get('checked', e.get('days', 30)), 40)):
                    ev.append((at + q * e.get('stagger', 0.08), 'tick', 0.3))
            elif k == 'curve':
                ev.append((at, 'riser', 0.3))
    return ev


def render(spec_path, vdir, out_path, preview_dir=None):
    spec = json.load(open(spec_path))
    scenes = prepare(spec, vdir)
    durs = [sc['_dur'] for sc in scenes]
    starts = [sum(durs[:i]) for i in range(len(scenes))]
    total = sum(durs)
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        thumbs = []
        for i, sc in enumerate(scenes):
            for frac in (0.45, 0.95):
                t = durs[i] * frac
                thumbs.append(frame(sc, t, starts[i] + t).resize((270, 480)))
        cols = 6
        m = Image.new('RGB', (280 * cols, 490 * ((len(thumbs) + cols - 1) // cols)), (60, 60, 60))
        for i, im in enumerate(thumbs):
            m.paste(im, ((i % cols) * 280, (i // cols) * 490))
        m.save(f'{preview_dir}/montage.png')
        print('preview', round(total, 1))
        return
    work = out_path + '.work'
    os.makedirs(work, exist_ok=True)
    files = []
    for i, sc in enumerate(scenes):
        tmp, fin = f'{work}/tmp_s{i}.mp4', f'{work}/s{i}.mp4'
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                              '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast',
                              '-crf', '20', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for k in range(int(round(durs[i] * FPS))):
            p.stdin.write(frame(sc, k / FPS, starts[i] + k / FPS).tobytes())
        p.stdin.close()
        if p.wait() != 0:
            sys.exit(f'scene {i} failed')
        os.rename(tmp, fin)
        files.append(os.path.abspath(fin))
    import sfx as SFX
    SFX.build(sfx_events(scenes, starts), total, f'{work}/sfx.wav')
    spec['_sfx'] = f'{work}/sfx.wav'
    R.mix_and_mux(spec, vdir, starts, total, files, work, out_path)


if __name__ == '__main__':
    a = sys.argv[1:]
    pv = a[a.index('--preview') + 1] if '--preview' in a else None
    render(a[0], a[1], a[2], pv)
