"""Synthesized sound effects (no samples): whoosh, pop, tick, ching, boom, riser, ding, scratch.
build(events, total, path) renders a list of (time_sec, kind, gain) to a stereo WAV."""
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 44100
_rng = np.random.default_rng(5)


def _env(n, a, d):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = max(int(a * SR), 1)
    e[:na] *= np.linspace(0, 1, na)
    return e


def _bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)


def _lp(x, hz):
    return sosfilt(butter(2, hz, 'low', fs=SR, output='sos'), x)


def whoosh(dur=0.38):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    noise = _rng.standard_normal(n)
    lo, hi = _bp(noise, 300, 1500), _bp(noise, 1500, 6000)
    mix = lo * (1 - t) + hi * t           # sweep upward
    env = np.sin(np.pi * t) ** 1.5
    return mix * env * 0.9


def pop():
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t / 0.02) + 380
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.001, 0.025)
    return s * 0.9


def tick():
    n = int(0.03 * SR)
    return _bp(_rng.standard_normal(n), 2500, 7000) * _env(n, 0.0005, 0.004) * 0.8


def ching():
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 2093 * t) * np.exp(-t / 0.25) + 0.7 * np.sin(2 * np.pi * 2637 * t) * np.exp(-t / 0.3)
         + 0.4 * np.sin(2 * np.pi * 3136 * t) * np.exp(-t / 0.2))
    click = _bp(_rng.standard_normal(n), 3000, 9000) * np.exp(-t / 0.01)
    return (0.5 * s + 0.6 * click) * 0.7


def boom():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    f = 45 + 60 * np.exp(-t / 0.05)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35)
    s += _lp(_rng.standard_normal(n), 400) * np.exp(-t / 0.12) * 0.5
    return np.tanh(1.8 * s) * 0.9


def riser(dur=1.2):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    noise = _rng.standard_normal(n)
    s = _bp(noise, 500, 2000) * (1 - t) + _bp(noise, 2000, 8000) * t
    tone = np.sin(2 * np.pi * np.cumsum(200 + 900 * t ** 2) / SR) * 0.25
    return (s * 0.7 + tone) * t ** 2 * 0.8


def ding():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1568 * t) + 0.3 * np.sin(2 * np.pi * 3136 * t)) * np.exp(-t / 0.18) * 0.5


def scratch():
    n = int(0.25 * SR)
    t = np.linspace(0, 1, n)
    s = _bp(_rng.standard_normal(n), 1800, 5000) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * t))
    return s * np.sin(np.pi * t) * 0.7


def vzyee(dur=0.32):
    """The meme 'vzyee/vwoop' zap: fast upward pitch sweep, buzzy, with a wobble."""
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    f = 180 * (2 ** (5.2 * t ** 0.8)) * (1 + 0.06 * np.sin(2 * np.pi * 34 * t * dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.tanh(2.5 * (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)))
    s += 0.25 * _bp(_rng.standard_normal(n), 2000, 8000) * t
    env = np.minimum(1, t * 25) * (1 - t) ** 0.6
    return s * env * 0.55


def record():
    """Record-scratch stop: two quick noisy pitch swipes down."""
    out = []
    for dur, a in ((0.11, 1.0), (0.16, 0.8)):
        n = int(dur * SR)
        t = np.linspace(0, 1, n)
        f = 2600 * (1 - 0.8 * t) + 200
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = np.sign(np.sin(ph)) * 0.3 + _bp(_rng.standard_normal(n), 900, 5000)
        out.append(s * np.sin(np.pi * t) * a)
        out.append(np.zeros(int(0.02 * SR)))
    return np.concatenate(out) * 0.6


def bonk():
    """Cartoon 'bonk': hollow wood hit with a falling pitch."""
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 520 * np.exp(-t / 0.08) + 160
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 2.7) / SR) * np.exp(-t / 0.03)
    return np.tanh(2 * s) * np.exp(-t / 0.09) * 0.7


def slide(up=True, dur=0.45):
    """Slide whistle (up = rising, used for 'number goes up'; down for fails)."""
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    f = (500 + 1300 * t) if up else (1800 - 1400 * t)
    f = f * (1 + 0.015 * np.sin(2 * np.pi * 6 * t * dur))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.2 * _bp(_rng.standard_normal(n), 800, 3000)
    return s * np.sin(np.pi * t) ** 0.5 * 0.45


def bling():
    """Sparkle 'bling' for wins/money: fast rising arpeggio of bell tones."""
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k, hz in enumerate((1319, 1568, 2093, 2637, 3136)):
        i = int(k * 0.045 * SR)
        tt = t[:n - i]
        s[i:] += np.sin(2 * np.pi * hz * tt) * np.exp(-tt / 0.22)
    return s * 0.28


def swish():
    n = int(0.16 * SR)
    t = np.linspace(0, 1, n)
    return _bp(_rng.standard_normal(n), 2500, 9000) * np.sin(np.pi * t) ** 2 * 0.9


SOUNDS = {'whoosh': whoosh, 'pop': pop, 'tick': tick, 'ching': ching, 'boom': boom,
          'riser': riser, 'ding': ding, 'scratch': scratch, 'vzyee': vzyee, 'record': record,
          'bonk': bonk, 'slideup': lambda: slide(True), 'slidedown': lambda: slide(False),
          'bling': bling, 'swish': swish}


def build(events, total, path):
    n = int((total + 1) * SR)
    buf = np.zeros(n)
    cache = {}
    for at, kind, gain in events:
        if kind not in cache:
            cache[kind] = SOUNDS[kind]()
        s = cache[kind]
        i = int(max(at, 0) * SR)
        if i >= n:
            continue
        j = min(n, i + len(s))
        buf[i:j] += gain * s[:j - i]
    buf = buf[:int(total * SR)]
    peak = np.max(np.abs(buf)) or 1
    buf = buf / max(peak, 1.0) * 0.9
    st = np.stack([buf, buf], axis=1)
    wavfile.write(path, SR, (st * 32767).astype(np.int16))
