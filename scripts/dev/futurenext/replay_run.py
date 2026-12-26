"""replay_run.py (next-week WR switch-on replay, reports/next_week_wr_on.md "Switch-on"; from the WR carry-over replay). Replay in one arm: python3 run.py <arm root> <out.json> [week]. Builds the owner's board offline (replay) and
dumps the served values for WR/RB/TE. Guard: a write to a symlinked cache file unlinks the link first, so the shared
cache it points to is never written."""
import builtins, io, json, os, sys, time
root, out = sys.argv[1], sys.argv[2]
_open = builtins.open
def guarded(file, mode="r", *a, **k):
    if isinstance(file, (str, os.PathLike)) and any(c in mode for c in "wax+"):
        p = os.fspath(file)
        if os.path.islink(p):
            os.unlink(p)
    return _open(file, mode, *a, **k)
builtins.open = guarded; io.open = guarded
import pickle, urllib.request, urllib.error
MODE, REC = os.environ.get("REC_MODE", "replay"), os.environ["REC_FILE"]
rec = pickle.load(_open(REC, "rb")) if MODE == "replay" else {}
_urlopen = urllib.request.urlopen
class Resp(io.BytesIO):
    def __init__(self, body, headers, url):
        super().__init__(body); self.headers = headers; self.status = 200; self.url = url
    def getcode(self): return 200
    def info(self): return self.headers
    def geturl(self): return self.url
def fake(req, *a, **k):
    url = req.full_url if hasattr(req, "full_url") else req
    if MODE == "replay":
        if url not in rec:
            raise urllib.error.URLError("not recorded: " + url)
        b, h = rec[url]
        if b is None:
            raise urllib.error.HTTPError(url, 404, "recorded 404", {}, None)
        return Resp(b, h, url)
    try:
        with _urlopen(req, *a, **k) as r:
            b = r.read(); h = dict(r.headers)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            rec[url] = (None, {})
        raise
    rec[url] = (b, h)
    pickle.dump(rec, _open(REC, "wb"))
    return Resp(b, h, url)
urllib.request.urlopen = fake
os.chdir(root); sys.path.insert(0, os.path.join(root, "scripts"))
import build_board as BB, model as M
GUARDS = []
if os.environ.get("GUARD_DIAG") in ("1", "2"):
    import blend_live as BL
    for nm in ("input_guard", "column_guard", "event_guard") + (("output_guard",) if os.environ.get("GUARD_DIAG") == "2" else ()):
        f0 = getattr(BL, nm)
        def w(*a, _f=f0, _n=nm, **k):
            ok, det = _f(*a, **k)
            GUARDS.append({"guard": _n, "pos": getattr(a[0], "pos", None), "ok": ok, "det": det})
            return True, det
        setattr(BL, nm, w)
t = time.time()
WEEK = int(sys.argv[3]) if len(sys.argv) > 3 else 16
inp = BB.gather(replay=WEEK)
ctx = M.Ctx(inp)
board = M.build_board(inp, ctx)
from display import public_board
pub = json.dumps(public_board(board), default=str)
pos = {sid: sp.get("position") for sid, sp in (inp.sleeper_players or {}).items() if isinstance(sp, dict)}
name = {sid: sp.get("full_name") or (str(sp.get("first_name")) + " " + str(sp.get("last_name")))
        for sid, sp in (inp.sleeper_players or {}).items() if isinstance(sp, dict)}
KEEP = ("healthy", "mean", "value", "p_play", "neutral", "neutral_med", "later_healthy", "later_mean", "next_recipe", "recipe")
def ser(d):
    o = {}
    for k, v in (d or {}).items():
        if pos.get(str(k)) in ("WR", "RB", "TE") and isinstance(v, dict):
            o[str(k)] = {f: v.get(f) for f in KEEP if f in v}
    return o
ros = {}
for k in list(ctx.next_values or {}):
    if pos.get(str(k)) in ("WR", "RB", "TE"):
        for basis in ("mean", "median"):
            try:
                r = ctx.ros_live(str(k), basis=basis)
            except Exception as e:  # noqa: BLE001
                r = {"err": repr(e)}
            if r:
                ros.setdefault(str(k), {})[basis] = {str(w): v for w, v in (r.get("weekly") or {}).items()}
bs = getattr(ctx, "blend_summary", None) or {}
json.dump({"week": inp.week, "season": inp.season, "secs": round(time.time() - t),
           "warnings": board.get("warnings"), "blend_summary": {k: bs.get(k) for k in bs if k != "log"}, "guards": GUARDS,
           "next_week_recipe": board.get("next_week_recipe"), "public_has_recipe": "next_week_recipe" in pub,
           "pos": {k: pos[k] for k in pos if pos[k] in ("WR", "RB", "TE")},
           "name": {k: name[k] for k in name if pos.get(k) in ("WR", "RB", "TE")},
           "mv": ser(ctx.matrix_values), "nv": ser(ctx.next_values), "ros": ros}, _open(out, "w"), default=str)
print("DONE", round(time.time() - t), "s")
