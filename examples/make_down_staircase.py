"""Builds specs/2026-12-08-studio-down-staircase.json — the reference example for the studio engine."""
import json
BASE, SW, SH, N, X0 = 860, 112, 50, 10, 330          # stairs geometry (16:9 canvas)
def step(k):   # standing spot on step k (0 = floor before stairs)
    return [X0 - 40, BASE] if k == 0 else [X0 + SW * (k - 0.5), BASE - SH * k]
pts = [[X0 - 160, BASE], [X0, BASE]]
for k in range(N):
    pts += [[X0 + SW * k, BASE - SH * (k + 1)], [X0 + SW * (k + 1), BASE - SH * (k + 1)]]
top = pts[-1]
pts.append([top[0] + 260, top[1]])
LAND = [top[0] + 70, top[1]]
HOUSE = [top[0] + 190, top[1]]
stairs = {"id": "stairs", "type": "line", "pts": pts, "w": 3.2, "at": 0.2, "draw_dur": 1.6}
floor = {"id": "floorline", "type": "line", "pts": [[-40, BASE], [X0 - 160, BASE]], "dashed": True, "w": 1.6, "opacity": 0.35, "at": 0}
def you(k, **kw):
    x, y = step(k)
    return {"id": "you", "type": "figure", "kind": "suit", "x": x, "y": y, "h": 150, "pose_l": 10, "pose_r": 10, **kw}
house = {"id": "house", "type": "house", "x": HOUSE[0], "y": HOUSE[1], "w": 150}
cone_you = lambda k, i=1.0: {"type": "cone", "x": step(k)[0], "w0": 110, "w1": 300, "y1": step(k)[1], "i": i}
num = lambda **kw: {"id": "num", "type": "number", "x": 600, "y": 300, "size": 120, **kw}
S = []
S.append({"line": "Imagine you, standing at the bottom of a staircase.", "caption": "Imagine **you,** standing at the bottom of a staircase.",
          "lights": [cone_you(0)], "elements": [floor, stairs, you(0, at=0.4)]})
S.append({"line": "At the top, is the life you want.", "caption": "At the top, is the life you **want.**",
          "lights": [cone_you(0, 0.6), {"type": "cone", "x": HOUSE[0], "w0": 100, "w1": 300, "y1": HOUSE[1], "i": 1.0}],
          "elements": [floor, stairs, you(0), dict(house, at="w:top", lit=0, keys=[{"at": "w:want.", "dur": 0.8, "lit": 1}]),
                       {"type": "pill", "text": "The life you want", "x": HOUSE[0], "y": HOUSE[1] - 190, "at": "w:life"}]})
S.append({"line": "So you start saving. Every dollar is supposed to be a step up.", "caption": "So you start **saving.** Every dollar is supposed to be a step up.",
          "lights": [cone_you(4)], "elements": [floor, stairs, dict(house, lit=1),
           you(0, keys=[{"at": "w:saving.", "dur": 3.2, "x": step(4)[0], "y": step(4)[1]}]),
           {"type": "pill", "text": "+ $100 saved", "x": step(4)[0], "y": step(4)[1] - 210, "size": 18, "at": "w:dollar"}]})
S.append({"line": "But nobody tells you this. The staircase is moving. Down.", "caption": "But nobody tells you this. The staircase is moving. **Down.**",
          "lights": [cone_you(2)], "elements": [floor, stairs, dict(house, lit=1),
           you(4, keys=[{"at": "w:moving.", "dur": 2.0, "x": step(2)[0], "y": step(2)[1]}]),
           {"type": "arrow", "from": [step(8)[0] + 40, step(8)[1] - 60], "to": [step(6)[0] + 40, step(6)[1] - 60], "at": "w:moving.", "draw_dur": 0.7, "w": 3},
           {"type": "arrow", "from": [step(7)[0] + 40, step(7)[1] - 60], "to": [step(5)[0] + 40, step(5)[1] - 60], "at": "w:Down.", "draw_dur": 0.7, "w": 3}]})
S.append({"line": "It's called inflation. Prices keep rising, around three percent a year.", "caption": "It's called **inflation.** Prices keep rising, around 3% a year.",
          "lights": [cone_you(2, 0.7)], "elements": [floor, stairs, dict(house, lit=1), you(2, state="dim"),
           num(value=3, **{"from": 0}, suffix="%", label="PRICES / YEAR", at="w:inflation.", count_at=0.3, count_dur=0.8)]})
S.append({"line": "And the average savings account? It pays less than half a percent.", "caption": "And the average savings account? It pays less than **half a percent.**",
          "lights": [cone_you(2, 0.7)], "elements": [floor, stairs, dict(house, lit=1), you(2, state="dim"),
           num(value=0.39, **{"from": 3}, decimals=2, suffix="%", label="AVG SAVINGS RATE", count_at=1.6, count_dur=1.0)]})
S.append({"line": "So ten thousand dollars, sitting there for ten years, only buys about seventy seven hundred dollars worth of stuff.",
          "caption": "So $10K sitting there for 10 years only buys about **$7,700** worth of stuff.",
          "lights": [cone_you(1, 0.7)], "elements": [floor, stairs, dict(house, lit=1),
           you(2, state="dim", keys=[{"at": "w:years", "dur": 2.0, "x": step(1)[0], "y": step(1)[1]}]),
           num(value=7744, **{"from": 10000}, prefix="$", label="BUYING POWER", count_at=2.2, count_dur=2.4),
           {"type": "title", "text": "Assumes 3% inflation, 0.4% interest", "x": 600, "y": 400, "size": 15, "font": "mont", "color": [170, 170, 176], "track": 0.12, "at": 2.0}]})
crowd = [{"id": f"c{j}", "type": "figure", "kind": "suit", "state": "dim", "x": 70 + j * 85, "y": BASE, "h": 120, "pose_l": 8, "pose_r": 8} for j in range(3)]
S.append({"line": "Other people just stand there. Wondering why they never get anywhere.", "caption": "Other people just **stand there.** Wondering why they never get anywhere.",
          "lights": [cone_you(1, 0.6)], "elements": [floor, stairs, dict(house, lit=1), you(1, state="dim")] +
          [dict(c, at=0.3 + j * 0.15) for j, c in enumerate(crowd)] + [{"type": "pill", "text": "One day...", "x": 155, "y": BASE - 200, "size": 18, "at": "w:Wondering"}]})
S.append({"line": "The people at the top didn't climb faster.", "caption": "The people at the top didn't climb **faster.**",
          "lights": [{"type": "cone", "x": LAND[0], "w0": 100, "w1": 280, "y1": LAND[1], "i": 1.0}],
          "elements": [floor, stairs, dict(house, lit=1), you(1, state="dim")] + crowd +
          [{"id": "winner", "type": "figure", "kind": "suit", "x": LAND[0], "y": LAND[1], "h": 150, "pose_l": 150, "pose_r": 150, "at": "w:top"}]})
S.append({"line": "They just stopped standing on stairs that go down.", "caption": "They just stopped standing on stairs that go **down.**",
          "lights": [cone_you(6)], "elements": [floor, stairs, dict(house, lit=1)] + crowd +
          [{"id": "winner", "type": "figure", "kind": "suit", "x": LAND[0], "y": LAND[1], "h": 150, "pose_l": 150, "pose_r": 150},
           you(1, keys=[{"at": "w:stopped", "dur": 2.6, "x": step(6)[0], "y": step(6)[1]}])]})
S.append({"line": "A high yield savings account pays around four percent right now. Same money. Ten times the rate.",
          "caption": "A high-yield savings account pays around **4%** right now. Same money. Ten times the rate.",
          "lights": [{"type": "cone", "x": 1300, "w0": 140, "w1": 420, "y1": 860, "i": 0.9}],
          "elements": [
           {"type": "pill", "text": "Same $10K  •  different account", "x": 960, "y": 95, "at": 0.2},
           {"type": "card", "x": 620, "y": 470, "w": 560, "h": 560, "at": 0.3, "active": False},
           {"type": "title", "text": "Big bank savings", "x": 620, "y": 250, "size": 26, "at": 0.4, "alpha": 0.45},
           {"type": "number", "value": 39, "prefix": "$", "suffix": "/yr", "x": 620, "y": 360, "size": 84, "at": 0.6, "alpha": 0.45, "count_dur": 0.8, "from": 0},
           {"type": "title", "text": "0.39% APY", "x": 620, "y": 440, "size": 18, "font": "mont", "at": 0.6, "alpha": 0.45},
           {"type": "figure", "kind": "suit", "state": "dim", "x": 620, "y": 700, "h": 150, "at": 0.6, "pose_l": 5, "pose_r": 5},
           {"type": "card", "x": 1300, "y": 470, "w": 560, "h": 560, "at": "w:high"},
           {"type": "title", "text": "High-yield savings", "x": 1300, "y": 250, "size": 26, "at": "w:high"},
           {"type": "number", "value": 400, "prefix": "$", "suffix": "/yr", "x": 1300, "y": 360, "size": 84, "at": "w:four", "count_dur": 1.2, "from": 0},
           {"type": "title", "text": "~4% APY", "x": 1300, "y": 440, "size": 18, "font": "mont", "at": "w:four"},
           {"type": "figure", "kind": "suit", "x": 1300, "y": 700, "h": 150, "at": "w:Same", "pose_l": 150, "pose_r": 150},
           {"type": "title", "text": "Rates change. Not financial advice.", "x": 960, "y": 800, "size": 14, "font": "mont", "color": [150, 150, 156], "track": 0.12, "at": 1.0}]})
S.append({"line": "Because with money, standing still is how you fall behind. Follow for more money moves.",
          "caption": "Because with money, standing still is how you fall **behind.** Follow for more money moves.",
          "lights": [{"type": "cone", "x": LAND[0], "w0": 100, "w1": 300, "y1": LAND[1], "i": 1.0}],
          "elements": [dict(floor, at=0), dict(stairs, at=0, draw_dur=0.8), dict(house, lit=1, at=0.2),
                       {"type": "figure", "kind": "suit", "x": LAND[0], "y": LAND[1], "h": 150, "pose_l": 150, "pose_r": 150, "at": 0.5, "prop": "crown"},
                       {"type": "hero", "text": "Don't stand **still.**", "x": 760, "y": 300, "size": 78, "at": "w:behind."}]})
spec = {"aspect": "16:9", "style": "studio", "title": "The Down Staircase", "topic": "Saving in a regular savings account is standing on stairs that move down",
        "beat": "larp_dark", "seed": 31, "music_volume": 0.6, "captions": {"style": "bold"},
        "caption": "Your savings account is a staircase going down. Where's your emergency fund sitting right now? \U0001f447\n#wealthmath #financetok #personalfinance #inflation #savingmoney #highyieldsavings #moneytips",
        "scenes": S}
json.dump(spec, open('specs/2026-12-08-studio-down-staircase.json', 'w'), indent=1)
print('ok', len(S))
