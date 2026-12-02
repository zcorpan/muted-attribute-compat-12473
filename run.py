# Loads sample pages in one or more Firefox setups (change.SETUPS) with the trace and interaction of
# change.py, and appends one JSON line per page to <outdir>/results.jsonl (resumable: pages already
# there are skipped). Each concurrency slot has its own session per setup; a page's visits run in
# the order of --labels, rotated by the page index so no setup always goes first.
# Labels are <name>=<setup>, e.g. A=m0 A2=m0 m1=m1 m3=m3.
# Usage: run.py <firefox> <sample.jsonl> <outdir> --labels A=m0 [...] [--conc 6] [--limit N] [--pages idx,...]
import argparse, json, os, queue, threading, time
import harness, harness_firefox

ap = argparse.ArgumentParser()
ap.add_argument('binary')
ap.add_argument('sample')
ap.add_argument('outdir')
ap.add_argument('--labels', nargs='+', required=True)
ap.add_argument('--conc', type=int, default=6)
ap.add_argument('--limit', type=int)
ap.add_argument('--only', help='file with one page URL per line to restrict to')
ap.add_argument('--no-safe-browsing', action='store_true', help='for a build without Safe Browsing keys')
a = ap.parse_args()

labels = [tuple(x.split('=', 1)) for x in a.labels]
os.makedirs(a.outdir, exist_ok=True)
out_path = os.path.join(a.outdir, 'results.jsonl')
# Output lines are keyed by sample idx (no page URLs: those are crawl data and stay in crawl/).
rows = [dict(r, idx=i) for i, r in enumerate(map(json.loads, open(a.sample)))]
done = set()
if os.path.exists(out_path):
    done_idx = {json.loads(l)['idx'] for l in open(out_path)}
    done = {r['page'] for r in rows if r['idx'] in done_idx}
if a.only:
    keep = {l.strip() for l in open(a.only) if l.strip()}
    rows = [r for r in rows if r['page'] in keep]
todo = [r for r in rows if r['page'] not in done][:a.limit]
print(f'{len(todo)} pages to visit ({len(done)} already done)', flush=True)

q = queue.Queue()
for r in todo:
    q.put(r)
lock = threading.Lock()
builds = {}
count = [0]
start = time.time()


def slot(n):
    sessions = {}
    try:
        for name, setup in labels:
            if setup not in sessions:
                sessions[setup] = harness_firefox.Session(a.binary, setup, safe_browsing=not a.no_safe_browsing)
                builds[setup] = f'{sessions[setup].version} ({sessions[setup].build})'
        while True:
            try:
                r = q.get_nowait()
            except queue.Empty:
                return
            k = r['idx'] % len(labels)
            order = labels[k:] + labels[:k]
            visits = {}
            for name, setup in order:
                rec = sessions[setup].visit(r['page'], wait=3000)
                if rec.get('fatal'):
                    # The browser died mid-visit; the session restarts on the next visit. Retry once.
                    rec = sessions[setup].visit(r['page'], wait=3000)
                visits[name] = harness.scrub_record(rec)
            builds_now = {s: f'{x.version} ({x.build})' for s, x in sessions.items()}
            line = {'idx': r['idx'], 'builds': builds_now, 'rank': r.get('rank'), 'stratum': r.get('stratum'),
                    'order': [name for name, _ in order], 'visits': visits}
            with lock:
                with open(out_path, 'a') as f:
                    f.write(json.dumps(line) + '\n')
                count[0] += 1
                if count[0] % 25 == 0:
                    rate = count[0] / ((time.time() - start) / 60)
                    print(f'{count[0]}/{len(todo)} pages, {rate:.1f}/min, about {(len(todo) - count[0]) / rate:.0f} min left', flush=True)
    finally:
        for s in sessions.values():
            s.close()


threads = [threading.Thread(target=slot, args=(i,)) for i in range(a.conc)]
for t in threads:
    t.start()
    time.sleep(5)
for t in threads:
    t.join()
json.dump(builds, open(os.path.join(a.outdir, 'builds.json'), 'w'))
print('done', count[0], 'pages in', round((time.time() - start) / 60), 'min; builds', builds, flush=True)
