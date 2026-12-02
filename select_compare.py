# Picks the pages for the comparison run from a detection run's classes.jsonl: every page with at
# least one muted attribute change in a risk class whose effect the trace doesn't rule out (not
# superseded by the .muted setter, and not on an element that is never connected or played).
# Writes <out.txt> (one page URL per line) and prints the counts.
# Usage: select_compare.py <detect-outdir> <sample.jsonl> <out.txt>
import collections, json, sys
pages = [json.loads(l)['page'] for l in open(sys.argv[2])]

rows = [json.loads(l) for l in open(sys.argv[1] + '/classes.jsonl')]
keep, by = [], collections.Counter()
for r in rows:
    items = [i for i in r['items'] if i['effect'] in ('plays', 'no playback seen')]
    if items:
        keep.append(pages[r['idx']])
        for c in {i['class'] for i in items}:
            by[c] += 1
open(sys.argv[3], 'w').write(''.join(p + '\n' for p in keep))
print(len(rows), 'pages classified;', len(keep), 'selected;', dict(by))
