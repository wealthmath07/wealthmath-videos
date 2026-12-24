# Wealth Math — daily video runbook

This repo makes and auto-posts 6+ short money/finance videos per day (config `posts_per_day`, AGGRESSIVE MODE) for the TikTok
account **@wealthmath.daily** (owner: Alfonso). Videos are faceless 16:9 LANDSCAPE motion graphics made with the STUDIO engine (`wm/studio.py`,
rules in DESIGN_SYSTEM.md + STUDIO_SPEC.md, measured from Alfonso's viral reference videos), an AI voiceover (Speko), an original synthesized beat, and a faint
`@wealthmath.daily` watermark. Posting goes through **Buffer**, which downloads the MP4
from this repo's public raw URL.

> **PRE-MADE VIDEOS + BUFFER LIMIT (12/14):** Buffer's plan allows only 10 scheduled posts at once, so never schedule more
> than ~1 day ahead. Before making anything, look for `specs/<today>-tl-*.json` with `"premade": true`: their MP4s are
> already rendered and pushed in videos/ (same name). Schedule each at its `"slot"` (caption = spec `caption`), log it
> (format_arm from the spec), and only make new videos for the remaining slots (12/15: all 8 done + scheduled by the 12/15 run.)
> **12/16 = DEAD-DAY TEST (12/15 run):** For You blocked every EVEN Denver date so far (12/8, 10, 12, 14: 0-1 views)
> while odd dates are live (80-130 views, 96-98 % For You). On 12/16 make and schedule only 4 posts, at 08:00, 11:45,
> 15:30 and 19:00 (≥ 3.5 h apart), log the skipped slots nowhere, and say so in the report. If 12/16 is live → volume
> was the trigger: keep ≤ 5/day on even dates. If it's still dead → it's account-level rhythm: go back to 8/day. If create_post says the limit is reached, schedule what fits and say so.
> **UPDATE 12/16 run: the even/odd theory broke.** 12/15 (odd) was ALSO dead: all 8 posts 0-1 views (Windsor, 8-20 h
> old). Since 12/14 11:45 every Buffer post is dead (14 in a row). The last posts that got reach were the 12/14 00:51
> manual posts (76-98 views) and the 12/14 11:45 race (99). 12/16 = 4 posts (done). **12/17 rule:** if 12/16's posts
> got ≥ 30 views → volume was the trigger: stay at 4-5/day, ≥ 3 h apart. If 12/16 is dead too → treat it as an account
> restriction: keep 4/day (don't burn content), push Alfonso again to check TikTok Studio (account status + any
> "not eligible for For You" note on a video) and to post ONE video by hand from the TikTok app with a trending sound.
> **12/17 VERDICT: 12/16 was LIVE → volume was the trigger.** 4 posts ≥ 3.5 h apart: 15:30 lines "your 2027 reset"
> (coast clip) 267 views, 99 % For You; 19:00 list "my 5 to 9 after the 9 to 5" (sunset-window clip) 288 views, 100 %
> For You = the best reach since 12/9. 08:00 fact + 11:45 race stayed at 0-1. **Rule from now: 5 posts/day, ≥ 3 h apart
> (config: 09:30 / 12:30 / 15:30 / 19:00 / 22:00), never 8.** If a day goes dead again at 5, drop to 4. Lean on what
> got reach: real-clip `lines` with the native font and real-clip `list` (3-4 of 5 slots), 1 slot for race/fact/studio.
> plan.py still names studio/edu topics per slot: the format_arm and topic are a suggestion, the winners come first.
> **12/18 FOLLOW FIX:** 12/16-17 text loops = ~1,800 views, 0 follows (all 5 of 12/17 live at 5/day: lists 292/283,
> race 134, lines 131/89). Every follow so far (15) came from VOICED studio explainers (39-76 s, 10-16 s avg watch).
> So: 1 voiced studio video per day (business/money math, e.g. specs/2026-12-18-followers-customers.json) + text for reach.
> Text videos now carry a follow reason: `"tag": "PART 1 / 3"` (green pill) and `"cta": "part 2 drops tonight at 7.\nfollow
> so you don't miss it."` (wm/textloop.py; lines show the cta after the last line). Run lists as 3-part series across
> slots/days and keep the promise. Studio gotcha: `"at": "w:<word>"` matches the scene's CAPTION words, so the caption
> must contain the word (and numbers as the transcript writes them: "w:100,000", "w:$50").
> **12/19 CAROUSELS (Alfonso sent "20 Viral Carousel Formats" and said "try these ideas"):** new `format_arm` **carousel** =
> TikTok PHOTO posts (swipe slides), built with `python3 -I wm/carousel.py specs/<date>-cr-<slug>.json videos/<date>-cr-<slug>`
> (+ `--preview work/<slug>.png`, Read it). Writes 01.jpg… (1080x1920) + a slideshow MP4 fallback. Buffer `create_post`
> takes them as `assets: [{"image": {"url": <raw url of each jpg>, "metadata": {"altText": "..."}}}, ...]` (tested OK).
> Slide kinds so far: notes (Notes app), sticky, tier, oldnew, dos, myth, maxxing, book, minimal, cover, follow. Rules:
> slide 1 = the hook (it's the thumbnail), 4-6 slides, LAST slide = follow CTA (button + reason: "part 2 tomorrow").
> Not built yet (good next tests): tweets-style card from @wealthmath.daily only (never fake a real person's tweet),
> split screen, breaking news ("BREAKING: 19-year-old saves first $1,000"), hype vs value, diagram, visual listicle,
> problem/solution, storytelling, 4-square. Never: podcast clips or photos of real people (not ours).
> 12/19 test: 12:30 notes "if you're 19 and broke", 15:30 tier list "first paycheck", 19:00 "money maxxing". **12/20
> must post the promised "Part 2: the first $10K plan"** (notes carousel). If a photo post shows status error in
> Buffer, re-post its `<slug>.mp4` slideshow at the next open slot. Judge on follows/post + saves vs text/studio.
> **12/19 PM: Buffer→TikTok PHOTO posts FAIL** ("TikTok is currently experiencing issues with publishing photo posts").
> Until a test post shows they work again, post every carousel as its slideshow `<slug>.mp4` (video asset), same caption.
> **12/19 VERDICT: SERIES = FOLLOWS.** 12/18 series pt 1 + pt 2 (lists with "part X of 3" + follow cta) = 4 follows on
> 586 views; all other text since 12/16 = 0. Every list / carousel is now part of a numbered series whose last slide or
> line promises the next part with a day ("part 3 tomorrow"); always make and post that next part. Open promises:
> 12/20 19:00 "Part 2: the first $10K plan" carousel (premade, specs/2026-12-20-cr-first-10k-plan.json) → it promises
> 12/21 "Part 3: what to do with $10K" (make it in the 12/21 run: emergency fund first, then e.g. Roth IRA / index
> funds basics, "Rules & limits apply. Not financial advice.").
> **12/20 run:** new list series "how i'd get rich starting at 18" pt 1 + 2 posted 12/20; pt 3 is ALREADY made and
> scheduled in Buffer for 12/21 09:30 (log row 85, don't make it again). Still open for 12/21: the carousel "Part 3: what to
> do with $10K" (promised by 12/20 19:00). Pattern to keep: parts 1+2 the same day (09:30/15:30), finale next morning.
> **12/21 run:** carousel "Part 3: what to do with $10K" posted 15:30 (kept the promise); its last slide promises
> **"Part 4: $10K to $100K" on 12/22** (make it in the 12/22 run as a notes carousel slideshow MP4; compute every number in
> Python, ~7 %/yr assumption + "Not guaranteed. Not financial advice."). New list series "habits keeping you broke at 20":
> pt 1 12:30 + pt 2 19:00 on 12/21, pt 3 (the fixes) ALREADY made + scheduled 12/22 09:30 (log row 90, don't remake).
> **From 12/22: 2 voiced studio explainers per day** (e.g. 12:30 + 22:00; Skylar, 35-50 s). Why: all-time follows/post =
> old voiced explainers 0.8 (n=20) > series lists 0.6 (n=8) > lines/race/carousel 0.0; followers flat at 22 for 3 days.
> Day = series pt 1 (09:30) + pt 2 (19:00), 2 studio, 1 carousel/finale slot. ~$0.05 of Speko per studio video.
> **12/22 run:** studio "sell your hour" (12/21 22:00) = 3 follows on 141 views, 7.8 s avg watch: studio leads follows/post
> (1.0, n=4). 12/22 posted Part 4 "$10K to $100K" (15:30); its last slide promises **Part 5 "the $100K habits" on 12/23**
> (make it in the 12/23 run, notes carousel slideshow MP4, honest habits: automate, raise savings rate with each raise,
> low-fee index funds, no lifestyle creep; "Not financial advice."). New list series "my 2027 money rules": pt 1 (saving)
> 12/22 19:00, **pt 2 (earning) ALREADY made + scheduled 12/23 09:30 (log row 95, don't remake)**, pt 3 (investing) must be
> made for 12/23 19:00 (pt 2 promises "tonight at 7"). 12/23 = pt 2 09:30, studio 12:30, Part 5 carousel 15:30, pt 3 19:00,
> studio 22:00. Studio topics that converted: selling a skill / boss's margin; keep that angle. Read each transcript
> back against the line (a "ten years" line was heard as "16 years": re-voice with unambiguous words).
> **12/23 run:** studio = 1.2 follows/post (n=6) vs list 0.4, carousel 0 → **from 12/25: 3 voiced studio/day** (12:30, 15:30,
> 22:00) + series pt 1 09:30 / pt 2 19:00. Open promises: **12/24 15:30 carousel "Part 6: $100K to $1M"** (last of the notes series,
> compute every number in Python, ~7 %/yr, "Not guaranteed. Not financial advice."; last slide: follow CTA, no new part) and
> **12/24 19:00 list "money moves before 2027" pt 2 (your January plan)**; pt 1 ALREADY made + scheduled 12/24 09:30 (log row 100).
> Pt 3 (the 2027 system) = 12/25 09:30. 12/24: studio at 12:30 + 22:00. Studio topics that converted: selling a skill, boss's
> margin, one skill $1K, raise/lifestyle creep; 12/23 added pricing ("under-priced") + finishing ("future CEO").
> **12/24 run:** Part 6 "$100K to $1M" posted 15:30 (notes carousel series COMPLETE, no open carousel promise). "money moves
> before 2027" pt 2 posted 19:00; **pt 3 ALREADY made + scheduled 12/25 09:30 (log row 105, don't remake)**; its cta says
> "new series starts tonight at 7" -> **12/25 run: make a NEW list series pt 1 for 19:00** (pt 2 next day 09:30 or 19:00, say
> which in its cta). 12/25 = pt 3 09:30, studio 12:30, studio 15:30, new series pt 1 19:00, studio 22:00. 12/24 22:00 studio =
> timely test (Christmas gift money); compare its follows with the selling-angle studios.
> **NICHE = GET-RICH MOTIVATION (Alfonso, 12/14 late: "I want this account more to be motivation to get rich, same idea,
> just motivation to be rich").** Same short text formats, but the WORDS are wealth motivation for 16-25 year olds:
> ambition, discipline, building, 2027, escaping broke habits, with a real money lesson underneath when it fits.
> Research (research/2026-12-13-vidiq.md, "motivation" section): the get-rich motivation outliers on small accounts are
> 5-17 s, music only (phonk / bass), ONE line of text over a night-city / car / luxury backdrop, and they loop. Proven hooks
> (rewrite, never copy): "2027 is going to be nothing but a money run." (1M on 1.1K followers) · "What job's gonna buy you
> this? Exactly." (355K) · "a 9-5 will never get you here" (485K) · "Name a problem $1B can't fix" (1.5M, comment bait) ·
> "Study 20 years, work 40, live 5" (154K) · "I started chasing money because I was tired of depending on my parents" (675K) ·
> "If you had 24 hours to make $1,000, what would you do?" (221K) · "You lose friends when you get serious about your goals" (2M).
> How to apply:
> - **REAL FOOTAGE (12/14): Alfonso sent his own trip clips** (camera roll / Snapchat memories), muted + metadata-stripped in
>   assets/bg/: highrise-night-view (26 s), coast-city-night (16 s), city-sunset-window (16 s; window view from ~6 s),
>   rooftop-pool-night (9 s), boat-yacht (7 s; a person's legs at ~3-4 s, use 5-7 s = yacht at night). DEFAULT background for
>   lines / fact / list = `"bg":"clip","clip":"assets/bg/<file>.mp4","clip_start":<s>`. Text look (Alfonso 12/14: Inter text
>   "looks super AI"): lines + fact use `"font":"native"` (Poppins, white, black outline, TikTok-like), all lowercase,
>   `"filter": false` (raw footage, no darkening); `"stroke": 5` on bright skies. Lists keep `"filter": true, "darken": 0.55`.
>   Preview a frame in the middle of the clip: if text sits on a bright or busy part (palm tree, sky), change clip/start.
>   Rotate clips and start points so neighbouring posts look different. Never use footage that isn't Alfonso's own.
> - Alfonso 12/14: "use a real city and/or the same thing where it shows up one line by one": the default is now `lines` with
>   `"bg": "skyline"` (city backdrop + one line at a time). A real city photo/clip we own can be used with `"bg": "photo",
>   "photo": "assets/bg/<file>.jpg"` (slow push-in); none exists yet (Alfonso may send his own night-city footage).
> - `fact` with `"bg": "skyline"` = a ONE-QUOTE motivation video over our own night-city backdrop (wm/textloop.py, original,
>   procedural). Copy specs/2026-12-14-tl-nobody-coming.json. 1-3 short sentences, green on the win word.
> - `lines` = motivation lists ("2027 is a money year." / "Less scrolling." / "More building." ...). Copy
>   specs/2026-12-15-tl-money-year.json (ready-made, use it for one of 12/15's lines slots).
> - `list` = "rules rich people follow", "things I stopped buying to get rich", savings plans. `race` = the motivating
>   math (same money, who wins). `studio` = @1percentdaily12-style stick-figure motivation with Skylar voice.
> - Captions: hashtags #wealthmath #motivation #moneymindset #getrich + 2 topical; end with a one-word answer prompt
>   ("Type YES if you're locked in", "Comment the number").
> - Guardrails (never break): no quotes attributed to real people unless verified word for word (the "Bill Gates Ferrari"
>   quote is fake: don't use it); no trading/crypto/"retired at 19" get-rich-quick claims, no income promises, no luxury
>   footage we don't own; keep the AI label. Motivation = effort, discipline, saving, investing, skills, business.

> **NEW DIRECTION (Alfonso, 12/14: "skip the whole 3-D animation... go back to the old look or find a new look... do
> research, a lot of it... then test").** BLOCKTOWN (3D) is RETIRED — never use wm/blocktown.py again. Research
> (research/2026-12-13-vidiq.md, 9 outliers watched/searched with vidIQ) found two things:
> 1. The format breaking out for SMALL faceless accounts right now is a 5-9 s, music-only, text-on-screen loop:
>    @midnight_memo_ 1M views (7.5 s black screen, 5 stacked lines lighting up white on the beat, drop on the last line),
>    @moneywithkatana 437K on 2K followers (5 s, one money fact as text), @oscardonproperty 113K (6 s, one money rule),
>    @kaylainvests5 383K on 148 followers (6 s, one relatable money confession). Text takes longer to read than the video
>    lasts, so people rewatch (watch time > 100 %).
> 2. Our OLD look (black background, white glowing stick figures, grid lines = STUDIO) is the same look as @1percentdaily12
>    (3.7M views) and @moneyinmono (9.2M). Our old-look posts also beat the 3D ones (5-15 likes vs ~1).
> Alfonso liked the text videos (12/14: "you're cooking... definitely put those in the test, make more"). posts_per_day = 8
> (text videos cost no Speko). `format_arm` = **lines / fact / list / race / studio**, assigned by plan.py:
> - **lines**: `python3 -I wm/textloop.py specs/<date>-tl-<slug>.json videos/<date>-tl-<slug>.mp4` with
>   `{"style":"lines","beat":"larp_phonk","seed":N,"lines":[5 short lines],"caption":"..."}`. Line 1 = the hook
>   ("2027 is coming...", "Broke at 25 starts at 19.", "Things rich 22-year-olds don't buy:"), lines 2-5 = punchy rules or
>   items (≤ 5 words each), `**word**` green only on a money WIN in the last line. ~8.5 s. Each line stays INVISIBLE until
>   its beat (Alfonso: suspense), already the default. Copy specs/2026-12-14-tl-2027-rules-v2's spec (specs/2026-12-14-tl-2027-rules.json).
> - **list** (@clearthinkingclub 4.3M, @the.one.income.met 496K on 428 followers, @goodmoneystewards 273K): the whole list
>   on screen from frame 0, 7 s, `{"style":"list","title":"6 money rules I'd give my 18-year-old self","items":[5-7 items,
>   each ≤ 32 characters]}`. Also savings plans ("$1,000 by March: week by week") — people SAVE these. Copy
>   specs/2026-12-14-tl-list-18-self.json; check the preview that no item runs off the right edge.
> - **race** (@smarterchoicevs 2M on 3.3K followers, @mindsettherapy36 460K): 12 s, two (max 4) glowing stick figures on
>   bars, counters ticking up along TRUE values you compute in Python, winner turns green, `punch` line at the end.
>   `{"style":"race","title":"Same **$200** a month.","steps":["AGE 25",...],"lanes":[{"label":"...","values":[...]}],
>   "punch":"...","note":"Assumes ~7%/yr avg. Not guaranteed."}`. Copy specs/2026-12-14-tl-race-25-vs-35.json.
> - **fact**: same tool, `{"style":"fact","beat":"slowed_dark","dur":6.0,"text":"...","note":"Assumes ~7%/yr avg. Not
>   guaranteed." (when it assumes a return)}`. 30-45 words, ONE surprising, TRUE money comparison with real numbers you
>   computed in Python (show the math in the commit message), green `**$number**` on the payoff. Copy
>   specs/2026-12-14-tl-200-a-month.json. Never exaggerate a number to make it viral.
> - **studio**: the old STUDIO look (wm/studio.py + wm/vertical.py, steps 3-6 below), short (25-40 s), Skylar voice,
>   in the @1percentdaily12 style: big bold CAPS phrase at the top of the frame for each line (captions "top"), a
>   provocative second-person question as line 1 ("If someone else spent money the way you do, would you call them broke?"),
>   1-2 s per shot, glowing stick figures acting out each line.
> - Preview every textloop with `--preview work/<slug>.png` and Read it (nothing cut off, ≤ 9 lines of text for fact).
> - Text videos skip all voice steps (no Speko cost). Captions end with an easy one-word answer question.
> - plan.py marks slots already made by hand as `"done": true` — skip those posts entirely.
> - Judge arms on views, avg watch time vs length, likes/view, follows/post (Windsor). After 3 days, the leading arm gets
>   4 of 6 slots; keep testing new variants of the winner (different hooks/backgrounds) in the other 2.
> **RESEARCH EVERY RUN:** spend the run's research budget first (vidIQ outlier search with `durationMax` 15 and
> `sort` "outlier_score", plus `vidiq_tiktok_trending_sound_search` when credits allow), write findings to
> research/<date>-vidiq.md, and base at least half the day's posts on hooks/structures that are breaking out NOW.
> vidIQ credits: 0 left until Jan 14 (last 5 spent 12/15). Until then skip the vidIQ search and build on research/2026-12-13-vidiq.md (12/15 section).
> **FOLLOW FIX (still applies):** concrete numbered money rules convert best; the close/caption asks a one-word question.

Tools a daily run needs: Speko connector (`audio_synthesize`), Buffer connector
(`create_post`, `get_post`), and push access to `wealthmath07/wealthmath-videos`.
Run all Python with `python3 -I`.

**Standing instruction (Alfonso, 12/12):** "Just do whatever you need to do, don't need my permission, just optimize it
every day. Just let me know if you need more money." Every run optimizes for FOLLOWERS (step 10b) and changes the
pipeline, tests and runbook on its own, without asking. The only things that need Alfonso first are spending money
and the "Never" list in GROWTH RULES.

**THE GOAL (Alfonso, 12/12): 1,000 followers by Feb 1, 2027 — real target JAN 1, 2027** (16 on 12/12: ~55/day for Jan 1, ~20/day for Feb 1). If it's missed he
cancels everything. Pace every report against Jan 1. He only adds Speko money if followers grow. Everything optimizes for followers, within the budget:
- **AGGRESSIVE MODE (Alfonso, 12/12): "Your goal shouldn't be to have money left over... gamble this money... push it
  to the limit while you're testing... worst case we fail."** Credit is ammunition, not savings:
  - Default 6 posts/day (~8¢ of Speko per video). Never cut volume just to stretch the runway to Feb 1.
  - When something works (a video ≥ 5x the median views, ≥ 10 new followers, or a day with a clear jump), go all in
    the same day: 2-4 follow-ups on that topic/hook/format, and raise `posts_per_day` (up to 10) while it keeps working.
    The afternoon SURGE run (separate scheduled task) does this.
  - Only floor: keep ~$1 in reserve so a run never dies halfway through a video. If credit is nearly gone, post what
    you can and send Alfonso the follower count + a top-up link (milestone deal below).
  - Speko is the only money we spend. The "Never" list still applies (no bought engagement, keep the AI label).
- **Milestone deal (Alfonso, 12/12):** he adds $10 now, then **$25 to Speko for every +100 followers** reached
  before Feb 1 (116, 216, 316, …, counting from 16 on 12/12). When a run sees a new milestone crossed (Windsor
  `total_followers_count`), create a fresh top-up link with Speko `billing_top_up_link_create`, and send it in a
  PushNotification and at the top of the report: "Hit N followers. Deal: $25 → <link>". Record each milestone + payout
  in OPTIMIZATION.md so it's only asked once. More credit = more posts/surges (AGGRESSIVE MODE, max 10/day).
- Every report starts with: followers now (Windsor `total_followers_count`) / 1,000, gained since the last run,
  needed per day from here, and Speko runway in days.

## DAILY RUN (do every step, in order)

1. **Plan:** `python3 -I wm/plan.py next` → gives `posts` (one plan per video for today:
   `n`, voice (+ id), beat, seed, post time / `due_at`) and the topics already used.
   **Do steps 2-9 once for EACH post in `posts`** (6 per day by default, more in a surge), each with a different topic.
   Each post has a `tone` (hook-serious / hook-funny / edu-math / edu-serious / edu-funny), so write it
   that way (see "Two video types" + "Tone mix" in STORY_SPEC.md); edu videos need web research first,
   and follow the plan's `cussing` yes/no exactly (it's an A/B test)
   and log it. Also follow the plan's two GROWTH TESTS exactly and log them: `format` (vertical / landscape)
   and `length_arm` (short / long), plus `loops` (chain / standard), `voice_arm`, and `beat_arm` when running — see "GROWTH RULES" below. When `suggested_topic` runs out, invent fresh topics in the spirit of the topic bank.
   Finish and schedule each video before starting the next, so one failure doesn't block the rest.
2. **Pick a topic:** use the plan's `suggested_topic` when it has one (Alfonso has seen
   that lineup). Otherwise pick one not in `used_topics` (see Topic bank below; you may invent new ones in
   the same spirit). Audience: 16-25 year olds starting out with money.
3. **Write the script** as `specs/<date>-<slug>.json` following **STUDIO_SPEC.md + DESIGN_SYSTEM.md** (read both
   every run; copy the structure of `examples/make_down_staircase.py` and the scene structures in `tests/*.json`;
   writing a small generator script per video in `work/<slug>/` is encouraged). **Write the words with
   SCRIPT_FORMULA.md** (the references' storytelling moves). `examples/make_same_paycheck.py` is the APPROVED
   production sample (voice, music, mix, sync, look) — every video must feel like the same studio made it. Old renderers (story.py, story2.py,
   CINEMATIC_SPEC.md, SPEC.md) are retired; only use them if Alfonso asks:
   - Length follows the plan's `length_arm`: **long** = 10-14 scenes, 62-80 s (≈ 170-210 words);
     **short** = 7-9 scenes, 35-50 s (≈ 100-135 words). Check the preview total and fix it if it's outside the range.
     (Alfonso, 12/12: "do whatever you need to optimize more followers". Creator Rewards needs 10K followers first, so
     the >60 s rule is now one arm of a test instead of a hard rule.) Strong hook in scene 1
     (curiosity, a surprising number, or "most people get this wrong"). Second-person
     story framing, the viewer is the white figure. For hook videos, the hook IS the first line.
   - Follow GROWTH RULES (below) for scene 1, the `headline`, and the caption.
   - Plain, punchy spoken lines. Numbers written as words in `line` (voice reads them),
     as digits on screen.
   - **Facts must be accurate.** Check any number you aren't sure of with a web search.
     No individual stock/crypto picks, no promises of returns, no "get rich quick". When a
     scene assumes a return, say so in the line or a `label` element like "Assumes ~7%/yr. Not guaranteed."
     When the topic is tax/retirement accounts, add "Rules & limits apply. Not financial advice."
   - Last scene: short punchline + "Follow for more money moves".
   - **Style = STUDIO (v3).** One continuous animation (persistent `id`s morph between scenes), soft spotlight on the
     subject of each line, big glowing characters (120-220 px), reveals synced to words (`"at": "w:word"`), 3-4
     different scene structures per video, a different main metaphor for each of the day's 6 videos.
     `aspect` "16:9", `captions.style` "bold" (use "top" + blue accent for one-vs-the-crowd stories, "soft" rarely).
     `beat` = the plan's `beat` (signature unless a `beat_arm` test is running) and `music_volume` 0.55 for every video — our own music stays in the file; posting is FULLY automatic (Alfonso, 12/10). `gap` 0.3. STORY_SPEC.md is still the guide for hook vs edu WRITING and tone.
   - Set `beat` and `seed` from the plan. Write `caption`: 1 hook line + a question to drive
     comments + 5-7 hashtags (always include #wealthmath #financetok #personalfinance).
4. **Voice: Skylar (Cartesia) ONLY — the scheduled task forbids other voices; `voice_arm` locked 12/13. (Old note: female narrator; WHICH voice was a test, `voice_arm`, Alfonso 12/12: "a better voice... try the premium
   features if they'd help"):** for each scene, in order, call Speko `audio_synthesize` with the plan's `speko_body`
   (already set for the post's `voice_arm` from config `voice_arms`), replacing only `<line>` with the scene's `line`.
   Use the same voice for every line of a video. Arms: skylar (Cartesia, ~7¢/video), fish_friendly (Fish Audio S2.1
   Pro, ~1.7¢), eleven_chloe (ElevenLabs v3, ~9¢), eleven_birdie (ElevenLabs v4, ~9¢), minimax_radiant (~11¢).
   Each result says where the WAV was saved; copy it to `work/<slug>/vo/l<i>.wav` (`work/` is git-ignored).
   **Then immediately** (the download link expires in 15 min) call Speko `audio_transcribe` with that result's
   download link as `audio_url` and `word_timestamps: true`, and save the returned JSON (`{"words": [...]}`) as
   `work/<slug>/vo/l<i>.json`. The renderer uses these REAL word times for captions and every `"at": "w:word"`
   reveal. If a transcription fails, retry once; if it still fails the renderer falls back to estimated timing.
   ElevenLabs is fine THROUGH SPEKO (billed to Speko credit). If a voice errors, retry once, then use `skylar` and log that;
   If Cartesia fails, retry once; then fall back to OpenAI `sage` (model gpt-4o-mini-tts, speed 1.05, calm young woman
   storyteller instructions) and log it.
5. **Preview + QC (mandatory):** `python3 -I wm/studio.py specs/<file>.json work/<slug>/vo videos/<date>-<slug>.mp4 --preview work/<slug>/pv`
   then Read `work/<slug>/pv/montage.png` and run the QC list at the end of STUDIO_SPEC.md (scale, overlaps with the
   caption band, every scene shows what its line says, nothing revealed early). Fix, re-preview until clean.
6. **Render:** same command without `--preview`. If the plan's `format` is **vertical**, then also run
   `python3 -I wm/vertical.py specs/<file>.json videos/<date>-<slug>.mp4 videos/<date>-<slug>-v.mp4 --preview work/<slug>/v.png`,
   Read `v.png` (headline readable, fits above the video, nothing cut), then the same command without `--preview`.
   Delete the 16:9 MP4 and post/log the `-v.mp4` file. Landscape posts use the 16:9 MP4 as before.
7. **Publish file:** `git add specs videos log.csv && git commit` (end the message with the
   session's attribution lines) and `git -c push.negotiate=true push`.
8. **Schedule post:** Buffer `create_post` with `channelId` from config, `schedulingType:
   "automatic"` (FULLY automatic — Alfonso does nothing by hand, 12/10), `mode: "customScheduled"`, `dueAt` = plan `due_at`, `text` = caption,
   `assets: [{"video": {"url": <github_raw_base + filename>}}]`,
   `metadata: {"tiktok": {"isAiGenerated": true}}`. Check the response has no `error`.
   If `due_at` is less than 15 minutes away (or past), schedule for now + 20 minutes instead and log that time.
9. **Log** (use the suggested topic text exactly as `topic` so the queue advances): `python3 -I wm/plan.py log '{"n":..,"date":..,"post_time":..,"voice":..,"gender":..,"beat":..,"tone":..,"cussing":..,"format":..,"length_arm":..,"loops":..,"voice_arm":..,"beat_arm":..,"topic":..,"length_sec":..,"video_file":..,"buffer_post_id":..}'`
   then commit + push log.csv.
10. **Metrics:** for every log row older than 2 days whose `metrics_updated` is empty or
    older than 3 days, call Buffer `get_post` with `includeMetrics: true` and record views,
    likes, comments, shares and `avg_watch_sec` (= "Avg. Watch Time (sec)") with `wm/plan.py metrics '<json>'`. Commit + push.
    **For You check (every run):** Windsor `get_data` on connector `tiktok_organic`, fields
    `video_id, video_create_datetime, video_views_count, video_new_followers` and
    `video_impression_sources_impression_source, video_impression_sources_percentage` for the last 3 days.
    If any video more than 12 h old has For You < 20 % of its views (or under 10 views total), TikTok held it back from
    recommendation. That happened to EVERY post on 12/8 and 12/10. Put it at the top of the report and send a
    PushNotification, so Alfonso can open that video in TikTok Studio and check the reason and his account status.
10b. **Optimize (every run, no permission needed):** read `OPTIMIZATION.md`, then `python3 -I wm/plan.py report`
    (it already leaves out For You-blocked posts). Also record `new_followers` and `fyp_pct` (For You share, 0-100;
    use 0 if under 10 views) for each post you checked in step 10, with `wm/plan.py metrics`. Then decide:
    - **Adopt a winner** when each arm of a test has ≥ 12 unblocked posts that are ≥ 48 h old, and one arm leads on
      new followers per post AND avg views by ≥ 30 %. Move it from `experiments` to `locked` in config.json. If it's
      still close after 30 posts per arm, lock the simpler/cheaper arm.
    - **Start the next test** from the backlog in OPTIMIZATION.md, so there are always 1-2 tests running (never more
      than 5). Add it to `experiments` in config.json (arms are balanced automatically). If a test needs new code or
      new rules (a new spec field, a runbook rule), build it, preview it, and update this file.
    - **Fix right away, without a test,** anything the data shows is broken (e.g. a QC problem, captions cut off,
      a whole day held back from For You).
    - Write one dated entry in OPTIMIZATION.md: what you saw (numbers + n), what you changed, and what you expect.
      Commit + push.
    - **Credit check (every run):** Speko `credits_balance_get` and `usage_summary_get` (last 3 days) → daily cost and
      runway. About 8¢ per video (Cartesia TTS ~$0.07 per 1,000 characters + transcription). Report the balance and
      runway; per AGGRESSIVE MODE, don't cut volume to save money. When under ~3 days left, send the follower count,
      what's working and a top-up link (Speko `billing_top_up_link_create`) in the report AND a PushNotification.
    - **Money:** never spend it or sign up for anything paid (Speko top-up, Buffer upgrade, TikTok Promote/ads,
      paid tools). If spending would clearly help, or a service runs out of credit, tell Alfonso the amount and why,
      in the report AND in a PushNotification.
11. **Cleanup:** delete MP4s in `videos/` older than 10 days (Buffer has already posted them).
12. **Report to Alfonso** (final message, short, casual): a compact list of today's videos
    (time, tone, topic, format, length) plus one or two lines: "What I changed today: … because …". Skip the full
    captions unless something is unusual.
    **Every Monday** (and whenever metrics exist for the first time) also run `python3 -I wm/chart.py`,
    commit + push `reports/results.png`, send it to Alfonso with SendUserFile if that tool exists
    (otherwise link https://github.com/wealthmath07/wealthmath-videos/blob/main/reports/results.png),
    and summarize `python3 -I wm/plan.py report` in plain words: **format (vertical vs landscape), length (short vs
    long)**, best post time, tone and cussing vs clean so far, followers gained per video (Windsor
    `video_new_followers`), and how confident that is given the sample sizes (n). Exclude For You-blocked posts when
    comparing arms (they measure the block, not the video).

If something fails (Buffer error, push refused, Speko credit out), still finish what you
can, and say plainly in the final message what failed and what Alfonso needs to do.

## GROWTH RULES (12/12, from TikTok's own analytics via Windsor)
Measured on Dec 7-11: ~50 % of viewers leave by second 3 (77 % at 1 s, ~48 % at 3 s, ~23 % at 10 s); full-watch rate
2-6 %; on good days 97 % of views come from For You.
1. **Cold open.** Scene 1 gets `"cold_open": true`: everything with `at` ≤ 1 s is on screen at frame 0 (no fade-in
   from black). Scene 1 MUST show, at `"at": 0`, a `hero` hook line (top of frame, y ≈ 150-200, size 70-84) that states
   the payoff/conflict in ≤ 7 words (e.g. "Your paycheck is **leaking.**"), plus the main subject already visible. The
   first spoken words land within 0.3 s; never open on a slow setup line.
2. **`headline`** (top-level spec field, ≤ 9 words, one `**word**` boxed) = the curiosity hook shown above the video in
   the vertical format. Write a different phrase from the scene-1 hero line, e.g. "Two roads at 18. Only **one** pays you back."
3. **Open loop.** Within the first 5 s, promise something that only pays off at the end ("...and the second one is the
   one nobody checks"). Put the most surprising number before 15 s.
4. **Short arm.** One idea, one metaphor, 2-3 structures. Cut setup, not the payoff. Keep the "Follow for more money
   moves" close.
5. **Comments.** End the post `caption` with an either/or or "comment X" question that's easy to answer in one word
   ("Road 1 or Road 2? 👇", "Comment your biggest leak"). Every post so far has 0 comments.
6. **Brand green `#3DDC84` = [61, 220, 132]** (the logo's "MATH." green, Alfonso 12/12: "keep our little green theme,
   a little spark every now and then"). It marks the MONEY WIN, 1-3 times per video, never everywhere: the payoff
   number (`number` `"color": [61,220,132]`), the final hero's boxed word (`hero` `"box": [61,220,132]`), or a green
   `glow` light on the winning moment. Blue stays for "the one who does it differently". The vertical headline's boxed
   word is green automatically.
7. **Loops test (`loops` arm, from @theseomethod's "open and close loops").**
   - **chain:** every line CLOSES the question the previous line opened AND OPENS a new one, so there's never a
     resting point. Example: "Your bank is paying you to stay broke." (wait, what?) → "Your savings earns 0.4%."
     (so?) → "Prices rise 3% a year." (meaning?) → "So your $1,000 quietly becomes $970." (what do I do?) → "Unless you
     move it here..." (where?). Each scene line = answer + new hook; the last real question pays off at the end.
   - **standard:** the normal SCRIPT_FORMULA story (one open loop up front, payoff at the end).
   Log the arm (`"loops": "chain"`) like the other tests.
8. **Never** remove the `isAiGenerated` label, buy or swap engagement, or use other creators' audio/clips. TikTok
   requires the AI label, and dropping it risks the account.

## Topic bank (pick unused; rephrase freely)
why rich people rent · $5/day for 40 years · build credit the right way · 5 money moves before 20 ·
the 50/30/20 budget · emergency fund first · high-yield savings vs big banks · Roth IRA vs 401(k) ·
employer 401(k) match is free money · index funds vs picking stocks · how compound interest works ·
rule of 72 · inflation eats cash · minimum payments trap on credit cards · credit utilization ·
buy now pay later trap · car payments vs paying cash · new vs used car depreciation ·
lifestyle creep · pay yourself first · sinking funds · side hustle math · how taxes on tips work ·
what a W-2 vs 1099 means · why your first paycheck is smaller · how a credit score is calculated ·
renting vs buying a house · what a down payment really costs · net worth explained ·
assets vs liabilities · dollar-cost averaging · why timing the market fails · expense ratios ·
student loans basics · scholarships vs loans · the latte factor myth · millionaire next door habits ·
saving your first $1,000 · $100/month at 18 vs 30 · good debt vs bad debt ·
how $1M breaks down · hourly vs results-based pay · revenue vs profit · pricing your skills ·
the 4% rule · job hopping vs raises · failing fast · selling outcomes not hours · first $1K online
