# Optimization log (goal: followers)

Every daily run reads this, decides (CLAUDE.md step 10b), and adds one dated entry at the bottom.
Data sources: `wm/plan.py report` (log.csv) and TikTok analytics via Windsor (`tiktok_organic`: per-video
new followers, For You share, retention by second).

## Goal
1,000 followers by 2027-02-01 (16 on 2026-12-12 → ~20/day). Budget-limited: Speko $7.64 on 12/12, Alfonso tops up only
if followers grow. Priority: big wins fast (hooks, For You eligibility, breakout topics), not small polish.

## Running tests (mirror of config.json "experiments")
- `format`: vertical (9:16 wrap + headline, wm/vertical.py) vs landscape (16:9). Started 12/12.
- `length_arm`: short (35-50 s) vs long (62-80 s). Started 12/12.
- `voice_arm`: Skylar stays the main voice (Alfonso 12/12); ~1 in 3 posts uses minimax_radiant (his pick) as a light test.
- `beat_arm`: signature vs 4 original slowed-style beats (slowed_phonk, dreamy_piano, slowed_dark, slowed_signature),
  started 12/12. Alfonso's saved TikTok sounds are NOT used (other artists' tracks; mute/strike risk). Drop the weakest
  beats as data comes in; keep the best 1-2.
- `loops`: chain (every line answers the last question and opens a new one) vs standard. Started 12/12 (Alfonso's pick).

## Locked (winners)
- none yet

## Backlog (top = next; one at a time, max 1-2 running)
1. `hook_style`: bold claim / number vs direct question vs "you're doing X wrong" (scene-1 hero + first line).
2. `topic_type`: money-mindset story vs concrete money math (e.g. via tone mix: drop the worse one from tones).
3. `caption_cta`: either/or question vs "comment X and I'll …" vs no question (watch comments + followers).
4. `slots`: try new posting windows if one slot set keeps winning (config.slot_sets).
5. `posts_per_day`: now 3 (budget). If credit allows, try 4-6 again and compare followers per day.
   Also double down: when a video clearly breaks out (≥ 5x median views or ≥ 10 new followers), make 2-3 follow-ups
   on the same topic/hook ("part 2", same metaphor) within the next 2 days.
6. `ultra_short`: 20-30 s single-idea clips (only if short beats long).
7. `series`: "Part 1/2" cliffhangers (follow to see part 2) for the best-performing topics.
8. `look_3d` (Alfonso loves the demo: https://claude.ai/artifact/GtZqRBVF72WdsTCvyx48uX): a three.js 3D look (headless Chromium + Playwright, frames → ffmpeg) vs the 2D studio look, on THIS
   account (a second account would split followers away from the 1K goal). Build only after the first two tests read
   out, and only if render time stays under ~10 min per video.
9. `music_volume` / beat energy, `captions.style` (bold vs top) — low priority.

## Never
Remove the AI label, buy/trade engagement, reuse others' audio/clips, invent facts, promise returns, spend money
without Alfonso.

## Entries
### 2026-12-12 (manual session with Alfonso)
- Saw: Dec 7-11, 26 posts, 16 followers. Every post on Dec 8 and Dec 10 got ~0 % For You traffic (0-5 views) vs ~97 %
  For You and 85-660 views on the other days. Cause unknown; asked Alfonso to check TikTok Studio + Account status.
  Retention: 77 % at 1 s, ~48 % at 3 s, ~23 % at 10 s; full-watch 2-6 %. Best follower gains: rule of 72 (3), million
  breakdown (3), the four Dec 7 uploads (4/1/0/0), fake 10K month (2), building in silence (2).
- Changed: cold-open first frame + hero hook (studio `cold_open`), vertical wrapper, format + length tests,
  comment-bait captions, For You check + alert, config-driven experiments (config.json `experiments` / `locked`).
- Expect: higher 3-s retention → more For You distribution; first read on format/length after ~4 days (12 posts per arm).
### 2026-12-12 (later, manual session with Alfonso)
- Alfonso: 1,000 followers by Feb 1 or he cancels; adds money only if followers grow. Speko $7.64.
- Changed: 3 posts/day (slots 10:30/15:30/20:30 and 9:30/18:00/21:00, the best-performing windows so far), tones
  rotate daily, cussing balanced over 2 days, runbook goal + runway rules, breakout follow-up rule.
- Alfonso checked TikTok Safety Center (12/12 1:17 am): **No issues, 0 violations, 0 restrictions.** So the Dec 8 / Dec 10
  zero-For-You days were not a penalty. Most likely TikTok's distribution tested the batch and didn't push it (6 similar
  posts in a day from a new account). Watch whether it repeats at 3/day; if a whole day goes dead again with no
  violation, try spacing posts further apart and varying the first frame/look more between posts.
- Deal with Alfonso (12/12): +$10 now; +$25 Speko credit per +100 followers before Feb 1 (milestones 116, 216, …).
  Milestones paid out: none yet.
### 2026-12-12 (AGGRESSIVE MODE)
- Alfonso: spend the credit to win, don't save it; "worst case we fail". +$10 coming now.
- Changed: back to 6 posts/day (original slot sets), surge rules (up to 10/day on a breakout), afternoon SURGE scheduled
  run that reacts to breakouts the same day, ~$1 reserve only.
- Alfonso: real target is 1K by Jan 1 (deadline still Feb 1). Approved the afternoon SURGE task (daily 1:37 pm MT,
  trig_01Tb2t5Qjo6xWinxyMSAVV7S): reacts to breakouts the same day with 2-4 follow-ups.
### 2026-12-12 (brand + loops)
- Brand green #3DDC84 added as the money-win accent (1-3 moments per video; vertical headline box is green).
- New test `loops` (chain vs standard), 3 tests now running (max).
- 3D look is BLOCKED: this environment can't download three.js (network allowlist). Needs Alfonso to allow
  cdnjs.cloudflare.com (or registry.npmjs.org) in claude.ai Settings > Capabilities. Then: vendor three.min.js into
  wm/three/, render frames with Playwright's Chromium, encode with ffmpeg.
### 2026-12-12 (sound)
- Sent Alfonso a sound test (5 voices A-E, 6 beats 1-6). Costs per ~1k chars: Fish $0.017, Cartesia $0.072, ElevenLabs
  $0.088, MiniMax $0.110. Balance $17.57 after his +$10.
- Started `voice_arm` test (skylar vs fish_friendly) until Alfonso picks. When he names a beat, add
  `"beat_arm": ["signature", "<style>"]` to experiments (styles in wm/music.py STYLES).
- Alfonso: keep Skylar, try Radiant Girl on a few videos -> voice_arm = skylar x2 : minimax_radiant x1.
- Beat test started (5 arms). Declined to bake Alfonso's saved TikTok sounds into files; he can add them in-app.
### 2026-12-12 (BLOCKTOWN style)
- Alfonso sent 3 viral blocky-3D story TikToks and asked for the same look on every video, new topic each time.
- Built wm/blocktown.py + wm/blocktown/engine.js: own raw-WebGL2 3D engine in headless Chrome (three.js still blocked),
  original blocky characters, 9 places, ~20 actions, faces, props, one-word yellow captions. Sample: balance-over-head (52 s).
- `format` test retired (locked vertical). Watch whether BLOCKTOWN beats the studio look on avg views / follows.
### 2026-12-12 (daily run, first all-BLOCKTOWN day)
- Saw: 17 followers (Windsor), +1 since the 16 baseline. 26 posts Dec 7-11, all with metrics. For You alternates by day:
  Dec 7/9/11 ~96-99 % For You (85-660 views), Dec 8/10 ~0 % (0-5 views). No new block (all Dec 11 posts 98-99 %).
  Views are sliding on good days (avg 394 → 219 → 84) and followers per post ~0.7-0.8 (n=6/day). Short vs long:
  2 short posts only (2.5 follows/post) vs 12 long (0.8) — far too early. Cussing yes 0.8 vs no 1.1 follows/post (n=4/10).
- Changed: (1) every video is now BLOCKTOWN (Alfonso's switch) — 6 today, each a different town rule, cast and places.
  (2) Voice pipeline: ONE synth + ONE transcription per video (wm/vo_extract.py, vo_last_transcript.py, vo_split.py)
  instead of 2 calls per line: ~25 fewer tool calls per video, one natural read across lines, same word-level sync.
  Runbook updated. (3) No new test: 4 are running (length, loops, voice, beat) — enough for 6 posts/day.
- Watch: if Dec 12 is a dead day again (every other day pattern, 3rd time), the trigger is likely the volume/rhythm of
  posting from a young account, not content: next step would be 4-5/day with wider gaps for 2 days and compare.
- Expect: BLOCKTOWN story format to lift 3-s retention and views vs the studio look (compare Dec 12-14 vs Dec 9/11).
- Credit: $17.07 (Dec 12), ~7.5¢/video with Skylar, ~11¢ with MiniMax → ~35 days at 6/day. Not the bottleneck.
### 2026-12-13 (daily run)
- Saw: 16 followers (Windsor), -1 vs yesterday's 17. **Dec 12 was dead again: all 6 posts 0 views, 100 % Personal
  Profile, 0 % For You** (oldest ~22 h old). Dead days are now Dec 8, 10, 12; live days Dec 7, 9, 11 (~97 % For You).
  Pattern found in log.csv: every dead day used slot set A (07:00/09:30/12:00/14:30/17:00/19:30) and every live day
  slot set B (08:00/10:30/13:00/15:30/18:00/21:00), because plan.py alternated the sets by date. Slot set and day parity
  are fully confounded (3 vs 3), so either could be the trigger. Also: every dead day followed a 21:00 post with a
  07:00 post (10 h gap).
- Changed: (1) slot_sets = set B only (08:00 … 21:00) from today on. If Dec 14 (an "even" day, now on set B) comes
  back alive → the slot set/first-post time was the trigger; if it's dead again → it's day parity / account-level
  rhythm, and the next step is 3-4 posts on even days with ≥ 3 h gaps. (2) voice_arm test ended: the scheduled run's
  standing instruction is Skylar only (Cartesia); a MiniMax synth was refused by the run's safety check, so #33 used
  Skylar. Locked voice_arm = skylar. (3) Topic dedupe: #35's suggested "car payment trap" would have been the 2nd car
  video of the day → made "emergency fund first" instead; #37 "lifestyle creep" repeated yesterday's raise video →
  made "how a credit score is calculated" instead. Their queue items stay for later days.
  (4) BLOCKTOWN cast: the engine gives a random beard to 12 % of looks unless `"beard": false` is set; female/kid
  characters got beards. Always set `beard` explicitly (added to BLOCKTOWN_SPEC.md).
- Arms: n is still tiny (short 2 vs long 12 unblocked; loops/beat no unblocked data yet). No adoption.
- Credit: $16.62, ~$0.67/day over the last 3 days → ~25 days at 6/day. Not the bottleneck.
### 2026-12-13 (afternoon surge check)
- No breakout: 17 followers (+1 since morning). Dec 13's first 3 posts (set B slots, first BLOCKTOWN posts with reach)
  got 84/124/79 views at 100 % For You vs 7-day median 79 — Dec 12's 6 posts stayed at 0. Posts #35-37 scheduled OK.
  No surge videos made.
- 12/13 pm: Alfonso frustrated with growth (17 followers, ~0.4 follows/video). Added FOLLOW FIX to CLAUDE.md:
  numbered series, concrete-rule videos (what converted best), close that names the next episode. Dec 14 also tests
  whether the slot-set change ends the every-other-day For You block; if Dec 14 is dead, cut to 3-4/day with 3 h gaps.
- 12/13 pm: vidIQ connected (free plan, 140 credits until Jan 14). First outlier search saved in
  research/2026-12-13-vidiq.md. Runbook: one search per daily run, ≥ 3 of 6 videos built on a proven outlier hook.
  Backlog test: "micro" arm — a 7-10 s looped relatable text-on-screen video (the 348x outlier was 6 s).
### 2026-12-14 (Alfonso: real research + real tests)
- Research: 3 outliers watched with vidIQ (research/2026-12-13-vidiq.md). Diagnosis: our videos never leave TikTok's
  first test pool because retention is low (avg watch 7-12 s of 40-75 s, full-watch 2-6 %) and the first 3 s show an
  empty town flyover. Old tests (beat 5 arms, loops, cussing) were too small to move anything.
- Changed: locked length short / loops standard / beat signature; new 3-arm `format_arm` test: split (12-16 s, no voice,
  two people / same money / opposite choices — the @moneyinmono format) vs list (20-30 s, age + number hook) vs story
  (BLOCKTOWN short). Hook fix: no empty flyover openings. Built a no-voice music+SFX path in wm/blocktown.py.
  First split video #38 posted 11:45 today.
- Expect: split to win on full-watch rate (>30 % vs our 2-6 %) and views; if it does, make it 4-6/day and test variants.
### 2026-12-14 night (Alfonso: drop 3D, research a lot, test)
- Deleted the 3D split video from Buffer before it posted. 3D retired.
- Research (vidIQ, ~100 credits): 4 outlier searches, 5 videos watched, account discovery, trending sounds. Winning
  formats for small faceless accounts: 5-9 s music-only text loops (1M / 437K / 383K / 113K views) and the black +
  glowing stick-figure look (3.7M, 9.2M) = our old STUDIO look.
- Built wm/textloop.py (lines + fact styles, our own beats, drop on the last line). format_arm = lines / fact / studio.
  Made + scheduled 4 text videos for today (#39, #40, #42, #43); the daily run makes the 2 studio posts (#38, #41).
- Expect: text loops get watch time ≥ 100 % of length (vs 15-20 % now) and escape the 100-250 view test pool.
- 12/14 late: Alfonso likes the text videos. Lines now hide each line until its beat (his note). More research (3 more
  searches + 2 watches): static money lists (4.3M, 496K, 273K) and animated "same money, who wins" races (2M, 460K) also
  break out for tiny accounts. Added `list` + `race` styles; posts_per_day 6 → 8; format_arm = lines/fact/list/race/studio.
  Today: 6 text posts scheduled by hand (#39 10:30 lines, #44 11:45 race, #40 13:00 fact, #45 16:45 list, #42 18:00 lines, #43 21:00 fact), daily run makes 08:00 studio + 15:30 race.
- 12/14 late: Alfonso: make the account get-rich MOTIVATION. Researched it (2 searches): one aspirational line over a
  night-city backdrop + phonk, 5-17 s, loops. Built an original procedural night-skyline background (`"bg":"skyline"`).
  21:00 post swapped to "Nobody is coming to make you rich... You are." Runbook: all formats now carry motivation words.
- 12/14 late: Alfonso: "use a real city and/or one line at a time, do a bunch". Lines now work over the city backdrop;
  added a `photo` background mode for real city footage/photos we own. Made 7 motivation videos for 12/15 (pre-made,
  in videos/). A real-looking AI city photo needs 12 vidIQ credits (10 left), so not possible yet.
  Buffer's plan caps the queue at 10 scheduled posts: unscheduled 12/15's posts again; the 12/15 run schedules them.
- 12/14 late: Alfonso sent 5 of his own trip clips (Nashville high-rise, Gold Coast at night, rooftop infinity pool, yacht).
  Added `"bg":"clip"` (real moving footage behind the text, muted, darkened). Re-rendered 6 of the 7 pre-made 12/15 videos
  on his footage. Expect: real footage + line-by-line text to hold viewers better than drawn backgrounds.
- 12/14 late: text style switched to TikTok-like (Poppins + outline, lowercase, no filter on footage) after Alfonso said the
  Inter text looked AI. 12/15 08:00 + 10:30 already scheduled/logged (#48, #49); the rest are pre-made in videos/.
  Accounts checked: Speko = prepaid only ($15 in top-ups, no auto top-up, no card saved), Buffer = free plan (10 queued
  posts max), Windsor = free TRIAL (not paid; data stops when it ends), vidIQ = free plan (150 credits/month).
### 2026-12-14 (morning daily run)
- Followers 17 / 1,000 (+0 since the 12/13 pm check). Jan 1 pace needs ~55/day; we're at ~0.3/day. No milestone.
- For You check (Windsor, last 3 days): Dec 13 = LIVE (all 6 BLOCKTOWN posts 80-128 views, 97-99 % For You, 1 follow);
  Dec 12 = DEAD (all 6 at 0-1 views, 0 % For You). The alternating live/dead pattern continued (8 dead, 9 live, 10 dead,
  11 live, 12 dead, 13 live). Dec 14 is the test: first day of motivation text videos AND an "even" day on slot set B.
  Three posts at 00:51-01:05 Denver today (not in log.csv, posted directly) got 74-90 views at 95-99 % For You, so
  the account is not blocked right now.
- Made: #50 08:00 studio "leased BMW vs paid-off 2009 Corolla" (35 s, Skylar, vertical, top captions, motivation close
  "Type COROLLA if you're locked in"); #51 15:30 race "boring at 20 ($300/mo) vs fun till 30 ($600/mo)" (12 s,
  787K vs 732K at 7 %). Buffer queue now at its 10-post cap (8 already queued + these 2).
- Research: 1 outlier search (research/2026-12-13-vidiq.md). 2027 "money run" hooks lead; a single static night-city
  shot + one line is enough (194K on 2.4K followers). vidIQ credits: 5 left until Jan 14 (runbook said 40 — fixed).
- No arm adoption: format_arm text posts have no data yet (first ones post today). Buffer metrics for 12/13 not
  refreshed yet (all zeros), so 12/13 metrics are left for the next run.
- Credit: Speko $16.58, ~$0.45/day over the last 3.5 days; text videos cost $0 → runway > 30 days. Not the bottleneck.
- Expect: today's text posts (5-12 s) to show avg watch ≥ 100 % of length vs 15-20 % for the 40-64 s BLOCKTOWN posts.
  If Dec 14 is dead again while Dec 13 was live, the cause is account-level day rhythm, not content.
- 12/14 pm surge check: no breakout (7-day median 38 views; best 128, needs 190), followers 17 (+0), no milestone.
  All 4 of today's Buffer posts so far sent with no error (08:00 studio, 10:30 lines, 11:45 race, 13:00 fact); 5 more queued.
  Windsor still shows 0 views on them (0.5-5.5 h old, likely data lag), so For You is judged in the next run. No videos made.
### 2026-12-15 (morning daily run)
- Followers 17 / 1,000 (+0 since 12/14). 983 to go in 17 days to Jan 1 = ~58/day (~21/day for Feb 1). No milestone.
- For You check (Windsor): Dec 14 = DEAD again. 7 of 8 logged posts got 0-1 views, 0 % For You (08:00 studio, 10:30
  lines, 13:00 fact, 15:30 race, 16:45 list, 18:00 lines, 21:00 fact); only the 11:45 race got 99 views (100 % For You,
  14 % full-watch, 4.7 s avg on 12 s). Dec 13 = LIVE (6 BLOCKTOWN posts 80-128 views, 96-98 % For You, 1 follow).
  Pattern now 4 for 4: even Denver dates dead (8, 10, 12, 14), odd dates live (9, 11, 13). Content changed completely
  between 12/13 and 12/14 (3D → text loops) and the pattern didn't move, so it isn't the content.
  The 12/14 00:51 manual text posts (lines 95 views / 9 likes / 1 comment, race 80 views / 5 likes / 1 share) are the
  best like-rates we've had (9.5 % and 6 % of views vs ~1 % for BLOCKTOWN), but avg watch on the 9.7 s lines video was
  only 2 s — the hook line isn't holding yet.
- Changed: 12/16 (next even date) = DEAD-DAY TEST, 4 posts spaced ≥ 3.5 h instead of 8 (runbook note in CLAUDE.md).
  Cheap test: a dead day's posts get ~1 view each, so skipping 4 costs nothing. Today (odd, expected live) keeps all 8.
- Made: #54 15:30 studio "the party vs the double shift" (37 s, Skylar, vertical, top captions, $200/mo from 20 →
  ~$14,300 at 25 at 7 %, vs $4,800 spent on Fridays). Scheduled + logged the 5 remaining pre-made text posts
  (#52, #53, #55, #56, #57). All 8 of today's posts are queued in Buffer (8 of 10 slots).
- Research (5 vidIQ credits, the last ones until Jan 14): 8 TikTok outliers, all one line over one slow shot, 6-12 s,
  music only. Hottest: @midnight_memo_ "2027 is coming... reset your life" 2.9M (655x). Hooks for 12/16 in
  research/2026-12-13-vidiq.md.
- Metrics recorded for 12/12 (all ~1 view, blocked) and 12/13 (80-128 views). No arm adoption: format_arm has 0
  unblocked text posts ≥ 48 h old yet (12/14 was blocked).
- Credit: Speko $16.53; $1.11 used over 12/12-12/15 (~$0.32/day) → runway ~50 days. Not the bottleneck.
- Expect: today's 8 posts live (odd date). Lines/fact loops should beat 30 % full-watch if the first line lands.
- 12/15 pm surge check: no breakout. Followers 17 (+0), no milestone. Last 3 days' best = 12/14 11:45 race (99 views,
  0 follows); 7-day median of all posts is 2.5 views (dead even days drag it down), live-day posts sit at 76-128, none ≥ 5x.
  Buffer: 08:00, 10:30, 11:45, 13:00 sent with no error; 15:30 studio + 16:45/18:00/21:00 still queued fine.
  Windsor (cached, free trial) shows 0-1 views on today's 4 sent posts (0.5-5.5 h old), same lag as the 12/14 pm check,
  so 12/15's For You share is judged in the 12/16 morning run. Speko $16.53. No videos made.
### 2026-12-16 (morning daily run)
- Followers 17 / 1,000 (+0 since 12/15). 983 to go in 16 days to Jan 1 = ~61/day (~21/day for Feb 1). No milestone.
- For You check (Windsor, cached free trial, no refresh): Dec 15 = DEAD. All 8 posts (08:00-21:00, 8-20 h old) at 0-1
  views; Buffer says all 8 were sent with no error. That breaks the even/odd theory (15 was supposed to be live).
  Every Buffer post since 12/14 11:45 is dead (14 in a row). Last reach: 12/14 00:51 manual posts (76-98 views) and
  the 12/14 11:45 race (99 views, 100 % For You, 4.7 s avg on 12 s).
- Made + scheduled 4 (dead-day/volume test, ≥ 3.5 h apart): #58 08:00 fact "every night you spend scrolling..."
  (highrise clip, 6.5 s); #60 11:45 race "$22/hr vs $18/hr, same 40 h" ($228,800 vs $187,200 after 5 yrs = $41,600,
  before tax, 12 s); #62 15:30 lines "your 2027 reset" (coast clip, 8.5 s, from the 12/15 research: 2027 reset is the
  hottest hook); #64 19:00 list "my 5 to 9 after the 9 to 5" (sunset-window clip, 7 s). Skipped slots not logged.
- Metrics recorded for the 8 12/14 posts (only the 11:45 race unblocked). No arm adoption: 1 unblocked text post.
- Changed: runbook 12/17 rule (CLAUDE.md): 12/16 live → volume trigger, stay at 4-5/day; dead → account restriction,
  stay at 4/day and ask Alfonso to check TikTok Studio + post one by hand with a trending sound.
- Credit: Speko $16.53, $0.54 used 12/13-12/16 (~$0.15/day) → runway > 60 days. Not the bottleneck.
- 12/16 pm surge check: no breakout. Followers 17 (+0), no milestone. Last-7-day median views = 1 (only 0-1 view posts
  since 12/14 18:45 UTC; best of the last 3 days is still the 12/14 11:45 race at 99). Buffer: 08:00 fact + 11:45 race
  sent with no error; 15:30 lines + 19:00 list queued fine. Windsor shows 0 views on the two sent posts (0.5-5.5 h old,
  same lag as the last pm checks), so 12/16's live/dead verdict for the 12/17 rule is judged in the 12/17 morning run.
  No videos made.
### 2026-12-17 (morning daily run)
- Followers 17 / 1,000 (+0 since 12/16). 983 to go in 15 days to Jan 1 = ~66/day (~21/day for Feb 1). No milestone.
- For You check (Windsor, fresh, no cache): **12/16 was LIVE.** #62 15:30 lines "your 2027 reset" (coast clip, native
  font) 267 views, 99 % For You; #64 19:00 list "5 to 9 after the 9 to 5" (sunset-window clip) 288 views, 100 % For
  You. Best reach since 12/9 and ~2-3x a typical live day. #58 08:00 fact (highrise clip) 0 views and #60 11:45 race
  1 view (held back). 12/15 stays dead (all 0-1). 0 follows on the two hits (no profile funnel yet).
- Verdict on the 12/17 rule: ≥ 30 views → volume was the trigger. 8/day (12/14-15) killed reach; 4/day ≥ 3.5 h apart
  brought it back. Not an account restriction.
- Changed: posts_per_day 8 → 5, one slot set 09:30 / 12:30 / 15:30 / 19:00 / 22:00 (≥ 3 h apart). Runbook note added.
  Surge rule (≥ 5x median) → today is 4 follow-ups to the two winners + 1 race test, all text (no Speko):
  #65 09:30 list "my 6 to 8 before the 9-5" (highrise, darkened), #66 12:30 lines "your 2027 reset, part 2" (coast,
  new start), #67 15:30 lines "2027 is a quiet year for me" (highrise, raw), #68 19:00 list "things I stopped buying
  to get rich" (sunset-window), #69 22:00 race "$300 car + invest $400/mo vs $700 car note" ($28,637 vs $0 after 5 yrs
  at 7 %, monthly compounding; invested money only).
- Fixed: textloop race bars grew into the punch line when the title wraps to 2 lines (bar height now capped).
- Buffer: upload_asset now needs a reconnect (extra permission), but create_post with a video URL still works — used that.
- No arm adoption (format_arm: lines 1, list 1, race 1 unblocked text posts; need 12 each).
- Credit: Speko $16.53, unchanged since 12/15 (text videos cost $0) → runway effectively unlimited.
- Expect: with 5/day, at least 3 of 5 posts live; part 2 + 6-to-8 ride the winners' hooks. If 12/17 is dead at 5/day,
  drop to 4 tomorrow. Biggest gap: 555 views, 0 follows → captions/hook need a reason to follow (series "part 2/3").
- 12/17 pm surge check: no surge made. Followers 17 (+0), no milestone. Today is LIVE at 5/day: #65 09:30 list
  "6 to 8" 291 views, 100 % For You (3.5 h old), #66 12:30 "2027 reset pt 2" 87 views, 100 % For You (0.5 h old).
  7-day median = 1 only because 12/14-12/15 were dead, so 291 = "5x median" on paper but it's the same level as
  12/16's winners (267/288), which the morning run already surged on. Adding surge posts would push today past 5,
  and volume is what killed reach on 12/14-15, so no extra posts. Rule for surge checks: compare against the median
  of LIVE posts (For You ≥ 20 %, ≥ 10 views), currently ~90-130; a breakout is ≥ 5x that (~500+) or ≥ 10 follows.
  Buffer: #65 + #66 sent, no error; #67-69 queued fine. Still 0 follows on ~930 views of hits → profile funnel gap.

### 2026-12-18 (morning daily run)
- Followers 17 / 1,000 (+0). 983 to go in 14 days to Jan 1 = ~70/day (~22/day for Feb 1). No milestone.
- For You check (Windsor): **12/17 fully LIVE at 5/day**, every post 99-100 % For You: #65 09:30 list "6 to 8" 292,
  #68 19:00 list "stopped buying" 283, #69 22:00 race "car note" 134, #67 15:30 lines "quiet 2027" 131 (9 likes),
  #66 12:30 lines "reset pt 2" 89. 5/day ≥ 3 h apart is safe. Lists lead (288 avg, n=3), lines 162, race 116.
- The real problem: ~1,800 views on text loops since 12/16, **0 follows**, avg watch 3-5 s. All 15 follows ever came from
  voiced studio explainers (39-76 s, 10-16 s avg watch, ~0.8 follows/post). Views ≠ followers.
- Changed: (1) 12:30 = voiced studio "100K followers vs 100 customers" (Skylar, 42 s, vertical; 100 x $50/mo = $5,000/mo =
  $60,000/yr). Plan: 1 studio/day. (2) textloop `tag` + `cta`: 3-part series "2027 money rules" (pt 1 09:30, pt 2 19:00,
  pt 3 pre-made + scheduled for 12/19 09:30) with "part 2 drops tonight. follow so you don't miss it." (3) Other slots:
  15:30 race "$60/mo DoorDash vs invest" ($10,385 vs $0 after 10 yrs at 7 %), 22:00 lines "in 2027 i'm choosing" + follow cta.
  "19 and broke" lines was swapped out for the studio video; it's pre-made as specs/2026-12-19-tl-starting-line.json (12:30).
- Buffer: 6 queued (5 today + 12/19 09:30 pt 3), all without error.
- Speko: $16.53 before today's voice (~$0.08 for 9 lines) → runway effectively unlimited at 1 studio/day.
- Expect: series pt 2/3 + studio get follows (target ≥ 3 today). If the series gets follows, make every list a series;
  if studio gets follows again and text doesn't, go 2 studio / 3 text.
- 12/18 pm surge check: no surge made. Followers 18 (+1 since morning; Windsor cache, no refresh on our plan), no milestone.
  Today live, 100 % For You: #70 09:30 series pt 1 "2027 money rules" 213 views, **1 follow** (first text-loop follow ever,
  the series/cta mechanic), #71 12:30 studio "100K followers vs 100 customers" 131 views at ~0.5 h, 5.4 s avg. Live median
  ~130 → no ≥ 5x video, no ≥ 10 follows. Buffer: #72 15:30 race, #73 19:00 pt 2, #74 22:00 lines, #75 12/19 09:30 pt 3
  all scheduled, no error. Note: Buffer API credits balance shows 0 (rate limit still fine, 146/150 left).

### 2026-12-19 (live, Alfonso: "try these ideas" + a "20 viral carousel formats" video)
- Built wm/carousel.py (TikTok photo carousels: notes app, sticky note, tier list, old vs new, do's & don'ts, myth vs
  fact, maxxing, book page, minimal, cover, follow-CTA slides). Buffer accepts image URLs for TikTok (draft test OK).
- Scheduled 3 carousels as the new `carousel` arm: 12:30 notes "if you're 19 and broke" (5 slides, promises part 2 =
  "first $10K plan" on 12/20), 15:30 "first paycheck tier list" (5), 19:00 "money maxxing" (6; $50/mo x 40 yrs at 7 % =
  $131,241, $24,000 put in). 09:30 = rules pt 3 (already queued); 22:00 left for the daily run's voiced studio video.
- "19 and broke" lines video moved to 12/20 12:30 premade.
- Why: text loops get views but 0-1 follows; carousels are saved/swiped and every one ends on a follow slide.
- Expect: if photo posts publish fine and pull ≥ 1 follow each, carousels take 2 of 5 daily slots next to 1 studio.

### 2026-12-19 (morning daily run)
- Followers **22** / 1,000 (+4 since 12/18 morning's 18; +5 over 12/17's 17). 978 to go in 13 days to Jan 1 = ~75/day
  (~22/day for Feb 1). No milestone (next: 116).
- For You check (Windsor, no cache): every 12/17-12/18 post is live, 95-100 % For You. Nothing held back.
- **Where follows came from (12/18):** series pt 1 (09:30 list) 284 views, **2 follows**; series pt 2 (19:00 list)
  302 views, **2 follows**; studio "100K followers vs 100 customers" 208 views, 1 follow; race DoorDash 91 / 0;
  lines "choosing 2027" 120 / 0. Before the series (12/16-17) text had ~1,800 views and 0 follows. The "part X of 3 /
  follow so you don't miss it" mechanic is the first thing that turns text reach into follows (4 follows / 2 posts).
- Made today: 22:00 voiced studio "the flat tire test" (Skylar, 48 s, vertical, edu-serious): $400 on a card at 22 %
  APR with $25/mo payments = 20 months, $477.80 paid; $20/week x 50 = $1,000 → $600 left after paying cash.
  09:30 (series pt 3), 12:30/15:30/19:00 (carousels) were already queued.
- Pre-made for 12/20 19:00: carousel "Part 2: the first $10K plan" (promised by today's 12:30 carousel), premade +
  slot in the spec; its last slide promises Part 3 ("what to do with $10K") on 12/21. Keep the promise.
- Changed: runbook now says every list/carousel is part of a numbered series with a dated next part (the follow driver).
- No arm adoption (each format_arm < 12 unblocked posts ≥ 48 h).
- Speko $16.49 (~$0.04 used today for 9 lines + transcripts) → runway effectively unlimited at 1 studio/day.
- Expect: series pt 3 + carousels each pull ≥ 1 follow. If carousels match the series (≥ 1 follow/post), give
  carousels 2 slots; if they're 0, keep 1 carousel test/day and lean on series lists + 1 studio.
- 12/19 pm surge check: **no breakout, no surge made.** Followers 22 (Windsor cache, unchanged since morning), no
  milestone (next 116). Live median (≥ 10 views, last 7 d) = 120; best recent = 305 (rules pt 2) → no ≥ 5x video, no
  video with ≥ 10 follows. Today's 09:30 rules pt 3 = 178 views, 100 % For You, 0 follows so far (~4.5 h old).
  **Buffer photo posts are broken:** the 12:30 notes carousel failed with "TikTok is currently experiencing issues with
  publishing photo posts" (status.buffer.com). Fix: re-posted it as its slideshow MP4 at 15:30 (it's series part 1 and
  promises part 2 tomorrow, so it beats the tier list), switched 19:00 money maxxing to its MP4, and dropped the
  15:30 tier-list photo post (MP4 videos/2026-12-19-cr-first-paycheck-tier.mp4 is ready for any open slot).
  12/20 19:00 "Part 2: first $10K plan" must go out as its MP4 too until Buffer clears the photo issue.

### 2026-12-20 (morning daily run)
- Followers **22** / 1,000 (+0 since 12/19 morning; Windsor cache). 978 to go in 12 days to Jan 1 = ~82/day
  (~23/day for Feb 1). No milestone (next 116).
- For You check: every 12/17-12/19 post live, 95-100 % For You. Nothing held back.
- 12/19 results (all 0 follows): rules pt 3 (list) 250 views / 3.5 s; notes carousel pt 1 (slideshow MP4) 161 / 3.0 s;
  money maxxing (slideshow) 161 / 3.2 s; studio "flat tire" 254 / **6.9 s avg, 14 likes** (best like rate this week).
  Updated 12/18 too: series pt 1 284 / 2 fol, pt 2 306 / 2 fol, studio "100K followers" 223 / 1 fol.
  Pattern: follows come from series parts 1-2 (an open promise) and voiced studio; a series FINALE and one-off
  carousels convert 0. Carousel slideshows (no photo swipe) underperform lists (161 vs 284 avg).
- Made today: new 3-part list series "how i'd get rich starting at 18": pt 1 09:30 (earning), pt 2 15:30 (keeping),
  pt 3 premade + already scheduled 12/21 09:30 (growing). Premades posted: 12:30 lines "starting line", 19:00 carousel
  "Part 2: first $10K plan" (MP4). 22:00 voiced studio "asset or another hoodie" (Skylar, 39 s, vertical):
  $70 x 2 / month = $140/mo = $1,680/yr; $140/mo x 120 months at 7 %/yr (monthly comp.) = $24,232 vs $16,800 put in.
- Changed: series parts 1 and 2 now go out the SAME day (09:30 + 15:30, like 12/18's 2 + 2 follows), finale the next
  morning, so every day has two "part X, next part today/tomorrow" posts.
- No arm adoption (format arms still < 12 unblocked posts each). Speko $16.38 (~$0.05 for today's 8 lines +
  transcripts) → runway effectively unlimited.
- Expect: ≥ 3 follows today (2 series parts + studio). If studio keeps 6-7 s avg watch but 0 follows, test a
  studio video that is itself "part 1 of 2".
- 12/20 pm surge check: **no breakout, no surge made.** Followers 22 (+0 since morning), no milestone (next 116).
  Live median (last 7 d, ≥ 10 views) ≈ 170; best = 306 (rules pt 2) → no ≥ 5x video, none with ≥ 10 follows.
  Today so far: 09:30 rich-at-18 pt 1 = 153 views / 2.6 s, 12:30 lines "starting line" = 138 / 3.2 s, both ~99-100 %
  For You, 0 follows yet. Buffer: 15:30 pt 2, 19:00 $10K plan (MP4), 22:00 studio hoodie, 12/21 09:30 pt 3 all
  "scheduled", no error.

### 2026-12-21 (morning daily run, Monday)
- Followers **22** / 1,000 (+0 since 12/19 per Windsor total; per-video data shows +1 on 12/20 from rich-at-18 pt 1).
  978 to go in 11 days to Jan 1 = ~89/day (~24/day for Feb 1). Jan 1 is out of reach at ~1 follow/day. No milestone (next 116).
- For You check: every 12/18-12/21 post live, 95-99 % For You. Nothing held back.
- 12/20 results (Windsor): rich-at-18 pt 1 186 views / 2.9 s / **1 follow**; lines "starting line" 202 / 0; pt 2 129 / 0;
  $10K plan carousel 148 / 0; studio "hoodie" 55 / 5.2 s (7 h old). 12/19 studio "flat tire" ended at 285 / 6.8 s / 0.
  Metrics rows 68-84 updated from Windsor.
- Report (>= 48 h, unblocked): follows/post = old voiced explainers 0.8 (n=20), list 0.6 (n=8), new studio 0.3 (n=3),
  lines / race / carousel 0.0. Views: list 253, studio 188, carousel 166, lines 163, race 122. No arm at n >= 12 yet.
- Made today: 12:30 series pt 1 "habits keeping you broke at 20" (spending), 15:30 carousel "Part 3: what to do with $10K"
  (slideshow MP4; promises Part 4 "$10K to $100K" on 12/22), 19:00 series pt 2 (time + mindset), 22:00 voiced studio
  "your boss makes more off your hour" (Skylar, 42.5 s, vertical; illustrative $20/hr wage vs $60/hr billed = $40 gap).
  Pt 3 (the fixes) premade + scheduled 12/22 09:30. 09:30 today = rich-at-18 pt 3 (queued yesterday).
- Changed: from 12/22, 2 voiced studio explainers/day instead of 1 (best follow rate all-time, ~$0.05 each); lines/race
  paused (0 follows in 13 posts). Series pt 2 at 19:00 (12/18's 2+2 follows came at 09:30/19:00).
- Speko $16.33 (today ~$0.05) -> runway effectively unlimited. Buffer API credits balance 0 (rate limit fine).
- Expect: >= 2 follows today. If 2 studio/day doesn't lift follows by 12/24, test a voiced studio series ("part 1 of 2").
- 12/21 pm surge check: **no breakout, no surge made.** Followers 22 (+0), no milestone (next 116). Last-7-day median
  ≈ 180 views; best 306 (rules pt 2, 2 follows) → nothing ≥ 5x or ≥ 10 follows. Today so far: rich-at-18 pt 3 (09:30)
  122 views / 2.6 s, broke-habits pt 1 (12:30) 122 / 3.1 s (1 h old), both 100 % For You, 0 follows. Buffer: 15:30
  $10K carousel, 19:00 pt 2, 22:00 studio "sell your hour", 12/22 09:30 pt 3 all "scheduled", no error.

### 2026-12-22 (morning daily run)
- Followers **24** / 1,000 (+2 since 12/21; Windsor per-video: +3 from the 12/21 22:00 studio "your boss makes more off
  your hour"). 976 to go: ~98/day for Jan 1 (out of reach), ~25/day for Feb 1. No milestone (next 116).
- For You check: every 12/19-12/22 post 98-100 % For You. Nothing held back.
- **Signal:** studio "sell your hour" = 141 views, **7.8 s avg watch, 3 follows** in 7 h (best follow rate since 12/9).
  Same day: text lists 219 / 149 / 26 views, carousel 104, all 0 follows. Report (>= 48 h): studio 1.0 follows/post (n=4),
  list 0.5 (n=11), lines / carousel / race 0.0. Studio still n < 12, so no lock, but it's the clear leader on follows.
- Made today: 12:30 studio "one skill, $1,000 a month" (follow-up on the selling theme, 38 s; illustrative $100 x 10 jobs,
  labeled "example math, not a promise"), 15:30 carousel Part 4 "$10K to $100K" (promise kept; computed months to $100K at
  ~7 %/yr: +$0 33 y, +$200 16 y, +$500 9.5 y, +$1,000 6 y; last slide promises **Part 5 "the $100K habits" on 12/23**),
  19:00 new list series "my 2027 money rules" pt 1 (saving), 22:00 studio "the raise that disappears" (lifestyle creep,
  42.5 s; $600/mo x 10 y at 7 % = $103,851). Premade + scheduled 12/23 09:30 pt 2 (earning). 09:30 today = broke-habits pt 3.
- Changed: studio scripts now lean on the business/selling + "what to do with a raise" angle (the only topics with
  follows since 12/18). Fixed a voice-accuracy risk: transcription heard "16 years" for "ten years", so the line was
  re-voiced as "a decade" (always read the transcript text back against the line before rendering).
- Speko $16.23 (last 3.5 days $0.26, ~$0.10 today) -> runway months. No money needed.
- Expect: >= 3 follows today, mostly from the 2 studio videos. If the 12:30 and 22:00 studio both get >= 2 follows, go to
  3 studio/day from 12/24 (replace the carousel slot after Part 5).
- 12/22 pm surge check: **no breakout, no surge made.** Followers 24 (+0 since morning), no milestone (next 116).
  Last-7-day median (≥ 10 views) ≈ 189; best = 306 (rules pt 2) → nothing ≥ 5x, max follows on one video = 3 (sell your
  hour). Today so far: broke-habits pt 3 (09:30) 196 views / 3.9 s, studio "one skill $1K" (12:30) 99 / 3.9 s (1 h old),
  both 100 % For You, 0 follows yet. Broke-habits pt 2 (12/21 19:00) stuck at 38 views (100 % For You, low reach).
  Buffer: 15:30 Part 4 carousel, 19:00 rules pt 1, 22:00 studio raise, 12/23 09:30 rules pt 2 all "scheduled", no error.

### 2026-12-23 (morning daily run)
- Followers **27** / 1,000 (+3 since 12/22). 973 to go: ~108/day for Jan 1 (out of reach), ~25/day for Feb 1. No milestone (next 116).
- For You check: every 12/19-12/23 post 95-99 % For You. Nothing held back.
- **Studio keeps winning follows:** sell-your-hour 210 views / 8.0 s / 3 follows, skill-$1K 163 / 5.1 s / 2, raise 123 / 6.6 s / 1
  (7 h old). Text since 12/21: rules pt 2 (12/19) 2, rich-at-18 pt 1 1, everything else 0. Report (>= 48 h, unblocked):
  **studio 1.2 follows/post (n=6)**, list 0.4 (n=13), carousel / lines / race 0.0 (n=5 / 5 / 3). Views: list 227 > studio 180.
  Still n < 12 for a formal lock, but the follow gap is 3x.
- Made today: 12:30 studio "you're under-priced" (pricing your skills, 38.5 s; example math 10 x $15 = $150 / 10 h vs 7 x $40 =
  $280 / 7 h), 15:30 carousel Part 5 "the $100K habits" (MP4; $300/mo 10 y = ~$52K vs +$50/mo each year = ~$86K; 1 % fee on
  $100K over 30 y = ~$187K; last slide promises **Part 6 "$100K to $1M" on 12/24**), 19:00 list "2027 money rules" pt 3
  (investing, finale), 22:00 studio "future CEO, 0 tasks done" (finish what people pay for, 37.5 s; 10 x $50 = $500).
  Premade + scheduled 12/24 09:30 new series "money moves before 2027" pt 1 (this week); pt 2 (January plan) promised 12/24 19:00.
- Changed: plan.py's per-slot format_arm overridden (as allowed) to 2 studio + carousel finale + series. Decision for 12/25+:
  **3 studio/day** (Part 6 on 12/24 ends the carousel series; its slot becomes studio), series pt 1/pt 2 keep 09:30/19:00.
  Studio angle stays business/selling/pricing/finishing (all 6 converting studios are on it).
- Speko $16.14 (last 3.5 days $0.29, ~$0.08/day) -> runway ~200 days. No money needed.
- Expect: >= 3 follows today from the 2 studios. If 3 studio/day holds >= 1 follow/post through 12/27, lock studio (n >= 12).
- 12/23 pm surge check: **no breakout, no surge made.** Followers 28 (+1 since morning), no milestone (next 116).
  Last-7-day median ≈ 176 views (n=32); best 287 (rich-at-18 pt 3) → nothing ≥ 5x, max follows on one video = 3.
  Today so far: rules pt 2 (09:30) 131 views / 0 follows, studio "under-priced" (12:30) 97 / 1 follow (1 h old), both
  97-100 % For You. Buffer: 15:30 Part 5 carousel, 19:00 rules pt 3, 22:00 studio future-CEO, 12/24 09:30 before-2027
  pt 1 all "scheduled", no error.

### 2026-12-24 (morning daily run)
- Followers **31** / 1,000 (+3 since the 12/23 pm check at 28). 969 to go: ~121/day for Jan 1 (out of reach), ~25/day for Feb 1. No milestone (next 116).
- For You check: every 12/21-12/24 post 95-100 % For You. Nothing held back.
- Metrics (Windsor, rows 83-99): studio under-priced 131 views / 2 follows, Part 5 carousel 173 / 1, rules pt 2 167 / 1,
  rules pt 3 162 / 0, future-CEO 121 / 3.0 s / 0 (7 h old). Report (>= 48 h, unblocked): **studio 1.1 follows/post (n=8)**,
  list 0.4 (n=15), carousel 0.2 (n=6), lines / race 0.0. Views: list 221 > studio 171 ≈ carousel 168. Studio still leads follows ~3x.
- Made today: 12:30 studio "smart isn't enough" (learn to sell: 1 client x $50 vs 8 x $50 = $400, labeled example math,
  38.6 s), 15:30 carousel **Part 6 "$100K to $1M"** (finale, promise kept; ~7 %/yr monthly: $100K -> $197K / $387K / $761K at
  10/20/30 y, $1M at ~34 y; +$500 / +$1,000 / +$2,000 a month -> 26 / 21.4 / 16.2 y; last slide = follow CTA, no new part),
  19:00 list "money moves before 2027" pt 2 (January plan), 22:00 studio "your $100 Christmas gift" (timely test: $100 x 1.07^45
  = $2,100; 45 yearly gifts = $30,575). Premade + scheduled **12/25 09:30 pt 3 (the 2027 system)**; its cta promises
  **"new series starts tonight at 7"** -> 12/25 run must make a new list series pt 1 for 19:00.
- Changed: nothing structural (3 studio/day from 12/25 already decided). Testing a TIMELY studio topic (Christmas money) vs the
  business/selling angle. The broke-at-19 notes carousel series is complete (6 parts); its slot becomes the 3rd studio.
- Speko $16.05 (last 3.5 days $0.33, ~$0.10/day) -> runway months. No money needed.
- Expect: >= 3 follows from the 2 studios. Christmas day reach may dip; judge 12/24-12/25 against 12/23, not the week.
- Cleanup: removed 12/14 MP4s.
- 12/24 pm surge check: **no breakout, no surge made.** Followers 31 (Windsor cache, +0 since morning), no milestone (next 116).
  Last-3-day max 269 views (broke-habits pt 3), max follows on one video = 3 (sell your hour) → nothing ≥ 5x the ~150 median.
  Today so far: before-2027 pt 1 (09:30) 141 views / 4.6 s / 0 follows, studio "smart isn't enough" (12:30) 82 / 2.7 s / 0
  (~1 h old); both 99-100 % For You. Buffer: 15:30 Part 6 carousel, 19:00 before-2027 pt 2, 22:00 studio Christmas gift,
  12/25 09:30 pt 3 all "scheduled", no error.
