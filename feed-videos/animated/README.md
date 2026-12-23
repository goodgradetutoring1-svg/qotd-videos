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

## Nov 23, 2026 upgrades
Approved by Brandon Nov 23, 2026; these replace the older "50–65 s", "captions high on screen (y≈470)" and "end card CTA rotates" lines above. Episode 002 (ep002-limiting-reagent) is the model for the new look.
- Formats rotate, never the same twice in a row: A Parable, B Mistake-first, C Quiz/pause-and-try (subjects still rotate bio → chem → math → physics).
- Length 30–60 s by default (~140 words max); up to 62 s only for a Parable with a real escalation and twist.
- Hook: one line done by ~3 s, motion on frame 0; spoken line + on-screen text + first picture make one clear promise a stranger understands in 3 s. No logo, greeting or follow ask.
- Re-hook every 8–10 s, a visual change every 3–5 s, twist at ~60–70%.
- Captions: word-by-word, 1–3 words, big heavy Inter, lower-middle third (baseline ~y 1330), x 90–900, nothing below y 1500, at most 1–2 gold emphasis words.
- One CTA chosen by goal (save / send / comment with a specific question). Free cheat sheets / consultation go in the platform captions, never on the end card. No "follow for more", "like for Part 2", "follow to unlock".
- Different wording per platform: search-phrased YouTube title/description, TikTok search words + comment question, Instagram/Facebook send or save line.
- Quality bar: gradient backgrounds with vignette, grain and parallax depth; shaded characters with highlights, contact shadows, tinted outlines, blinking eyes; eased/overshoot motion, squash and stretch, camera push-in, zoom on re-hooks; quick transitions; CRF 18 medium render.
- LOG.md columns from ep002 on: format, hook line, CTA goal, CTA line, length.

## Nov 25, 2026: daily, concepts not math, no comment asks
Daily at 8 PM from Nov 26, 2026. Conceptual science (why/how it works), not math or calculations; subjects rotate biology, chemistry, physics. Never ask viewers to comment. CTA is SAVE or SEND only. (Brandon, Nov 25, 2026)
These replace the "biology → chemistry → math → physics" rotation and the "comment" CTA option in the sections above. Episode 003 (ep003-newtons-third-law) is the model for Format C (quiz with visible countdown).
Note: final MP4s are encoded at CRF 21 for the upload copy when CRF 18 would exceed GitHub's 100 MB file limit (film grain makes files large).

## Nov 29, 2026: Practice Hub
Every episode promotes the Practice Hub free demo (10 free questions in the matching subject, goodgradetutoring.com/practice-hub/try-free/) instead of the cheat sheets. Spoken CTA stays SAVE or SEND; the end card adds one smaller unspoken line '10 free <subject> questions → link in bio'; captions carry the Hub line. (Brandon, Nov 29, 2026)
These replace the "Free cheat sheets / consultation go in the platform captions" line above. LOG.md lines end with "| hub: <topic>". Episode 007 (ep007-where-wood-comes-from) is the first with the end-card Hub line.

## Nov 30, 2026: easy-to-follow scripts, early answer, second hook
Narration 110–130 words, no sentence over 15 words (checked with Python). One idea only: no side facts in the narration. One main character, no new people mid-video, use names instead of ambiguous he/she/it, plain spoken grammar. Answer the hook by about 12–15 s (viewers average only 12–17 s), then a second hook line ('But here's the part your teacher will test you on...') with a visual change, then the why, diagram, exam rule, callback, CTA. Replaces 'twist at 60–70%'. (Brandon, Nov 30, 2026)
Episode 008 (ep008-why-ice-floats) is the first built this way. Final cut (Dec 1, 2026, after Brandon feedback): 109 words, 45.5 s, answer at ~10.9 s; v1 (speed .93 with "..." chunk pauses, 55 s) felt slow and v2 (speed 1.10, 44 s) too fast. Its voice.py (v2: whole-sentence synthesis at .92, small speed variation, natural gaps) and mix.py (warm EQ + light room) aim to sound less robotic.

## Dec 1, 2026: natural pace, 90–110 words, returning characters
Brandon approved, Dec 1, 2026 (after watching ep008: v1 at 55 s "so slow", v2 at 44 s with speed 1.10 "too fast", v3 "a lot better"):
- Pace: middle speed. Copy ep008's voice.py (each sentence read whole, speed .92 with ±3% per sentence, 0.30–0.38 s breaths between sentences) and mix.py (warm EQ + light room). anim.py timeline tail .28 s per beat. Aim for about 165–175 spoken words per minute and 40–48 s total. Replaces "speed .93" with "..." chunk pauses.
- Narration 90–110 words (replaces 110–130); no sentence over 15 words; checked with Python.
- Sound like a tutor talking, not a robot: contractions, commas instead of "...", varied sentence lengths, no list-like lines.
- Answer the hook by about 11–13 s; second hook right after.
- Returning characters are welcome when they fit the topic (replaces "invent a new character each episode, no recurring mascot"). Still one main character per video, no new people mid-video. Make a new character only when none in the roster fits, and add it to the roster.

### Character roster (reuse when the topic fits)
- Frost: chunky translucent ice cube, blue outline, glints (ep008, `ice_cube()` in ep008 anim.py). Water, ice, phases, density, hydrogen bonding, freezing/melting.
- Ruby: red blood cell (ep004). Blood, osmosis, cells, oxygen transport, A&P.
- Hex: catalyst character (ep005). Reactions, kinetics, enzymes.
- Pip: molecule that rolls over the energy hill (ep005). Reactions, energy.
- Twig: tree that grows from a seed (ep007, `tree()` in ep007 anim.py). Plants, photosynthesis, ecology.
- Beam: ray of sunlight carrying every color (ep006, ep009; `beam()` in ep009 anim.py). Light, color, optics, lenses, refraction.

## Dec 2, 2026: fix problems before posting, never wait for Brandon
Brandon, Dec 2, 2026: "if there is wording issues you need to fix that. You should not be waiting for me to clear it." Before scheduling, re-read every caption, title and on-screen line against the science; if anything is wrong, unclear or even debatable, rewrite it yourself and only then schedule. The report lists what you fixed, never a known issue left for him to clear. If a problem is found after scheduling and the post is still pending, update it in Metricool (updateScheduledPost) yourself. Posts must go out on time at 8 PM; never hold a post for his review.

## Dec 2, 2026: post time and US reach
Post time from the Project doc social/posting-schedule-and-us-reach.md (animated: 3:30 PM weekdays, 11:00 AM weekends, ET); AP labels for US reach (small on-screen label such as "AP Bio · Unit 7", AP course named in captions and titles, 2–3 US hashtags, never more than 5).

## Dec 3, 2026: big picture first, no named characters, MCAT Tue/Fri, 8-bit Thursdays
Big picture first: after the hook, 1–2 plain sentences give the map (what the whole topic does, where today's piece fits) with the whole diagram on screen and today's part highlighted; zoom back out at the end. No named characters or faces: science objects are drawn as what they are and called by their real names (the character roster above is retired). MCAT episodes every Tuesday and Friday, model ep010 (Krebs step 3). 8-bit pixel look on Thursdays (Project doc feed-videos/animated/8bit-style.md; first one: ep011).

## Dec 4, 2026: Trend Scout hook rules
Dec 4, 2026: Trend Scout hook rules approved: myth-bust opener, say the search phrase, exam-rule end card (Project doc feed-videos/animated-series.md). First episode built this way: ep012 (Le Chatelier's principle).

## Dec 12, 2026: whole topics only
Never one step of a pathway; whole topics only (except PDH-level steps); the one-step Krebs series is ended (Brandon, Dec 11 and Dec 12). Every video also ends with the 6.4 s Practice Hub end card (schedule doc section 8; Project doc ads/practice-hub-end-card/README.md).

## Dec 22, 2026: why-it-matters-first opening (standard from Dec 23)
Every episode opens with an everyday moment -> "Here's why" + one-line answer in the same scene -> a bridge question that says the search phrase -> the lesson -> a callback to the opening scene -> CTA. YouTube titles for animated videos are everyday questions Dec 23, 2026 to Jan 4, 2027 (Project doc feed-videos/animated-series.md section 3).
