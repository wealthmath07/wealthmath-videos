# Wealth Math design system (v3 "studio") — derived from the reference videos

Status: ACTIVE — the daily run uses it from Dec 9, 2026 (Alfonso: "tomorrow's posts should be the new ones"). Tests in `tests/`.
Renderer: `wm/studio.py`. Previous system preserved at git tag `pre-studio-overhaul` (story.py / story2.py untouched).

## 1. What was measured (Dec 8, 2026)
Reference set (Group A): hush.run (time ceiling, 1024x576, 69 s), motivxmab (blue figures, 1024x576, 53 s),
gearoriginality (GPS, 1024x576, 51 s), lockd.in (peak curve, 576x1024, 69 s), byvantheorvisuals ($7 / 10K box,
576x1024, 69 s) + earlier staircase (1024x576, 42 s) and dark-explainer (1024x576, 67 s).
Group B (failures): "Why Rich People Rent" text-card video, the 12/8 larper (tilted grid) video, the white "Bro thinks" video.

| Property | Measurement | Our old system |
|---|---|---|
| Orientation | **5 of 7 refs are 16:9 landscape**, 2 are 9:16 | always 9:16 |
| Hard cuts (ffmpeg scdet >8) | **0-3 per video**: one continuous animation, scenes morph | hard cut every scene |
| Background | 5th-percentile luminance 0-4/255, median 0-15 | 6-16 + flat grey gradients / white theme |
| Spotlight (hush) | soft trapezoid ~11 % W wide at top -> ~28 % at floor, +~45 luminance, haze outside edge, pool on floor | hard polygon, blurred |
| Character height | 17 % (hush), 20 % (motivxmab), 10 % (GPS dot-figure), ~14 % (lockd) of frame height | 6-9 % |
| Character silhouette | suit: head r .16h, body .64h, shoulders .54h -> hem .62h, black tie, capsule arms; bust: head r .19h, tombstone body .58h x .62h | blobs / thin stick men |
| Character fill | gradient 252 -> ~214 (lit), 118 -> 82 (dim), blue core (128,236,252) + blue glow | flat colour |
| Glow | every white object blooms; halo ~0.6x figure height | weak |
| Pill label | white capsule, black Archivo-Black-style caps, +8 % tracking, ~2 % H tall | Inter, inconsistent |
| Titles | heavy caps, +15-20 % tracking (TIME CEILING • LOCKED) | none |
| Big numbers | heavy geometric sans, cap ≈ 5-6 % H, glow | Inter Black, ok |
| Captions | 3 systems: GPS = bottom, uppercase ExtraBold, words pop, key words in white boxes; motivxmab = small top line, key word blue; lockd = sentence case, upcoming words blurred | one generic system |
| Containers | 1.5-2.5 px white border, radius ~1.8 % H, dark fill; inactive = 28 % border + dimmed content | rarely used |
| Accent colour | only blue (motivxmab) for "the one who does it differently" | random blue/gold/green, red/green text cards |
| Transitions | elements fade 0.3-0.5 s or MORPH into the next layout; camera eases | 0.24 s push / crossfade cuts |

## 2. Root causes found in the old code (audit)
- `story.py` / `story2.py` are **scene-per-file** renderers: every scene is rendered separately and concatenated,
  so continuity is impossible -> "resets to an unrelated composition" (Group B look).
- Layout is hand-placed per element with small default sizes (figures 0.75-1.45 scale ≈ 120-200 px tall on a
  1920 canvas) -> "objects too small, excessive empty space".
- Spotlight = blurred polygon of fixed size on every scene -> "rigid triangle, identical lighting".
- Lane/tilted grid was the default `kind` in story.py -> "tilted grids everywhere".
- Captions were always a sentence at the top -> "random sentences at the top of every scene".
- Theme `light` existed for hook-funny -> the white video.
- Figures were drawn as flat shapes, no gradient, no proper silhouette proportions.

## 3. Tokens (all sizes in px at 1080 short side; multiply by U = min(W,H)/1080)
- BG (5,5,7); ambient radial +9; vignette to 25 % at corners; grain sigma 3.2.
- Light cone: w0 150, w1 430, soft 7, intensity 46/255; glow light r 300-700 (blue: (60,140,255)).
- White (246,246,246); dim (92,92,98); blue (128,236,252) / deep (40,130,235).
- Character h: 150-220 (16:9) — never below 120. Suit for work/time/money-earning stories; bust for social /
  life comparisons; stick for climbing / walking metaphors; pill for map/route metaphors.
- Pill: Archivo Black 22, tracking .08, height 2.1x font. Title: Archivo Black 24-34, tracking .2.
- Number: Archivo Black 90-120 with small label (Montserrat ExtraBold 15, tracking .22) above.
- Card: radius 18, border 2.5 (active 0.9 / inactive 0.28 alpha).
- Captions: bold = Montserrat ExtraBold 46 caps, y = 86 % H (16:9) / 20 % H (9:16); top = Montserrat Bold 34 caps at y 110;
  soft = Inter SemiBold 50 with blurred upcoming words.
- Motion: easeInOutCubic for moves/morphs (0.6 s), easeOutCubic for reveals (0.4 s), line draw-on 0.8-2.4 s,
  counters 0.8-1.4 s, camera 1.2 s + slow 2.5 % drift over the video. No bounce, no random rotation.

## 4. Scene structures (pick from narration, never by default)
character-under-light · side-by-side cards (active vs dim) · crowd / group in a frame with one lit ·
route / branching path with a travelling dot · balance scale · curve / mountain with riders ·
big-number reveal · hero typography line · blue-highlight contrast (one person different) · object
transformation (morph by `id`).

## 5. Sync rule
Every element's `at` should be a word (`"w:ceiling"`) when it illustrates that word. Never reveal the whole
scene before the narrator explains it.

## 6. QC rule
After every preview: compare against the matching reference frame (`tests/compare/`), check scale (characters
≥ 14 % H), no element overlaps captions, ≤ 3 focal elements, only one accent colour, no white backgrounds.

## 7. Locked audio identity (12/8, approved-sample candidate)
Measured on the references (music mixed in, so approximate): speech rate 6.1-7.7 syllables per voiced second,
21-40 pauses/min averaging 0.35-0.6 s, speech level only ~1-4 dB above the music in gaps, music energy
sub 33-69 % / low-mid 21-36 % / mid 5-17 % / high 4-18 %, pulse ~80-100 BPM (or double-time hats).
Our old narrator was far too slow (4.0 syl/s, 56 pauses/min): fixed.
- Narrator: **FEMALE** — the references' narrator median pitch is ~155-215 Hz (6 of 7). Locked: Cartesia `Skylar`
  (db6b0ed5-d5d3-463d-ae85-518a07d3c2b4): median 178 Hz, IQR 153-216 Hz (expressive like the refs), 6.8 syl/s.
  (Ash, a male voice, was briefly chosen by mistake on 12/8 and replaced the same night.)
- Music: `signature` (wm/music.py) — dark sub-heavy bed, ~94 BPM, sparse distant piano, air + soft hats, swell in
  the second half; measured band split 61/15/13/11 %. Original synthesis (the references' exact tracks could not be
  identified, and their audio can't be reused).
- Mix: music loudnorm -16 then x0.55, side-chain ducked under the voice, SFX bus x0.35, master -14 LUFS.
- Scene gap 0.3 s (pauses come from sentence breaks, not dead air).
- Word timing: real per-word timestamps from Speko transcription (`vo/l<i>.json`).

## 8. Alfonso's favourite reference (cryothum, 12/9) — measured
Narrator: female, median 184 Hz, range 134-278 Hz (wide = the "urgent" energy), 7.3 syl/s, only ~21 pauses/min
(continuous delivery), voice ~3.6 dB over the music. Skylar "upbeat" measures 182 Hz / 144-287 Hz — near-identical.
Music: ~97 BPM, band split 37/35/13/15 % -> `signature` retuned to 97 BPM and 45/30/12/13 %.
His preferred TikTok sounds (Solitude - juno, Solace - Txmy, Expansión, Clouds as Witnesses - $uicideboy$, oskr./AH MUSIC
originals) are copyrighted library tracks: they can't be baked into our files or attached through Buffer's API.
Visual notes from it: very sparse white line-art (coin, scale with price/value pans, glasses + globe, building with
"A REASON" pill, hub-and-spoke "REASON" diagram with convenience/time saved/problem solved/certainty icons,
complex-gears vs simple-paperclip with effort/value bars, Venn of wants/frustrations/willing to pay, "WEALTH" glowing
word, dotted network of people). Objects are thin 2 px outlines, lots of black space, tiny spaced caps labels.
