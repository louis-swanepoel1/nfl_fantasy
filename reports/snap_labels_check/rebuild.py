"""Rebuild matrix rows from raw data, offline, with one snap-label rule.
usage: rebuild.py VARIANT CACHE_COPY OUT_DIR [first-last]   (VARIANT: old | hb | all)"""
import json, re, sys, time
from pathlib import Path
variant, cache, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
a, _, b = (sys.argv[4] if len(sys.argv) > 4 else "2020-2026").partition("-")
sys.dont_write_bytecode = True
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/dev")
import boards as B
now = B.snapshot_now(cache)
import datetime as _dt
real = _dt.datetime
class Frozen(real):
    @classmethod
    def now(cls, tz=None): return cls.fromtimestamp(now, tz)
    @classmethod
    def utcnow(cls): return cls.fromtimestamp(now, _dt.timezone.utc).replace(tzinfo=None)
time.time = lambda: now
_dt.datetime = Frozen
import sources
def no_net(url, tries=4): raise OSError("network blocked: " + url)
def cached_sleeper(self, path):
    f = self.cache_dir / ("sleeper_" + re.sub(r"[^A-Za-z0-9]", "_", path.strip("/")) + ".json")
    if f.exists(): return json.loads(f.read_text())
    raise OSError("not in cache: " + path)
sources._get = no_net
sources.Fetcher.sleeper = cached_sleeper
sources.CACHE = cache
class Any:
    def __contains__(self, x): return True
if variant == "old": sources.snap_label_kept = lambda l: l in sources.PLAYER_POSITIONS
elif variant == "hb": sources.snap_label_kept = lambda l: l in sources.SNAP_POSITIONS
elif variant == "all": sources.snap_label_kept = lambda l: True
import matrix as M
M.use_numpy()
cfg = json.loads(Path("config.json").read_text())
f = sources.Fetcher(cache)
league = f.sleeper(f"/league/{cfg['league_id']}")
U = M.Universe(f, int(league["season"]), league)
print(variant, "snap rows", {s: len(U.raw[s]["snaps"]) for s in U.raw}, flush=True)
for s in range(int(a), int(b or a) + 1):
    t = time.monotonic(); rows = []
    for w in range(2, 19 if s < U.current else 13):
        rows.extend(M.week_rows(U, s, w))
    (out / f"{variant}_{s}.json").write_text(json.dumps(rows))
    print(f"{variant} {s}: {len(rows)} rows ({time.monotonic() - t:.0f}s)", flush=True)
