# Classifies every script change of a media element's muted content attribute in a detection run
# (mode 0 / Nightly with the pref off) by what the other modes would do with it:
#   add-detached: added to a detached element whose resource selection hasn't started
#     (networkState EMPTY) and whose muted state script hasn't set. Modes 1 and 3 mute the element
#     (mode 3 once it's connected, loads or plays); mode 0 doesn't.
#   add-live: added to a connected or loading element whose muted state script hasn't set and that
#     isn't muted. Mode 1 mutes it; modes 0 and 3 don't (mirlo).
#   remove-live: removed from an element muted only by the attribute (muted, attribute present, muted
#     state not set by script). Mode 1 unmutes it; modes 0 and 3 don't.
# Changes the trace shows can't matter are counted as such: script sets .muted on the same element
# later (the setter decides), or the element is never connected and never plays.
# Writes <outdir>/classes.jsonl (one line per page) and prints totals.
# Usage: classify.py <outdir> [<label>]   (label of the visit to classify; default A)
import collections, json, os, re, sys

outdir = sys.argv[1]
label = sys.argv[2] if len(sys.argv) > 2 else 'A'


def script(stack):
    # The first frame's script URL, without the line and column: the calling script.
    m = re.search(r'@(\S+?):\d+:\d+', stack or '')
    if not m:
        return 'unknown'
    u = re.sub(r'^https?://(www\.)?', '', m.group(1))
    return re.sub(r'\b[0-9a-f]{8,}\b', 'H', re.sub(r'\d+(\.\d+)+', 'V', u))[:120]


def classify_trace(trace):
    els = collections.defaultdict(list)
    for e in trace:
        st = e.get('before') or e.get('state') or {}
        if 'id' in st:
            els[(e.get('origin'), e.get('top'), st['id'])].append(e)
    out = []
    for key, evs in els.items():
        evs.sort(key=lambda e: e['t'])
        for i, e in enumerate(evs):
            if e['ev'] != 'attr':
                continue
            b = e['before']
            later = evs[i + 1:]
            cls = None
            if e['op'] == 'add' and not b['smuted'] and not b['muted']:
                cls = 'add-detached' if not b['conn'] and b['ns'] == 0 else 'add-live'
            elif e['op'] == 'remove' and b['muted'] and b['attr'] and not b['smuted']:
                cls = 'remove-live'
            if not cls:
                continue
            setter_later = any(x['ev'] == 'setmuted' for x in later)
            plays = [x for x in later if x['ev'] in ('play', 'event:playing')]
            connects = b['conn'] or any(x['ev'] == 'connect' or (x.get('state') or x.get('before') or {}).get('conn') for x in later)
            if setter_later:
                effect = 'superseded by .muted'
            elif cls == 'add-detached' and not connects and not plays:
                effect = 'never used'
            elif plays:
                effect = 'plays'
            else:
                effect = 'no playback seen'
            ua = any((x.get('before') or x.get('state') or {}).get('ua') for x in plays)
            out.append({'class': cls, 'effect': effect, 'tag': b['tag'], 'top': e['top'], 'api': e['api'],
                        'ua_play': ua, 'script': script(e.get('stack'))})
    return out


rows = [json.loads(l) for l in open(os.path.join(outdir, 'results.jsonl'))]
totals = collections.Counter()
pages = collections.Counter()
scripts = collections.defaultdict(collections.Counter)
with open(os.path.join(outdir, 'classes.jsonl'), 'w') as f:
    for r in rows:
        v = r['visits'].get(label, {})
        items = classify_trace(v.get('trace', []))
        f.write(json.dumps({'idx': r['idx'], 'page': r['page'], 'rank': r['rank'], 'stratum': r['stratum'],
                            'error': v.get('error'), 'items': items}) + '\n')
        seen = set()
        for it in items:
            k = (it['class'], it['effect'])
            totals[k] += 1
            seen.add(k)
            scripts[k][it['script']] += 1
        for k in seen:
            pages[k] += 1
print(f'{len(rows)} pages; errors: {sum(1 for r in rows if r["visits"].get(label, {}).get("error"))}')
for k in sorted(totals):
    print(f'{k[0]:13} {k[1]:22} changes={totals[k]:5} pages={pages[k]:5}  top scripts: ' +
          '; '.join(f'{s} ({n})' for s, n in scripts[k].most_common(3)))
