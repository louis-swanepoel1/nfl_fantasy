"""Review: train_blend.extend (the weekly job's path) re-run with force on 2026 W12 over a copy of the rebuilt RB file;
every series it writes compared with the rebuild tool's numbers."""
import sys, gzip, json; sys.path[:0] = ['scripts', 'scripts/dev/bakeoff']
import train_blend as TB
wf = sys.argv[1]
old = json.loads(gzip.decompress(open(f'{wf}/RB.json.gz', 'rb').read()))
TB.extend('RB', 2026, 12, root='.cache/blend/rb/mat3', wf_dir=wf, force=True)
new = json.loads(gzip.decompress(open(f'{wf}/RB.json.gz', 'rb').read()))
keys = [k for k in new['series']['L2'] if k.startswith('2026|12|')]
for n in sorted(new['series']):
    ks = [k for k in keys if k in new['series'][n] and k in old['series'].get(n, {})]
    if ks:
        print(n, len(ks), 'max |extend - rebuild|', max(abs(new['series'][n][k] - old['series'][n][k]) for k in ks))
print('week entry', {k: v for k, v in new['weeks']['2026|12'].items() if k != 'series'})
import blend_model as BM; print('wf_input_problem:', BM.wf_input_problem(new, 'RB'))
