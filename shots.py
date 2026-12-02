# Viewport screenshots after the play clicks, one per setup, for reviewing sound differences.
# Usage: shots.py <firefox> <outdir> <name> <url> <setup>... [--no-safe-browsing]
import os, sys, json
import harness_firefox
args = [a for a in sys.argv[1:] if a != '--no-safe-browsing']
binary, outdir, name, url, setups = args[0], args[1], args[2], args[3], args[4:]
os.makedirs(outdir, exist_ok=True)
for setup in setups:
    with harness_firefox.Session(binary, setup, safe_browsing='--no-safe-browsing' not in sys.argv) as s:
        rec = s.visit(url, shot=os.path.abspath(os.path.join(outdir, f'{name}-{setup}.png')), wait=3000)
    print(setup, json.dumps({k: rec.get(k) for k in ('error', 'consent')}), [(c.get('what'), c.get('sound')) for c in rec.get('clicks', [])])
