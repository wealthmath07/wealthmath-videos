"""Results chart: average views by post time, voice, male/female, beat and tone.
Usage: python3 -I wm/chart.py [out.png]   (default: reports/results.png)"""
import sys, os, csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'reports', 'results.png')
rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'log.csv'))) if r.get('views')]
keys = [('post_time', 'Post time'), ('voice', 'Voice'), ('gender', 'Voice gender'), ('beat', 'Beat'), ('tone', 'Video tone'), ('cussing', 'Cussing')]
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
fig, axes = plt.subplots(len(keys), 1, figsize=(8, 3.1 * len(keys)))
fig.patch.set_facecolor('white')
for ax, (k, title) in zip(axes, keys):
    agg = {}
    for r in rows:
        agg.setdefault(r.get(k) or '?', []).append(float(r['views'] or 0))
    items = sorted(agg.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))
    labels = [f'{a}  (n={len(v)})' for a, v in items]
    vals = [sum(v) / len(v) for a, v in items]
    colors = ['#1f9d55' if i == len(vals) - 1 else '#9aa0a6' for i in range(len(vals))]
    ax.barh(labels, vals, color=colors)
    for y, v in enumerate(vals):
        ax.text(v, y, f' {v:,.0f}', va='center', fontsize=10)
    ax.set_title(f'Average views by {title.lower()}', loc='left', fontweight='bold')
    ax.tick_params(axis='x', labelsize=9)
fig.suptitle(f'@wealthmath.daily results ({len(rows)} posts with data)', x=0.02, ha='left', fontsize=14, fontweight='bold')
fig.tight_layout(rect=(0, 0, 1, 0.97))
os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out, dpi=130)
print('saved', out)
