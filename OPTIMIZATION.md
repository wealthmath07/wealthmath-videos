# Optimization log (goal: followers)

Every daily run reads this, decides (CLAUDE.md step 10b), and adds one dated entry at the bottom.
Data sources: `wm/plan.py report` (log.csv) and TikTok analytics via Windsor (`tiktok_organic`: per-video
new followers, For You share, retention by second).

## Running tests (mirror of config.json "experiments")
- `format`: vertical (9:16 wrap + headline, wm/vertical.py) vs landscape (16:9). Started 12/12.
- `length_arm`: short (35-50 s) vs long (62-80 s). Started 12/12.

## Locked (winners)
- none yet

## Backlog (top = next; one at a time, max 1-2 running)
1. `hook_style`: bold claim / number vs direct question vs "you're doing X wrong" (scene-1 hero + first line).
2. `topic_type`: money-mindset story vs concrete money math (e.g. via tone mix: drop the worse one from tones).
3. `caption_cta`: either/or question vs "comment X and I'll …" vs no question (watch comments + followers).
4. `slots`: try new posting windows if one slot set keeps winning (config.slot_sets).
5. `posts_per_day`: 6 vs 3 better videos (run as alternating weeks, not within a day; compare followers per day).
6. `ultra_short`: 20-30 s single-idea clips (only if short beats long).
7. `series`: "Part 1/2" cliffhangers (follow to see part 2) for the best-performing topics.
8. `music_volume` / beat energy, `captions.style` (bold vs top) — low priority.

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
