"""BLOCKTOWN renderer: blocky-3D story videos (vertical 9:16) with one-word captions.

usage: python3 -I wm/blocktown.py <spec.json> <vo_dir|-> <out.mp4> [--preview <dir>] [--frames 1.0,2.5]

The 3D scenes are drawn by wm/blocktown/engine.js (raw WebGL2, no downloads) inside headless Chrome;
timing, word-synced captions, SFX and the audio mix reuse the studio pipeline (studio.prepare, render.mix_and_mux).
Spec format: see BLOCKTOWN_SPEC.md.
"""
import base64
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import studio  # noqa: E402

FPS = 30
W, H = 720, 1280


def resolve(spec, scenes):
    """Turn every "at": "w:word" into scene-local seconds and build the per-scene payload for the engine."""
    out = []
    for i, sc in enumerate(scenes):
        js = {k: v for k, v in sc.items() if not k.startswith('_')}
        js['start'] = sc['_start']
        js['dur'] = sc['_dur']
        js['words'] = [{'w': w, 't': t, 'hi': m == 'hi'} for (w, m), t in zip(sc['_words'], sc['_times'])]
        for a in js.get('actors', []):
            for ev in a.get('then', []):
                ev['at'] = studio.resolve_at(ev.get('at', 0), sc)
        for p in js.get('props', []):
            p['at'] = studio.resolve_at(p.get('at', 0), sc)
        if 'shake' in js:
            js['shake'] = studio.resolve_at(js['shake'], sc)
        out.append(js)
    payload = {k: v for k, v in spec.items() if k != 'scenes'}
    payload.update({'scenes': out, 'W': W, 'H': H})
    return payload


def sfx_events(scenes):
    ev = []
    for i, sc in enumerate(scenes):
        s0 = sc['_start']
        if i > 0:
            ev.append((s0 - 0.06, 'whoosh', 0.3))
        for p in sc.get('props', []):
            at = s0 + studio.resolve_at(p.get('at', 0), sc)
            k = p.get('type')
            if k in ('coins', 'cash_pile', 'bag', 'piggy'):
                ev.append((at, 'ching', 0.4))
            elif k in ('float', 'label', 'sign', 'house_sign'):
                ev.append((at, 'pop', 0.35))
            elif k == 'money_rain':
                for q in range(6):
                    ev.append((at + q * 0.35, 'ching', 0.18))
            elif k == 'chart':
                ev.append((at, 'riser', 0.25))
            elif k == 'car' and p.get('drive'):
                ev.append((at, 'whoosh', 0.35))
        for a in sc.get('actors', []):
            for e in a.get('then', []):
                ev.append((s0 + studio.resolve_at(e.get('at', 0), sc), 'pop', 0.22))
        if 'shake' in sc:
            ev.append((s0 + studio.resolve_at(sc['shake'], sc), 'boom', 0.45))
    return list(dict.fromkeys((round(a, 2), b, c) for a, b, c in ev))


class Engine:
    def __init__(self, payload):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self.b = self._pw.chromium.launch(executable_path='/usr/bin/google-chrome',
                                          args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
                                                '--allow-file-access-from-files'])
        self.pg = self.b.new_page(viewport={'width': W, 'height': H})
        errs = []
        self.pg.on('pageerror', lambda e: errs.append(str(e)))
        self.pg.goto('file://' + os.path.join(HERE, 'blocktown', 'index.html'))
        self.pg.wait_for_function('() => window.init')
        self.pg.evaluate('s => init(s)', payload)
        if errs:
            raise RuntimeError(errs)

    def frames(self, ts, q=0.9):
        urls = self.pg.evaluate('([ts, q]) => frames(ts, q)', [ts, q])
        return [base64.b64decode(u.split(',', 1)[1]) for u in urls]

    def close(self):
        self.b.close()
        self._pw.stop()


def render(spec_path, vdir, out_path, preview=None, frames_at=None):
    spec = json.load(open(spec_path))
    spec.setdefault('aspect', '9:16')
    scenes, total = studio.prepare(spec, vdir)
    payload = resolve(spec, scenes)
    eng = Engine(payload)
    try:
        if frames_at is not None or preview:
            os.makedirs(preview, exist_ok=True)
            from PIL import Image
            import io
            if frames_at is None:
                frames_at = [sc['_start'] + sc['_dur'] * f for sc in scenes for f in (0.2, 0.75)]
            ims = [Image.open(io.BytesIO(b)).convert('RGB') for b in eng.frames(frames_at)]
            tw, th = 240, int(240 * H / W)
            cols = 6
            m = Image.new('RGB', (cols * (tw + 6), ((len(ims) + cols - 1) // cols) * (th + 6)), (60, 60, 60))
            for q, im in enumerate(ims):
                m.paste(im.resize((tw, th)), ((q % cols) * (tw + 6), (q // cols) * (th + 6)))
            m.save(f'{preview}/montage.png')
            for q, im in enumerate(ims[:4]):
                im.save(f'{preview}/f{q}.jpg', quality=90)
            print('preview', round(total, 2), 'sec,', len(scenes), 'scenes')
            return
        work = out_path + '.work'
        os.makedirs(work, exist_ok=True)
        tmp = f'{work}/video_tmp.mp4'
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(spec.get('crf', 21)), '-pix_fmt', 'yuv420p',
                              '-vf', 'scale=1080:1920:flags=lanczos', tmp], stdin=subprocess.PIPE)
        n = int(round(total * FPS))
        t0 = time.time()
        B = 8
        for f0 in range(0, n, B):
            for jpg in eng.frames([(f0 + j) / FPS for j in range(min(B, n - f0))]):
                p.stdin.write(jpg)
            if f0 % (FPS * 10) < B:
                print(f'  {f0}/{n} frames, {time.time() - t0:.0f}s', flush=True)
        p.stdin.close()
        if p.wait() != 0:
            sys.exit('encode failed')
    finally:
        eng.close()
    import sfx as SFX
    SFX.build(sfx_events(scenes), total, f'{work}/sfx.wav')
    spec['_sfx'] = f'{work}/sfx.wav'
    spec.setdefault('sfx_volume', 0.35)
    if any('_wav' in sc for sc in scenes):
        import render as R
        R.mix_and_mux(spec, vdir, [sc['_start'] for sc in scenes], total, [os.path.abspath(tmp)], work, out_path)
    else:
        # no-voice formats (split): our own beat + SFX only
        beat = spec.get('beat', 'signature')
        subprocess.run([sys.executable, '-I', os.path.join(HERE, 'music.py'), beat, str(total), f'{work}/music.wav',
                        str(spec.get('seed', 0))], check=True)
        mv = spec.get('music_volume', 0.8)
        sv = spec.get('sfx_volume', 0.6)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{work}/music.wav', '-i', f'{work}/sfx.wav', '-filter_complex',
                        f'[0:a]loudnorm=I=-16:TP=-2,volume={mv}[m];[1:a]volume={sv}[s];[m][s]amix=inputs=2:normalize=0,'
                        f'atrim=0:{total},loudnorm=I=-14:TP=-1.5[a]', '-map', '[a]', '-ar', '44100', f'{work}/audio.wav'], check=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-i', f'{work}/audio.wav', '-map', '0:v', '-map', '1:a',
                        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out_path], check=True)
        print('rendered (no voice, music+sfx)', out_path, round(total, 1))


if __name__ == '__main__':
    a = sys.argv[1:]
    pv = a[a.index('--preview') + 1] if '--preview' in a else None
    fa = [float(x) for x in a[a.index('--frames') + 1].split(',')] if '--frames' in a else None
    render(a[0], a[1], a[2], pv, fa)
