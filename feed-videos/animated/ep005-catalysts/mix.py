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
                    'highpass=f=70,equalizer=f=200:t=q:w=1:g=2,acompressor=threshold=-22dB:ratio=2:attack=15:release=250',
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
put(sfx, whoosh, at('hook', 0)); put(sfx, pop, at('hook', .3))
put(sfx, whoosh, at('myth', 0)); put(sfx, buzz, at('myth', .2)); put(sfx, pop, at('myth', wt('myth', 'most')))
put(sfx, thud, at('myth', wt('myth', 'shoves'))); put(sfx, whoosh, at('myth', wt('myth', 'shoves') + .1)); put(sfx, whoosh, at('myth', wt('myth', 'shoves') + 1.1))
put(sfx, buzz, at('myth', wt('myth', 'doesnt')))
put(sfx, whoosh, at('hill', 0)); put(sfx, pop, at('hill', wt('hill', 'hill'))); put(sfx, whoosh, at('hill', wt('hill', 'activation') - .1)); put(sfx, pop, at('hill', wt('hill', 'activation')))
put(sfx, chime, at('hill', wt('hill', 'over')))
put(sfx, whoosh, at('twist', 0)); put(sfx, pop, at('twist', wt('twist', 'twist'))); put(sfx, whoosh, at('twist', wt('twist', 'lower') - .1)); put(sfx, chime, at('twist', wt('twist', 'lower')))
put(sfx, pop, at('twist', wt('twist', 'same'))); put(sfx, pop, at('twist', wt('twist', 'finish'))); put(sfx, pop, at('twist', wt('twist', 'smaller')))
put(sfx, whoosh, at('title', 0)); put(sfx, chime, at('title', .2))
put(sfx, whoosh, at('graph', 0)); put(sfx, pop, at('graph', wt('graph', 'catalyzed'))); put(sfx, pop, at('graph', wt('graph', 'lower'))); put(sfx, pop, at('graph', wt('graph', 'delta')))
put(sfx, whoosh, at('graph', wt('graph', 'exactly') - .1)); put(sfx, chime, at('graph', wt('graph', 'exactly')))
put(sfx, whoosh, at('example', 0)); put(sfx, pop, at('example', wt('example', 'enzymes'))); put(sfx, pop, at('example', wt('example', 'catalysts'))); put(sfx, pop, at('example', wt('example', 'body')))
put(sfx, whoosh, at('rule', 0))
for w in ('lower', 'same', 'used'): put(sfx, pop, at('rule', wt('rule', w)))
put(sfx, whoosh, at('callback', 0)); put(sfx, buzz, at('callback', wt('callback', 'pushed'))); put(sfx, whoosh, at('callback', wt('callback', 'lower') - .1)); put(sfx, chime, at('callback', wt('callback', 'lower')))
put(sfx, chime, at('cta', .1))
mixd = vt + mu + sfx; fo = int(1.2 * SR); mixd[-fo:] *= np.linspace(1, 0, fo); mixd = mixd / np.abs(mixd).max() * .89
w = wave.open('mix.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.stack([mixd, mixd], 1) * 32767).astype(np.int16).tobytes()); w.close()
open('list.txt', 'w').write(''.join(f"file 'seg_{b['id']}.mp4'\n" for b in tl)); print('total', round(TOTAL, 2))
