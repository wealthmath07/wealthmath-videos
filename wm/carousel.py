"""Photo-carousel renderer (12/19, from Alfonso's "20 viral carousel formats" reference video).

Usage:
  python3 -I wm/carousel.py specs/<date>-cr-<slug>.json videos/<date>-cr-<slug>      # -> <out>/01.png ... + <out>.mp4
  python3 -I wm/carousel.py specs/<file>.json <out> --preview work/<slug>.png         # contact sheet only

Spec: {"style": "carousel", "slides": [{"kind": ..., ...}, ...], "caption": "...", "beat": "slowed_dark", "sec": 2.6}
Every slide is 1080x1920 (TikTok photo mode). Slide kinds (one per reference format we can do with our own content):
  notes    - iPhone Notes look:          title, lines[] ("- " = bullet, "" = blank), date
  sticky   - yellow sticky note:          text (Permanent Marker), color [r,g,b] optional, tilt
  tier     - tier list S/A/B/C/D:          title, rows {"S": "...", "A": "..."}
  oldnew   - old me vs new me:             title, old[], new[]
  dos      - do's and don'ts:              title, donts[], dos[]
  myth     - myth vs fact:                 myth, fact
  maxxing  - "money maxxing" editorial:    title, items[], kicker
  book     - book page:                    chapter, title, body (paragraphs split by \n\n), page
  minimal  - one quiet line on black:      text, sub
  cover    - big hook slide:               text, sub, theme dark/cream
  follow   - last slide CTA:               text, sub
`**word**` turns a word green (our money-win colour) in every kind that draws text with draw_rich().
The MP4 is a slideshow fallback (each slide `sec` seconds + our own beat) in case photo posts can't go through Buffer.
"""
import json
import math
import os
import random
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H = 1080, 1920
GREEN = (61, 220, 132)
RED = (235, 70, 70)
INTER = '/usr/share/fonts/opentype/inter/Inter-{}.otf'
ARCHIVO = '/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf'
POPPINS = '/usr/share/fonts/truetype/google-fonts/Poppins-{}.ttf'
FONTS = os.path.join(ROOT, 'assets', 'fonts')
MARKER = os.path.join(FONTS, 'PermanentMarker.ttf')
CAVEAT = os.path.join(FONTS, 'Caveat.ttf')
SERIF = os.path.join(FONTS, 'EBGaramond.ttf')
PLAYFAIR = os.path.join(FONTS, 'Playfair.ttf')


def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def tokens(s):
    out = []
    for i, part in enumerate(s.split('**')):
        out += [(w, i % 2 == 1) for w in part.split()]
    return out


def wrap(d, s, f, maxw):
    if '\n' in s:
        out, green = [], False
        for part in s.split('\n'):
            if green:
                part = '**' + part
            green = part.count('**') % 2 == 1
            out += wrap(d, part + ('**' if green else ''), f, maxw)
        return out
    rows, cur = [], []
    for w, g in tokens(s):
        trial = ' '.join(x for x, _ in cur + [(w, g)])
        if cur and d.textlength(trial, font=f) > maxw:
            rows.append(cur)
            cur = []
        cur.append((w, g))
    if cur:
        rows.append(cur)
    return rows


def draw_rich(d, s, f, x, y, maxw, color, green=GREEN, lh=1.3, align='left', stroke=0):
    """Wrapped text with **green** words. Returns the y below the block."""
    for row in wrap(d, s, f, maxw):
        line = ' '.join(w for w, _ in row)
        cx = x if align == 'left' else x + (maxw - d.textlength(line, font=f)) / 2
        for w, g in row:
            kw = {'stroke_width': stroke, 'stroke_fill': (0, 0, 0)} if stroke else {}
            d.text((cx, y), w, font=f, fill=green if g else color, **kw)
            cx += d.textlength(w + ' ', font=f)
        y += f.size * lh
    return y


def text_h(d, s, f, maxw, lh=1.3):
    return len(wrap(d, s, f, maxw)) * f.size * lh


def watermark(im, dark=True):
    d = ImageDraw.Draw(im)
    f = font(INTER.format('Medium'), 28)
    t = '@wealthmath.daily'
    d.text(((W - d.textlength(t, font=f)) / 2, H - 150), t, font=f, fill=(120, 120, 120) if dark else (150, 140, 125))


def grain(im, amt=6, seed=0):
    rnd = random.Random(seed)
    n = Image.effect_noise((W // 2, H // 2), amt * 4).resize((W, H)).convert('RGB')
    return Image.blend(im, Image.composite(n, im, Image.new('L', (W, H), 18)), 0.5)


# ---------------------------------------------------------------- kinds
def k_notes(s):
    im = Image.new('RGB', (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    gold = (227, 171, 40)
    d.text((48, 120), '‹', font=font(INTER.format('Regular'), 84), fill=gold)
    d.text((100, 142), 'Notes', font=font(INTER.format('Regular'), 44), fill=gold)
    fi = font(INTER.format('Regular'), 40)
    d.text((W - 150, 142), 'Done', font=fi, fill=gold)
    d.text(((W - d.textlength(s.get('date', 'December 19, 2026 at 6:12 AM'), font=font(INTER.format('Regular'), 30))) / 2, 250),
           s.get('date', 'December 19, 2026 at 6:12 AM'), font=font(INTER.format('Regular'), 30), fill=(140, 140, 145))
    y = 330
    y = draw_rich(d, s['title'], font(INTER.format('Bold'), 76), 60, y, W - 120, (245, 245, 245), lh=1.2) + 40
    fb = font(INTER.format('Regular'), 54)
    for ln in s['lines']:
        if ln == '':
            y += 34
            continue
        if ln.startswith('- '):
            d.ellipse([70, y + 28, 86, y + 44], fill=(245, 245, 245))
            y = draw_rich(d, ln[2:], fb, 112, y, W - 180, (235, 235, 235), lh=1.35) + 18
        else:
            y = draw_rich(d, ln, fb, 60, y, W - 120, (235, 235, 235), lh=1.35) + 8
    # keyboard-free bottom bar like a real screenshot
    d.line([0, H - 210, W, H - 210], fill=(40, 40, 42), width=2)
    watermark(im)
    return im


def k_sticky(s):
    im = Image.new('RGB', (W, H), (24, 22, 20))
    # dark desk with a soft light pool
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse([-200, 300, W + 200, 1700], fill=70)
    im = Image.composite(Image.new('RGB', (W, H), (70, 62, 52)), im, glow.filter(ImageFilter.GaussianBlur(220)))
    col = tuple(s.get('color', (255, 232, 90)))
    note = Image.new('RGBA', (860, 860), col + (255,))
    nd = ImageDraw.Draw(note)
    for yy in range(860):   # slight paper shading
        nd.line([0, yy, 860, yy], fill=tuple(int(c * (1 - 0.06 * yy / 860)) for c in col) + (255,))
    f = font(MARKER, s.get('size', 100))
    y = 110
    tot = text_h(nd, s['text'], f, 700, 1.25)
    y = (860 - tot) / 2
    draw_rich(nd, s['text'], f, 80, y, 700, (25, 25, 30), green=(20, 120, 60), lh=1.25, align='center')
    tilt = s.get('tilt', -4)
    sh = Image.new('RGBA', (1000, 1000), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([90, 110, 950, 970], fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(30)).rotate(tilt, resample=Image.BICUBIC)
    nr = note.rotate(tilt, resample=Image.BICUBIC, expand=True)
    base = im.convert('RGBA')
    base.alpha_composite(sh, ((W - 1000) // 2, 420))
    base.alpha_composite(nr, ((W - nr.width) // 2, 430 + (860 - nr.height) // 2 + 40))
    im = grain(base.convert('RGB'), seed=len(s['text']))
    watermark(im)
    return im


TIER = {'S': (255, 127, 127), 'A': (255, 191, 127), 'B': (255, 223, 127), 'C': (191, 255, 127), 'D': (127, 191, 255),
        'F': (200, 200, 200)}


def k_tier(s):
    im = Image.new('RGB', (W, H), (18, 18, 20))
    d = ImageDraw.Draw(im)
    y = draw_rich(d, s['title'], font(ARCHIVO, 62), 60, 190, W - 120, (245, 245, 245), lh=1.2, align='center') + 40
    rows = s['rows']
    rh = min(230, (H - 320 - y) / len(rows))
    fl, fi = font(ARCHIVO, 84), font(INTER.format('SemiBold'), 40)
    for i, (tier, txt) in enumerate(rows.items()):
        y0 = y + i * rh
        d.rectangle([60, y0, 240, y0 + rh - 8], fill=TIER.get(tier, (200, 200, 200)))
        d.text((150 - d.textlength(tier, font=fl) / 2, y0 + rh / 2 - 58), tier, font=fl, fill=(20, 20, 20))
        d.rectangle([248, y0, W - 60, y0 + rh - 8], fill=(36, 36, 40))
        th = text_h(d, txt, fi, W - 360, 1.25)
        draw_rich(d, txt, fi, 280, y0 + (rh - 8 - th) / 2, W - 360, (240, 240, 240), lh=1.25)
    watermark(im)
    return im


def k_oldnew(s):
    bg = (244, 240, 232)
    im = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(im)
    ft = font(PLAYFAIR, 74, 800)
    draw_rich(d, s['title'], ft, 60, 200, W - 120, (25, 25, 25), lh=1.15, align='center')
    fh = font(ARCHIVO, 54)
    fi = font(INTER.format('Medium'), 44)
    cx = [W * 0.27, W * 0.73]
    y0 = 520
    for c, (lab, items, col) in enumerate([('OLD ME', s['old'], (150, 60, 60)), ('NEW ME', s['new'], (25, 130, 75))]):
        d.text((cx[c] - d.textlength(lab, font=fh) / 2, y0), lab, font=fh, fill=col)
        y = y0 + 110
        for it in items:
            h = text_h(d, it, fi, 420, 1.25)
            d.rounded_rectangle([cx[c] - 245, y - 26, cx[c] + 245, y + h + 22], radius=18,
                                fill=(255, 255, 255), outline=(220, 214, 204), width=2)
            draw_rich(d, it, fi, cx[c] - 210, y, 420, (30, 30, 30), green=(25, 130, 75), lh=1.25, align='center')
            y += h + 100
    d.line([W / 2, y0, W / 2, y0 + 760], fill=(205, 198, 186), width=3)
    watermark(im, dark=False)
    return im


def k_dos(s):
    im = Image.new('RGB', (W, H), (250, 250, 248))
    d = ImageDraw.Draw(im)
    draw_rich(d, s['title'], font(ARCHIVO, 58), 60, 170, W - 120, (20, 20, 20), lh=1.2, align='center')
    fh, fi = font(ARCHIVO, 76), font(INTER.format('Medium'), 52)
    y = 420
    for lab, items, col, mark in [("DON'TS", s['donts'], RED, '✕'), ("DO'S", s['dos'], (30, 160, 90), '✓')]:
        d.text((70, y), lab, font=fh, fill=(20, 20, 20))
        bx = 70 + d.textlength(lab + ' ', font=fh)
        d.rounded_rectangle([bx, y + 8, bx + 86, y + 94], radius=12, fill=col)
        fm = font('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 66)
        d.text((bx + 43 - d.textlength(mark, font=fm) / 2, y + 6), mark, font=fm, fill=(255, 255, 255))
        y += 140
        for it in items:
            d.text((80, y - 4), '•', font=fi, fill=col)
            y = draw_rich(d, it, fi, 120, y, W - 200, (35, 35, 35), green=(30, 160, 90), lh=1.3) + 22
        y += 60
    watermark(im, dark=False)
    return im


def k_myth(s):
    im = Image.new('RGB', (W, H), (14, 14, 16))
    d = ImageDraw.Draw(im)
    fh = font(ARCHIVO, 56)
    fb = font(PLAYFAIR, 80, 600)
    y = 330
    d.rounded_rectangle([70, y, 70 + d.textlength('MYTH', font=fh) + 56, y + 84], radius=42, fill=RED)
    d.text((98, y + 10), 'MYTH', font=fh, fill=(255, 255, 255))
    y += 140
    y0 = y
    y = draw_rich(d, s['myth'], fb, 70, y, W - 140, (150, 150, 150), lh=1.25)
    ry = y0
    for row in wrap(d, s['myth'], fb, W - 140):
        lw = d.textlength(' '.join(w for w, _ in row), font=fb)
        d.line([70, ry + fb.size * 0.62, 70 + lw, ry + fb.size * 0.62], fill=RED, width=6)
        ry += fb.size * 1.25
    y += 150
    d.rounded_rectangle([70, y, 70 + d.textlength('FACT', font=fh) + 56, y + 84], radius=42, fill=GREEN)
    d.text((98, y + 10), 'FACT', font=fh, fill=(10, 10, 10))
    y += 140
    draw_rich(d, s['fact'], fb, 70, y, W - 140, (245, 245, 245), lh=1.25)
    if s.get('note'):
        fn = font(INTER.format('Regular'), 28)
        d.text(((W - d.textlength(s['note'], font=fn)) / 2, H - 210), s['note'], font=fn, fill=(110, 110, 110))
    watermark(im)
    return im


def k_maxxing(s):
    bg = (12, 12, 12)
    im = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(im)
    ft = font(PLAYFAIR, 124, 700)
    t = s['title']
    y = 230
    y = draw_rich(d, t, ft, 60, y, W - 120, (245, 245, 245), lh=1.05, align='center') + 10
    fk = font(INTER.format('Medium'), 30)
    k = s.get('kicker', 'THE ART OF')
    d.text(((W - d.textlength(k, font=fk)) / 2, 180), k, font=fk, fill=(150, 150, 150))
    y += 60
    fn, fi = font(PLAYFAIR, 66, 700), font(INTER.format('Regular'), 50)
    for i, it in enumerate(s['items']):
        d.text((90, y - 8), f'{i + 1:02d}', font=fn, fill=GREEN)
        y = draw_rich(d, it, fi, 210, y, W - 290, (230, 230, 230), lh=1.3) + 60
        d.line([210, y - 32, W - 90, y - 32], fill=(45, 45, 45), width=2)
    watermark(im)
    return im


def k_book(s):
    paper = (238, 230, 214)
    im = Image.new('RGB', (W, H), paper)
    d = ImageDraw.Draw(im)
    # page edge shading on the gutter side
    for x in range(60):
        d.line([x, 0, x, H], fill=tuple(int(c * (0.86 + 0.14 * x / 60)) for c in paper))
    fc = font(SERIF, 30, 500)
    ch = s.get('chapter', 'CHAPTER ONE')
    d.text(((W - d.textlength(ch, font=fc)) / 2, 400), ch, font=fc, fill=(120, 100, 80))
    y = draw_rich(d, s['title'], font(SERIF, 80, 600), 110, 470, W - 220, (40, 32, 26), lh=1.15, align='center') + 70
    fb = font(SERIF, 54, 420)
    for para in s['body'].split('\n\n'):
        y = draw_rich(d, para, fb, 110, y, W - 220, (45, 38, 30), green=(25, 110, 60), lh=1.45) + 36
    fp = font(SERIF, 32, 420)
    pg = str(s.get('page', 27))
    d.text(((W - d.textlength(pg, font=fp)) / 2, H - 230), pg, font=fp, fill=(120, 100, 80))
    im = grain(im, 5, seed=7)
    watermark(im, dark=False)
    return im


def k_minimal(s):
    im = Image.new('RGB', (W, H), (8, 8, 8))
    d = ImageDraw.Draw(im)
    f = font(SERIF, s.get('size', 70), 450)
    th = text_h(d, s['text'], f, W - 240, 1.35)
    y = draw_rich(d, s['text'], f, 120, (H - th) / 2 - 80, W - 240, (235, 235, 235), lh=1.35, align='center')
    if s.get('sub'):
        fs = font(INTER.format('Regular'), 30)
        d.text(((W - d.textlength(s['sub'], font=fs)) / 2, y + 50), s['sub'], font=fs, fill=(120, 120, 120))
    watermark(im)
    return im


def k_cover(s):
    cream = s.get('theme') == 'cream'
    bg, fg = ((244, 240, 232), (20, 20, 20)) if cream else ((8, 8, 10), (245, 245, 245))
    im = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(im)
    f = font(ARCHIVO, s.get('size', 96))
    th = text_h(d, s['text'], f, W - 140, 1.12)
    y = draw_rich(d, s['text'], f, 70, (H - th) / 2 - 140, W - 140, fg, green=(25, 150, 80) if cream else GREEN,
                  lh=1.12, align='center')
    if s.get('sub'):
        fs = font(INTER.format('Medium'), 40)
        d.text(((W - d.textlength(s['sub'], font=fs)) / 2, y + 50), s['sub'], font=fs, fill=(120, 120, 120))
    fsw = font(INTER.format('SemiBold'), 34)
    sw = s.get('swipe', 'swipe  →')
    d.text(((W - d.textlength(sw, font=fsw)) / 2, H - 330), sw, font=fsw, fill=(130, 130, 130))
    watermark(im, dark=not cream)
    return im


def k_follow(s):
    im = Image.new('RGB', (W, H), (8, 8, 10))
    d = ImageDraw.Draw(im)
    f = font(ARCHIVO, 78)
    th = text_h(d, s['text'], f, W - 160, 1.15)
    y = draw_rich(d, s['text'], f, 80, (H - th) / 2 - 160, W - 160, (245, 245, 245), lh=1.15, align='center') + 70
    fb = font(ARCHIVO, 44)
    b = s.get('button', 'FOLLOW @WEALTHMATH.DAILY')
    bw = d.textlength(b, font=fb) + 90
    d.rounded_rectangle([(W - bw) / 2, y, (W + bw) / 2, y + 110], radius=55, fill=GREEN)
    d.text(((W - d.textlength(b, font=fb)) / 2, y + 26), b, font=fb, fill=(10, 10, 10))
    if s.get('sub'):
        fs = font(INTER.format('Medium'), 38)
        d.text(((W - d.textlength(s['sub'], font=fs)) / 2, y + 170), s['sub'], font=fs, fill=(140, 140, 140))
    return im


CENTER = {'oldnew', 'dos', 'myth', 'maxxing', 'tier'}


def center(im):
    """Move the content block to the visual centre (between y 140 and the watermark)."""
    bg = im.getpixel((W - 3, 3))
    top = im.crop((0, 0, W, H - 230))
    diff = Image.eval(Image.merge('RGB', [Image.eval(c, lambda v: v) for c in top.split()]), lambda v: v)
    from PIL import ImageChops
    box = ImageChops.difference(top, Image.new('RGB', top.size, bg)).convert('L').point(lambda v: 255 if v > 24 else 0).getbbox()
    if not box:
        return im
    y0, y1 = box[1], box[3]
    target = 140 + ((H - 260 - 140) - (y1 - y0)) / 2
    out = im.copy()
    out.paste(Image.new('RGB', (W, H - 230), bg), (0, 0))
    out.paste(im.crop((0, y0, W, y1)), (0, int(target)))
    return out


KINDS = {k[2:]: v for k, v in globals().items() if k.startswith('k_')}


def render(spec_path, out, preview=None):
    spec = json.load(open(spec_path))
    ims = [center(KINDS[s['kind']](s)) if s['kind'] in CENTER else KINDS[s['kind']](s) for s in spec['slides']]
    if preview:
        tw = 270
        m = Image.new('RGB', (len(ims) * (tw + 6), int(tw * H / W)), (60, 60, 60))
        for i, im in enumerate(ims):
            m.paste(im.resize((tw, int(tw * H / W))), (i * (tw + 6), 0))
        m.save(preview)
        print('preview', len(ims), 'slides ->', preview)
        return
    os.makedirs(out, exist_ok=True)
    for i, im in enumerate(ims):
        im.save(f'{out}/{i + 1:02d}.jpg', quality=92)
    # slideshow fallback video: hard cuts, our own beat (wm/music.py via textloop's helper)
    sec = spec.get('sec', 2.6)
    total = sec * len(ims)
    work = out + '.work'
    os.makedirs(work, exist_ok=True)
    with open(f'{work}/list.txt', 'w') as fl:
        for i in range(len(ims)):
            fl.write(f"file '{os.path.abspath(out)}/{i + 1:02d}.jpg'\nduration {sec}\n")
        fl.write(f"file '{os.path.abspath(out)}/{len(ims):02d}.jpg'\n")
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'music.py'), spec.get('beat', 'slowed_dark'),
                    str(total + 0.5), f'{work}/music.wav', str(spec.get('seed', 0))], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{work}/list.txt',
                    '-i', f'{work}/music.wav', '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '18', '-af', f'atrim=0:{total},afade=t=out:st={total - 0.6}:d=0.6,loudnorm=I=-14:TP=-1.5',
                    '-c:a', 'aac', '-b:a', '192k', '-t', str(total), '-movflags', '+faststart', out + '.mp4'], check=True)
    print('rendered', len(ims), 'slides ->', out, '+', out + '.mp4', round(total, 1), 'sec')


if __name__ == '__main__':
    a = sys.argv[1:]
    render(a[0], a[1], a[a.index('--preview') + 1] if '--preview' in a else None)
