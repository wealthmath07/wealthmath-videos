# STUDIO spec — how to write a video for `wm/studio.py` (default since Dec 9, 2026)

Read DESIGN_SYSTEM.md first (measured tokens + rules). Then copy the structure of
`examples/make_down_staircase.py` (a full 76 s video) and the 7 test specs in `tests/` (one per scene structure).
Write specs with a small Python generator when geometry repeats (stairs, rows of people, curves): it avoids math mistakes.

Render: `python3 -I wm/studio.py specs/<file>.json work/<slug>/vo videos/<date>-<slug>.mp4 [--preview work/<slug>/pv]`
Single frames: `... --preview <dir> --frames 3.5,12,40` (seconds into the video).

## Canvas
`"aspect": "16:9"` (1920x1080). 5 of the 7 viral references are landscape. Captions live at the bottom (y ≈ 930).
Keep the main composition between y 80 and y 880. Characters 120-220 px tall (never smaller).

## Top level
```
{"aspect": "16:9", "style": "studio", "title", "topic", "beat", "seed", "music_volume", "caption",
 "captions": {"style": "bold"},           # bold (default) | top (motivxmab-style, use with blue accent) | soft (lockd-style)
 "lights": [...],                          # default lights; scenes can override
 "floor": {"y": 880} | {"y": 900, "kind": "perspective"},   # optional dashed floor / perspective floor
 "dust": true,                             # optional floating particles (motivxmab look)
 "camera": {"zoom": 1, "x": 960, "y": 540}, "drift": 0.025,
 "scenes": [ {line, caption, lights?, camera?, cam_dur?, cap_style?, elements: [...]}, ... ]}
```
- `"cold_open": true` (scene 1, required): elements due in the first second are fully visible at frame 0.
  `"headline"` (top level): hook text for the 9:16 wrapper (`wm/vertical.py`). See GROWTH RULES in CLAUDE.md.
- `line` = what the voice says (numbers as words). `caption` = on-screen words (digits); `**word**` = highlighted
  (white box in bold style, blue in top style); `*word*` = serif italic (soft style). `"caption": false` hides captions.
- Scene length = its voice line + 0.5 s. `min_dur` forces a minimum.

## Continuity (the most important rule)
The references are ONE continuous animation. Give persistent things an `"id"` and repeat them in the next scene:
the engine MORPHS them (position, size, alpha, values, pose) instead of cutting. Things without a matching id fade out
in 0.45 s; new things fade/draw in at their `at`. Plan each video as 2-4 "worlds" (e.g. stairs -> two cards -> stairs),
not 12 unrelated slides.

## Timing / sync
`"at"` = seconds into the scene OR `"w:<word>"` (the moment that word is spoken, case-insensitive, punctuation
kept e.g. `"w:down."`) OR `"w:<index>"`. Use word sync for every reveal that illustrates a word.
`"until"`: fade the element out at that time. `"fade"`: reveal duration (default 0.4).
`"keys": [{"at": "w:saving", "dur": 2.5, "x": 760, "y": 660, "pose_r": 150, "state": "lit", ...}]` = in-scene motion
(eased). Lines/curves/arrows draw on automatically over `draw_dur`.

## Lights
- `{"type": "cone", "x", "w0": 150, "w1": 430, "y1": <floor y under the subject>, "i": 1.0, "soft": 7}` soft spotlight.
- `{"type": "glow", "x", "y", "r": 500, "i": 0.5, "color": [60,140,255]}` ambient pool (blue = motivxmab).
Light the subject of THIS line. Lights crossfade between scenes, so moving the cone = moving attention.

## Elements
| type | props |
|---|---|
| figure | x, y (feet), h (120-220), kind suit/bust/pill, state lit/dim/ghost/outline/blue, pose_l / pose_r (arm angle: 0 down, 90 out, 150 up), prop crown/cap |
| stick | x, y, h, pose stand/walk/run/climb/point/cheer/think/sad/shrug, flip |
| pill | text, x, y, size (22), invert |
| title | text, x, y, size (24-34), color, track (0.2), font archivo/mont |
| number | value, from, prefix, suffix, decimals, label, x, y, size (90-120), count_at, count_dur |
| hero | text with **word** boxes, x, y, size (70-100) — the "KEEP [DRIVING]" headline |
| card | x, y (center), w, h, active (bright border) / false (dim), dashed |
| clock | x, y, r, speed |
| scale | x, y (base), s, tilt (-1..1), left, right (labels) |
| shop | x, y, w, roof colour, label |
| house | x, y, w, lit (0..1 window light) |
| watch | x, y, s |
| flag | x, y, label |
| xbox | x, y, w, h, label, crossed (0..1) — crossed-out option boxes |
| line | pts [[x,y],...], dashed, w, opacity, draw_dur |
| arrow | from, to, w, draw_dur |
| dot | x, y, r, rings — the glowing "you" dot on routes |
| curve | kind peak/exp/steps_up, x0, x1, y (baseline), h, w, draw_dur |
| spiral | x, y, r, turns, spin |
| grid | x, y, w, h, n — framed map grid |
| bar | x, y, w, th — glowing horizontal bar (ceiling / limit) |
| strings | xs [..], y0, y1 — puppet strings |

## Scene structures (choose by what the line MEANS)
1. **Character under light** — one figure, cone light, a pill naming the idea, one object (clock/bar). (test t1)
2. **Group in a frame, one lit** — dashed card + 3-5 figures, the subject lit, others dim. (t2)
3. **Side-by-side cards** — active vs dim card, title, big number counting, figure inside. (t3)
4. **Route / branching path** — dashed route, solid travelled line, glowing dot moving, flag, crossed boxes. (t4)
5. **Typography moment** — hero line with a boxed word, a dot line behind it. Max once per video. (t5)
6. **Blue contrast** — dust + perspective floor, white person vs blue person + their object, top captions. (t6)
7. **Curve / mountain story** — curve drawn, figure riding it, outline followers sliding. (t7)
8. **Staircase / ladder world** — line steps + figure walking up/down via keys. (examples/make_down_staircase.py)
9. **Balance scale** — two labels, tilt animates on the key word.
Use 3-4 different structures per video, and different ones across the day's 6 videos.

## Do NOT
- No white backgrounds, no tilted grids, no random colours (only white/grey + blue for "the different one").
- No sentence at the top of every scene (captions are at the bottom in bold style).
- No figure smaller than 120 px, no more than ~4 focal elements at once.
- Never reveal everything at second 0 — sync reveals to words.

## QC (mandatory before render)
Run `--preview`, Read `montage.png` (3 frames per scene). Check: nothing overlaps the caption band (y > 880),
characters big enough, the visual matches the line, no empty scenes, numbers correct. Fix and re-preview.
