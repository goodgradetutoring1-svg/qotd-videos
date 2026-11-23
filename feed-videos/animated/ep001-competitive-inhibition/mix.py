import subprocess, wave, json
import numpy as np, soundfile as sf
import anim, music

SR = 44100
tl = anim.timeline(); TOTAL = sum(b['D'] for b in tl)
N = int((TOTAL + .1) * SR)

def resample(a, sr): return np.interp(np.arange(int(len(a) * SR / sr)) / SR, np.arange(len(a)) / sr, a).astype(np.float32)
def put(track, sig, t0):
    i = int(t0 * SR); n = min(len(sig), N - i)
    if n > 0: track[i:i + n] += sig[:n]

# voice
vt = np.zeros(N, np.float32)
for b in tl:
    a, sr = sf.read(f"v_{b['id']}.wav", dtype='float32'); put(vt, resample(a, sr), b['t0'] + b['lead'])
pcm = (np.clip(vt, -1, 1) * 32767).astype(np.int16).tobytes()
r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                    'highpass=f=70,equalizer=f=200:t=q:w=1:g=2,acompressor=threshold=-22dB:ratio=2:attack=15:release=250',
                    '-f', 's16le', '-'], input=pcm, capture_output=True).stdout
o = np.frombuffer(r, np.int16).astype(np.float32) / 32768; vt = np.zeros(N, np.float32); vt[:min(N, len(o))] = o[:N]

# music: approved lofi_rhodes bed, ducked under the voice
mu = np.zeros(N, np.float32); bedsig = music.lofi_rhodes(TOTAL + .1); mu[:min(N, len(bedsig))] = bedsig[:N]
mu = mu / (np.abs(mu).max() + 1e-9) * .2
env = np.convolve(np.abs(vt), np.ones(int(.12 * SR)) / int(.12 * SR), mode='same')
mu *= np.convolve(1 - .6 * np.clip(env / .05, 0, 1), np.ones(int(.2 * SR)) / int(.2 * SR), mode='same')

# sound effects
x = np.arange(int(.08 * SR)) / SR
click = (np.sin(2 * np.pi * 2400 * x) * np.exp(-x / .006) * .25 + np.sin(2 * np.pi * 900 * x) * np.exp(-x / .015) * .15).astype(np.float32)
x = np.arange(int(1.2 * SR)) / SR
chime = ((np.sin(2 * np.pi * 1046.5 * x) + .7 * np.sin(2 * np.pi * 1318.5 * x)) * np.exp(-x / .35) * .07).astype(np.float32)
x = np.arange(int(.35 * SR)) / SR
buzz = (np.sign(np.sin(2 * np.pi * 120 * x)) * np.exp(-x / .15) * .05).astype(np.float32)
x = np.arange(int(.6 * SR)) / SR
whoosh = (np.random.default_rng(3).standard_normal(len(x)) * np.sin(np.pi * x / .6) ** 2 * .035).astype(np.float32)
sfx = np.zeros(N, np.float32); B = {b['id']: b for b in tl}
def at(bid, t): return B[bid]['t0'] + t
put(sfx, click, at('hook', .8)); put(sfx, buzz, at('hook', 1.45))
D = B['normal']['D']; cyc = (D - .2) / 3
for k in range(3):
    put(sfx, click, at('normal', .05 + k * cyc + cyc * .55)); put(sfx, chime, at('normal', .05 + k * cyc + cyc * .6))
D = B['stranger']['D']; put(sfx, click, at('stranger', D * .45 + .4)); put(sfx, buzz, at('stranger', D * .45 + .6))
D = B['crowd']['D']; put(sfx, whoosh, at('crowd', D * .42)); put(sfx, click, at('crowd', D * .64)); put(sfx, chime, at('crowd', D * .67))
put(sfx, whoosh, at('title', .05))
D = B['science']['D']; put(sfx, chime, at('science', D * .34)); put(sfx, click, at('science', D * .66)); put(sfx, buzz, at('science', D * .82))
D = B['statin']['D']; put(sfx, click, at('statin', D * .55))
put(sfx, chime, at('cta', .1))

mix = vt + mu + sfx
fo = int(1.2 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
mix = mix / np.abs(mix).max() * .89
w = wave.open('mix.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes()); w.close()
open('list.txt', 'w').write(''.join(f"file 'seg_{b['id']}.mp4'\n" for b in tl))
print('total', round(TOTAL, 2))
