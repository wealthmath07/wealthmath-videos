"""Split ONE full-script voiceover into per-scene l<i>.wav + l<i>.json (word timestamps).

Why: 1 Speko synth + 1 transcribe per video instead of 2 calls per line (fewer calls, more natural
storytelling intonation across lines). Usage:
  python3 -I wm/vo_split.py <spec.json> <full.wav> <transcript.json> <out_vo_dir>
transcript.json = Speko audio_transcribe result (or {"words": [...]}) with word_timestamps.
Lines in the synth text must be the spec's scene `line`s joined with spaces, in order.
"""
import json, re, sys, wave, difflib, os


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen ' \
       'seventeen eighteen nineteen'.split()
TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def n2w(n):
    if n < 20:
        return [ONES[n]]
    if n < 100:
        return [TENS[n // 10]] + ([ONES[n % 10]] if n % 10 else [])
    if n < 1000:
        return [ONES[n // 100], 'hundred'] + (n2w(n % 100) if n % 100 else [])
    for big, name in ((10 ** 9, 'billion'), (10 ** 6, 'million'), (1000, 'thousand')):
        if n >= big:
            return n2w(n // big) + [name] + (n2w(n % big) if n % big else [])


def spoken(tok):
    """'$5,000.' -> ['five','thousand','dollars']; '20%' -> ['twenty','percent']; words -> [norm(word)]."""
    m = re.fullmatch(r'[^\w$]*(\$?)([\d,]+)(?:\.(\d+))?(%?)[^\w]*', tok)
    if not m or not m.group(2).replace(',', ''):
        return [norm(tok)]
    out = n2w(int(m.group(2).replace(',', '')))
    if m.group(3):
        out += ['point'] + [ONES[int(c)] for c in m.group(3)]
    if m.group(1):
        out.append('dollars')
    if m.group(4):
        out.append('percent')
    return out


def main(spec_p, wav_p, tr_p, out):
    spec = json.load(open(spec_p))
    lines = [sc['line'] for sc in spec['scenes']]
    tr = json.load(open(tr_p))
    if isinstance(tr, list):
        tr = next((json.loads(x['text']) for x in tr if x.get('text', '').lstrip().startswith('{')), {})
    words = tr.get('words', tr)
    tw = [norm(w.get('text', w.get('word', ''))) for w in words]
    exp, eidx = [], []                    # transcript tokens with digits spelled out, mapped to word index
    for k, w in enumerate(words):
        for t in spoken(w.get('text', w.get('word', ''))):
            exp.append(t); eidx.append(k)
    lw, owner = [], []
    for i, ln in enumerate(lines):
        for w in ln.split():
            if norm(w):
                lw.append(norm(w)); owner.append(i)
    # map each transcript word to a line via sequence alignment; unmatched words inherit neighbours
    sm = difflib.SequenceMatcher(None, lw, exp, autojunk=False)
    tline = [None] * len(tw)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            if tline[eidx[b + k]] is None:
                tline[eidx[b + k]] = owner[a + k]
    # unmatched words (numbers spoken as words but transcribed as digits): between two different lines,
    # they belong to the next line once a sentence has ended before them
    raw = [w.get('text', w.get('word', '')) for w in words]
    last, ended = 0, False
    for k in range(len(tw)):
        if tline[k] is None:
            nxt = next((tline[j] for j in range(k + 1, len(tw)) if tline[j] is not None), last)
            tline[k] = nxt if (nxt != last and (ended or k == 0)) else last
        last = tline[k]
        ended = raw[k].rstrip().endswith(('.', '?', '!', ',', ';', ':'))
    for k in range(1, len(tw)):           # monotonic
        tline[k] = max(tline[k], tline[k - 1])
    src = wave.open(wav_p, 'rb')
    sr, nch, sw = src.getframerate(), src.getnchannels(), src.getsampwidth()
    pcm = src.readframes(src.getnframes()); src.close()
    total_ms = len(pcm) / (sr * nch * sw) * 1000
    st = lambda w: w.get('start_ms', w.get('start', 0) * 1000)
    en = lambda w: w.get('end_ms', w.get('end', 0) * 1000)
    # cut points between lines: middle of the silence between last word of line i and first of line i+1
    cuts = [0.0]
    for i in range(len(lines) - 1):
        a = [k for k in range(len(tw)) if tline[k] <= i]
        b = [k for k in range(len(tw)) if tline[k] > i]
        if not a or not b:
            sys.exit(f'cannot place boundary after line {i}: {lines[i]!r}')
        e, s = en(words[a[-1]]), st(words[b[0]])
        cuts.append(max(cuts[-1] + 50, (e + s) / 2 if s > e else e))
    cuts.append(total_ms)
    os.makedirs(out, exist_ok=True)
    bpm = sr * nch * sw / 1000
    for i in range(len(lines)):
        c0, c1 = cuts[i], cuts[i + 1]
        b0, b1 = int(c0 * bpm) // (nch * sw) * (nch * sw), int(c1 * bpm) // (nch * sw) * (nch * sw)
        o = wave.open(f'{out}/l{i}.wav', 'wb'); o.setnchannels(nch); o.setsampwidth(sw); o.setframerate(sr)
        o.writeframes(pcm[b0:b1]); o.close()
        ws = [{'text': words[k].get('text', words[k].get('word', '')), 'start_ms': max(0, st(words[k]) - c0),
               'end_ms': max(0, en(words[k]) - c0)} for k in range(len(tw)) if tline[k] == i]
        json.dump({'words': ws}, open(f'{out}/l{i}.json', 'w'))
        print(i, round((c1 - c0) / 1000, 2), 's', ' '.join(w['text'] for w in ws)[:70])
    print('total', round(total_ms / 1000, 2))


if __name__ == '__main__':
    main(*sys.argv[1:5])
