# Runs sanity/matrix.html in each named setup and checks the muted state of every scenario against
# the model of the mode (EXPECT). Usage: sanity_matrix.py <firefox> <setup>...
#   e.g. sanity_matrix.py "$NIGHTLY" nightly-off nightly-on;  sanity_matrix.py "$BUILD" m0 m1 m3
import json, os, sys
import harness, harness_firefox

from sanity_matrix_expect import EXPECT
MODEL = {'nightly-off': 0, 'm0': 0, 'nightly-on': 1, 'm1': 1, 'm3': 2}

local = '--local-only' in sys.argv
args = [x for x in sys.argv[1:] if x != '--local-only']
binary, setups = args[0], args[1:]
base = harness.serve(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sanity'))
bad = 0
for setup in setups:
    with harness_firefox.Session(binary, setup, local_only=local) as s:
        rec = s.visit(base + 'matrix.html', precheck=False, wait=2500)
    res = rec.get('results') or {}
    print(f'== {setup} (Firefox {s.version}, {s.build})  load sound={rec.get("load", {}).get("sound")} clicks={json.dumps([{k: c.get(k) for k in ("what", "how", "sound", "blocked")} for c in rec.get("clicks", [])])}')
    if rec.get('error'):
        print('  error:', rec['error'])
    for name, exp in EXPECT.items():
        got = res.get(name)
        want = exp[MODEL[setup]]
        ok = got is not None and got['muted'] == want
        bad += not ok
        print(f"  {'ok ' if ok else 'BAD'} {name}: muted={got and got['muted']} (want {want}) paused={got and got['paused']} ct={got and got['ct']} {got and got.get('note') or ''}")
sys.exit(1 if bad else 0)
