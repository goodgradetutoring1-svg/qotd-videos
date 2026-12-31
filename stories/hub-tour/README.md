# Practice Hub tour Stories (Instagram + Facebook STORIES only)

Brandon, Dec 23, 2026: "I want videos that showcase our practice hub uploaded to our stories regularly so people can actually see it how it looks/works" ... "I like them all" ... "yes throw it into the loop daily". One NEW video every day. Never post these on the feed, Reels, TikTok or YouTube.

## Slot (America/New_York)
- 7:30 PM every day, EXCEPT Tue and Thu: 7:45 PM (the community answer Story is 7:30 and "Prove it" is 7:31 on those days).
- If a community answer Story sits at 7:30 PM on another day, use 7:45 PM that day too. Never move or replace another Story.

## What it is
`hub_tour.py` films the REAL free demo on goodgradetutoring.com in phone layout: nothing on the phone is mocked up. Someone taps through one question: answer, result, explanation, key takeaway. Captions on top, our lo-fi bed, end card "Try 10 free questions".

## Rules
- A different question every day, never one already in the Log. A different subject from the day before.
- Audience: college and pre-med first. In any 7 days: about 4 college or MCAT, 2 high school / SAT / ACT, 1 of the "menu" kind. No USMLE, K-5 or passage questions.
- Mix the three kinds and don't run the same kind more than two days in a row:
  - TOUR: right answer, with highlight and/or cross (cross out only WRONG choices).
  - MISSED: "pick" is a tempting wrong answer, and the hook sets it up.
  - MENU: `"menu": true`, index 0, at most once a week. The list scrolls SLOWLY (Brandon asked for that, so people can read every option): never raise SPEED.
- Reword the hook every day and at least 2 of the other captions ("caps"), so days don't look the same. Short, plain, calm; two lines at most; `<b>` = gold.
- Never claim anything unproven ("most people miss this", "90% fail", score promises). No prices, sale codes or tutor names. Never say a question is a real exam item.
- Choose with `python3 hub_tour.py --list <topic> ...`. Pick questions with a short stem (under ~170 characters), short choices and no picture. Check the site's answer AND explanation yourself (numbers in Python). If the site is wrong, don't film it: report it to Brandon.
- Topics: calculus-1/2/3, linear-algebra, differential-equations, statistics, organic-chemistry, biochemistry, anatomy-physiology, genetics, microbiology, gen-chem-1/2, gen-bio-1/2, college-physics-1/2, mcat-cp, mcat-bb, mcat-ps, biology, chemistry, physics, math-9 to math-12, trigonometry, sat-math, act-math, act-science.

## Build
1. In this folder: `npm pack @fontsource/space-grotesk; mkdir -p f/space-grotesk; tar xzf fontsource-space-grotesk-*.tgz -C f/space-grotesk --strip 1`. music.py is already here. Needs Playwright Chromium, opencv, scipy, ffmpeg.
2. Write specs/<first date>.json (examples in specs/; slug = `<YYYY-MM-DD>_story_hubtour`).
3. `python3 hub_tour.py specs/<file>.json out --stills`, then LOOK at every sheet: no pop-up or chat bubble, captions readable, the right row marked, nothing covered. Fix, then run without --stills (about 30 s per video).
4. ffprobe: 1080x1920, h264 + aac, under 58 s.

## Post
1. Host on WordPress.com site 258022965 (wpcom-media-upload, curl, wpcom-media-create with upload_ref + sha256).
2. Metricool blogId 7586805: one post, instagram + facebook, both type STORY, autoPublish true, no text, no first comment. Confirm both networks show PENDING.
3. Add a Log line per video, commit and push.

## Log (date, time, kind, topic + index, question, hook, Metricool uuid)
- Wed Dec 23, 2026 7:30 PM | TOUR | biology 1 | why ice floats | This is our Practice Hub. | 1703509613180242538
- Thu Dec 24, 2026 7:45 PM | MISSED | math-9 6 | x² = 64 | What happens when you get one wrong? | -3902975651645208287
- Fri Dec 25, 2026 7:30 PM | MENU | mcat-cp 0 | largest atomic radius | K–12. College. SAT, ACT, MCAT. | -5907655243073109294
- Sat Dec 26, 2026 7:30 PM | TOUR | organic-chemistry 7 | SN2 rate law | Can you get this orgo question? | 8886789853637462736
- Sun Dec 27, 2026 7:30 PM | MISSED | sat-math 3 | isosceles triangle angle | Don't forget the last step. | -6265166871473536325

- Mon Dec 28, 2026 7:30 PM | TOUR | anatomy-physiology 5 | leaky mitral valve | Taking A&P? Try this one. | 3624097537237338175
- Tue Dec 29, 2026 7:45 PM | MISSED | calculus-1 3 | derivative of sin(x²) | Calc practice: watch the inside. | -8647299837902041209
- Wed Dec 30, 2026 7:30 PM | TOUR | act-math 9 | f(g(3)) | A little ACT math practice? | 3264697133546883578
- Thu Dec 31, 2026 7:45 PM | MISSED | mcat-bb 5 | Hardy-Weinberg carriers | MCAT practice, with mistakes explained. | 3736022940261435968

- Fri Jan 1, 2027 7:30 PM | TOUR | linear-algebra 5 | nullity of a 4x6 rank-3 matrix | New year, new class? Try linear algebra. | -5039382469670059983
- Sat Jan 2, 2027 7:30 PM | MENU | mcat-ps 0 | Weber's law, 500 g | What can you practice here? | -6235733100934051561
- Sun Jan 3, 2027 7:30 PM | MISSED | chemistry 3 | Boyle's law, half the volume | Half the volume. What about pressure? | 8641900667129251599

- Mon Jan 4, 2027 7:30 PM | TOUR | genetics 6 | UAC to UAA, nonsense mutation | Starting genetics? Name this mutation. | -1343577332378285762
- Tue Jan 5, 2027 7:45 PM | MISSED | statistics 3 | standard error, SD 12, n = 36 | Stats practice. Can you spot the slip? | -7030481120705557571
- Wed Jan 6, 2027 7:30 PM | TOUR | sat-math 5 | printer rate, 5 minutes | One SAT math question. Ready? | 8104238085244602334
- Thu Jan 7, 2027 7:45 PM | MISSED | college-physics-1 1 | stone dropped, 3.0 s | Physics 1: how far does the stone fall? | -5724807008700248419
