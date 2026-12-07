"""Original background beats, synthesized from scratch (no samples, no copyright issues).

Styles: lux_trap (luxury trap), lofi (chill lo-fi), hype (hard, energetic).
Usage: python3 -I wm/music.py <style> <seconds> <out.wav> [seed]
"""
import sys
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.io import wavfile

SR = 44100


def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


def decay(n, d, a=0.004):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = max(int(a * SR), 1)
    e[:na] *= np.linspace(0, 1, na)
    return e


def lp(x, hz, order=2):
    return sosfilt(butter(order, hz, 'low', fs=SR, output='sos'), x)


def hp(x, hz, order=2):
    return sosfilt(butter(order, hz, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


# ---------- instruments ----------
def bell(f, dur, d=0.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.15)
         + 0.15 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t / 0.08))
    return s * decay(n, d, 0.003)


def epiano(f, dur, d=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.3))
    s *= 1 + 0.15 * np.sin(2 * np.pi * 4.5 * t)
    return s * decay(n, d, 0.008)


def saw_pluck(f, dur, d=0.18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(2 * ((t * f * 2 ** (c / 1200)) % 1) - 1 for c in (-8, 0, 8)) / 3
    return lp(s, 2600) * decay(n, d, 0.002)


def pad(freqs, dur, cutoff=900):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.12):
            s += 2 * ((t * f * 2 ** (det / 12)) % 1) - 1
    s = lp(s, cutoff) / (len(freqs) * 3)
    e = np.clip(np.minimum(t / 0.4, (dur - t) / 0.3), 0, 1)
    return s * e


def bass808(f, dur, sat=2.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = f * (1 + 1.5 * np.exp(-t / 0.03))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.9)
    s = np.tanh(sat * s) / np.tanh(sat)
    na, rel = int(0.004 * SR), int(0.02 * SR)
    s[:na] *= np.linspace(0, 1, na)
    s[-rel:] *= np.linspace(1, 0, rel)
    return s


def kick(soft=False):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    fr = 50 + 110 * np.exp(-t / 0.04)
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / (0.12 if soft else 0.2))
    return np.tanh(2 * s) * (0.7 if soft else 1.0)


def clap(rng):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    s = bp(rng.standard_normal(n), 900, 5000)
    e = np.exp(-t / 0.09)
    for k in (0.0, 0.011, 0.022):
        e += 0.6 * np.exp(-np.clip(t - k, 0, None) / 0.008) * (t >= k)
    return s * e * 0.5


def snare(rng):
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05)
    noise = bp(rng.standard_normal(n), 1500, 8000) * np.exp(-t / 0.11)
    return 0.6 * tone + 0.8 * noise


def rim(rng):
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    return bp(rng.standard_normal(n), 1800, 3500) * np.exp(-t / 0.012) + 0.4 * np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.01)


def hat(rng, open_=False):
    n = int((0.25 if open_ else 0.06) * SR)
    t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 7500, 4) * np.exp(-t / (0.08 if open_ else 0.018))


def add(buf, sig, at, g=1.0):
    i = int(at * SR)
    if i >= len(buf) or i < 0:
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += g * sig[:j - i]


def reverb(x, rng, secs=1.8, d=0.5):
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / d)
    w = fftconvolve(x, ir)[:len(x)]
    return w / (np.max(np.abs(w)) + 1e-9) * np.max(np.abs(x))


# ---------- styles ----------
def lux_trap(seconds, rng):
    bpm = 140
    beat = 60 / bpm
    bar = beat * 4
    n = int((seconds + 2) * SR)
    drums, bass, keys = np.zeros(n), np.zeros(n), np.zeros(n)
    prog = [[53, 56, 60], [49, 53, 56], [56, 60, 63], [51, 55, 58]]   # Fm Db Ab Eb
    roots = [41, 37, 44, 39]
    for b in range(int(seconds / bar) + 2):
        t0, ch = b * bar, prog[b % 4]
        add(keys, pad([midi(x) for x in ch], bar), t0, 0.35)
        arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12, ch[2] + 12]
        for k, note in enumerate(arp):
            add(keys, bell(midi(note), beat * 1.5, 0.35), t0 + k * beat / 2, 0.22)
        if b == 0:
            continue
        r = midi(roots[b % 4])
        for pos, ln in [(0, 1.4), (1.5, 0.45), (2.5, 1.4)]:
            add(bass, bass808(r, ln * beat), t0 + pos * beat, 0.9)
        add(drums, clap(rng), t0 + 2 * beat, 0.9)
        for k in range(8):
            add(drums, hat(rng), t0 + k * beat / 2, 0.35 if k % 2 == 0 else 0.22)
        if b % 2 == 1:
            for k in range(6):
                add(drums, hat(rng), t0 + 3 * beat + k * beat / 6, 0.18)
        add(drums, hat(rng, True), t0 + 3.5 * beat, 0.15)
    keys = keys + 0.25 * reverb(keys, rng)
    return 0.9 * drums + 0.8 * bass + 0.7 * keys


def lofi(seconds, rng):
    bpm = 82
    beat = 60 / bpm
    bar = beat * 4
    sw = beat / 2 * 0.16  # swing
    n = int((seconds + 2) * SR)
    drums, bass, keys = np.zeros(n), np.zeros(n), np.zeros(n)
    prog = [[51, 55, 58, 62], [48, 51, 55, 58], [53, 56, 60, 63], [46, 50, 53, 56]]  # Ebmaj7 Cm7 Fm7 Bb7
    roots = [39, 36, 41, 34]
    for b in range(int(seconds / bar) + 2):
        t0, ch = b * bar, prog[b % 4]
        for k, note in enumerate(ch):
            add(keys, epiano(midi(note), bar, 1.2), t0 + k * 0.012, 0.22)
        add(keys, epiano(midi(ch[-1] + 12), beat * 2, 0.6), t0 + 2.5 * beat + sw, 0.12)
        if b == 0:
            continue
        r = midi(roots[b % 4])
        add(bass, lp(bass808(r, 1.8 * beat, 1.2), 400), t0, 0.7)
        add(bass, lp(bass808(r * 1.5, 0.8 * beat, 1.2), 400), t0 + 2.5 * beat + sw, 0.5)
        add(drums, kick(True), t0, 0.9)
        add(drums, kick(True), t0 + 2.5 * beat + sw, 0.7)
        add(drums, rim(rng), t0 + beat, 0.5)
        add(drums, rim(rng), t0 + 3 * beat, 0.5)
        for k in range(8):
            add(drums, hat(rng), t0 + k * beat / 2 + (sw if k % 2 else 0), 0.2 if k % 2 == 0 else 0.12)
    keys = lp(keys + 0.35 * reverb(keys, rng, 2.2, 0.7), 3200)
    crackle = np.zeros(n)
    idx = rng.integers(0, n, size=int(seconds * 18))
    crackle[idx] = rng.uniform(-1, 1, size=idx.size)
    crackle = hp(crackle, 2000) * 0.25 + lp(rng.standard_normal(n), 1200) * 0.01
    return 0.8 * drums + 0.8 * bass + 0.9 * keys + crackle


def hype(seconds, rng):
    bpm = 150
    beat = 60 / bpm
    bar = beat * 4
    n = int((seconds + 2) * SR)
    drums, bass, keys = np.zeros(n), np.zeros(n), np.zeros(n)
    prog = [[48, 51, 55], [44, 48, 51], [43, 46, 50], [44, 48, 51]]   # Cm Ab Gm Ab
    roots = [36, 32, 31, 32]
    lead = [72, 75, 74, 70, 72, 67, 70, 72]
    for b in range(int(seconds / bar) + 2):
        t0, ch = b * bar, prog[b % 4]
        add(keys, pad([midi(x) for x in ch], bar, 1400), t0, 0.3)
        for k in range(8):
            note = lead[(k + b * 3) % 8] - (12 if b % 4 == 3 and k > 4 else 0)
            add(keys, saw_pluck(midi(note), beat * 0.6), t0 + k * beat / 2, 0.16)
        if b == 0:
            continue
        r = midi(roots[b % 4])
        for pos, ln in [(0, 0.7), (0.75, 0.5), (1.5, 0.9), (2.5, 0.45), (3.0, 0.9)]:
            add(bass, bass808(r, ln * beat, 3.0), t0 + pos * beat, 0.85)
        add(drums, snare(rng), t0 + 2 * beat, 0.8)
        add(drums, clap(rng), t0 + 2 * beat, 0.5)
        for k in range(16):
            if b % 2 == 1 and k >= 12:
                for j in range(3):
                    add(drums, hat(rng), t0 + k * beat / 4 + j * beat / 12, 0.16)
            else:
                add(drums, hat(rng), t0 + k * beat / 4, 0.3 if k % 4 == 0 else 0.17)
        add(drums, hat(rng, True), t0 + 1.5 * beat, 0.15)
    keys = keys + 0.2 * reverb(keys, rng, 1.4, 0.4)
    return 0.95 * drums + 0.85 * bass + 0.6 * keys


STYLES = {'lux_trap': lux_trap, 'lofi': lofi, 'hype': hype}


def make(style, seconds, seed=0):
    rng = np.random.default_rng(seed)
    mix = STYLES[style](seconds, rng)[:int(seconds * SR)]
    fade = int(1.5 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix = np.tanh(1.2 * mix / (np.max(np.abs(mix)) + 1e-9)) * 0.9
    return np.stack([mix, mix], axis=1)


if __name__ == '__main__':
    style, secs, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    wavfile.write(out, SR, (make(style, secs, seed) * 32767).astype(np.int16))
