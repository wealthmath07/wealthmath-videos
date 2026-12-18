"""TEXTLOOP: short, faceless, music-only text videos that loop (12/14, from vidIQ research).

Models (structure only, all our own words/music):
- "lines": @midnight_memo_ (1M views, 7.5 s): pitch-black screen, 4-6 stacked lines, all dim gray from frame 0, each
  lights up white on the beat, the last one on the drop.
- "fact": @moneywithkatana / @oscardonproperty / @kaylainvests5 (113K-437K on tiny accounts, 5-6 s): ONE money
  statement on screen for the whole video; it takes longer to read than the video lasts, so people rewatch.

usage: python3 -I wm/textloop.py <spec.json> <out.mp4> [--preview <png>]
spec: {"style": "lines"|"fact", "lines": [...] | "text": "...", "green": [line indexes] (lines style),
       "beat": "larp_phonk", "seed": 1, "dur": 6.0 (fact), "note": "small disclaimer", "caption": "..."}
`**word**` inside a line/text = brand green.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
W, H, FPS = 1080, 1920, 30
WHITE, DIM, GREEN = (245, 245, 245), (58, 58, 58), (61, 220, 132)
F_SEMI = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
F_MED = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
F_REG = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
F_BOLD = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
F_NATIVE = '/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'   # closest to TikTok's own in-app text
BEAT = {'larp_phonk': 60 / 70 / 2, 'larp_dark': 60 / 70 / 2, 'hype': 60 / 150, 'lux_trap': 60 / 140}


def tokens(s):
    """'a **b c** d' -> [(word, green?)]"""
    out, g = [], False
    for part in re.split(r'(\*\*)', s):
        if part == '**':
            g = not g
            continue
        out += [(w, g) for w in part.split()]
    return out


def wrap(toks, f, maxw, d):
    rows, cur = [], []
    for w, g in toks:
        test = ' '.join(x for x, _ in cur + [(w, g)])
        if cur and d.textlength(test, font=f) > maxw:
            rows.append(cur)
            cur = []
        cur.append((w, g))
    if cur:
        rows.append(cur)
    return rows


def draw_rows(d, rows, f, y, color, green_on=True, lh=1.22, stroke=0):
    for r in rows:
        line = ' '.join(w for w, _ in r)
        x = (W - d.textlength(line, font=f)) / 2
        for w, g in r:
            kw = {'stroke_width': stroke, 'stroke_fill': (0, 0, 0)} if stroke and not isinstance(color, int) else {}
            d.text((x, y), w, font=f, fill=GREEN if (g and green_on and not isinstance(color, int)) else color, **kw)
            x += d.textlength(w + ' ', font=f)
        y += f.size * lh
    return y


def chrome(d, spec, show_cta=True):
    # 12/18 follow fix: ~1,800 views on 12/16-17 hits, 0 follows. `tag` = series pill at the top ("RICH HABITS #1"),
    # `cta` = one native-font line above the watermark ("part 2 tomorrow. follow so you don't miss it.").
    if spec.get('tag'):
        fp = ImageFont.truetype(F_BOLD, 38)
        tw = d.textlength(spec['tag'], font=fp)
        x0, y0 = (W - tw) / 2 - 28, spec.get('tag_y', 200)
        d.rounded_rectangle([x0, y0, x0 + tw + 56, y0 + 70], radius=35, fill=GREEN)
        d.text((x0 + 28, y0 + 12), spec['tag'], font=fp, fill=(0, 0, 0))
    if spec.get('cta') and show_cta:
        fc = ImageFont.truetype(F_NATIVE, 44)
        for k, row in enumerate(spec['cta'].split('\n')):
            d.text(((W - d.textlength(row, font=fc)) / 2, H - 470 + k * 58), row, font=fc, fill=WHITE,
                   stroke_width=3, stroke_fill=(0, 0, 0))
    fw = ImageFont.truetype(F_REG, 30)
    t = '@wealthmath.daily'
    d.text(((W - d.textlength(t, font=fw)) / 2, H - 260), t, font=fw, fill=(90, 90, 90))
    if spec.get('note'):
        fn = ImageFont.truetype(F_REG, 28)
        d.text(((W - d.textlength(spec['note'], font=fn)) / 2, H - 310), spec['note'], font=fn, fill=(110, 110, 110))


def timeline(spec):
    if spec['style'] == 'lines':
        step = BEAT.get(spec.get('beat', 'larp_phonk'), 0.43) * spec.get('beats_per_line', 4)
        n = len(spec['lines'])
        on = [round(i * step, 3) for i in range(n)]
        total = on[-1] + spec.get('tail', 1.6)
        return on, total
    if spec['style'] == 'race':
        return [0.0], spec.get('dur', 12.0)
    return [0.0], spec.get('dur', 7.0 if spec['style'] == 'list' else 6.0)


def frame_lines(spec, t, on):
    im = fact_bg(spec, t, spec.get('_total', 8.0)) if spec.get('bg') else Image.new('RGB', (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    native = spec.get('font') == 'native'
    f = ImageFont.truetype(F_NATIVE if native else F_SEMI, spec.get('size', 58 if native else 72))
    stroke = spec.get('stroke', 3 if native else 0)
    blocks = [wrap(tokens(s), f, W - 200, d) for s in spec['lines']]
    gap = f.size * 0.75
    tot = sum(len(b) * f.size * 1.22 for b in blocks) + gap * (len(blocks) - 1)
    y = spec['text_y'] if 'text_y' in spec else ((H * 0.40 - tot / 2) if spec.get('bg') in ('skyline', 'photo', 'clip') else (H - tot) / 2 - 60)
    if spec.get('bg') and spec.get('filter', True):   # soft shadow behind the text block for contrast on busy backgrounds
        sh = Image.new('L', (W, H), 0)
        ImageDraw.Draw(sh).rectangle([60, y - 40, W - 60, y + tot + 40], fill=120)
        im = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), im, sh.filter(ImageFilter.GaussianBlur(60)))
        d = ImageDraw.Draw(im)
    for i, b in enumerate(blocks):
        lit = t >= on[i]
        if lit or spec.get('show_upcoming'):   # Alfonso 12/14: hidden until its turn = suspense
            draw_rows(d, b, f, y, WHITE if lit else DIM, green_on=lit, stroke=stroke)
        y += len(b) * f.size * 1.22 + gap
    chrome(d, spec, show_cta=t >= on[-1])
    return im


def frame_fact(spec, t, total, bg):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    native = spec.get('font') == 'native'
    f = ImageFont.truetype(F_NATIVE if native else F_SEMI, spec.get('size', 62 if native else 64))
    stroke = spec.get('stroke', 3 if native else 0)
    rows = wrap(tokens(spec['text']), f, W - 180, d)
    tot = len(rows) * f.size * 1.25
    y = spec['text_y'] if 'text_y' in spec else (H * 0.33 - tot / 2 if spec.get('bg') == 'skyline' else (H - tot) / 2 - 80)
    # soft shadow for depth
    sh = Image.new('L', (W, H), 0)
    ds = ImageDraw.Draw(sh)
    draw_rows(ds, rows, f, y + 4, 255, green_on=False, lh=1.25)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    draw_rows(d, rows, f, y, WHITE, lh=1.25, stroke=stroke)
    chrome(d, spec)
    return im


def frame_list(spec, t, total, bg):
    """Static list (@clearthinkingclub 4.3M, @the.one.income.met 496K): big title + numbered rows, all on screen at 0 s."""
    im = bg.copy()
    d = ImageDraw.Draw(im)
    ft = ImageFont.truetype(F_BOLD, spec.get('title_size', 76))
    fr = ImageFont.truetype(F_SEMI, spec.get('size', 50))
    rows_t = wrap(tokens(spec['title']), ft, W - 160, d)
    items = spec['items']
    lh = fr.size * 1.55
    tot = len(rows_t) * ft.size * 1.15 + 50 + len(items) * lh
    y = (H - tot) / 2 - 90
    y = draw_rows(d, rows_t, ft, y, WHITE, lh=1.15) + 50
    left = spec.get('left', 120)
    for i, it in enumerate(items):
        num = f"{i + 1}." if spec.get('numbered', True) else ''
        if num:
            d.text((left, y), num, font=fr, fill=(150, 150, 150))
        x = left + (d.textlength('10. ', font=fr) if num else 0)
        for w, g in tokens(it):
            d.text((x, y), w, font=fr, fill=GREEN if g else WHITE)
            x += d.textlength(w + ' ', font=fr)
        y += lh
    chrome(d, spec)
    return im


def stick(d, cx, cy, h, color, glow_img=None):
    """Simple white glowing stick figure (our old STUDIO look) standing at (cx, cy=feet)."""
    r = h * 0.13
    w = max(4, int(h * 0.045))
    hy = cy - h + r
    d.ellipse([cx - r, hy - r, cx + r, hy + r], fill=color)
    d.line([cx, hy + r, cx, cy - h * 0.38], fill=color, width=w)
    d.line([cx, cy - h * 0.38, cx - h * 0.16, cy], fill=color, width=w)
    d.line([cx, cy - h * 0.38, cx + h * 0.16, cy], fill=color, width=w)
    d.line([cx - h * 0.2, cy - h * 0.55, cx, hy + r * 1.6], fill=color, width=w)
    d.line([cx + h * 0.2, cy - h * 0.55, cx, hy + r * 1.6], fill=color, width=w)


def money(v):
    return f"${v:,.0f}"


def frame_race(spec, t, total):
    """Same money, different choices (@smarterchoicevs 2M, @mindsettherapy36 460K): lanes with a stick figure, a label,
    a growing bar and a counter that ticks up along TRUE computed values; the winner turns green at the end."""
    im = Image.new('RGB', (W, H), (0, 0, 0))
    glow = Image.new('L', (W, H), 0)
    dg = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(im)
    steps = spec['steps']
    lanes = spec['lanes']
    run = total - spec.get('hold', 2.2)
    u = min(1.0, max(0.0, (t - 0.4) / max(run - 0.4, 0.1)))
    pos = u * (len(steps) - 1)
    k = int(min(pos, len(steps) - 2))
    fr = pos - k
    ft = ImageFont.truetype(F_BOLD, spec.get('title_size', 70))
    rows_t = wrap(tokens(spec['title']), ft, W - 140, d)
    y = 190
    y = draw_rows(d, rows_t, ft, y, WHITE, lh=1.12)
    fs = ImageFont.truetype(F_SEMI, 48)
    st = steps[min(int(pos), len(steps) - 1)]
    d.text(((W - d.textlength(st, font=fs)) / 2, y + 20), st, font=fs, fill=(150, 150, 150))
    n = len(lanes)
    vmax = max(max(l['values']) for l in lanes)
    finals = [l['values'][-1] for l in lanes]
    win = finals.index(max(finals))
    done = u >= 1.0
    lane_w = (W - 120) / n
    base_y = H - 660
    bar_h_max = 560
    if spec.get('punch'):   # keep the winner's figure below the punch line (2-line titles pushed it into the text)
        fp0 = ImageFont.truetype(F_BOLD, 54)
        p_bottom = y + 110 + len(wrap(tokens(spec['punch']), fp0, W - 160, d)) * 54 * 1.15 + 30
        bar_h_max = min(bar_h_max, base_y - 12 - 190 - p_bottom)
    fl = ImageFont.truetype(F_SEMI, 34 if n > 2 else 40)
    fn = ImageFont.truetype(F_BOLD, 58 if n > 2 else 66)
    for i, l in enumerate(lanes):
        cx = 60 + lane_w * (i + 0.5)
        v = l['values'][k] + (l['values'][k + 1] - l['values'][k]) * fr if not done else l['values'][-1]
        bh = bar_h_max * v / vmax
        col = GREEN if (done and i == win) else (235, 235, 235)
        bw = lane_w * 0.42
        d.rounded_rectangle([cx - bw / 2, base_y - bh, cx + bw / 2, base_y], radius=14,
                            fill=(28, 90, 60) if (done and i == win) else (55, 55, 55))
        stick(d, cx, base_y - bh - 12, 190, col)
        stick(dg, cx, base_y - bh - 12, 190, 255)
        txt = money(v)
        d.text((cx - d.textlength(txt, font=fn) / 2, base_y + 30), txt, font=fn, fill=col)
        for j, row in enumerate(wrap(tokens(l['label']), fl, lane_w - 20, d)):
            line = ' '.join(w for w, _ in row)
            d.text((cx - d.textlength(line, font=fl) / 2, base_y + 120 + j * fl.size * 1.2), line, font=fl, fill=(170, 170, 170))
    d.line([60, base_y, W - 60, base_y], fill=(80, 80, 80), width=3)
    if done and spec.get('punch'):
        fp = ImageFont.truetype(F_BOLD, 54)
        rows = wrap(tokens(spec['punch']), fp, W - 160, d)
        draw_rows(d, rows, fp, y + 110, WHITE, lh=1.15)
    g = glow.filter(ImageFilter.GaussianBlur(14))
    im = Image.composite(Image.new('RGB', (W, H), (90, 90, 90)), im, g.point(lambda x: x // 3)).copy()
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lanes):   # redraw crisp figures over the glow
        cx = 60 + lane_w * (i + 0.5)
        v = l['values'][k] + (l['values'][k + 1] - l['values'][k]) * fr if not done else l['values'][-1]
        stick(d, cx, base_y - bar_h_max * v / vmax - 12, 190, GREEN if (done and i == win) else (240, 240, 240))
    chrome(d, spec)
    return im


_SKY = {}


def skyline_bg(spec, t, total):
    """Original night-city backdrop (the 'city at night' look of the get-rich motivation outliers), drawn procedurally:
    deep blue sky, two parallax rows of towers with lit windows, slow drift, soft street glow, film grain."""
    seed = spec.get('seed', 0)
    if seed not in _SKY:
        rng = np.random.default_rng(seed)
        layers = []
        for depth, (hmin, hmax, col, wcol) in enumerate([(560, 980, (16, 20, 34), (110, 105, 85)),
                                                          (360, 720, (5, 7, 12), (255, 210, 130))]):
            Wl = W * 2
            im = Image.new('RGBA', (Wl, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            x = 0
            while x < Wl:
                bw = int(rng.integers(90, 220))
                bh = int(rng.integers(hmin, hmax))
                top = H - bh
                d.rectangle([x, top, x + bw, H], fill=col + (255,))
                if rng.random() < 0.3:   # antenna
                    d.rectangle([x + bw // 2 - 3, top - 60, x + bw // 2 + 3, top], fill=col + (255,))
                lit_p = rng.uniform(0.08, 0.35)
                for wy in range(top + 20, H - 30, 24):
                    for wx in range(x + 10, x + bw - 12, 18):
                        if rng.random() < lit_p:
                            a = int(rng.integers(70, 230))
                            d.rectangle([wx, wy, wx + 7, wy + 11], fill=wcol + (a,))
                x += bw + int(rng.integers(0, 14))
            layers.append(im)
        yy = np.linspace(0, 1, H)[:, None]
        sky = np.zeros((H, W, 3))
        sky[..., 0] = 4 + 16 * yy
        sky[..., 1] = 6 + 22 * yy
        sky[..., 2] = 18 + 40 * yy
        skyim = Image.fromarray(sky.astype(np.uint8))
        ds = ImageDraw.Draw(skyim)
        for _ in range(140):
            sx, sy = int(rng.integers(0, W)), int(rng.integers(0, H // 2))
            ds.point((sx, sy), fill=(200, 200, 220))
        glow = Image.new('L', (W, H), 0)
        ImageDraw.Draw(glow).ellipse([-200, H - 380, W + 200, H + 300], fill=120)
        _SKY[seed] = (skyim, layers, glow.filter(ImageFilter.GaussianBlur(120)))
    skyim, layers, glow = _SKY[seed]
    im = skyim.copy()
    for depth, ly in enumerate(layers):
        off = int((t / max(total, 1)) * (25 + 45 * depth))
        im.paste(ly.crop((off, 0, off + W, H)), (0, 0), ly.crop((off, 0, off + W, H)))
    im = Image.composite(Image.new('RGB', (W, H), (60, 52, 40)), im, glow.point(lambda v: v // 2))
    shade = Image.new('L', (W, H), 0)   # darken the middle so white text reads
    ImageDraw.Draw(shade).rectangle([0, int(H * 0.28), W, int(H * 0.68)], fill=110)
    im = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), im, shade.filter(ImageFilter.GaussianBlur(90)))
    return im


class ClipBG:
    """Alfonso's own trip footage (assets/bg/*.mp4, muted, 1080x1920, 30 fps) as a moving background. Frames are read in
    order from one ffmpeg pipe (looping if the clip is shorter than the video); `clip_start` picks the part to use."""
    def __init__(self, path, start=0.0, preview=False):
        self.path, self.start, self.i, self.last = path, start, -1, None
        self.p = None if preview else subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-stream_loop', '-1', '-ss', str(start), '-i', path, '-f', 'rawvideo',
             '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def at(self, t):
        if self.p is None:   # preview: grab one frame directly
            out = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', str(self.start + t), '-i', self.path, '-frames:v', '1',
                                  '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-'], capture_output=True).stdout
            if len(out) < W * H * 3:   # past the end: wrap
                out = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', '0', '-i', self.path, '-frames:v', '1', '-f',
                                      'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-'], capture_output=True).stdout
            return Image.frombytes('RGB', (W, H), out[:W * H * 3])
        k = int(round(t * FPS))
        while self.i < k:
            buf = self.p.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            self.last, self.i = Image.frombytes('RGB', (W, H), buf), self.i + 1
        return self.last


_CLIP = {}


def clip_bg(spec, t, total):
    key = (spec['clip'], spec.get('clip_start', 0), spec.get('_preview', False))
    if key not in _CLIP:
        _CLIP[key] = ClipBG(spec['clip'], spec.get('clip_start', 0), spec.get('_preview', False))
    im = _CLIP[key].at(t)
    if not spec.get('filter', True):
        return im.copy()
    return Image.blend(im, Image.new('RGB', (W, H), (0, 0, 0)), spec.get('darken', 0.35))


_PHOTO = {}


def photo_bg(spec, t, total):
    """A real photo/frame we own (assets/bg/...), cover-cropped to 9:16, slow push-in, darkened a little."""
    path = spec['photo']
    if path not in _PHOTO:
        src = Image.open(path).convert('RGB')
        sc = max(W / src.width, H / src.height) * 1.12
        src = src.resize((int(src.width * sc), int(src.height * sc)), Image.LANCZOS)
        _PHOTO[path] = src
    src = _PHOTO[path]
    z = 1.0 + 0.08 * (t / max(total, 0.1))
    cw, ch = W / z * (src.width / (W * 1.12)) * 1.0, H / z * (src.height / (H * 1.12))
    cw, ch = min(src.width, W * 1.12 / z), min(src.height, H * 1.12 / z)
    x0, y0 = (src.width - cw) / 2, (src.height - ch) / 2
    im = src.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    return Image.blend(im, Image.new('RGB', (W, H), (0, 0, 0)), spec.get('darken', 0.35))


def fact_bg(spec, t, total):
    if spec.get('bg') == 'skyline':
        return skyline_bg(spec, t, total)
    if spec.get('bg') == 'photo':
        return photo_bg(spec, t, total)
    if spec.get('bg') == 'clip':
        return clip_bg(spec, t, total)
    """Very slow breathing dark gradient with a soft green-teal glow (the brand spark), no busy motion."""
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    ph = 2 * np.pi * t / total
    cx, cy = W * (0.5 + 0.08 * np.sin(ph)), H * (0.38 + 0.04 * np.cos(ph))
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (W * 0.9)
    glow = np.clip(1 - r, 0, 1) ** 2.2
    base = np.stack([glow * 18 + 6, glow * 46 + 8, glow * 34 + 9], -1)
    img = Image.fromarray(base.astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return img


def audio(spec, on, total, work):
    beat = spec.get('beat', 'larp_phonk')
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'music.py'), beat, str(total + 0.5), f'{work}/music.wav',
                    str(spec.get('seed', 0))], check=True, stdout=subprocess.DEVNULL)
    import sfx as SFX
    if spec['style'] == 'lines':
        drop = on[-1]
        ev = [(drop, 'boom', 0.55)] + [(x, 'tick', 0.25) for x in on[1:-1]]
        SFX.build(ev, total, f'{work}/sfx.wav')
        # build-up: filtered + quieter until the drop, then the full beat
        flt = (f"[0:a]atrim=0:{total},loudnorm=I=-16:TP=-2,asplit=2[a][b];[a]atrim=0:{drop},lowpass=f=700,volume=0.5[pre];"
               f"[b]atrim={drop}:{total},asetpts=PTS-STARTPTS,volume=1.5[post];[pre][post]concat=n=2:v=0:a=1[m];"
               f"[1:a]volume=0.9[s];[m][s]amix=inputs=2:normalize=0,alimiter=limit=0.89[out]")
    elif spec['style'] == 'race':
        run = total - spec.get('hold', 2.2)
        SFX.build([(run, 'ching', 0.5), (0.4, 'riser', 0.15)], total, f'{work}/sfx.wav')
        flt = f"[0:a]atrim=0:{total},loudnorm=I=-15:TP=-2[m];[1:a]volume=0.9[s];[m][s]amix=inputs=2:normalize=0,alimiter=limit=0.89[out]"
    else:
        SFX.build([], total, f'{work}/sfx.wav')
        flt = f"[0:a]atrim=0:{total},afade=t=in:d=0.05,loudnorm=I=-14:TP=-1.5[m];[1:a]volume=0[s];[m][s]amix=inputs=2:normalize=0[out]"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{work}/music.wav', '-i', f'{work}/sfx.wav',
                    '-filter_complex', flt, '-map', '[out]', '-ar', '44100', f'{work}/audio.wav'], check=True)


def draw_frame(spec, t, on, total):
    st = spec['style']
    if st == 'lines':
        return frame_lines(spec, t, on)
    if st == 'race':
        return frame_race(spec, t, total)
    bg = fact_bg(spec, t, total)
    return frame_list(spec, t, total, bg) if st == 'list' else frame_fact(spec, t, total, bg)


def render(spec_path, out, preview=None):
    spec = json.load(open(spec_path))
    on, total = timeline(spec)
    spec['_total'] = total
    if preview:
        spec['_preview'] = True
        ts = on + [total - 0.05] if spec['style'] == 'lines' else (
            [0.2, total * 0.35, total * 0.6, total - 0.1] if spec['style'] == 'race' else [0.1, total / 2])
        ims = [draw_frame(spec, t, on, total) for t in ts]
        tw = 270
        m = Image.new('RGB', (len(ims) * (tw + 6), int(tw * H / W)), (60, 60, 60))
        for i, im in enumerate(ims):
            m.paste(im.resize((tw, int(tw * H / W))), (i * (tw + 6), 0))
        m.save(preview)
        print('preview', round(total, 2), 'sec ->', preview)
        return
    work = out + '.work'
    os.makedirs(work, exist_ok=True)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-pix_fmt', 'yuv420p', f'{work}/v.mp4'], stdin=subprocess.PIPE)
    n = int(round(total * FPS))
    last_key, last = None, None
    for i in range(n):
        t = i / FPS
        if spec['style'] == 'lines' and spec.get('bg') and (spec.get('bg') == 'clip' or i % 2 == 0 or last is None):
            last = frame_lines(spec, t, on).tobytes()
        elif spec['style'] == 'lines' and not spec.get('bg'):
            key = sum(t >= x for x in on)
            if key != last_key:
                last, last_key = frame_lines(spec, t, on).tobytes(), key
        elif spec['style'] == 'race':
            last = frame_race(spec, t, total).tobytes()
        else:
            if spec.get('bg') == 'clip' or i % 2 == 0 or last is None:   # footage moves every frame; drawn bgs at 15 fps
                last = draw_frame(spec, t, on, total).tobytes()
        p.stdin.write(last)
    p.stdin.close()
    p.wait()
    audio(spec, on, total, work)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{work}/v.mp4', '-i', f'{work}/audio.wav', '-map', '0:v',
                    '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out],
                   check=True)
    print('rendered', out, round(total, 2), 'sec')


if __name__ == '__main__':
    a = sys.argv[1:]
    render(a[0], a[1], a[a.index('--preview') + 1] if '--preview' in a else None)
