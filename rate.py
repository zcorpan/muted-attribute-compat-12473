# Writes out/review-<option>.csv for modes 1 and 3 from the detection and comparison runs, plus
# crawl/sample-grouped.jsonl (strata prefixed with the group name, for extrapolate.py). Pages with a
# sound difference were rechecked (out-recheck/) and rated by hand below; every other page is rated
# from the runs: a failed load is not assessable, and anything else is no visible change.
# Usage: rate.py, then: extrapolate.py out/review-m1.csv crawl/sample-grouped.jsonl desktop=646703
import csv, json

sample = [json.loads(l) for l in open('crawl/sample.jsonl')]
det = {json.loads(l)['idx']: json.loads(l) for l in open('out-detect/results.jsonl')}
cmp_ = {json.loads(l)['idx']: json.loads(l) for l in open('out-compare/results.jsonl')}
rated = {
    ('m1', 1118): ('broken', 'testimonial video in a carousel plays silently after the user presses play; '
                   'no mute control on the tile (out/evidence/1118.json)'),
    ('m1', 1779): ('not assessable', 'AnyClip player: sound varied between rechecks in every mode'),
    ('m3', 1779): ('not assessable', 'AnyClip player: sound varied between rechecks in every mode'),
}
with open('crawl/sample-grouped.jsonl', 'w') as f:
    for r in sample:
        f.write(json.dumps({**r, 'stratum': 'top1M-' + r['stratum']}) + '\n')
for opt in ('m1', 'm3'):
    with open(f'out/review-{opt}.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['idx', 'stratum', 'rating', 'reason'])
        for i, r in enumerate(sample):
            st = 'top1M-' + r['stratum']
            if (opt, i) in rated:
                w.writerow([i, st, *rated[(opt, i)]])
            elif det[i]['visits']['A'].get('error'):
                w.writerow([i, st, 'not assessable', 'detection load failed'])
            elif i in cmp_ and any(v.get('error') for v in cmp_[i]['visits'].values()):
                w.writerow([i, st, 'not assessable', 'comparison load failed'])
            else:
                w.writerow([i, st, 'no visible change', 'no sound difference (compared)' if i in cmp_
                            else 'no attribute change the option treats differently (detection)'])
