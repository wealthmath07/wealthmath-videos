"""Experiment rotation + post log.

  python3 -I wm/plan.py next              -> prints today's plans (one per post: voice, beat, post time) as JSON
  python3 -I wm/plan.py log '<json row>'  -> appends a row to log.csv
  python3 -I wm/plan.py metrics '<json {"buffer_post_id":..., "views":..., ...}>' -> fills metrics
  python3 -I wm/plan.py report            -> averages by post_time / voice / gender / beat
"""
import sys, os, csv, json, datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, 'config.json')))
LOG = os.path.join(ROOT, 'log.csv')
BASE_COLS = ['n', 'date', 'post_time', 'voice', 'gender', 'beat', 'tone', 'cussing', 'topic', 'length_sec', 'video_file',
             'buffer_post_id', 'views', 'likes', 'comments', 'shares', 'metrics_updated', 'format', 'length_arm',
             'avg_watch_sec', 'new_followers', 'fyp_pct']
# experiments live in config.json: "experiments" = {name: [arm, arm, ...]} (balanced daily), "locked" = {name: winner}
EXP = CFG.get('experiments', {})
LOCKED = CFG.get('locked', {})
COLS = BASE_COLS + [k for k in list(EXP) + list(LOCKED) if k not in BASE_COLS]


def rows():
    if not os.path.exists(LOG):
        return []
    with open(LOG) as f:
        return list(csv.DictReader(f))


def write(rs):
    with open(LOG, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rs:
            w.writerow({k: r.get(k, '') for k in COLS})


def nxt():
    """Plans today's posts: posts_per_day videos, slots alternate between the two slot sets daily."""
    tz = ZoneInfo(CFG['timezone'])
    now = datetime.datetime.now(tz)
    # posts already made by hand today keep their slot: number from rows before today, mark logged slots done
    base = len([r for r in rows() if r.get('date', '') < now.date().isoformat()])
    done_slots = {r.get('post_time') for r in rows() if r.get('date') == now.date().isoformat()}
    sets = CFG['slot_sets']
    day_set = sets[now.date().toordinal() % len(sets)]
    cs = CFG.get('cuss_slot_sets', [[]])
    cuss = cs[now.date().toordinal() % len(cs)]
    used = CFG.get('manual_topics', []) + [r['topic'] for r in rows()]
    queue = [t for t in CFG.get('topic_queue', []) if t not in used]
    hooks = [t for t in CFG.get('hook_queue', []) if t not in used]
    plans = []
    for k in range(CFG.get('posts_per_day', 1)):
        n = base + k
        v = CFG['voices'][(n - 1) % len(CFG['voices'])]
        slot = day_set[k % len(day_set)]
        hh, mm = map(int, slot.split(':'))
        due = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if due <= now + datetime.timedelta(minutes=30):
            due += datetime.timedelta(days=1)
        plans.append({'n': n, 'date': now.date().isoformat(), 'voice': v['name'], 'voice_id': v['id'],
                      'gender': v['gender'], 'beat': CFG['beats'][n % len(CFG['beats'])], 'post_time': slot,
                      'tone': CFG.get('tones', ['any'])[(k + now.date().toordinal() * CFG.get('posts_per_day', 1)) % len(CFG.get('tones', ['any']))],
                      'cussing': 'yes' if k in cuss else 'no',

                      'due_at': due.isoformat(timespec='seconds'), 'seed': n * 7 + 3,
                      'suggested_topic': None})
        t = CFG.get('tts')
        if CFG.get('tts_body'):
            plans[-1]['speko_body'] = {'text': CFG.get('tts_text_prefix', '') + '<line>', **json.loads(json.dumps(CFG['tts_body'])), 'voice': v['id']}
        elif t:
            ins = t['instructions']['funny' if 'funny' in plans[-1]['tone'] else 'default']
            plans[-1]['speko_body'] = {'text': CFG.get('tts_text_prefix', '') + '<line>', 'intent': {'language': 'en-US'}, 'voice': v['id'],
                                       'model': t['model'], 'speed': t['speed'], 'instructions': ins,
                                       'constraints': {'allowedProviders': {'tts': [t['provider']]}}}
    # growth experiments: each experiment's arms spread evenly over the day, offset per experiment, rotated daily
    day = now.date().toordinal()
    for j, (name, arms) in enumerate(EXP.items()):
        m = len(arms)
        for k, p in enumerate(plans):
            idx = k if (j == 0 or m > 2) else (k + j) // (j + 1)   # 2-arm tests offset per test; 3+ arms spread over the day
            p[name] = arms[(idx + day) % m]
    for name, win in LOCKED.items():
        for p in plans:
            p[name] = win
    for p in plans:      # voice / beat arms (config "voice_arms" = Speko bodies; "beat_arm" = a wm/music.py style)
        va = p.get('voice_arm')
        if va and va in CFG.get('voice_arms', {}):
            p['voice'], p['voice_id'] = va, CFG['voice_arms'][va].get('voice')
            p['speko_body'] = {'text': '<line>', **json.loads(json.dumps(CFG['voice_arms'][va]))}
        if p.get('beat_arm'):
            p['beat'] = p['beat_arm']
    for p in plans:
        q = hooks if p['tone'].startswith('hook') else queue
        p['suggested_topic'] = q.pop(0) if q else None
    nxt_n = max([int(r['n']) for r in rows() if str(r.get('n', '')).isdigit()] + [base - 1]) + 1
    for p in plans:
        if p['post_time'] in done_slots:
            p['done'] = True     # already made + scheduled + logged: skip it
        else:
            p['n'], nxt_n = nxt_n, nxt_n + 1   # unique numbers even when some slots were made by hand
    print(json.dumps({'posts': plans, 'used_topics': used}, indent=2))


def report():
    rs = [r for r in rows() if r.get('views')]
    if not rs:
        print('No metrics yet.')
        return
    fyp_ok = [r for r in rs if not r.get('fyp_pct') or float(r['fyp_pct']) >= 20]
    print(f'(arms below exclude {len(rs) - len(fyp_ok)} For You-blocked posts)')
    for key in ['date'] + list(EXP) + ['post_time', 'tone', 'cussing']:
        src = rs if key == 'date' else fyp_ok
        agg = {}
        for r in src:
            agg.setdefault(r.get(key) or '?', []).append(r)
        print(f'\n== by {key}: avg views / likes per 100 views / avg watch sec / new followers per post ==')
        for k, v in sorted(agg.items(), key=lambda kv: -sum(float(r['views'] or 0) for r in kv[1]) / len(kv[1])):
            views = sum(float(r['views'] or 0) for r in v)
            likes = sum(float(r['likes'] or 0) for r in v)
            w = [float(r['avg_watch_sec']) for r in v if r.get('avg_watch_sec')]
            nf = [float(r['new_followers']) for r in v if r.get('new_followers')]
            print(f'  {k:14s} {views / len(v):8.0f}  {100 * likes / max(views, 1):5.1f}  {(sum(w) / len(w)) if w else 0:5.1f}s  '
                  f'{(sum(nf) / len(nf)) if nf else 0:4.1f}  (n={len(v)})')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'next':
        nxt()
    elif cmd == 'log':
        rs = rows()
        r = json.loads(sys.argv[2])
        r.setdefault('n', len(rs))
        rs.append(r)
        write(rs)
        print('logged', r['n'])
    elif cmd == 'metrics':
        m = json.loads(sys.argv[2])
        rs = rows()
        for r in rs:
            if r['buffer_post_id'] == m['buffer_post_id']:
                r.update({k: m[k] for k in m if k in COLS})
                r['metrics_updated'] = datetime.date.today().isoformat()
        write(rs)
    elif cmd == 'report':
        report()
