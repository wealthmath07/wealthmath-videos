# Cinematic spec (v2, the default since Dec 9 2026)

Renderer: `python3 -I wm/story2.py <spec.json> <voice_dir> <out.mp4> [--preview <dir>]`
Example: `specs/2026-12-08-first-10k-hardest.json` (copy its structure).

## The look (copy the viral refs exactly)
- Black, near-empty stage. ONE idea per scene. Lots of empty space. Soft spotlight beam, dashed floor
  line, film grain, bloom. Nothing busy: no grids of pills, no rain, no clutter.
- The viewer is the **glowing white bust figure** (`you`). Others are `figure` with style `hollow`
  (outline) or `dim` (grey). Use 1 figure, a small crowd, or a people grid. Never more than ~3 elements on screen.
- **One persistent world object** per video when possible: a curve, a box, a grid that carries across
  several scenes with `"span": N` (or `"all"`). Its time keeps running across the spanned scenes, so a rider
  can climb the curve over 20+ seconds. This continuity is what makes the refs feel premium.
- Captions: word-by-word at the top (upcoming word faintly previews). `**big**` for the 1-2 key words or
  numbers per scene, `*italic*` (serif) for the emotional word. Digits on screen, words in `line`.
- Big numbers via `counter` (counts up with ticks + cash ching). Small grey spaced labels via `label`.
  White `pill` only for one key phrase per scene, max.

## Narrator
OpenAI `gpt-4o-mini-tts` through Speko, voice from the plan, **use the plan's `speko_body` exactly**
(it carries model, speed 0.95 and the calm documentary / deadpan instructions). Write lines that breathe:
short sentences. "Your hours. Your shifts. Your time." Fragments are good. No hype words, no exclamation marks.

## Music
`beat` = plan's beat (`cinematic_piano` or `cinematic_dark`), `music_volume` 0.42 (all tones).

## Spec fields
Top level: `style: "cinematic"`, title, topic, beat, seed, music_volume, caption, scenes.
Optional: `push` (camera zoom over the video, default 0.07), `bloom` (0.6), `gap` (0.55 s after each line),
`floor` (true), `beams` ([540]).
Scene: `line`, `caption`, `elements` [...], optional `floor: false` (hide floor, e.g. under a chart),
`beams: []` (no spotlight).

Stage geometry (1080x1920): captions use y 300-560. Floor y=1400. Put the main visual between y 650 and 1450.
Every element takes `at` (seconds into its scene) and optional `span`.

| type | key fields |
|---|---|
| you | x, y (feet, default 1400), scale (1.25), alpha, point ("left"/"right"), prop ("crown"/"cap"), to [x,y] + move_at, move_dur (walk), label |
| figure | same as you + style "hollow"/"dim" |
| crowd | n, x0, x1, y, scale, style, highlight (index that is you), stagger |
| people_grid | cols, rows, x, y, gap, highlight (index) — "1 in 50" style |
| curve | kind peak/exp/flat/bell/steps/zigzag_up, x0, x1, y (baseline), h, draw_dur, dots, rider {from, to, at, dur, scale, prop}, followers [{u, style, at}] |
| counter | value, from, prefix, suffix, label, x, y, size, count_dur, comma |
| big | text, sub, x, y, size |
| pill | text, x, y |
| label | text, x, y, size |
| icon | name clock/box/bill/coin/gauge/magnifier/laptop/phone/house/car/trophy/lock/check/cross/store, text (box label, store sign, gauge value 0-1), x, y, scale, cross_at (strike it out) |
| prop | name (any of: airfryer, bag, bank, bell, brain, briefcase, bulb, calculator, car, card, cash, chain, chartdown, chartup, chat, clock, coffee, coin, controller, crown, dumbbell, fire, food, gift, gradcap, hoodie, hourglass, house, key, laptop, lock, magnifier, mail, moneybag, paycheck, phone, piggy, receipt, rocket, scaleicon, school, scissors, shoe, skull, target, tax, test, ticket, trophy, wallet), x, y, size (240), anim pop/drop/slide/shake/spin/float, label, glow, cross_at — plays the meme "vzyee" zap |
| props | items [name or {name, label, anim, cross_at, glow}], y, size, gap, stagger — a row of 2-3 props popping in one by one |
| hours_grid | cols, rows, x, y, cell, dur, fill (0-1), caption — great for "625 hours of work" |
| bars | items [{label, fill}], y — segmented progress bars |
| split | y, top, bottom — dashed divider for "them vs you" |
| vs | text, x, y |
| line | from [x,y], to [x,y], dur |

## Show what the line says + meme sounds (Alfonso, Dec 8)
- **Every scene shows the actual thing the line is about** with a `prop`/`props` (hoodie, car, paycheck,
  credit card, phone, air fryer, 401(k) piggy bank…). Don't fall back to the same bust/curve/beam layout
  scene after scene. Never use the same layout in two consecutive scenes, and no prop more than twice per video.
  `icon` also accepts any prop name. Words → objects: "car payment" = car + card, "taxes" = tax + paycheck,
  "scrolling" = phone, "grind" = dumbbell/clock, "stuck" = chain/lock, "win" = trophy/crown (glow).
- **Meme SFX (synthesized, automatic):** props enter with the "vzyee" zap, rows with swishes, `cross_at` with a
  record scratch, BIG words with the boom. Override per element with `"sfx"` or per scene with
  `"sfx": [[sec, kind], ...]`. Kinds: vzyee, record, bonk (fail/dumb move), slideup / slidedown (number goes up/down),
  bling (win/money), swish, boom, ching, ding, pop, riser, whoosh. Aim for a sound every 1-2 s.

## Writing rules (unchanged)
10-14 scenes, 62-80 s, MUST be over 60 s. Hook in the first line. Accurate facts (search when unsure),
"Assumes ~7%/yr. Not guaranteed." label on return math, "Rules & limits apply. Not financial advice." on
tax/retirement topics. Last scene: punchline + "Follow for more money moves". Censoring of swears on
screen is automatic.

## Preview check
Read `montage.png` (2 frames per scene). Fix: anything overlapping captions (y < 600), elements touching
each other, more than ~3 things on screen, empty scenes with nothing moving. Re-preview after fixing.
