"""Wrap a rendered 16:9 studio video into a 9:16 TikTok frame with a big hook headline on top.

  python3 -I wm/vertical.py <spec.json> <in_16x9.mp4> <out_9x16.mp4> [--preview out.png]

Layout (1080x1920): dark background, hook headline (spec "headline", **word** = white box) in the upper third,
the 16:9 video (side margins cropped) scaled to full width in the middle, a small series tag under it. Text stays out of TikTok's UI zones
(top ~150 px, bottom ~420 px, right ~140 px).
"""
import sys, json, subprocess, os, re
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
VY = 640                       # top of the video band
VH = 729                       # 16:9 frame cropped to 1600x1080 (side margins only) then scaled to 1080 wide
BG = (5, 5, 7)
GREEN = (61, 220, 132)            # brand green #3DDC84 (profile picture)
FONT_DIR = '/usr/share/fonts/truetype/google-fonts/ofl/'


def font(size, weight=800):
    f = ImageFont.truetype(FONT_DIR + 'montserrat/Montserrat[wght].ttf', size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def tokens(text):
    out = []
    for part in re.split(r'(\*\*[^*]+\*\*)', text):
        if part.startswith('**'):
            out += [(w, True) for w in part[2:-2].split()]
        else:
            out += [(w, False) for w in part.split()]
    return out


def layout(toks, f, maxw, pad):
    lines, cur, cw = [], [], 0
    sp = f.getlength(' ')
    for w, hi in toks:
        ww = f.getlength(w.upper()) + (2 * pad if hi else 0)
        if cur and cw + sp + ww > maxw:
            lines.append(cur)
            cur, cw = [], 0
        cur.append((w, hi, ww))
        cw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    return lines, sp


def overlay(spec, path):
    img = Image.new('RGBA', (W, H), BG + (255,))
    d = ImageDraw.Draw(img)
    # transparent hole for the video
    d.rectangle([0, VY, W, VY + VH], fill=(0, 0, 0, 0))
    # the studio watermark sits in the bottom-right corner and is half-cropped: cover it (our tag below carries the handle)
    d.rectangle([W - 150, VY + VH - 46, W, VY + VH], fill=BG + (255,))
    head = spec.get('headline') or spec.get('title', '')
    size = 84
    while True:
        f = font(size)
        pad = int(size * 0.22)
        lines, sp = layout(tokens(head), f, W - 160, pad)
        lh = int(size * 1.22)
        if len(lines) * lh <= 430 or size <= 54:
            break
        size -= 4
    y = VY - 60 - len(lines) * lh                  # headline sits just above the video
    for ln in lines:
        tw = sum(ww for _, _, ww in ln) + sp * (len(ln) - 1)
        x = (W - tw) / 2
        for w, hi, ww in ln:
            if hi:
                d.rounded_rectangle([x, y - size * 0.08, x + ww, y + size * 1.08], radius=int(size * 0.14), fill=GREEN + (255,))
                d.text((x + pad, y), w.upper(), font=f, fill=(10, 10, 12, 255))
            else:
                d.text((x, y), w.upper(), font=f, fill=(246, 246, 246, 255))
            x += ww + sp
        y += lh
    tag = spec.get('series_tag', '@WEALTHMATH.DAILY  •  DAILY MONEY MOVES')
    ft = font(30, 700)
    tw = ft.getlength(tag)
    d.text(((W - tw) / 2, VY + VH + 50), tag, font=ft, fill=(150, 150, 156, 255))
    img.save(path)


def main():
    spec_p, src, dst = sys.argv[1:4]
    spec = json.load(open(spec_p))
    ov = dst + '.overlay.png'
    overlay(spec, ov)
    if '--preview' in sys.argv:
        prev = sys.argv[sys.argv.index('--preview') + 1]
        t = spec.get('preview_t', 2.0)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(t), '-i', src, '-i', ov, '-filter_complex',
                        f'[0:v]crop=1600:1080:160:0,scale={W}:{VH},pad={W}:{H}:0:{VY}:color=0x050507[v];[v][1:v]overlay=0:0', '-frames:v', '1', prev], check=True)
        os.remove(ov)
        print('preview', prev)
        return
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-i', ov, '-filter_complex',
                    f'[0:v]crop=1600:1080:160:0,scale={W}:{VH},pad={W}:{H}:0:{VY}:color=0x050507[v];[v][1:v]overlay=0:0,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'copy', '-movflags', '+faststart', dst], check=True)
    os.remove(ov)
    print('vertical', dst)


if __name__ == '__main__':
    main()
