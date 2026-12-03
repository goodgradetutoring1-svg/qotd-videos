import subprocess, wave
import numpy as np, soundfile as sf
import anim, music
SR = 44100
tl = anim.timeline(); TOTAL = sum(b['D'] for b in tl); N = int((TOTAL + .1) * SR)
def resample(a, sr): return np.interp(np.arange(int(len(a) * SR / sr)) / SR, np.arange(len(a)) / sr, a).astype(np.float32)
def put(track, sig, t0):
    i = int(t0 * SR); n = min(len(sig), N - i)
    if n > 0 and i >= 0: track[i:i + n] += sig[:n]
vt = np.zeros(N, np.float32)
for b in tl:
    a, sr = sf.read(f"v_{b['id']}.wav", dtype='float32'); put(vt, resample(a, sr), b['t0'] + b['lead'])
pcm = (np.clip(vt, -1, 1) * 32767).astype(np.int16).tobytes()
r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                    'highpass=f=70,equalizer=f=180:t=q:w=1:g=2.5,equalizer=f=6500:t=q:w=1.5:g=-2,acompressor=threshold=-22dB:ratio=2:attack=15:release=250,aecho=0.85:0.9:23|41:0.10|0.06',
                    '-f', 's16le', '-'], input=pcm, capture_output=True).stdout
o = np.frombuffer(r, np.int16).astype(np.float32) / 32768; vt = np.zeros(N, np.float32); vt[:min(N, len(o))] = o[:N]
mu = np.zeros(N, np.float32); bed = music.lofi_rhodes(TOTAL + .1); mu[:min(N, len(bed))] = bed[:N]
mu = mu / (np.abs(mu).max() + 1e-9) * .2
env = np.convolve(np.abs(vt), np.ones(int(.12 * SR)) / int(.12 * SR), mode='same')
mu *= np.convolve(1 - .6 * np.clip(env / .05, 0, 1), np.ones(int(.2 * SR)) / int(.2 * SR), mode='same')
def T(d): return np.arange(int(d * SR)) / SR
# 8-bit flavoured cues (square-wave blips)
def sq(f, d, decay, g): x = T(d); return (np.sign(np.sin(2 * np.pi * f * x)) * np.exp(-x / decay) * g).astype(np.float32)
x = T(.12); pop = (np.sin(2 * np.pi * (500 + 900 * x / .12) * x) * np.exp(-x / .03) * .14).astype(np.float32)
chime = np.concatenate([sq(784, .09, .08, .045), sq(1046.5, .09, .08, .045), sq(1318.5, .3, .12, .045)])
buzz = sq(110, .35, .15, .05)
blip = sq(880, .08, .03, .05)
x = T(.5); whoosh = (np.random.default_rng(3).standard_normal(len(x)) * np.sin(np.pi * x / .5) ** 2 * .03).astype(np.float32)
x = T(.4); thud = (np.sin(2 * np.pi * (60 + 80 * np.exp(-x / .04)) * x) * np.exp(-x / .1) * .35).astype(np.float32)
sfx = np.zeros(N, np.float32); B = {b['id']: b for b in tl}
def at(bid, t): return B[bid]['t0'] + t
wt = lambda bid, w, n=0: anim.wt(B[bid], w, n)
P = lambda bid, w, snd=None, d=0., n=0: put(sfx, snd if snd is not None else pop, at(bid, wt(bid, w, n) + d))
for bid in B: put(sfx, whoosh, at(bid, 0))
put(sfx, blip, at('hook', .05)); put(sfx, thud, at('hook', .85)); P('hook', 'stop', buzz)
P('big', 'natural', chime); P('big', 'population')
P('quiz', 'learn'); P('quiz', 'already')
Dq = B['quiz']['D']
for k in range(3): put(sfx, blip, at('quiz', Dq - 3.0 + k))
P('answer', 'already', chime); put(sfx, buzz, at('answer', .05)); P('answer', 'killed', thud)
P('hook2', 'exam'); P('hook2', 'how', chime)
P('vary', 'random'); P('vary', 'different', chime)
P('select', 'gene', chime)
P('multiply', 'dies', thud); P('multiply', 'multiply', blip); P('multiply', 'multiply', blip, .4)
P('shift', 'most', pop)
put(sfx, chime, at('title', .2))
P('rule', 'individuals', buzz, .2); P('rule', 'populations', chime, .2)
P('callback', 'selected', chime)
put(sfx, chime, at('cta', .1))
mixd = vt + mu + sfx; fo = int(1.2 * SR); mixd[-fo:] *= np.linspace(1, 0, fo); mixd = mixd / np.abs(mixd).max() * .89
w = wave.open('mix.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.stack([mixd, mixd], 1) * 32767).astype(np.int16).tobytes()); w.close()
open('list.txt', 'w').write(''.join(f"file 'seg_{b['id']}.mp4'\n" for b in tl)); print('total', round(TOTAL, 2))
