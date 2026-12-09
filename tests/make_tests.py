import json, math
def curve_xy(u, x0=60, x1=1020, yb=1400, h=700):
    v = (u / 0.33) ** 1.7 if u <= 0.33 else math.exp(-((u - 0.33) / 0.42) ** 1.3 * 1.6)
    return round(x0 + (x1 - x0) * u), round(yb - h * v)
T = {}
cone = lambda x, w0=150, w1=430, y1=880, i=1.0: {"type": "cone", "x": x, "w0": w0, "w1": w1, "y1": y1, "i": i}
# T1 cinematic character lighting (hush.run "time ceiling")
T['t1_lighting'] = {"aspect": "16:9", "beat": "cinematic_dark", "music_volume": 0.4, "floor": {"y": 880},
 "captions": {"style": "bold"}, "lights": [cone(960)],
 "scenes": [
  {"line": "Twenty five dollars an hour feels safe.", "caption": "$25 an hour feels **safe.**",
   "elements": [
    {"id": "you", "type": "figure", "kind": "suit", "x": 960, "y": 880, "h": 190, "pose_l": 12, "pose_r": 12, "at": 0,
     "keys": [{"at": "w:safe", "dur": 0.6, "pose_r": 95}]},
    {"id": "wage", "type": "number", "value": 25, "from": 0, "prefix": "$", "suffix": "/HR", "x": 960, "y": 470, "size": 110, "label": "HOURLY WAGE", "at": "w:$25", "count_dur": 0.9},
    {"id": "clk", "type": "clock", "x": 1290, "y": 760, "r": 46, "at": 0.6}]},
  {"line": "But it has a ceiling. Every hour is capped.", "caption": "But it has a **ceiling.** Every hour is capped.",
   "elements": [
    {"id": "you", "type": "figure", "kind": "suit", "x": 960, "y": 880, "h": 190, "pose_l": 155, "pose_r": 155},
    {"id": "clk", "type": "clock", "x": 1290, "y": 760, "r": 46},
    {"type": "pill", "text": "The time ceiling", "x": 960, "y": 95, "at": 0.1},
    {"type": "line", "pts": [[470, 0], [470, 420]], "dashed": True, "w": 1.6, "opacity": 0.5, "at": 0.2, "draw_dur": 0.8},
    {"type": "line", "pts": [[1450, 0], [1450, 420]], "dashed": True, "w": 1.6, "opacity": 0.5, "at": 0.2, "draw_dur": 0.8},
    {"type": "bar", "x": 960, "y": 215, "w": 1000, "th": 15, "at": 0.3, "keys": [{"at": "w:ceiling", "dur": 1.0, "y": 430}]},
    {"type": "title", "text": "Time ceiling  •  locked", "x": 960, "y": 180, "size": 34, "at": 0.4, "keys": [{"at": "w:ceiling", "dur": 1.0, "y": 395}]}]}]}
# T2 multiple characters (hush.run "invisible trap")
xs = [720, 880, 1040, 1200]
T['t2_multi'] = {"aspect": "16:9", "beat": "cinematic_dark", "music_volume": 0.4, "floor": {"y": 880}, "captions": {"style": "bold"},
 "lights": [cone(880, 120, 300, 880, 1.0)],
 "scenes": [{"line": "Everyone in an hourly job looks safe. Nobody sees the strings.", "caption": "Everyone in an hourly job looks safe. Nobody sees the **strings.**",
  "elements": [
   {"type": "pill", "text": "Hourly feels safe", "x": 960, "y": 95, "at": 0},
   {"type": "card", "x": 960, "y": 600, "w": 780, "h": 500, "dashed": True, "at": 0.2},
   {"type": "title", "text": "“Safe”  •  invisible trap", "x": 960, "y": 395, "size": 24, "at": 0.4},
   {"type": "strings", "xs": xs, "y0": 352, "y1": 690, "at": "w:strings", "fade": 0.6}] +
   [{"type": "figure", "kind": "suit", "x": x, "y": 830, "h": 150, "state": "lit" if j == 1 else "dim", "pose_l": 10, "pose_r": 10, "at": 0.5 + j * 0.12} for j, x in enumerate(xs)]}]}
# T3 financial numbers & diagrams (hush.run cards)
T['t3_numbers'] = {"aspect": "16:9", "beat": "cinematic_dark", "music_volume": 0.4, "floor": {"y": 900}, "captions": {"style": "bold"},
 "lights": [cone(1360, 140, 420, 900, 0.9)],
 "scenes": [{"line": "Solve it in ten minutes and you earn four dollars. Drag it out three hours, and you earn seventy five.",
  "caption": "Solve it in 10 minutes, you earn $4. Drag it out 3 hours, you earn **$75.**",
  "elements": [
   {"type": "pill", "text": "10 min ($4) vs 3 hrs ($75)", "x": 960, "y": 95, "at": 0},
   {"type": "card", "x": 560, "y": 540, "w": 640, "h": 560, "at": 0.2, "keys": [{"at": "w:Drag", "dur": 0.6, "alpha": 0.45}]},
   {"type": "title", "text": "Solved in 10 minutes", "x": 560, "y": 320, "size": 26, "at": 0.3},
   {"type": "number", "value": 4.17, "from": 0, "decimals": 2, "prefix": "$", "x": 560, "y": 420, "size": 92, "at": "w:earn", "count_dur": 0.8},
   {"type": "pill", "text": "Problem solved", "x": 560, "y": 540, "size": 18, "at": "w:$4."},
   {"type": "figure", "kind": "suit", "x": 560, "y": 790, "h": 170, "at": 0.4, "pose_l": 10, "pose_r": 10},
   {"type": "card", "x": 1360, "y": 540, "w": 640, "h": 560, "at": 0.2, "active": False, "keys": [{"at": "w:Drag", "dur": 0.6, "active": True}]},
   {"type": "title", "text": "Stretched to 3 hours", "x": 1360, "y": 320, "size": 26, "at": 0.3, "alpha": 0.3, "keys": [{"at": "w:Drag", "dur": 0.6, "alpha": 1.0}]},
   {"type": "number", "value": 75, "from": 4.17, "decimals": 2, "prefix": "$", "x": 1360, "y": 420, "size": 92, "at": "w:Drag", "count_at": 1.2, "count_dur": 1.4},
   {"type": "clock", "x": 1360, "y": 560, "r": 44, "at": "w:Drag", "speed": 6},
   {"type": "figure", "kind": "suit", "x": 1360, "y": 790, "h": 170, "state": "dim", "at": 0.4, "pose_l": 150, "pose_r": 150,
    "keys": [{"at": "w:$75.", "dur": 0.5, "state": "lit"}]}]}]}
# T4 branching paths (gearoriginality GPS)
route = [[260, 600], [700, 600], [700, 380], [1560, 380]]
T['t4_paths'] = {"aspect": "16:9", "beat": "cinematic_dark", "music_volume": 0.4, "captions": {"style": "bold", "y": 900},
 "lights": [{"type": "glow", "x": 960, "y": 500, "r": 700, "i": 0.5}],
 "scenes": [{"line": "Miss a turn, and a GPS never makes you start over. It just finds a new way to the same place.",
  "caption": "Miss a turn, and a GPS never makes you **start over.** It just finds a **new way** to the same place.",
  "elements": [
   {"type": "line", "pts": route, "dashed": True, "w": 2, "opacity": 0.55, "at": 0, "draw_dur": 1.2},
   {"type": "flag", "x": 1560, "y": 380, "at": 1.0},
   {"type": "line", "pts": [[260, 600], [1000, 600]], "w": 4, "at": 0.6, "draw_dur": 2.4},
   {"type": "dot", "x": 260, "y": 600, "r": 13, "at": 0.4, "keys": [{"at": 0.6, "dur": 2.4, "x": 1000}]},
   {"type": "pill", "text": "Wrong turn", "x": 1000, "y": 545, "size": 16, "at": "w:turn"},
   {"type": "xbox", "x": 560, "y": 170, "w": 220, "h": 70, "label": "Turn back", "at": "w:never"},
   {"type": "xbox", "x": 800, "y": 170, "w": 220, "h": 70, "label": "Start over", "at": "w:start"},
   {"type": "line", "pts": [[1000, 600], [1000, 380], [1560, 380]], "w": 4, "at": "w:new", "draw_dur": 1.6},
   {"type": "pill", "text": "New route", "x": 1000, "y": 330, "size": 16, "at": "w:way"}]}]}
# T5 typography-driven ("keep driving")
T['t5_type'] = {"aspect": "16:9", "beat": "cinematic_dark", "music_volume": 0.4, "captions": {"style": "bold", "y": 900},
 "lights": [{"type": "glow", "x": 960, "y": 540, "r": 650, "i": 0.45}],
 "scenes": [
  {"line": "Your mistakes aren't dead ends. They're just new coordinates.", "caption": "Your **mistakes** aren't dead ends. They're just new **coordinates.**",
   "elements": [
    {"id": "track", "type": "line", "pts": [[-40, 540], [1960, 540]], "dashed": True, "w": 2, "opacity": 0.4, "at": 0, "draw_dur": 1.0},
    {"id": "d1", "type": "dot", "x": 620, "y": 540, "r": 11, "at": "w:dead"},
    {"type": "title", "text": "41.88, -87.63", "x": 620, "y": 600, "size": 14, "font": "mont", "at": "w:new", "track": 0.1},
    {"type": "dot", "x": 1300, "y": 540, "r": 11, "at": "w:new", "rings": False},
    {"type": "title", "text": "34.05, -118.24", "x": 1300, "y": 600, "size": 14, "font": "mont", "at": "w:coordinates.", "track": 0.1}]},
  {"line": "So keep driving.", "caption": False, "min_dur": 3.2,
   "elements": [
    {"id": "track", "type": "line", "pts": [[-40, 540], [1960, 540]], "dashed": True, "w": 2, "opacity": 0.4},
    {"id": "d1", "type": "dot", "x": 1500, "y": 540, "r": 11},
    {"type": "line", "pts": [[620, 540], [1500, 540]], "w": 3, "at": 0, "draw_dur": 0.6},
    {"type": "hero", "text": "Keep **driving**", "x": 1000, "y": 540, "size": 96, "at": 0.35}]}]}
# T6 selective blue highlighting (motivxmab)
T['t6_blue'] = {"aspect": "16:9", "beat": "cinematic_dark", "music_volume": 0.4, "dust": True, "floor": {"y": 900, "kind": "perspective"},
 "captions": {"style": "top", "y_top": 110},
 "lights": [{"type": "glow", "x": 1000, "y": 800, "r": 360, "i": 0.6, "color": [60, 140, 255]}],
 "scenes": [{"line": "After work, one of them scrolls. The other one builds a small business.",
  "caption": "After work, one scrolls. The other builds a small **business.**",
  "elements": [
   {"type": "figure", "kind": "bust", "x": 330, "y": 900, "h": 220, "at": 0.1},
   {"type": "watch", "x": 560, "y": 640, "s": 0.85, "at": 0.4},
   {"type": "figure", "kind": "bust", "x": 1000, "y": 900, "h": 220, "state": "blue", "at": "w:other"},
   {"type": "shop", "x": 1380, "y": 900, "w": 330, "at": "w:small"}]}]}
# T7 complex storytelling (lockd.in peak), vertical
peak = curve_xy(0.33)
fol = [curve_xy(u) for u in (0.46, 0.56, 0.66, 0.76)]
T['t7_story'] = {"aspect": "9:16", "beat": "cinematic_dark", "music_volume": 0.4, "captions": {"style": "soft", "y": 330},
 "camera": {"zoom": 1.0, "x": 540, "y": 1100},
 "scenes": [{"line": "Everyone says college is your peak. Then they spend the next ten years sliding down from it.",
  "caption": "Everyone says college is your *peak.* Then they spend the next 10 years sliding down from it.",
  "camera": {"zoom": 1.12, "x": 520, "y": 1050}, "cam_dur": 5,
  "elements": [
   {"type": "curve", "kind": "peak", "x0": 60, "x1": 1020, "y": 1400, "h": 700, "w": 4.5, "at": 0, "draw_dur": 1.6},
   {"type": "line", "pts": [[60, 1440], [1020, 1440]], "dashed": True, "w": 2, "opacity": 0.3, "at": 0.3, "draw_dur": 0.8},
   {"type": "figure", "kind": "bust", "x": peak[0], "y": peak[1] + 4, "h": 170, "at": 1.2},
   {"type": "number", "value": 22, "from": 18, "x": peak[0] + 270, "y": peak[1] + 90, "size": 120, "label": "AGE", "at": "w:peak.", "count_dur": 0.6},
   {"type": "pill", "text": "Best 4 years", "x": 540, "y": 1500, "size": 20, "at": "w:college"}] +
   [{"type": "figure", "kind": "bust", "state": "outline", "x": peak[0], "y": peak[1] + 4, "h": 120 - 6 * j, "at": "w:%d" % (9 + j),
     "keys": [{"at": "w:%d" % (9 + j), "dur": 0.9 + 0.2 * j, "x": fx, "y": fy + 4}]} for j, (fx, fy) in enumerate(fol)]}]}
for k, v in T.items():
    json.dump(v, open(f'tests/{k}.json', 'w'), indent=1)
print(list(T))
