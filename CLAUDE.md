# Wealth Math — daily video runbook

This repo makes and auto-posts six short money/finance videos per day for the TikTok
account **@wealthmath.daily** (owner: Alfonso). Videos are faceless 16:9 LANDSCAPE motion graphics made with the STUDIO engine (`wm/studio.py`,
rules in DESIGN_SYSTEM.md + STUDIO_SPEC.md, measured from Alfonso's viral reference videos), an AI voiceover (Speko), an original synthesized beat, and a faint
`@wealthmath.daily` watermark. Posting goes through **Buffer**, which downloads the MP4
from this repo's public raw URL.

Tools a daily run needs: Speko connector (`audio_synthesize`), Buffer connector
(`create_post`, `get_post`), and push access to `wealthmath07/wealthmath-videos`.
Run all Python with `python3 -I`.

## DAILY RUN (do every step, in order)

1. **Plan:** `python3 -I wm/plan.py next` → gives `posts` (one plan per video for today:
   `n`, voice (+ id), beat, seed, post time / `due_at`) and the topics already used.
   **Do steps 2-9 once for EACH post in `posts`** (6 per day), each with a different topic.
   Each post has a `tone` (hook-serious / hook-funny / edu-math / edu-serious / edu-funny), so write it
   that way (see "Two video types" + "Tone mix" in STORY_SPEC.md); edu videos need web research first,
   and follow the plan's `cussing` yes/no exactly (it's an A/B test)
   and log it. When `suggested_topic` runs out, invent fresh topics in the spirit of the topic bank.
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
   - 10-14 scenes, 62-80 s total (≈ 170-210 spoken words). MUST be over 60 s (TikTok only pays for videos ≥1 min); check the preview total and add a scene if it is under 62 s. Strong hook in scene 1
     (curiosity, a surprising number, or "most people get this wrong"). Second-person
     story framing, the viewer is the white figure. For hook videos, the hook IS the first line.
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
     **NO MUSIC IN THE FILE (12/9): set `music_volume` 0** — Alfonso adds a TikTok library sound by hand in the TikTok app (sound name in config `tiktok_sound`). Keep `beat` `signature` in the spec (it renders silent). SFX stay. `gap` 0.3. STORY_SPEC.md is still the guide for hook vs edu WRITING and tone.
   - Set `beat` and `seed` from the plan. Write `caption`: 1 hook line + a question to drive
     comments + 5-7 hashtags (always include #wealthmath #financetok #personalfinance).
4. **Voice (LOCKED narrator: Cartesia `Skylar`, FEMALE — the reference videos use a female narrator; never change it):** for each scene,
   in order, call Speko `audio_synthesize` with the plan's `speko_body`, replacing only `<line>` with the scene's `line`
   (keep `speed` 1.12 and the "Happy, upbeat, energized, smiling while talking" instructions — Alfonso's chosen delivery).
   Each result says where the WAV was saved; copy it to `work/<slug>/vo/l<i>.wav` (`work/` is git-ignored).
   **Then immediately** (the download link expires in 15 min) call Speko `audio_transcribe` with that result's
   download link as `audio_url` and `word_timestamps: true`, and save the returned JSON (`{"words": [...]}`) as
   `work/<slug>/vo/l<i>.json`. The renderer uses these REAL word times for captions and every `"at": "w:word"`
   reveal. If a transcription fails, retry once; if it still fails the renderer falls back to estimated timing.
   Do NOT use ElevenLabs (paid). If a voice errors, use the next voice in `config.json` and log that one;
   If Cartesia fails, retry once; then fall back to OpenAI `sage` (model gpt-4o-mini-tts, speed 1.05, calm young woman
   storyteller instructions) and log it.
5. **Preview + QC (mandatory):** `python3 -I wm/studio.py specs/<file>.json work/<slug>/vo videos/<date>-<slug>.mp4 --preview work/<slug>/pv`
   then Read `work/<slug>/pv/montage.png` and run the QC list at the end of STUDIO_SPEC.md (scale, overlaps with the
   caption band, every scene shows what its line says, nothing revealed early). Fix, re-preview until clean.
6. **Render:** same command without `--preview`.
7. **Publish file:** `git add specs videos log.csv && git commit` (end the message with the
   session's attribution lines) and `git -c push.negotiate=true push`.
8. **Schedule post:** Buffer `create_post` with `channelId` from config, `schedulingType:
   "notification"` (12/9: Alfonso asked to finish every post in the TikTok app so he can add the sound — Buffer
   reminds him at `due_at`; NEVER use "automatic" unless he says so), `mode: "customScheduled"`, `dueAt` = plan `due_at`, `text` = caption,
   `assets: [{"video": {"url": <github_raw_base + filename>}}]`,
   `metadata: {"tiktok": {"isAiGenerated": true}}`. Check the response has no `error`.
   If `due_at` is less than 15 minutes away (or past), schedule for now + 20 minutes instead and log that time.
9. **Log** (use the suggested topic text exactly as `topic` so the queue advances): `python3 -I wm/plan.py log '{"n":..,"date":..,"post_time":..,"voice":..,"gender":..,"beat":..,"tone":..,"cussing":..,"topic":..,"length_sec":..,"video_file":..,"buffer_post_id":..}'`
   then commit + push log.csv.
10. **Metrics:** for every log row older than 2 days whose `metrics_updated` is empty or
    older than 3 days, call Buffer `get_post` with `includeMetrics: true` and record views,
    likes, comments, shares with `wm/plan.py metrics '<json>'`. Commit + push.
11. **Cleanup:** delete MP4s in `videos/` older than 10 days (Buffer has already posted them).
12. **Report to Alfonso** (final message, short, casual): a compact list of today's videos
    (time, tone, topic). Remind him: at each time Buffer pings him -> open it in TikTok -> add the sound from
    config `tiktok_sound` -> set that sound's volume to ~20 % and keep "original sound" at 100 % -> post. Skip the full captions unless something is unusual.
    **Every Monday** (and whenever metrics exist for the first time) also run `python3 -I wm/chart.py`,
    commit + push `reports/results.png`, send it to Alfonso with SendUserFile if that tool exists
    (otherwise link https://github.com/wealthmath07/wealthmath-videos/blob/main/reports/results.png),
    and summarize `python3 -I wm/plan.py report` in plain words: best post time, voice, male vs
    female, beat, tone and cussing vs clean so far, and how confident that is given the sample sizes (n).

If something fails (Buffer error, push refused, Speko credit out), still finish what you
can, and say plainly in the final message what failed and what Alfonso needs to do.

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
