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
x = T(.12); pop = (np.sin(2 * np.pi * (500 + 900 * x / .12) * x) * np.exp(-x / .03) * .14).astype(np.float32)
x = T(1.2); chime = ((np.sin(2 * np.pi * 1046.5 * x) + .7 * np.sin(2 * np.pi * 1318.5 * x)) * np.exp(-x / .35) * .07).astype(np.float32)
x = T(.35); buzz = (np.sign(np.sin(2 * np.pi * 120 * x)) * np.exp(-x / .15) * .05).astype(np.float32)
x = T(.5); whoosh = (np.random.default_rng(3).standard_normal(len(x)) * np.sin(np.pi * x / .5) ** 2 * .03).astype(np.float32)
x = T(.4); thud = (np.sin(2 * np.pi * (60 + 80 * np.exp(-x / .04)) * x) * np.exp(-x / .1) * .35).astype(np.float32)
sfx = np.zeros(N, np.float32); B = {b['id']: b for b in tl}
def at(bid, t): return B[bid]['t0'] + t
wt = lambda bid, w, n=0: anim.wt(B[bid], w, n)
x = T(.05); tick = (np.sin(2 * np.pi * 1800 * x) * np.exp(-x / .012) * .12).astype(np.float32)
P = lambda bid, w, snd=None, d=0., n=0: put(sfx, snd if snd is not None else pop, at(bid, wt(bid, w, n) + d))
x = T(.25); crack = (np.random.default_rng(9).standard_normal(len(x)) * np.exp(-x / .025) * .22).astype(np.float32) + thud[:len(x)] * .6
x = T(.6); fizz = (np.random.default_rng(9).standard_normal(len(x)) * np.exp(-x / .2) * .05).astype(np.float32)
splash = (np.random.default_rng(4).standard_normal(int(.5 * SR)) * np.exp(-T(.5) / .09) * .12).astype(np.float32)
put(sfx, whoosh, at('moment', .0)); put(sfx, crack, at('moment', .05)); put(sfx, fizz, at('moment', .3)); P('moment', 'white', chime)
P('why', 'heres'); P('why', 'unfolds', chime); P('why', 'proteins')
put(sfx, whoosh, at('bridge', 0)); P('bridge', 'denaturation', chime)
put(sfx, whoosh, at('big', 0)); P('big', 'shape'); P('big', 'job', chime)
put(sfx, whoosh, at('quiz', 0)); P('quiz', 'clear')
for k in range(3): put(sfx, tick, at('quiz', B['quiz']['lead'] + B['quiz']['dur'] + .05 + (B['quiz']['D'] - B['quiz']['lead'] - B['quiz']['dur'] - .15) * k / 3))
put(sfx, whoosh, at('answer', 0)); P('answer', 'no', chime); P('answer', 'tangled')
put(sfx, whoosh, at('hook2', 0)); put(sfx, pop, at('hook2', .2)); P('hook2', 'exam'); P('hook2', 'holds', chime)
put(sfx, whoosh, at('chain', 0)); P('chain', 'folded'); P('chain', 'amino', chime)
put(sfx, whoosh, at('bonds', 0)); P('bonds', 'weak'); P('bonds', 'hydrogen', chime)
put(sfx, whoosh, at('heat', 0)); P('heat', 'heat'); P('heat', 'ph'); P('heat', 'breaks', crack)
put(sfx, whoosh, at('title', 0)); put(sfx, chime, at('title', .2)); P('title', 'denaturation')
put(sfx, whoosh, at('rule', 0)); P('rule', 'lost', buzz); P('rule', 'order', chime)
put(sfx, whoosh, at('callback', 0)); P('callback', 'pan', fizz); P('callback', 'clumped', chime)
put(sfx, whoosh, at('cta', 0)); put(sfx, chime, at('cta', .1))
mixd = vt + mu + sfx; fo = int(1.2 * SR); mixd[-fo:] *= np.linspace(1, 0, fo); mixd = mixd / np.abs(mixd).max() * .89
w = wave.open('mix.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.stack([mixd, mixd], 1) * 32767).astype(np.int16).tobytes()); w.close()
open('list.txt', 'w').write(''.join(f"file 'seg_{b['id']}.mp4'\n" for b in tl)); print('total', round(TOTAL, 2))
