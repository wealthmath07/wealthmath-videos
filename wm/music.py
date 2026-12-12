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


def house_kick():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    fr = 48 + 140 * np.exp(-t / 0.025)
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.16)
    click = hp(np.random.default_rng(1).standard_normal(n), 3000) * np.exp(-t / 0.002) * 0.3
    return np.tanh(2.5 * s) + click


def stab(freqs, dur, cutoff=2200, d=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.08, 0.08):
            s += 2 * ((t * f * 2 ** (det / 12)) % 1) - 1
    return lp(s / (len(freqs) * 2), cutoff) * decay(n, d, 0.003)


def piano(freqs, dur, d=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        s += (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.2)
              + 0.25 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.08))
    return s / len(freqs) * decay(n, d, 0.002)


def house(seconds, rng, variant):
    """Upbeat 'rich' house: four-on-the-floor kick, offbeat open hats, claps on 2 & 4,
    offbeat bass, and chords that change by variant (deep / piano / funky)."""
    bpm = 124
    beat = 60 / bpm
    bar = beat * 4
    n = int((seconds + 2) * SR)
    drums, bass, keys = np.zeros(n), np.zeros(n), np.zeros(n)
    if variant == 'deep':      # Am9 - Fmaj9 - Cmaj9 - G6  (smooth, luxurious)
        prog = [[57, 60, 64, 67, 71], [53, 57, 60, 64, 67], [48, 52, 55, 59, 62], [55, 59, 62, 64, 67]]
        roots = [45, 41, 48, 43]
    elif variant == 'piano':   # C - G/B - Am - F  (bright, uplifting piano house)
        prog = [[60, 64, 67, 72], [59, 62, 67, 71], [57, 60, 64, 69], [53, 57, 60, 65]]
        roots = [48, 47, 45, 41]
    else:                      # funky: Dm7 - G7 - Cmaj7 - A7 (disco/funk house)
        prog = [[62, 65, 69, 72], [55, 59, 62, 65], [60, 64, 67, 71], [57, 61, 64, 67]]
        roots = [38, 43, 36, 45]
    k = house_kick()
    for b in range(int(seconds / bar) + 2):
        t0, ch = b * bar, prog[b % 4]
        fr = [midi(x) for x in ch]
        if variant == 'piano':
            for pos in (0, 1.5, 2.5, 3.0):
                add(keys, piano(fr, beat * 1.2), t0 + pos * beat, 0.5)
        elif variant == 'deep':
            add(keys, pad(fr, bar, 1100), t0, 0.35)
            for pos in (0.5, 1.75, 2.5, 3.5):
                add(keys, stab(fr, beat * 0.6, 1800, 0.18), t0 + pos * beat, 0.45)
        else:
            for pos in (0.5, 1.5, 2.25, 2.5, 3.5):
                add(keys, stab(fr, beat * 0.4, 3000, 0.12), t0 + pos * beat, 0.45)
        intro = b == 0
        r = midi(roots[b % 4])
        for q in range(4):
            if not intro:
                add(drums, k, t0 + q * beat, 0.95)
                add(drums, hat(rng, True), t0 + (q + 0.5) * beat, 0.22)
                bl = saw_pluck(r, beat * 0.45, 0.12) if variant == 'funky' else lp(bass808(r, beat * 0.45, 1.5), 600)
                add(bass, bl, t0 + (q + 0.5) * beat, 0.75)
                if variant == 'funky':
                    add(bass, saw_pluck(r * 2, beat * 0.2, 0.06), t0 + (q + 0.75) * beat, 0.4)
            for s16 in range(4):
                if s16 != 2:
                    add(drums, hat(rng), t0 + q * beat + s16 * beat / 4, 0.12 if s16 else 0.16)
        if not intro:
            add(drums, clap(rng), t0 + beat, 0.75)
            add(drums, clap(rng), t0 + 3 * beat, 0.75)
    keys = keys + 0.3 * reverb(keys, rng, 1.6, 0.45)
    # sidechain-style pump on keys/bass from the kick (the classic house 'breathing')
    t = (np.arange(n) / SR) % beat
    pump = 0.55 + 0.45 * np.clip(t / (beat * 0.6), 0, 1)
    return 0.95 * drums + 0.8 * bass * pump + 0.75 * keys * pump


def cinematic(seconds, rng, variant):
    """Soft cinematic bed like the viral explainer refs: slow felt-piano arpeggios over warm pads,
    a sub swell each bar, light ticking hats (from bar 3), lots of reverb. ~80 BPM."""
    beat = 60 / 80
    bar = beat * 4
    n = int((seconds + 3) * SR)
    keys, pads, low, perc = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    if variant == 'piano':      # Am - F - C - G  (hopeful, reflective)
        prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    else:                       # dark: Dm - Bb - F - C/E  (tense, moody)
        prog = [[50, 53, 57], [46, 50, 53], [53, 57, 60], [52, 55, 60]]
    for b in range(int(seconds / bar) + 2):
        t0, ch = b * bar, prog[b % 4]
        fr = [midi(x) for x in ch]
        add(pads, pad([f / 2 for f in fr] + [fr[0]], bar + 0.4, 700), t0, 0.5)
        add(low, np.sin(2 * np.pi * midi(ch[0] - 24) * np.arange(int(bar * SR)) / SR) * decay(int(bar * SR), 2.2, 0.3), t0, 0.35)
        arp = [fr[0] * 2, fr[1] * 2, fr[2] * 2, fr[1] * 2, fr[0] * 4, fr[2] * 2, fr[1] * 2, fr[2] * 2]
        for q, f in enumerate(arp):
            g = 0.32 if q % 2 == 0 else 0.22
            add(keys, piano([f], beat * 1.6, 0.9), t0 + q * beat / 2 + rng.uniform(0, 0.012), g)
        if b >= 2:
            for q in range(8):
                add(perc, hat(rng), t0 + q * beat / 2, 0.05 if q % 2 else 0.08)
            add(perc, lp(kick(True), 160), t0, 0.35)
            add(perc, lp(kick(True), 160), t0 + 2.5 * beat, 0.25)
    keys = lp(keys, 3200) + 0.55 * reverb(keys, rng, 3.0, 0.9)
    pads = pads + 0.4 * reverb(pads, rng, 3.0, 1.2)
    return 0.8 * keys + 0.6 * pads + 0.7 * low + perc


def cowbell(f, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * f * t)) + np.sign(np.sin(2 * np.pi * f * 1.48 * t))
    return bp(s, 500, 4000) * decay(n, 0.12, 0.001) * 0.5


def choir(freqs, dur):
    """'Aah' pad: detuned saws pushed through two vowel formants."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.15, 0, 0.15):
            s += 2 * ((t * f * 2 ** (det / 12) * (1 + 0.003 * np.sin(2 * np.pi * 5 * t))) % 1) - 1
    s = bp(s, 600, 1000) + 0.6 * bp(s, 1000, 1400)
    e = np.clip(np.minimum(t / 0.8, (dur - t) / 0.6), 0, 1)
    return s * e / (len(freqs) * 3)


def larp(seconds, rng, variant):
    """Dark 'larp edit' bed (original): slow, ominous, epic. 'dark' = choir + sub + sparse piano + trap hats;
    'phonk' = drift-phonk style: cowbell riff, distorted 808, hard clap. ~70 / 140 BPM."""
    beat = 60 / 70
    bar = beat * 4
    n = int((seconds + 3) * SR)
    pad_, mel, low, drums = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    prog = [[45, 48, 52], [41, 45, 48], [43, 47, 50], [40, 44, 47]]   # Am - F - G - E (harmonic minor tension)
    riff = [69, 72, 76, 74, 72, 71, 72, 69]
    for b in range(int(seconds / bar) + 2):
        t0, ch = b * bar, prog[b % 4]
        fr = [midi(x) for x in ch]
        add(pad_, choir([f * 2 for f in fr], bar + 0.5), t0, 0.6 if variant == 'dark' else 0.35)
        add(low, bass808(midi(ch[0] - 12), bar * 0.95, 1.4 if variant == 'dark' else 3.0), t0, 0.7)
        if variant == 'dark':
            for q in (0, 3, 6):
                add(mel, piano([midi(riff[(b * 3 + q) % 8] + 12)], beat * 2, 1.4), t0 + q * beat / 2, 0.28)
        else:
            for q in range(8):
                add(mel, cowbell(midi(riff[(q + b) % 8] - 12 + (12 if q in (3, 7) else 0)), beat / 2), t0 + q * beat / 2, 0.55)
        if b >= 1:
            for q in range(16):
                if variant == 'dark' and q % 2:
                    continue
                add(drums, hat(rng), t0 + q * beat / 4, 0.07 if q % 4 else 0.1)
            if variant == 'dark':
                add(drums, snare(rng), t0 + 2 * beat, 0.5)
                add(drums, kick(), t0, 0.6)
            else:
                add(drums, clap(rng), t0 + beat, 0.7)
                add(drums, clap(rng), t0 + 3 * beat, 0.7)
                for q in (0, 1.5, 2.5):
                    add(drums, kick(), t0 + q * beat, 0.8)
    pad_ = pad_ + 0.5 * reverb(pad_, rng, 3.5, 1.4)
    mel = mel + 0.5 * reverb(mel, rng, 2.5, 0.9)
    if variant == 'phonk':
        low = np.tanh(low * 2.5) * 0.6
    return 0.7 * pad_ + 0.8 * mel + 0.8 * low + 0.8 * drums


def signature(seconds, rng):
    """WEALTH MATH SIGNATURE BED (locked 12/2026). Matched to the 7 reference videos' measured music:
    ~94 BPM slow pulse, energy concentrated in sub (43-69 %) and low-mids, almost no midrange melody
    (5-17 %), airy highs (shimmer + soft hats). Dark, tense, cinematic. Gentle swell into the 2nd half,
    fade in 1.5 s / out 2.5 s. Original synthesis = no licensing issues."""
    beat = 60 / 97
    bar = beat * 4
    n = int((seconds + 3) * SR)
    sub, padb, air, perc, keys = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    roots = [33, 29, 31, 28]                       # A1 F1 G1 E1 (A minor, tense)
    chords = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]]
    nb = int(seconds / bar) + 2
    for b in range(nb):
        t0 = b * bar
        r, ch = roots[(b // 2) % 4], chords[(b // 2) % 4]
        build = min(1.0, max(0.0, (t0 / max(seconds, 1) - 0.35) / 0.45))
        t = np.arange(int(bar * SR)) / SR
        f = midi(r)
        drone = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t)
        add(sub, drone * np.clip(np.minimum(t / 0.5, (bar - t) / 0.4 + 0.6), 0, 1), t0, 0.55)
        for q in (0, 2):                            # heartbeat sub pulses
            add(sub, bass808(midi(r), beat * 1.2, 1.2), t0 + q * beat, 0.45 + 0.25 * build)
        add(padb, pad([midi(x - 12) for x in ch], bar + 0.6, 520), t0, 0.5)
        if b % 2 == 0:                              # sparse, deep, far-away piano note
            add(keys, piano([midi(ch[2] + 12)], bar * 1.5, 1.6), t0 + beat * 0.5, 0.16)
        # air: soft noise shimmer + light hats
        nz = rng.normal(0, 1, int(bar * SR))
        add(air, hp(nz, 6500) * 0.02 * (0.6 + 0.4 * np.sin(np.pi * t / bar)), t0, 1.0)
        if b >= 2:
            for q in range(8):
                add(perc, hat(rng), t0 + q * beat / 2, (0.05 if q % 2 else 0.07) * (0.6 + 0.6 * build))
            if build > 0.2:
                add(perc, lp(kick(True), 140), t0, 0.35 * build)
                add(perc, snare(rng), t0 + 2 * beat, 0.12 * build)
    padb = lp(padb, 900) + 0.5 * reverb(padb, rng, 3.5, 1.4)
    keys = keys + 0.8 * reverb(keys, rng, 3.5, 1.5)
    out = 0.32 * lp(sub, 220) + 1.9 * padb + 1.1 * keys + 17.0 * air + 7.5 * perc
    m = len(out)
    env = np.ones(m)
    fi, fo = int(1.5 * SR), int(2.5 * SR)
    env[:fi] = np.linspace(0, 1, fi)
    end = int(seconds * SR)
    env[max(end - fo, 0):end] = np.linspace(1, 0, min(fo, end))
    env[end:] = 0
    return out * env


STYLES = {'lux_trap': lux_trap, 'lofi': lofi, 'hype': hype,
          'house_deep': lambda s, r: house(s, r, 'deep'),
          'house_piano': lambda s, r: house(s, r, 'piano'),
          'house_funky': lambda s, r: house(s, r, 'funky'),
          'cinematic_piano': lambda s, r: cinematic(s, r, 'piano'),
          'cinematic_dark': lambda s, r: cinematic(s, r, 'dark'),
          'larp_dark': lambda s, r: larp(s, r, 'dark'),
          'larp_phonk': lambda s, r: larp(s, r, 'phonk'),
          'signature': lambda s, r: signature(s, r)}


# ---------- "slowed" family (original; 12/12): the slowed + reverb vibe of the beats Alfonso likes ----------
def slowed(base, seconds, rng, rate=0.82, wet=0.55, cutoff=7000):
    """Render `base` a bit longer, then play it back slower (pitch + tempo drop together, like 'slowed' edits),
    add a big wet reverb and a gentle top-end roll-off."""
    src = base(seconds * rate + 1, rng)
    n = int(seconds * SR)
    x = np.interp(np.arange(n) * rate, np.arange(len(src)), src)
    x = x + wet * reverb(x, rng, 3.2, 1.3)
    return lp(x, cutoff)


def dreamy(seconds, rng):
    """Original dreamy felt-piano + warm pad ('nostalgic game soundtrack' mood). ~66 BPM, no drums at first."""
    beat = 60 / 66
    bar = beat * 4
    n = int((seconds + 4) * SR)
    pno, pd, low, drums = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    prog = [[50, 54, 57, 61], [47, 50, 54, 57], [43, 47, 50, 54], [45, 49, 52, 57]]   # Dmaj7 - Bm7 - Gmaj7 - A
    arp = [0, 2, 1, 3, 2, 1, 3, 2]
    for b in range(int(seconds / bar) + 2):
        t0, ch = b * bar, prog[b % 4]
        add(pd, pad([midi(x) for x in ch], bar + 0.6, 700), t0, 0.45)
        add(low, bass808(midi(ch[0] - 24), bar * 0.9, 1.1), t0, 0.35)
        for q in range(8):
            if (b * 8 + q) % 7 == 5:
                continue                                   # leave little gaps, like a person playing
            add(pno, piano([midi(ch[arp[q]] + 12)], beat * 1.6, 1.6), t0 + q * beat / 2 + rng.uniform(0, 0.02), 0.32)
        if b >= 2:
            add(drums, kick(soft=True), t0, 0.35)
            add(drums, rim(rng), t0 + 2 * beat, 0.18)
    pno = pno + 0.7 * reverb(pno, rng, 3.0, 1.2)
    return 0.8 * pno + 0.6 * pd + 0.5 * low + 0.6 * drums


STYLES.update({
    'slowed_phonk': lambda s, r: slowed(lambda a, b: larp(a, b, 'phonk'), s, r, 0.8, 0.5, 6500),
    'slowed_dark': lambda s, r: slowed(lambda a, b: larp(a, b, 'dark'), s, r, 0.84, 0.6, 7000),
    'dreamy_piano': lambda s, r: slowed(dreamy, s, r, 0.92, 0.35, 8000),
    'slowed_signature': lambda s, r: slowed(signature, s, r, 0.85, 0.45, 7500),
})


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
