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
COLS = ['n', 'date', 'post_time', 'voice', 'gender', 'beat', 'tone', 'cussing', 'topic', 'length_sec', 'video_file',
        'buffer_post_id', 'views', 'likes', 'comments', 'shares', 'metrics_updated', 'format', 'length_arm', 'avg_watch_sec']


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
    base = len(rows())
    tz = ZoneInfo(CFG['timezone'])
    now = datetime.datetime.now(tz)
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
                      'tone': CFG.get('tones', ['any'])[k % len(CFG.get('tones', ['any']))],
                      'cussing': 'yes' if k in cuss else 'no',
                      # growth experiments (12/12): 9:16 wrap vs plain 16:9, short (35-50 s) vs long (62-80 s); balanced, flips daily
                      'format': 'vertical' if (k + now.date().toordinal()) % 2 == 0 else 'landscape',
                      'length_arm': 'short' if ((k + 1) // 2 + now.date().toordinal()) % 2 == 0 else 'long',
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
    for p in plans:
        q = hooks if p['tone'].startswith('hook') else queue
        p['suggested_topic'] = q.pop(0) if q else None
    print(json.dumps({'posts': plans, 'used_topics': used}, indent=2))


def report():
    rs = [r for r in rows() if r.get('views')]
    if not rs:
        print('No metrics yet.')
        return
    for key in ('date', 'format', 'length_arm', 'post_time', 'voice', 'gender', 'beat', 'tone', 'cussing'):
        agg = {}
        for r in rs:
            agg.setdefault(r.get(key) or '?', []).append(r)
        print(f'\n== by {key}: avg views / likes per 100 views / avg watch sec ==')
        for k, v in sorted(agg.items(), key=lambda kv: -sum(float(r['views'] or 0) for r in kv[1]) / len(kv[1])):
            views = sum(float(r['views'] or 0) for r in v)
            likes = sum(float(r['likes'] or 0) for r in v)
            w = [float(r['avg_watch_sec']) for r in v if r.get('avg_watch_sec')]
            print(f'  {k:14s} {views / len(v):8.0f}  {100 * likes / max(views, 1):5.1f}  {(sum(w) / len(w)) if w else 0:5.1f}s  (n={len(v)})')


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
