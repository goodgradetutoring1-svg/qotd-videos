# Animated story videos (approved by Brandon, Nov 22, 2026)

Brandon liked the first one ("I like this a lot") and asked for one every 2 days.
Episode 001 (competitive inhibition, lock and keys) is the model: `ep001-competitive-inhibition/`.

## The format
- A short, odd, ORIGINAL visual story first (a metaphor told with simple characters), then the concept name as a title card, then the real science or math, then an exam takeaway, a callback to the opening, and a save CTA.
- Beat order (ep001): hook (moving on frame 0) → story 3–4 beats → TITLE card → real science with labels → real-world example → exam rule card → callback line → end card.
- 50–65 s. MALE natural voice (am_michael 55% + am_fenrir 45%, speed .93), the approved lofi_rhodes bed ducked under the voice, soft click/chime/buzz effects.
- Captions: phrase-at-a-time (up to 4 words) high on screen (y≈470), the word being spoken in gold, upcoming words dimmed. No captions on the title card or end card.
- Look: flat, muted illustration on a dark navy night/plain background; thin dark outlines; palette = night navy, teal, gold, gray, cream, a little red for "wrong"; Inter font; small "THE GOOD GRADE" label at the top. Draw with Cairo (anti-aliased) at 1080x1920, 30 fps.
- Characters are simple shape-drawn objects with dot eyes (keys, a padlock, molecules, numbers...). No people, no AI teacher, no recurring mascot: new characters each episode (a running visual gag like the fedora "imposter" is fine inside one episode).
- Never copy another creator's script, characters, art or story. Inspiration only.
- Subjects rotate: biology → chemistry → math (algebra/geometry/precalc/calculus) → physics. High school and college level. One idea per video, every fact and number verified (Python for any math).
- End card CTA rotates: save for your exam / comment your answer / free cheat sheets / free consultation.

## Build kit
`setup.sh` installs Cairo + Kokoro ONNX (prints "ANIMATED setup OK"). In an episode folder:
`script.py` (beats) → `python3 voice.py` → `python3 anim.py stills` (contact sheet; Read it) → `python3 anim.py render` (one MP4 per beat) → `python3 mix.py` → concat with `list.txt` and add `mix.wav`.
New episodes copy ep001's helpers (primitives, captions, timeline, render, mix) and write new scene functions.
