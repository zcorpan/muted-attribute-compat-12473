# Compares the comparison run's visits per page: A and A2 (mode 0 twice; their differences are page
# noise), m1 (mode 1) and m3 (mode 3). Per page and option, against A and A2:
#   lost sound: the tab played sound in A and A2 (at load or after a play click) but not in the option
#   gained sound: no sound in A and A2, sound in the option
#   at load only: the same, for the load read alone (sound before any click: autoplay with sound)
#   muted differs: a traced attribute change left the element's muted value (read right after the
#     call) different from A, matched by position among the page's traced changes
#   play rejected: play() calls rejected with NotAllowedError, more (or fewer) than in A and A2
# Writes <outdir>/compare.jsonl and prints totals per option and the pages with a sound difference.
# Usage: compare_analyze.py <outdir>
import collections, json, sys

outdir = sys.argv[1]
rows = [json.loads(l) for l in open(outdir + '/results.jsonl')]


def sound(v):
    return bool(v.get('load', {}).get('sound')) or any(c.get('sound') for c in v.get('clicks', []))


def summary(v):
    tr = v.get('trace', [])
    return {
        'error': v.get('error'),
        'sound': sound(v),
        'load_sound': bool(v.get('load', {}).get('sound')),
        'muted': [e['sync']['muted'] for e in tr if e['ev'] == 'attr' and 'sync' in e],
        'rejected': sum(1 for e in tr if e['ev'] == 'playfail' and e.get('name') == 'NotAllowedError'),
        'playing': sum(1 for e in tr if e['ev'] == 'event:playing'),
    }


tot = {o: collections.Counter() for o in ('A2', 'm1', 'm3')}
diffs = []
with open(outdir + '/compare.jsonl', 'w') as f:
    for r in rows:
        s = {k: summary(v) for k, v in r['visits'].items()}
        if any(x['error'] for x in s.values()):
            for o in tot:
                tot[o]['error'] += 1
            f.write(json.dumps({'idx': r['idx'], 'error': True}) + '\n')
            continue
        a, a2 = s['A'], s['A2']
        out = {'idx': r['idx'], 'rank': r['rank'], 'stratum': r['stratum'], 'noise': {}, 'options': {}}
        for o in ('A2', 'm1', 'm3'):
            x = s[o]
            ref = [a] if o == 'A2' else [a, a2]
            d = {}
            if all(y['sound'] for y in ref) and not x['sound']:
                d['lost sound'] = True
            if not any(y['sound'] for y in ref) and x['sound']:
                d['gained sound'] = True
            if not any(y['load_sound'] for y in ref) and x['load_sound']:
                d['gained sound at load'] = True
            if all(y['load_sound'] for y in ref) and not x['load_sound']:
                d['lost sound at load'] = True
            n = min(len(a['muted']), len(x['muted']))
            if a['muted'][:n] != x['muted'][:n]:
                d['muted differs'] = True
            if x['rejected'] > max(y['rejected'] for y in ref):
                d['more play rejected'] = True
            if x['rejected'] < min(y['rejected'] for y in ref):
                d['fewer play rejected'] = True
            for k in d:
                tot[o][k] += 1
            tot[o]['pages'] += 1
            out['options' if o != 'A2' else 'noise'][o] = d
        f.write(json.dumps(out) + '\n')
        if any(k in out['options'].get(o, {}) for o in ('m1', 'm3') for k in ('lost sound', 'gained sound')):
            diffs.append(out)
for o, c in tot.items():
    print(o, dict(c))
for d in diffs:
    print(d['idx'], d['rank'], json.dumps(d['options']), 'noise', json.dumps(d['noise']))
