"""Probe (foundation phase 1): does a URL answer here, how big is it, when was it last changed,
and what are its columns / first rows? Usage: probe_urls.py URL [URL ...]. Standard library only."""
import gzip, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sources import _get

for u in sys.argv[1:]:
    try:
        body, meta = _get(u, tries=1)
    except Exception as e:  # noqa: BLE001
        print("FAIL", u, str(e)[:100]); continue
    if u.endswith(".gz"):
        try: body = gzip.decompress(body)
        except Exception: pass  # noqa: BLE001
    text = body[:200000].decode("utf-8", "replace")
    lines = text.split("\n")
    print("OK  ", u, "bytes", len(body), "lines~", body.count(b"\n"), "modified", meta.get("Last-Modified"))
    for ln in lines[:3]: print("     ", ln[:700])
