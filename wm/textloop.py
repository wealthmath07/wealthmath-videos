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


def draw_rows(d, rows, f, y, color, green_on=True, lh=1.22):
    for r in rows:
        line = ' '.join(w for w, _ in r)
        x = (W - d.textlength(line, font=f)) / 2
        for w, g in r:
            d.text((x, y), w, font=f, fill=GREEN if (g and green_on and not isinstance(color, int)) else color)
            x += d.textlength(w + ' ', font=f)
        y += f.size * lh
    return y


def chrome(d, spec):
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
    return [0.0], spec.get('dur', 6.0)


def frame_lines(spec, t, on):
    im = Image.new('RGB', (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(F_SEMI, spec.get('size', 72))
    blocks = [wrap(tokens(s), f, W - 200, d) for s in spec['lines']]
    gap = f.size * 0.75
    tot = sum(len(b) * f.size * 1.22 for b in blocks) + gap * (len(blocks) - 1)
    y = (H - tot) / 2 - 60
    for i, b in enumerate(blocks):
        lit = t >= on[i]
        y = draw_rows(d, b, f, y, WHITE if lit else DIM, green_on=lit) + gap
    chrome(d, spec)
    return im


def frame_fact(spec, t, total, bg):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(F_SEMI, spec.get('size', 64))
    rows = wrap(tokens(spec['text']), f, W - 180, d)
    tot = len(rows) * f.size * 1.25
    y = (H - tot) / 2 - 80
    # soft shadow for depth
    sh = Image.new('L', (W, H), 0)
    ds = ImageDraw.Draw(sh)
    draw_rows(ds, rows, f, y + 4, 255, green_on=False, lh=1.25)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    draw_rows(d, rows, f, y, WHITE, lh=1.25)
    chrome(d, spec)
    return im


def fact_bg(spec, t, total):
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
    else:
        SFX.build([], total, f'{work}/sfx.wav')
        flt = f"[0:a]atrim=0:{total},afade=t=in:d=0.05,loudnorm=I=-14:TP=-1.5[m];[1:a]volume=0[s];[m][s]amix=inputs=2:normalize=0[out]"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{work}/music.wav', '-i', f'{work}/sfx.wav',
                    '-filter_complex', flt, '-map', '[out]', '-ar', '44100', f'{work}/audio.wav'], check=True)


def render(spec_path, out, preview=None):
    spec = json.load(open(spec_path))
    on, total = timeline(spec)
    if preview:
        ts = on + [total - 0.05] if spec['style'] == 'lines' else [0.1, total / 2]
        ims = []
        for t in ts:
            ims.append(frame_lines(spec, t, on) if spec['style'] == 'lines' else frame_fact(spec, t, total, fact_bg(spec, t, total)))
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
        if spec['style'] == 'lines':
            key = sum(t >= x for x in on)
            if key != last_key:
                last, last_key = frame_lines(spec, t, on).tobytes(), key
        else:
            if i % 2 == 0 or last is None:   # background breathes slowly; 15 fps redraw is plenty
                last = frame_fact(spec, t, total, fact_bg(spec, t, total)).tobytes()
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
