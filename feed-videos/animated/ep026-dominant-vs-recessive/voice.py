# Voice v2 (Dec 1, 2026) + PH phoneme map (big A / little a read as letters, AP). Each SENTENCE whole, ±3% speed, 0.30–0.38 s breaths.
# 0.30–0.38 s breaths between sentences, gentle loudness matching. PH fixes a lone "A" and "polymerase".
import json, re, random
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import BEATS, PH

K = Kokoro('/home/claude/kk/kokoro-v1.0.onnx', '/home/claude/kk/voices-v1.0.bin')
VOICE = K.get_voice_style('am_michael') * .55 + K.get_voice_style('am_fenrir') * .45   # approved male blend
SPEED = 0.95
rng = random.Random(5)
PAT = re.compile(r'\b(' + '|'.join(re.escape(k) for k in sorted(PH, key=len, reverse=True)) + r')\b')   # whole words only
def phon(s):
    if not PH: return K.tokenizer.phonemize(s, 'en-us')
    out = []
    for p in PAT.split(s):
        if not p.strip(): continue
        out.append(PH[p] if p in PH else K.tokenizer.phonemize(p, 'en-us'))
    return re.sub(r'\s+', ' ', ' '.join(out)).strip()

out = []
for bid, text in BEATS:
    chunks = [c.strip() for c in re.split(r'(?<=[.?!:])\s+', text.replace('...', ',')) if c.strip()]
    parts, words, t = [], [], 0.0
    for i, c in enumerate(chunks):
        sp = SPEED * rng.uniform(.97, 1.03)
        print("   ", phon(c)); raw, SR = K.create(phon(c), voice=VOICE, speed=sp, lang='en-us', is_phonemes=True)
        idx = np.where(np.abs(raw) > .01)[0]; a = raw[max(0, idx[0] - 240): idx[-1] + 900]
        g = .11 / (np.sqrt(np.mean(a ** 2)) + 1e-9); a = (a * (1 + .6 * (g - 1))).astype(np.float32)   # partial match only
        L = len(a) / SR
        ws = c.split()
        wt = [len(re.sub(r'\W', '', w)) + 2 + (4 if re.search(r'[,:]$', w) else 0) for w in ws]
        acc = 0; tot = sum(wt)
        for w, x in zip(ws, wt):
            words.append((w, t + L * acc / tot, t + L * (acc + x) / tot)); acc += x
        parts.append(a); t += L
        if i < len(chunks) - 1:
            gap = .30 + rng.uniform(0, .08); parts.append(np.zeros(int(gap * SR), np.float32)); t += gap
    a = np.concatenate(parts)
    sf.write(f'v_{bid}.wav', a, SR)
    out.append({'id': bid, 'text': text, 'dur': len(a) / SR, 'words': words, 'sr': SR})
    print(bid, round(len(a) / SR, 2))
json.dump(out, open('voice.json', 'w'), indent=1)
tot = sum(b['dur'] for b in out); nw = sum(len(b['text'].split()) for b in out)
print('total', round(tot, 1), 'words', nw, 'wpm', round(nw / tot * 60, 1))
