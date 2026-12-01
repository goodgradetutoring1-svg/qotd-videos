import json, re, random
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import BEATS

K = Kokoro('/home/claude/kk/kokoro-v1.0.onnx', '/home/claude/kk/voices-v1.0.bin')
VOICE = K.get_voice_style('am_michael') * .55 + K.get_voice_style('am_fenrir') * .45   # approved male blend
SPEED = 1.10
rng = random.Random(5)

out = []
for bid, text in BEATS:
    chunks = [c.strip() for c in text.replace('... ', '...|').split('|') if c.strip()]
    parts, words, t = [], [], 0.0
    for i, c in enumerate(chunks):
        raw, SR = K.create(c, voice=VOICE, speed=SPEED, lang='en-us')
        idx = np.where(np.abs(raw) > .01)[0]; a = raw[max(0, idx[0] - 240): idx[-1] + 480]
        a = (a * (.11 / (np.sqrt(np.mean(a ** 2)) + 1e-9))).astype(np.float32)
        L = len(a) / SR
        ws = c.split()
        wt = [len(re.sub(r'\W', '', w)) + 2 + (3 if re.search(r'[,.?!]$', w) else 0) for w in ws]
        acc = 0; tot = sum(wt)
        for w, x in zip(ws, wt):
            words.append((w, t + L * acc / tot, t + L * (acc + x) / tot)); acc += x
        parts.append(a); t += L
        if i < len(chunks) - 1:
            g = .07 + rng.uniform(0, .04); parts.append(np.zeros(int(g * SR), np.float32)); t += g
    a = np.concatenate(parts)
    sf.write(f'v_{bid}.wav', a, SR)
    out.append({'id': bid, 'text': text, 'dur': len(a) / SR, 'words': words, 'sr': SR})
    print(bid, round(len(a) / SR, 2))
json.dump(out, open('voice.json', 'w'), indent=1)
print('total', round(sum(b['dur'] for b in out), 1))
