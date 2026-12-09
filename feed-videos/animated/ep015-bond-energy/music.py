# Approved 'lofi_rhodes' bed (from feed-videos/music_beds_2026-11-18.py), trimmed to that style.
import numpy as np
from scipy.signal import lfilter, fftconvolve
SR = 44100; R = np.random.default_rng(7)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def T(n): return np.arange(n) / SR
def rhodes(m, dur, amp):
    n = int(dur * SR); t = T(n); f = hz(m)
    s = np.sin(2 * np.pi * f * t + .8 * np.exp(-t / .3) * np.sin(2 * np.pi * f * t)) * (1 + .12 * np.sin(2 * np.pi * 4.5 * t))
    return (s * np.minimum(1, t / .006) * np.exp(-t / 1.4) * amp).astype(np.float32)
def kick(amp=.5): t = T(int(.3 * SR)); return (np.sin(2 * np.pi * (45 + 70 * np.exp(-t / .03)) * t) * np.exp(-t / .12) * amp).astype(np.float32)
def snare(amp=.18): t = T(int(.2 * SR)); s = R.standard_normal(len(t)); s = lfilter([1, -1], [1], s); return ((s * .6 + np.sin(2 * np.pi * 190 * t)) * np.exp(-t / .06) * amp).astype(np.float32)
def hat(amp=.05): t = T(int(.06 * SR)); s = np.diff(np.concatenate([[0], R.standard_normal(len(t))])); return (s * np.exp(-t / .012) * amp).astype(np.float32)
def reverb(x, wet=.12, dec=1.6):
    t = T(int(dec * SR)); ir = R.standard_normal(len(t)) * np.exp(-t / (dec / 5)); ir = lfilter([.3], [1, -.7], ir); ir /= np.abs(ir).sum() / 8
    return x + wet * fftconvolve(x, ir)[:len(x)]
def lofi_rhodes(total):
    N = int((total + 2) * SR); out = np.zeros(N, np.float32)
    def add(sig, t0):
        i = int(t0 * SR)
        if 0 <= i < N: out[i:i + len(sig)] += sig[:N - i]
    bpm = 82; b = 60 / bpm; prog = [[60, 64, 67, 71], [57, 60, 64, 67], [62, 65, 69, 72], [55, 59, 62, 65]]
    for bar in range(int(total / (4 * b)) + 1):
        t0 = bar * 4 * b; ch = prog[bar % 4]
        for j, n in enumerate(ch): add(rhodes(n, 4 * b, .06), t0 + j * .02)
        add(rhodes(ch[0] - 12, 2 * b, .08), t0); add(rhodes(ch[2] + 12, b, .03), t0 + 2.5 * b)
        for k in range(8): add(hat(.035), t0 + k * b / 2 + (.03 if k % 2 else 0))
        add(kick(.45), t0); add(kick(.35), t0 + 2.5 * b); add(snare(.12), t0 + b); add(snare(.12), t0 + 3 * b)
    out += ((R.random(N) < .0004) * R.uniform(-.15, .15, N)).astype(np.float32) * .3
    out = reverb(out)[:int(total * SR)]
    fo = int(1.5 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    return (out / np.abs(out).max() * .8).astype(np.float32)
