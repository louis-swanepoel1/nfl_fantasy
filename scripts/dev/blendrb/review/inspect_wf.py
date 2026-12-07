import gzip, json, sys
from collections import Counter
def load(p): return json.loads(gzip.decompress(open(p,'rb').read()))
new = load('.cache/blend/rb/wf3/RB.json.gz')
print('new inputs', new.get('inputs'), 'series', sorted(new['series']), 'weeks', len(new['weeks']))
print(Counter(e.get('source','')[:20] for e in new['weeks'].values()))
for p in sys.argv[1:]:
    o = load(p)
    print('==', p, o.get('inputs'), len(o['weeks']), Counter(e.get('source','')[:20] for e in o['weeks'].values()))
    for n in sorted(set(new['series'])|set(o['series'])):
        a, b = new['series'].get(n, {}), o['series'].get(n, {})
        ks = set(a)&set(b)
        d = max((abs(a[k]-b[k]) for k in ks), default=None)
        print(f'  {n:6s} new {len(a):6d} old {len(b):6d} common {len(ks):6d} maxdiff {d}')
