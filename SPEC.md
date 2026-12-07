# Video spec format (specs/YYYY-MM-DD-slug.json)

```json
{
  "title": "Why Rich People Rent",
  "topic": "why rich people rent",
  "beat": "house_piano",          // from today's plan
  "seed": 10,                  // from today's plan
  "music_volume": 0.32,
  "caption": "Renting isn't the flex. Investing is. 💸 Would you rent or buy? 👇 #money ...",
  "scenes": [
    {
      "line": "What the voice says during this scene (1-3 short sentences).",
      "elements": [ ... ]
    }
  ]
}
```

Each scene lasts as long as its voice line + 0.7 s. Elements animate in at `at` seconds
after the scene starts — keep every `at` below the length of that scene's line (roughly
words ÷ 2.7 seconds), and time them to land when the voice says that thing.

Canvas is 1080x1920. Keep content between y=380 and y=1500 (TikTok covers the top tabs,
the right-side buttons and the bottom caption). Text auto-shrinks to fit, but short lines
look best: ≤ 22 characters at size 90+, ≤ 32 for cards.

## Element types
| type | fields |
|---|---|
| `text` | `text`, `y`, `size` (90), `color`, `at` (0), `fx` `"appear"`/`"pop"`, `w` (`Bold`/`SemiBold`/`Black`/`Medium`) |
| `card` | rounded box row: `text`, `y`, `color` (border+text), `at`. Space rows 150 px apart. |
| `badge` | big numbered circle: `text` (e.g. "3"), `y` (420), `at` |
| `pill` | filled label like MYTH/FACT: `text`, `y`, `color` (red) |
| `note` | small muted footnote / disclaimer: `text`, `y` (≈1480), `at` |
| `growth` | animated $ counter + curve: `lump` and/or `monthly`, `rate` (0.07), `years`, `at`, `dur` (4.5), `y` (760), `labels` ["age 20","age 60"] |
| `bars` | horizontal comparison bars: `items` [[label, value, color]...], `y` (800), `at`, `stagger` (1.6), `gap` (260), `format` `money_k`/`money`/`pct` |

Colors: `white`, `muted`, `green` (good/money), `red` (bad/myth), `gold` (highlight), `blue`.

## Layout recipes
- Hook: 2-3 `text` lines at y≈700-1020, last one `pop` in green/gold.
- Numbered tip: `badge` y 420, title `text` y 640 (+105 for 2nd line), then `card`s from y 900 (1 title line) or 990 (2 lines), 150 apart.
- Math scene: title `text` y 450 + `growth` (y 760). Add a `note` disclaimer when you assume a return.
- Comparison: title y 560 + `bars` at y 800.
- Outro: `text` y 790, `pop` y 950 (green), `Follow for more money moves` muted SemiBold size 52 at y 1150.
