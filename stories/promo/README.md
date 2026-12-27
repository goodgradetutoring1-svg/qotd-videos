# Promo Stories (Instagram + Facebook STORIES only)

Approved by Brandon, Dec 21, 2026 ("I like A, C, D"; "these are meant to be only for stories correct?" → yes; "yes thats fine. Start today"). Why: more people are watching our Stories, so they now promote the Practice Hub and tutoring harder. Never post these on the feed, Reels, TikTok or YouTube.

## Weekly timetable (America/New_York)
| Slot | Style | Notes |
|---|---|---|
| Tue 5:00 PM | A "5 seconds" (video, Practice Hub) | REPLACES the old still Practice Hub spotlight |
| Thu 5:00 PM | C "Mom text" (video, tutoring) | REPLACES the old still consultation Story |
| 1 minute after EVERY community-question answer Story: Tue/Thu 7:31 PM, Sat (or Sun) 8:31 PM | D "Prove it" (image, Practice Hub) | extra Story; only when that day has an answer Story in Metricool; names that day's question |

Mon and Fri 5:00 PM are the answers to the 2:00 PM questions: never replace them. Style B ("You got it wrong. Good.") was REJECTED: never use it.

## Rules
- A: a NEW true/false claim every week (check the Log). One short claim that looks right or wrong at a glance, answerable in 5 seconds, with a two-line why. Rotate math, chemistry, physics, biology; mix TRUE and FALSE over time. No trick wording. Verify every claim (numbers in Python, facts from a reliable source).
- C: change the chat and the subject every week. Warm and funny, never mean; no names, no real family. The time line must fit the calendar (don't say "due tomorrow" during a school break). Exactly 5 bubbles, 30 characters or fewer each. End card stays as is (never names the tutors, no husband-and-wife or family wording).
- D: "Got <answer or formula> right?" or "Solved <equation>?", about 24 characters or fewer, taken from the answer key in social/community-questions/README.md.
- Same look every time (build with promo_story.py, change only the spec). A and C carry our own lo-fi music bed. No prices or sale codes unless Brandon approves them. Buttons are pictures only; Metricool can't add link stickers, so the text says "link in bio".

## Build and post
1. Copy promo_story.py and music.py from this folder into a work folder, get the fonts as the script header says, write spec.json, run with --stills and LOOK at every frame, then run without it. ffprobe the MP4s (1080x1920, h264 + aac, 12 s / 11 s).
2. Host on WordPress.com site 258022965 (wpcom-media-upload → curl → wpcom-media-create with upload_ref + sha256), names <YYYY-MM-DD>_story_5seconds.mp4 / _story_momtext.mp4 / _story_proveit.png.
3. Metricool blogId 7586805, createScheduledPost: instagram + facebook, both type STORY, autoPublish true, no text. Confirm both networks show PENDING.
4. Add one line per Story to the Log below, commit and push (this kit lives in the repo because the claude.ai Project is full).

## Log
- Mon Dec 21, 2026 7:30 PM (one-off launch Story, Brandon: "Start today") · A · √(a² + b²) = a + b → FALSE · 2113214135212591388
- Tue Dec 22, 2026 5:00 PM · A · −3² = 9 → FALSE · 5879437666352644642
- Tue Dec 22, 2026 7:31 PM · D · Got CCl4 right? · -8145955703734320075
- Thu Dec 24, 2026 5:00 PM · C · chemistry, winter break, test on the first day back · -8381053605318800863
- Thu Dec 24, 2026 7:31 PM · D · Solved 2^x = 32? · -6422506663841347839
- Sat Dec 26, 2026 8:31 PM · D · Got the newton right? · -2052135049401381676
- Tue Dec 29, 2026 5:00 PM · A · Ice is less dense than water → TRUE · -2254204453445679591
- Tue Dec 29, 2026 7:31 PM · D · Got uracil right? · -2626711470167472544
- Thu Dec 31, 2026 5:00 PM · C · algebra, New Year's Eve, resolution ("so what's slope again") · 6642120751351351577
- Thu Dec 31, 2026 7:31 PM · D · Got log2(8) right? · 6995795605514305675
- Sat Jan 2, 2027 8:31 PM · D · Got mitochondria right? · 6680581642701000319
