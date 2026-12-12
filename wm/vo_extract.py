"""Extract the WAV + synthesis_id from a saved Speko audio_synthesize tool result.
Usage: python3 -I wm/vo_extract.py <result.txt> <out.wav>   -> prints synthesis_id, duration
"""
import json, sys, base64, re, shutil

d = json.load(open(sys.argv[1]))
meta, saved = None, None
for x in d:
    t = x.get('text', '')
    m = re.search(r'saved to (\S+\.wav)', t)
    if m:
        saved = m.group(1)
    try:
        j = json.loads(t)
        if isinstance(j, dict) and 'synthesis_id' in j:
            meta = j
    except Exception:
        pass
if meta and meta.get('audio_base64'):
    open(sys.argv[2], 'wb').write(base64.b64decode(meta['audio_base64']))
elif saved:
    shutil.copy(saved, sys.argv[2])
else:
    sys.exit('no audio found')
print(meta.get('synthesis_id'), meta.get('duration_seconds'), meta.get('provider'), meta.get('model'))
