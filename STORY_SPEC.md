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
- 9-13 scenes, 1-2 short sentences each, 55-75 s total. One idea per scene.
- `caption` = the same words as `line` (digits allowed: line "nineteen" → caption "19"),
  plus emphasis markup: `**WORDS**` = huge bold caps punch-in (max ~2 words, once per scene),
  `*words*` = elegant serif italic (1-2 words). Keep captions under ~22 words per scene.
- Facts still must be accurate; add a tag/counter with real numbers when you use them.

## Visuals (`visual.kind`)
| kind | use | options |
|---|---|---|
| `crowd` | you among everyone else on the lane | `count` (9), `crowd_fade_at` (sec), `you_ahead` 0-1 (you walk ahead), `crowd_drift` (crowd falls behind), `lane_x`, `lane_angle` |
| `lane` | you alone walking the lane | `trail` true, `you_ahead`, `scroll` (speed) |
| `solo` | close-up on you | `rings` (true), `rain` (moody), `crowd_below` |
| `strings` | things weighing you down / holding you | `labels` ["Rent","Car note",…], `ats` [sec…] when each drops in |
| `fork` | two paths / choice | `labels` ["Spend","Invest"], `count` |

## Extras
| type | fields |
|---|---|
| `tag` | small white pill: `text`, `at`, and `x`,`y` or `dx`,`dy` relative to you (default above you) |
| `counter` | big number with spaced label: `label` ("Age"/"Day"/"Saved"), `value`, `from` (animates), `prefix` "$", `x`,`y`, `at`, `count_dur` |
| `sticker` | tilted black/white title card that pops in: `text` (use \n for 2 lines), `y`, `at` — use once per video for the "name" of the idea |

Keep visuals between y=650 and y=1550; captions own y=330-650. Use a different `kind`
every 1-2 scenes so the video keeps moving. Preview and fix anything that overlaps.
