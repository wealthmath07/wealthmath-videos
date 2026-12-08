# Story-style spec (default style) — rendered by `wm/story.py`

Black & white, pictogram people, a glowing white "you", a tilted grid lane, captions that
appear word-by-word in sync with the voice. Example: `specs/2026-12-08-let-them-upgrade.json`.

```json
{
  "style": "story",
  "title": "Let Them Upgrade",
  "topic": "<topic text from the plan>",
  "beat": "house_deep", "seed": 21, "music_volume": 0.30,
  "caption": "<hook line> <question> #hashtags",
  "scenes": [
    {"line": "spoken words", "caption": "on-screen words (optional)", "visual": {...}, "extras": [...]}
  ]
}
```

## Writing (most important)
- Second person, story/mindset framing about money: "Right now, everyone your age is…",
  "At nineteen, nobody expects anything from you…". Make the viewer the white figure.
- 10-14 scenes, 1-2 short sentences each, 62-80 s total (must be over 1 minute). One idea per scene.
- `caption` = the same words as `line` (digits allowed: line "nineteen" → caption "19"),
  plus emphasis markup: `**WORDS**` = huge bold caps punch-in (max ~2 words, once per scene),
  `*words*` = elegant serif italic (1-2 words). Keep captions under ~22 words per scene.
- Facts still must be accurate; add a tag/counter with real numbers when you use them.

## Caption modes
- `"lines"` (default): word-by-word reveal in 1-3 lines at the top.
- `"word"`: ONE huge word at a time, top center (`**word**` / `*word*` = inverted white box). Set per
  scene with `"caption_mode": "word"` or for the whole video at the top level. Use it for
  fast, funny, or hype videos.

## Two video types (the plan's `tone` says which: `hook-…` or `edu-…`)
**Hook videos (`hook-serious`, `hook-funny`):** start from a provocative, relatable hook line, which is
the `suggested_topic`. Use it (almost) word for word as the first 3 seconds, with BIG punch words.
Then tell the story behind it (why the "larper"/"cheater"/"quiet kid" wins), and land on a
real money lesson (saving rate, investing early, skills, side income, avoiding payments).
Voice: Gen-Z, a little savage, confident, never preachy. Roast habits, not people. **Cussing is an experiment:** each plan says `cussing: yes/no`.
- `yes`: use natural, casual swearing (2-4 times, e.g. "fucking", "shit", "damn") in the voice AND captions,
  like a friend talking. Never slurs, never aimed at a group of people.
- `no`: completely clean. If the suggested hook has a swear word, clean it ("you'd actually see results"). Facts still have to be true.
**Edu videos (`edu-math`, `edu-serious`, `edu-funny`):** teach one concrete money topic. RESEARCH
FIRST: do 2-4 web searches on the topic (current numbers and limits for this year, recent news,
common myths, a surprising stat), and pick an angle that's different from the last 20 topics in
log.csv. Never repeat the same structure twice in a row (rotate between a story, a myth vs. fact,
a "3 mistakes" list, a math reveal, and a before/after).

## Beat sheet (every video)
0-2 s hook (no intro) → 2-12 s setup (who + what they want) → 12-35 s contrast (two paths / the math)
→ 35-55 s turning point (the consequence or the number that changes everything) → 55-68 s lesson
(true, no guaranteed wealth) → final line: one short command, said after a beat of silence.
If a `suggested_topic` contains "| hook:", use that hook as the first line (rewording is OK).
Recurring series labels for the first scene's `title`: mindset stories "YOU VS EVERYONE", money math
"THE REAL COST", funny roasts "BRO THINKS…". This helps viewers recognize the series.

## Tone mix
1. **Serious/mindset story** — quiet, cinematic: lane, solo + rain, stickers ("THE QUIET LEAD").
2. **Money math** — stage + networth chart, counters, real numbers.
3. **Funny** — self-aware, relatable roast of bad money habits: word captions + moon/stage,
   speech bubbles from the crowd ("lookin good bro", "bro got a car payment lmao"),
   sign boxes, deadpan punchline. Funny but never mean to the viewer; roast the habit, not the person.
No emoji in on-screen text (they're stripped); emoji are fine in the post caption.

## Every video (non-negotiable quality bar)
- **Sound effects are automatic** (whoosh on scene changes, pops on tags/boxes, ticks on counters, ching on $,
  boom on BIG words, riser before charts, ding on check marks), so use those elements on purpose to create the rhythm:
  something new should appear every 1-2 seconds.
- **Music volume by type** (set `music_volume` at the top of the spec): `hook-*` videos `0.7` (loud,
  emotional bed, about 5 dB under the voice like the viral motivational refs), `edu-*` videos `0.38` (about 10 dB under).
- **Give every scene a `title`**: a 2-5 word pill label ("THE TIME CEILING", "WHERE IT GOES").
- **Break every number down visually**: grids of people/dots for "X people × $Y", value `cards` with
  `≠`/`=`/`vs`, `scale` for "A vs B", `progress` bars, `timer` rings, `stairs` for growth, `mark` ✓/✗ for verdicts.
- **One idea per scene, one comparison per scene.** Structure: surprising claim → simple math, one step per
  scene → flip the viewer's belief → short command payoff ("CHARGE FOR RESULTS." / "START TODAY.").
- Scenes push in from the previous one automatically. To make it feel continuous, reuse the same object
  across 2-3 scenes as it transforms (box → grid → bigger grid; one stair → six stairs).
- `money: true` on a scene's `visual` adds floating dollar bills (use on wins/payoffs).
- Top-level `"accent": "blue"` (or gold/green) colors YOU + its glow, like the motivemob refs. Use blue on about half the videos.
- `you_label` on a visual puts "YOU" under the figure. Pair it with a bright `figure` labeled "FUTURE YOU".
- `caption_pos: "bottom"` (per scene or top level) puts captions under the floor line, for a cinematic feel.
- Time-skip labels: a `counter` with a string value: label "6 months later" / value "FAILED"; label "Age" / value 26.
- Top-level `"theme": "light"` = inverted white background with black figures. Use it for `hook-funny` videos.
- Swears are censored on screen automatically (F*CK) while the voice says them, for cussing=yes videos.

## Visuals (`visual.kind`)
| kind | use | options |
|---|---|---|
| `crowd` | you among everyone else on the lane | `count` (9), `crowd_fade_at` (sec), `you_ahead` 0-1 (you walk ahead), `crowd_drift` (crowd falls behind), `lane_x`, `lane_angle` |
| `lane` | you alone walking the lane | `trail` true, `you_ahead`, `scroll` (speed) |
| `solo` | close-up on you | `rings` (true), `rain` (moody), `crowd_below` |
| `strings` | things weighing you down / holding you | `labels` ["Rent","Car note",…], `ats` [sec…] when each drops in |
| `fork` | two paths / choice | `labels` ["Spend","Invest"], `count` |
| `stage` | people standing on a dashed floor under spotlights; great for "two kinds of people" / before-after | `you` (true), `you_x`, `spotlight` (on you), `groups`: [{`x`, `n`, `label`, `bright`, `spotlight`, `platform`, `at`}] |
| any kind + `moon: true` | big moon backdrop, stars, water ripples (funny/dramatic, pairs with word captions) | with `solo`: `you_x` |
| any kind + `stars: true` | twinkling stars | |

## Extras
| type | fields |
|---|---|
| `tag` | small white pill: `text`, `at`, and `x`,`y` or `dx`,`dy` relative to you (default above you) |
| `counter` | big number with spaced label: `label` ("Age"/"Day"/"Saved"), `value`, `from` (animates), `prefix` "$", `x`,`y`, `at`, `count_dur` |
| `bubble` | speech bubble (comedy, what other people say): `text` lowercase ("lookin good bro", "lmao", "you're boring"), `x`,`y` or `dx`,`dy` from you, `at` |
| `box` | outlined sign / label box: `text` ("3XL", "GYM", "FIX IT", "DAY 30\nEASY"), `x`,`y`,`size`,`at` |
| `networth` | animated net-worth line chart with big $ counter: `lump`/`monthly`, `rate` (0.07), `years`, `at`, `dur`, `labels` ["age 20","age 60"] — say "assuming ~7%" in the line |
| `grid` | dots for "1,000 people": `n` (100-10000), `x`,`y`,`w`,`h` (140,720,800,560), `at`, `dur`, `label` pill under it |
| `cards` | side-by-side value cards: `items` [{`label`,`value`,`sub`,`highlight`}], `symbol` "≠"/"="/"vs", `y` (980), `at`, `stagger`. Use with `you:false` or a visual without a centered figure |
| `progress` | bar + %: `label`, `from`, `to`, `y`, `at`, `dur` |
| `timer` | ring with big text: `text` ("23h"), `sub`, `x`,`y`,`r`, `at`, `fill` 0-1 |
| `scale` | balance: `left`, `right`, `tilt` (-1..1, + = left side heavier), `y`, `at` |
| `stairs` | growing steps with you climbing: `n`, `x`,`y`, `at`, `stagger` |
| `mark` | animated ✓ / ✗: `kind` "check"/"cross", `x`,`y`,`size`, `at` (put a ✗ over a `box` to cross it out) |
| `figure` | extra person: `x`,`y` (floor 1400), `scale`, `bright` (glowing), `color`, `label` ("future you", "his friends"), `ghost`, `at` |
| `building` | floors stacking one by one (one per attempt/failure/year): `floors`, `x`,`y`, `stagger`, `sign` ("OPEN"/"CLOSED"), you stands on top / beside it |
| `network` | system radiating to many nodes (clients, customers, income streams): `n`, `center` ("$"), `x`,`y`,`r`, `at`, `stagger` |
| `calendar` | 30-day grid that fills with ✓: `days`, `checked`, `label`, `y`, `at`, `stagger` |
| `curve` | `kind` "bell" (average vs. above average, with `marker` 0-1 placing you on it) or "exp" (scalability/compounding), `labels`, `y`, `h`, `at` |
| `sticker` | tilted black/white title card that pops in: `text` (use \n for 2 lines), `y`, `at` — use once per video for the "name" of the idea |

Keep visuals between y=650 and y=1550; captions own y=330-650. Use a different `kind`
every 1-2 scenes so the video keeps moving. Preview and fix anything that overlaps.
