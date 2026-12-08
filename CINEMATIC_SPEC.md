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
- Captions: like the refs, the whole phrase shows BLURRED first and each word sharpens as it's spoken. `**big**` for the 1-2 key words or
  numbers per scene, `*italic*` (serif) for the emotional word. Digits on screen, words in `line`.
- Big numbers via `counter` (counts up with ticks + cash ching). Small grey spaced labels via `label`.
  White `pill` only for one key phrase per scene, max.

## EVERY SCENE MUST ILLUSTRATE ITS OWN LINE (Alfonso's #1 complaint, 12/8)
The refs never reuse a generic animation: what you SEE is literally what the voice says.
- Before writing elements, write the picture for each line in plain words ("he climbs 5 steps", "the
  staircase slides him back down", "3 friends with '...' bubbles while you hold a lit bulb"). Then build it.
- Pick ONE world metaphor per video that fits the topic and keep it the whole video (stairs / mountain /
  box / people grid / hours grid / bulb + crowd / blocks stack / flame / zigzag / a scene you compose with
  `shapes`). Rotate worlds across the day: never two videos with the same world on the same day, and do not
  reuse yesterday's worlds if you can avoid it (check specs/ from the last 2 days).
- Never fall back on "curve + counter" or "box + grid" by default. A counter is a detail ON the world, not the world.
- Characters act: climb, slide back, run, cheer, shrug, point, stand with the crowd, say things in bubbles.
- If the library has no prop for what's said, draw it with `shapes` (lines, arrows, rects, circles,
  dashed circles, polygons, text, dots, glow). Example: a bucket with holes = poly + dots falling.

## Narrator
OpenAI `gpt-4o-mini-tts` through Speko, voice from the plan, **use the plan's `speko_body` exactly**
(it carries model, speed 0.95 and the calm documentary / deadpan instructions). Write lines that breathe:
short sentences. "Your hours. Your shifts. Your time." Fragments are good. No hype words, no exclamation marks.

## Music + loudness (measured from the refs)
`beat` = plan's beat (`larp_dark` dark choir/sub/piano, `larp_phonk` cowbell drift-phonk, `cinematic_piano`).
All original synths (trending TikTok sounds can't be embedded: copyrighted + not possible via the API).
`music_volume`: hook-* and motivational = **0.6** (music ~6 dB under the voice, like the viral motivational refs);
edu-* = **0.4** (explainers keep the bed quieter). SFX are automatic.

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
| stick | stick figure: x, y, scale (1.4), pose stand/walk/run/climb/point/cheer/think/sad/shrug/lying, glow, to [x,y] + move_at/move_dur (walks), flip, label |
| sticks | row of stick figures: n, x, gap, y, scale, pose, alpha |
| stairs | world: x, y (bottom-left), steps, step_w, step_h, landing, house, house_at, house_glow, draw_dur, figures [{scene, step OR from/to (0 = floor, 1..n = step, n+1 = landing), move_at, dur, pose, glow, scale}], trail {from,to,at,dur}. Use `span` + figures keyed by `scene` index so the same staircase carries the story. |
| bubble | text ('' = "..."), x, y, kind speech/thought, size |
| bulb | x, y, scale, on_at (glows from then) |
| flame | x, y (base), scale (flickers) |
| card | big white number card: text, x, y, scale, caption |
| blocks | stack that builds one block at a time: n, x, y, every (secs), label |
| divider | dashed vertical line: x, y0, y1 |
| orbit | dashed option circles: items [{x, y, r, icon, label, cross_at}] |
| zigzag | rising dotted path: x0,y0,x1,y1, n, dashed, dots, draw_dur |
| shapes | free drawing: shapes [{s: line/arrow/dashed/rect/rrect/circle/dcircle/poly/text/label/dot/glow, from/to, box, xy, r, pts, closed, fill black/white, w, at, dur, text, size}] |
| money_rain | falling bills: n, seed |
| person_box | you inside a glowing 3D box (ending shot) |

Icons now also: credit_card, bank, scale (text = tilt -1..1), calendar (text = fraction checked), funnel, ladder,
star, doc, dumbbell, briefcase, couch, gears (spin).
Counters take `decimals` (e.g. 0.39%).

## Writing rules (unchanged)
10-14 scenes, 62-80 s, MUST be over 60 s. Hook in the first line. Accurate facts (search when unsure),
"Assumes ~7%/yr. Not guaranteed." label on return math, "Rules & limits apply. Not financial advice." on
tax/retirement topics. Last scene: punchline + "Follow for more money moves". Censoring of swears on
screen is automatic.

## Preview check
Read `montage.png` (2 frames per scene). Fix: anything overlapping captions (y < 600), elements touching
each other, more than ~3 things on screen, empty scenes with nothing moving. Re-preview after fixing.
