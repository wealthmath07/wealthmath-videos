# BLOCKTOWN — the house style from 12/12/2026 (every video)

Alfonso, 12/12: "same animation, same illustration and captions, same everything, just a different topic every time."
Modeled on his three reference TikToks (blocky-3D "In a town where…" story videos). Everything is ORIGINAL:
our own engine, our own characters and town. Never copy another creator's characters, names, footage or audio.

Approved sample: `specs/2026-12-12-bt-balance-over-head.json` → `videos/2026-12-12-bt-balance-over-head.mp4`.
Copy its structure for every video.

## The look (locked — don't change per video)
- Vertical 9:16, rendered 720x1280, upscaled to 1080x1920, 30 fps. Hard cuts between scenes, slow camera moves inside.
- Blocky characters with big cube heads and cartoon decal faces, low-poly pastel town, soft shadows, sky + clouds + mountains.
- Captions: ONE word at a time, centered at 60% height (74% on close-ups), lime-yellow `#F2F25A` with thick black
  outline and a quick pop. `**word**` in `caption` = brand green `#3DDC84` (use it for the money number / punch word).
- Narrator: Skylar (or the plan's `voice_arm`), first person kid storyteller ("my dad…", "I checked my own number").
- Audio: plan's beat at `music_volume` 0.55 + auto SFX (whoosh on cuts, ching on coins/cash, pop on floats, boom on `shake`).
- Faint `@wealthmath.daily` watermark bottom-right (automatic).

## Writing formula (what made the references work)
1. Scene 1 = "In a town where <one weird money rule>," shown ON a character at frame 0 (12/14: never the empty `town` flyover — viewers left in the first 3 s). The rule is the hook, e.g.
   "everyone's bank balance floats over their head", "your rent is whatever your neighbor guesses",
   "you get paid in time instead of money", "every purchase shows up on a billboard", "credit scores are tattooed on your hand".
2. Cast: a kid narrator (`me`) + family/neighbors with clear archetypes (show-off, quiet saver, broke friend…).
3. Twist in the middle (the show-off is broke / the quiet one is rich / the rule backfires), with a big money number.
4. The REAL lesson, said plainly in one or two lines (index funds, interest, budgeting, debt, compounding…). Facts must be
   true; search anything you aren't sure of. If a line assumes a return, add `"note": "Assumes ~7%/yr avg. Not guaranteed."`.
5. Ending: the narrator applies it to themself (funny or relatable) + "Follow for more money moves."
- 12-16 scenes, one short sentence each (4-14 words). Long arm 55-80 s, short arm 35-50 s. Numbers as words in `line`,
  digits in `caption`.
- Every scene needs a DIFFERENT shot than the one before (change place, shot, or actors). Use 4+ different places per video.
- Rotate the town rule, the cast looks and the places between videos so no two videos look alike.

## Spec format (`specs/<date>-<slug>.json`)
```json
{"style": "blocktown", "aspect": "9:16", "time": "day", "seed": <plan seed>, "beat": "<plan beat>",
 "music_volume": 0.55, "gap": 0.12, "caption": "<post caption>",
 "cast": {"me": {...look}, "dad": {...look}},
 "scenes": [ {"line": "...", "caption": "optional on-screen text", "place": "...", ...}, ... ]}
```
**Look** (all optional): `skin`, `hair` (short, spiky, curly, long, bun, flat, cap, beanie, crown, tophat, bald),
`hair_color`, `cap_color`, `shirt`, `stripes` (stripe color), `suit` (suit color → jacket + tie), `tie`, `pants`, `shoes`,
`beard` (true/false — ALWAYS set it: unset = random 12 % beard, so women/kids got beards), `beard_color`, `chain` (gold chain), `glasses`, `logo` (text on the shirt). Unknown names get a random look.

**Scene keys**
- `place`: `town` (aerial flyover, use for scene 1), `street`, `home`, `bank`, `store`, `park`, `bedroom`, `office`, `studio`.
- `time`: `day`, `sunset`, `night` (lamps + lit windows + stars). Indoor places follow day/night too.
- `env`: `{"sign": "PAWN SHOP", "store_color": "#..", "awning": "#..", "wall": "#..", "blanket": "#..", "house_color": "#..", "floor": "#.."}`.
- `shot`: `medium` (default), `close` (face), `wide`, `low` (hero, looking up), `high`, `bed` (above a sleeping actor).
- `cam`: `push` (default), `pull`, `orbit` (default for 2 actors), `pan`, `static`. `fx`: shift the frame sideways (units).
- `shake`: `"w:word"` → camera shake + boom on that word. `note`: small disclaimer at the top.
- `crowd`: N background people, `crowd_action`, `crowd_face`.
- `actors`: list of `{"who": "<cast key>", "action": "...", "face": "...", "hold": "...", "talk": true,
  "then": [{"at": "w:word", "action": "...", "face": "...", "hold": "..."}]}`. Optional `x`, `z`, `ry`, `lead`.
  - actions: idle, walk, run (move toward camera; give `"z": -5` so they walk into frame), wave, cheer, jump, sad, cry,
    point, think, shrug, hold, phone, angry, dance, shocked, type, sit, sleep (in `bedroom` → lies in bed), fall.
  - faces: neutral, smile, happy, laugh, excited, money ($ eyes), cool (sunglasses), smug, bored, shocked, sad, worried,
    cry, angry, sleep, talk.
  - hold: cash, bigcash, phone, card, bag, coffee, gift, trophy, book.
- `props`: `{"type": ..., "at": "w:word" | seconds, "on": "<cast key>"}`
  - `float` / `label`: text over the actor's head. `text`, `color` (green/gold/red/white/#hex), `size`, `dx`, `dy`, `fade`, `rise`.
  - `coins` (burst of gold coins, `n`), `money_rain` (`n`), `cash_pile` (`n`, `dx`), `bag`, `piggy` (`broken`),
  - `car` (`color`, `dx`, `dz`, `ry`, `drive`: true = drives past), `sign` (`text`, posts in the ground), `house_sign` (SOLD),
  - `chart` (`values`, `down`: true = red/orange falling, `h`, `w`, `gap`, `dx`, `dz`), `box`.
- 2 actors stand side by side and turn toward each other; 3+ in a loose row. Max ~3 actors in one vertical shot.

## Commands
- Preview (mandatory, Read the montage): `python3 -I wm/blocktown.py specs/<file>.json work/<slug>/vo x --preview work/<slug>/pv`
  - Specific moments: add `--frames 12.5,20.1`.
  - `"at": "w:<digits>"` is a WORD INDEX, not a number: for a caption like "Chase? **-$31,000**" use `"w:1"` (or the
    exact token `"w:$31,000"` style only if it matches a caption word). Floats near store/bank signs overlap them:
    give `"dy": -0.5` or skip the float there. `**word**` turns green = money WIN only (never for a loss).
  - QC: faces visible (not hidden by floats or the caption), floats not cut off at the top, the prop/word on screen matches
    what the line says, no two neighbouring scenes look the same, total length inside the plan's length arm.
- Render (≈5 min per minute of video on this machine): `python3 -I wm/blocktown.py specs/<file>.json work/<slug>/vo videos/<date>-<slug>.mp4`
- Engine source: `wm/blocktown/engine.js` (raw WebGL2 in headless Chrome, no downloads). New places/props/actions go there;
  keep the look consistent.
