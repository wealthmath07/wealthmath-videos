"""Approval sample (12/8): 'Same paycheck' — 2-person contrast formula, studio engine, signature music, Ash narrator."""
import json
LX, RX, FY = 620, 1300, 820
cone = lambda x, i=1.0: {"type": "cone", "x": x, "w0": 120, "w1": 360, "y1": FY, "i": i}
fig = lambda side, **kw: {"id": "fig" + side, "type": "figure", "kind": "suit", "x": LX if side == "L" else RX, "y": FY, "h": 200,
                          "pose_l": 10, "pose_r": 10, **kw}
pay = lambda side, **kw: {"id": "pay" + side, "type": "number", "x": LX if side == "L" else RX, "y": 300, "size": 96,
                          "value": 4000, "prefix": "$", "suffix": "/mo", "label": "PAYCHECK", **kw}
stack = [("car", "New car", 440), ("phone", "New phone", 508), ("apt", "Bigger apartment", 576)]
def stack_el(key, text, y, **kw):
    return {"id": "s_" + key, "type": "pill", "text": text, "x": LX, "y": y, "size": 19, **kw}
floor = {"id": "floor", "type": "line", "pts": [[200, FY], [1720, FY]], "dashed": True, "w": 1.6, "opacity": 0.3}
S = [
 {"line": "Two people earn the exact same paycheck.", "caption": "Two people earn the **exact same** paycheck.",
  "lights": [cone(LX), cone(RX)],
  "elements": [dict(floor, at=0), fig("L", at="w:Two"), fig("R", at="w:people"),
               pay("L", **{"from": 0}, at="w:paycheck.", count_dur=0.7), pay("R", **{"from": 0}, at="w:paycheck.", count_dur=0.7)]},
 {"line": "One upgrades his life with every raise. New car. New phone. Bigger apartment.",
  "caption": "One upgrades his life with every raise. New **car.** New **phone.** Bigger **apartment.**",
  "lights": [cone(LX), cone(RX, 0.25)],
  "elements": [floor, fig("L", keys=[{"at": "w:upgrades", "dur": 0.6, "pose_r": 120}]), fig("R", state="dim"),
               pay("L", keys=[{"at": "w:apartment.", "dur": 1.0, "value": 0, "label": "LEFT OVER"}]), pay("R", alpha=0.35)] +
              [stack_el(k, t, y, at="w:" + ("car" if k == "car" else "phone" if k == "phone" else "apartment.")) for k, t, y in stack]},
 {"line": "The other keeps living the same, and invests the difference.",
  "caption": "The other keeps living the same, and **invests** the difference.",
  "lights": [cone(LX, 0.25), cone(RX)],
  "elements": [floor, fig("L", state="dim"), fig("R", state="lit"), pay("L", value=0, alpha=0.35, label="LEFT OVER"), pay("R")] +
              [stack_el(k, t, y, alpha=0.35) for k, t, y in stack] +
              [{"id": "growth", "type": "curve", "kind": "exp", "x0": 1430, "x1": 1760, "y": FY, "h": 330, "w": 4, "at": "w:invests", "draw_dur": 1.4},
               {"id": "plus", "type": "pill", "text": "+ $500 / mo invested", "x": RX, "y": 470, "size": 19, "at": "w:difference."}]},
 {"line": "Ten years later, one has payments. The other has about eighty six thousand dollars.",
  "caption": "**10 years later,** one has payments. The other has about **$86,000.**",
  "lights": [cone(LX, 0.25), cone(RX, 1.1)],
  "elements": [floor, fig("L", state="dim"), fig("R"), pay("L", value=0, alpha=0.35, label="LEFT OVER"),
               pay("R", value=86542, **{"from": 4000}, suffix="", label="INVESTED", count_at=0, count_dur=1.6, at="w:about")] +
              [stack_el(k, t + "  •  payment", y, alpha=0.6) for k, t, y in stack] +
              [{"id": "growth", "type": "curve", "kind": "exp", "x0": 1430, "x1": 1760, "y": FY, "h": 520, "w": 4},
               {"id": "plus", "type": "pill", "text": "+ $500 / mo invested", "x": RX, "y": 470, "size": 19},
               {"type": "pill", "text": "10 years later", "x": 960, "y": 95, "at": 0},
               {"type": "title", "text": "$500/mo for 10 yrs  •  assumes ~7%/yr  •  not guaranteed", "x": RX, "y": 380, "size": 13,
                "font": "mont", "color": [160, 160, 166], "track": 0.1, "at": "w:about"}]},
 {"line": "Same paycheck. Only one of them is free.", "caption": "Same paycheck. Only one of them is **free.**",
  "lights": [cone(LX, 0.15), {"type": "glow", "x": RX, "y": 700, "r": 420, "i": 0.7, "color": [60, 140, 255]}, cone(RX, 0.8)],
  "elements": [floor, fig("L", state="dim"), fig("R", keys=[{"at": "w:free.", "dur": 0.5, "state": "blue", "pose_l": 150, "pose_r": 150}]),
               pay("L", value=0, alpha=0.2, label="LEFT OVER"), pay("R", value=86542, suffix="", label="INVESTED"),
               {"id": "growth", "type": "curve", "kind": "exp", "x0": 1430, "x1": 1760, "y": FY, "h": 520, "w": 4}]},
]
spec = {"aspect": "16:9", "style": "studio", "title": "Same Paycheck", "beat": "signature", "seed": 5, "music_volume": 0.55,
        "captions": {"style": "bold"}, "gap": 0.3, "scenes": S}
json.dump(spec, open('specs/sample-same-paycheck.json', 'w'), indent=1)
print('ok')
