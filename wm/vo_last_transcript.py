"""Save the most recent Speko audio_transcribe result (with "words") from this session's transcript log.
Usage: python3 -I wm/vo_last_transcript.py <session.jsonl> <out.json>
(Saves re-typing a long word-timestamp JSON by hand.)"""
import json, sys

best = None
for line in open(sys.argv[1]):
    if '"words"' not in line or 'start_ms' not in line:
        continue
    try:
        rec = json.loads(line)
    except Exception:
        continue
    stack = [rec]
    while stack:
        o = stack.pop()
        if isinstance(o, dict):
            stack.extend(o.values())
        elif isinstance(o, list):
            stack.extend(o)
        elif isinstance(o, str) and o.lstrip().startswith('{') and '"words"' in o:
            try:
                j = json.loads(o)
                if isinstance(j, dict) and j.get('words'):
                    best = j
            except Exception:
                pass
if not best:
    sys.exit('no transcript found')
json.dump(best, open(sys.argv[2], 'w'))
print(len(best['words']), 'words:', best.get('text', '')[:90])
