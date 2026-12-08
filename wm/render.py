"""Wealth Math video renderer.

Renders a vertical 1080x1920 video from a JSON spec plus one voice WAV per scene,
adds an original background beat (ducked under the voice) and the watermark.

Usage:
  python3 -I wm/render.py <spec.json> <voice_dir> <out.mp4> [--preview <dir>]

voice_dir must hold l0.wav, l1.wav, ... one per scene, in order.
See SPEC.md for the spec format.
"""
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
BASE = (8, 9, 13)
COLORS = {
    'white': (245, 245, 247), 'muted': (138, 138, 147), 'green': (61, 220, 132),
    'red': (255, 90, 95), 'gold': (255, 200, 87), 'blue': (90, 170, 255),
}
DARK = (11, 11, 15)
CARD = (26, 26, 33)
FONT_DIR = '/usr/share/fonts/opentype/inter/'
WATERMARK = '@wealthmath.daily'
MAX_W = 950
_fc = {}


def F(size, w='Bold'):
    size = max(int(size), 4)
    k = (size, w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(f'{FONT_DIR}InterDisplay-{w}.otf', size)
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


def col(c):
    return COLORS.get(c, c) if isinstance(c, str) else tuple(c)


def A(c, a):
    return tuple(col(c)) + (int(255 * clamp(a)),)


def fit(text, size, w='Bold', maxw=MAX_W):
    while size > 20 and F(size, w).getlength(text) > maxw:
        size -= 2
    return size


def txt(d, s, x, y, size, color, alpha=1, w='Bold', anchor='mm'):
    if alpha > 0:
        d.text((x, y), s, font=F(size, w), fill=A(color, alpha), anchor=anchor)


# ---------------- background ----------------
def _base():
    img = Image.new('RGB', (W, H), BASE)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 90):
        d.line([(x, 0), (x, H)], fill=(14, 15, 20))
    for y in range(0, H, 90):
        d.line([(0, y), (W, y)], fill=(14, 15, 20))
    return img


def _glow(size, color, peak):
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    a = np.clip(1 - r, 0, 1) ** 2.2 * peak
    return Image.new('RGB', (size, size), color), Image.fromarray(a.astype(np.uint8), 'L')


def _vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
    a = np.clip((r - 0.75) / 0.7, 0, 1) ** 1.5 * 200
    v = np.zeros((H, W, 4), np.uint8)
    v[..., 3] = a.astype(np.uint8)
    return Image.fromarray(v, 'RGBA')


BASEIMG = _base()
G1 = _glow(1500, (40, 200, 120), 70)
G2 = _glow(1200, (30, 120, 160), 45)
VIG = _vignette()


# ---------------- elements ----------------
def el_text(d, t, e):
    s = e['text']
    w = e.get('w', 'Bold')
    size = fit(s, e.get('size', 90), w)
    y, c, at = e['y'], e.get('color', 'white'), e.get('at', 0)
    if e.get('fx', 'appear') == 'pop':
        p = prog(t, at, 0.45)
        if p > 0:
            txt(d, s, W / 2, y, size * max(eback(p), 0.01), c, eo(p * 2), w)
    else:
        p = eo(prog(t, at, 0.45))
        if p > 0:
            txt(d, s, W / 2, y + (1 - p) * 50, size, c, p, w)


def el_card(d, t, e):
    p = eo(prog(t, e.get('at', 0), 0.4))
    if p <= 0:
        return
    c = e.get('color', 'white')
    y = e['y'] + (1 - p) * 40
    border = (60, 60, 70) if c == 'white' else col(c)
    d.rounded_rectangle([90, y - 60, 990, y + 60], radius=30, fill=A(CARD, p), outline=A(border, p), width=3)
    size = fit(e['text'], e.get('size', 54), 'SemiBold', 840)
    txt(d, e['text'], W / 2, y, size, c, p, 'SemiBold')


def el_badge(d, t, e):
    p = eo(prog(t, e.get('at', 0), 0.4))
    if p <= 0:
        return
    y = e.get('y', 420) + (1 - p) * 30
    c = e.get('color', 'green')
    d.ellipse([W / 2 - 90, y - 90, W / 2 + 90, y + 90], fill=A(c, p))
    txt(d, str(e['text']), W / 2, y, fit(str(e['text']), 120, 'Black', 160), DARK, p, 'Black')


def el_pill(d, t, e):
    p = eo(prog(t, e.get('at', 0), 0.4))
    if p <= 0:
        return
    s, y, c = e['text'], e['y'], e.get('color', 'red')
    f = F(60)
    wdt = f.getlength(s) + 80
    d.rounded_rectangle([W / 2 - wdt / 2, y - 50, W / 2 + wdt / 2, y + 50], radius=30, fill=A(c, p))
    txt(d, s, W / 2, y, 60, DARK, p)


def el_note(d, t, e):
    p = eo(prog(t, e.get('at', 0), 0.45))
    if p > 0:
        txt(d, e['text'], W / 2, e['y'] + (1 - p) * 20, fit(e['text'], e.get('size', 38), 'Medium'),
            e.get('color', 'muted'), p, 'Medium')


def el_growth(d, t, e):
    """Animated counter + curve. Either lump (one-time) or monthly contributions."""
    at, dur = e.get('at', 0.8), e.get('dur', 4.5)
    p0 = eo(prog(t, at, 0.4))
    if p0 <= 0:
        return
    rate, years = e.get('rate', 0.07), e['years']
    lump, monthly = e.get('lump', 0), e.get('monthly', 0)
    r = rate / 12

    def fv(yr):
        m = yr * 12
        return lump * (1 + r) ** m + (monthly * ((1 + r) ** m - 1) / r if monthly else 0)

    top = fv(years) * 1.03
    bottom = min(lump, fv(0)) * 0.75 if lump else 0
    gp = clamp((t - at - 0.4) / dur)
    gp = gp * gp * (3 - 2 * gp)
    yr = years * gp
    y0 = e.get('y', 760)
    txt(d, f'${round(fv(yr), -2):,.0f}', W / 2, y0, 160, 'green', p0)
    txt(d, f'year {int(yr + 1e-6)}', W / 2, y0 + 120, 52, 'muted', p0, 'SemiBold')
    x0, x1, yb, yt = 130, 950, y0 + 600, y0 + 250
    d.line([(x0, yb), (x1, yb)], fill=A((70, 70, 80), p0), width=3)
    pt = lambda y: (x0 + (x1 - x0) * y / years, yb - (yb - yt) * (fv(y) - bottom) / (top - bottom))
    n = max(int(yr * 8), 1)
    pts = [pt(yr * k / n) for k in range(n + 1)]
    if len(pts) > 1:
        d.line(pts, fill=A('green', p0), width=10, joint='curve')
    ex, ey = pts[-1]
    d.ellipse([ex - 16, ey - 16, ex + 16, ey + 16], fill=A('green', p0))
    lab = e.get('labels', ['now', f'{years} yrs'])
    txt(d, lab[0], x0, yb + 50, 42, 'muted', p0, 'SemiBold', 'lm')
    txt(d, lab[1], x1, yb + 50, 42, 'muted', p0, 'SemiBold', 'rm')


def el_bars(d, t, e):
    items, y0, at = e['items'], e.get('y', 800), e.get('at', 0.6)
    stagger = e.get('stagger', 1.6)
    mx = max(v for _, v, _ in items)
    x0, x1 = 130, 950
    fmt = e.get('format', 'money_k')
    for i, (lab, val, c) in enumerate(items):
        p = eo(prog(t, at + stagger * i, 0.8))
        if p <= 0:
            continue
        y = y0 + i * e.get('gap', 260)
        vs = f'${val / 1000:,.0f}K' if fmt == 'money_k' else (f'${val:,.0f}' if fmt == 'money' else f'{val:g}%')
        txt(d, lab, x0, y - 70, 54, 'white', p, 'SemiBold', 'lm')
        txt(d, vs, x1, y - 70, 70, c, p, 'Bold', 'rm')
        d.rounded_rectangle([x0, y - 20, x1, y + 40], radius=20, fill=A(CARD, p))
        wb = (x1 - x0) * val / mx * p
        if wb > 40:
            d.rounded_rectangle([x0, y - 20, x0 + wb, y + 40], radius=20, fill=A(c, p))


ELEMENTS = {'text': el_text, 'card': el_card, 'badge': el_badge, 'pill': el_pill,
            'note': el_note, 'growth': el_growth, 'bars': el_bars}


def frame(scene, t, T):
    img = BASEIMG.copy()
    img.paste(G2[0], (int(W / 2 + 300 * math.cos(0.19 * T) - 600), int(1450 + 200 * math.sin(0.21 * T + 2) - 600)), G2[1])
    img.paste(G1[0], (int(W / 2 + 260 * math.sin(0.23 * T) - 750), int(650 + 260 * math.sin(0.17 * T + 1) - 750)), G1[1])
    img = img.convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for e in scene['elements']:
        ELEMENTS[e['type']](d, t, e)
    txt(d, WATERMARK, W / 2, 205, 32, 'white', 0.28, 'Medium')
    img.alpha_composite(ov)
    img.alpha_composite(VIG)
    return img.convert('RGB')


def dur(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))


def run(cmd):
    subprocess.run(cmd, check=True)


def render(spec_path, vdir, out_path, preview_dir=None):
    spec = json.load(open(spec_path))
    scenes = spec['scenes']
    durs = [round(max(dur(f'{vdir}/l{i}.wav') + 0.7, 3.2) * FPS) / FPS for i in range(len(scenes))]
    starts = [sum(durs[:i]) for i in range(len(scenes))]
    total = sum(durs)
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        thumbs = []
        for i, sc in enumerate(scenes):
            im = frame(sc, durs[i] - 0.1, starts[i] + durs[i] - 0.1)
            im.save(f'{preview_dir}/scene_{i}.png')
            thumbs.append(im.resize((270, 480)))
        cols = 4
        m = Image.new('RGB', (280 * cols, 490 * ((len(thumbs) + cols - 1) // cols)), (80, 80, 80))
        for i, im in enumerate(thumbs):
            m.paste(im, ((i % cols) * 280, (i // cols) * 490))
        m.save(f'{preview_dir}/montage.png')
        print('preview', total)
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
    mix_and_mux(spec, vdir, starts, total, files, work, out_path)


def mix_and_mux(spec, vdir, starts, total, files, work, out_path):
    n = len(starts)
    with open(f'{work}/list.txt', 'w') as f:
        f.writelines(f"file '{x}'\n" for x in files)
    run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{work}/list.txt', '-c', 'copy', f'{work}/joined.mp4'])
    ins, fl = [], []
    for i, s in enumerate(starts):
        ins += ['-i', f'{vdir}/l{i}.wav']
        ms = int((s + 0.15) * 1000)
        fl.append(f'[{i}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{i}]')
    mix = ''.join(f'[a{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0,apad,atrim=0:{total}[out]'
    run(['ffmpeg', '-y', '-loglevel', 'error', *ins, '-filter_complex', ';'.join(fl) + ';' + mix, '-map', '[out]', f'{work}/voice.wav'])
    beat = spec.get('beat', 'house_piano')
    run([sys.executable, '-I', os.path.join(HERE, 'music.py'), beat, str(total), f'{work}/music.wav', str(spec.get('seed', 0))])
    vol = spec.get('music_volume', 0.32)
    sfx = spec.get('_sfx')
    sv = spec.get('sfx_volume', 0.45)
    if sfx:
        fc = (f'[0:a]asplit=2[v1][v2];[1:a]loudnorm=I=-16:TP=-2,volume={vol}[m];'
              '[m][v1]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=350[md];'
              f'[2:a]volume={sv}[sx];'
              '[v2][md][sx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5[a]')
        extra = ['-i', sfx]
    else:
        fc = (f'[0:a]asplit=2[v1][v2];[1:a]loudnorm=I=-16:TP=-2,volume={vol}[m];'
              '[m][v1]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=350[md];'
              '[v2][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]')
        extra = []
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{work}/voice.wav', '-i', f'{work}/music.wav', *extra,
         '-filter_complex', fc, '-map', '[a]', '-ar', '44100', f'{work}/audio.wav'])
    tmp_out = out_path + '.tmp.mp4'
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{work}/joined.mp4', '-i', f'{work}/audio.wav', '-map', '0:v', '-map', '1:a',
         '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp_out])
    os.replace(tmp_out, out_path)
    print('rendered', out_path, round(total, 1), 'sec')


if __name__ == '__main__':
    a = sys.argv[1:]
    pv = a[a.index('--preview') + 1] if '--preview' in a else None
    render(a[0], a[1], a[2], pv)
