#!/usr/bin/env python3
"""Özgün, telifsiz arka plan müziği sentezler (numpy).

Kullanım: python3 musicgen.py <stil> <süre_sn> <çıktı.wav> [seed]
Stiller:
  epic     - sinematik trap: 808 bas, half-time davul, süper-saw pad, riser
  hype     - hızlı phonk/drill hissi: 4'lük kick, cowbell melodisi, distorted 808
  ambient  - duygusal: piyano arpej, geniş pad, davulsuz
"""
import sys, numpy as np, wave

SR = 48000
rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 7)

def note(n):  # MIDI -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)

def env(n, a=0.005, d=0.1, s=0.6, r=0.2, length=None):
    length = length or n
    t = np.arange(n) / SR
    e = np.ones(n) * s
    ai = int(a * SR); di = int(d * SR); ri = int(r * SR)
    e[:ai] = np.linspace(0, 1, ai) if ai else e[:ai]
    e[ai:ai + di] = np.linspace(1, s, len(e[ai:ai + di]))
    if ri and ri < n:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e

def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):  # tek kutuplu, yeterince hızlı kısa sinyallerde
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    return y

def lp_fast(x, cutoff, passes=2):
    # FFT tabanlı yumuşak alçak geçiren
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** (2 * passes))
    return np.fft.irfft(X, len(x))

def hp_fast(x, cutoff):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 - 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))

def saw(freq, n, detune=0.0):
    t = np.arange(n) / SR
    ph = (freq * (1 + detune) * t + rng.random()) % 1.0
    return 2 * ph - 1

def supersaw(freq, n, voices=7, spread=0.012):
    return sum(saw(freq, n, d) for d in np.linspace(-spread, spread, voices)) / voices

def kick(n=int(0.45 * SR), punch=1.0):
    t = np.arange(n) / SR
    f = 45 + 120 * np.exp(-t * 35)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7) * punch + 0.3 * np.sin(ph) * np.exp(-t * 60)

def snare(n=int(0.3 * SR)):
    t = np.arange(n) / SR
    noise = hp_fast(rng.standard_normal(n), 1500) * np.exp(-t * 18)
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    return 0.6 * noise + 0.5 * body

def clap(n=int(0.25 * SR)):
    t = np.arange(n) / SR
    x = hp_fast(rng.standard_normal(n), 1000)
    e = np.exp(-t * 25)
    for off in (0.0, 0.011, 0.022):
        i = int(off * SR); e[i:i + 200] += 0.6
    return x * e * 0.5

def hat(n=int(0.05 * SR), open_=False):
    if open_: n = int(0.25 * SR)
    t = np.arange(n) / SR
    return hp_fast(rng.standard_normal(n), 7000) * np.exp(-t * (14 if open_ else 90)) * 0.35

def b808(freq, n, dist=1.5):
    t = np.arange(n) / SR
    f = freq * (1 + 0.6 * np.exp(-t * 40))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = np.tanh(x * dist) / np.tanh(dist)
    return x * env(n, 0.003, 0.3, 0.75, 0.08)

def cowbell(freq, n=int(0.22 * SR)):
    t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * freq * t)) + np.sign(np.sin(2 * np.pi * freq * 1.48 * t))
    return lp_fast(x, 3500) * np.exp(-t * 14) * 0.25

def piano(freq, n):
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * freq * k * t) * (0.6 ** (k - 1)) * np.exp(-t * (2.5 + k)) for k in range(1, 6))
    return x * env(n, 0.003, 0.05, 1.0, 0.3)

def riser(n):
    t = np.linspace(0, 1, n)
    x = hp_fast(rng.standard_normal(n), 800) * t ** 2 * 0.25
    x += np.sin(2 * np.pi * np.cumsum(200 + 1800 * t ** 2) / SR) * t ** 3 * 0.12
    return x

def impact(n=int(2.0 * SR)):
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(30 + 60 * np.exp(-t * 6)) / SR) * np.exp(-t * 2.2)
    noise = lp_fast(rng.standard_normal(n), 1200) * np.exp(-t * 4) * 0.5
    return boom + noise

def place(buf, x, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf): return
    m = min(len(x), len(buf) - i)
    buf[i:i + m] += x[:m] * gain

def reverb(x, wet=0.25, decay=1.8):
    n = int(decay * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * (6.9 / decay))
    ir = lp_fast(ir, 5000)
    y = np.fft.irfft(np.fft.rfft(x, len(x) + n) * np.fft.rfft(ir, len(x) + n))[:len(x)]
    y /= np.max(np.abs(y)) + 1e-9
    return x * (1 - wet) + y * wet * np.max(np.abs(x))

# Akorlar (MIDI kök + minör/majör üçlüler)
PROG_EPIC = [(57, 'm'), (53, 'M'), (48, 'M'), (55, 'M')]   # Am F C G
PROG_DARK = [(52, 'm'), (52, 'm'), (48, 'M'), (50, 'M')]   # Em Em C D
PROG_AMB = [(53, 'M'), (48, 'M'), (57, 'm'), (55, 'M')]    # F C Am G

def triad(root, q):
    return [root, root + (3 if q == 'm' else 4), root + 7]

def gen(style, dur):
    n = int(dur * SR) + SR
    L = np.zeros(n); R = np.zeros(n)
    drums = np.zeros(n); bass = np.zeros(n); pad = np.zeros(n); lead = np.zeros(n); fx = np.zeros(n)

    if style == 'epic':
        bpm = 140; prog = PROG_EPIC
    elif style == 'hype':
        bpm = 150; prog = PROG_DARK
    else:
        bpm = 80; prog = PROG_AMB
    beat = 60 / bpm
    bar = 4 * beat
    intro = 2 * bar if style != 'ambient' else 0
    nbars = int(dur / bar) + 2

    for b in range(nbars):
        t0 = b * bar
        root, q = prog[b % len(prog)]
        chord = triad(root, q)
        bn = int(bar * SR)
        # Pad
        p = sum(supersaw(note(c + 12), bn) for c in chord) / 3
        p = lp_fast(p, 1400 if style != 'ambient' else 900) * env(bn, 0.3, 0.2, 0.9, 0.3)
        place(pad, p, t0, 0.55)
        if style == 'ambient':
            # piyano arpej (8'lik)
            seq = chord + [chord[1] + 12, chord[2] + 12, chord[1] + 12] + chord[1:]
            for k in range(8):
                place(lead, piano(note(seq[k % len(seq)] + 12), int(1.6 * SR)), t0 + k * beat / 2, 0.35)
            place(bass, b808(note(root - 12), bn, 1.0), t0, 0.35)
            continue
        in_drop = t0 >= intro
        # Bas
        if in_drop:
            if style == 'epic':
                for off, ln in ((0, 1.5), (1.5, 1.0), (2.5, 1.5)):
                    place(bass, b808(note(root - 24), int(ln * beat * SR)), t0 + off * beat, 0.9)
            else:
                for k in range(8):
                    if k in (0, 3, 6):
                        place(bass, b808(note(root - 24), int(beat * 1.4 * SR), 3.0), t0 + k * beat / 2, 0.85)
        # Davul
        if in_drop:
            if style == 'epic':  # half-time
                place(drums, kick(), t0, 1.0); place(drums, kick(), t0 + 2.5 * beat, 0.8)
                place(drums, snare(), t0 + 2 * beat, 0.8); place(drums, clap(), t0 + 2 * beat, 0.6)
                for k in range(16):
                    roll = (b % 2 == 1 and k >= 12)
                    if roll:
                        for r in range(3): place(drums, hat(), t0 + k * beat / 4 + r * beat / 12, 0.5)
                    else:
                        place(drums, hat(), t0 + k * beat / 4, 0.55 if k % 2 == 0 else 0.35)
            else:
                for k in range(4): place(drums, kick(punch=1.2), t0 + k * beat, 0.95)
                for k in (1, 3): place(drums, clap(), t0 + k * beat, 0.8)
                for k in range(8): place(drums, hat(open_=(k % 2 == 1)), t0 + k * beat / 2, 0.35)
                # cowbell melodisi
                mel = [chord[0] + 24, chord[2] + 24, chord[1] + 24, chord[2] + 24, chord[0] + 24, chord[1] + 24, chord[0] + 24, chord[2] + 12]
                for k in range(8):
                    if k != 5: place(lead, cowbell(note(mel[k])), t0 + k * beat / 2, 0.9)
        else:
            # intro: filtreli plucks
            for k in range(8):
                c = chord[k % 3] + 24
                x = saw(note(c), int(0.25 * SR)) * np.exp(-np.arange(int(0.25 * SR)) / SR * 12)
                place(lead, lp_fast(x, 2500), t0 + k * beat / 2, 0.25)
    if style != 'ambient':
        rn = int(intro * SR)
        place(fx, riser(rn), 0, 0.9)
        place(fx, impact(), intro, 0.8)

    pad = reverb(pad, 0.35, 2.5); lead = reverb(lead, 0.3, 1.6)
    # stereo: pad ve lead geniş, bas/davul ortada
    d = int(0.012 * SR)
    pad_r = np.roll(pad, d); lead_r = np.roll(lead, d // 2)
    L = drums + bass + pad + lead + fx
    R = drums + bass + pad_r + lead_r + fx
    st = np.stack([L, R], 1)[: int(dur * SR)]
    # yumuşak limiter + giriş/çıkış
    st = np.tanh(st * 1.2)
    st /= np.max(np.abs(st)) + 1e-9
    st *= 0.89
    fo = int(1.5 * SR); st[-fo:] *= np.linspace(1, 0, fo)[:, None]
    fi = int(0.05 * SR); st[:fi] *= np.linspace(0, 1, fi)[:, None]
    return st

def save(st, path):
    pcm = (st * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

if __name__ == '__main__':
    style, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    save(gen(style, dur), out)
    print('OK', out)
