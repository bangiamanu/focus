"""Rebuild seed.enc.json (the history the phone app shows) from the artifact database.
Usage: FOCUS_PASS=... python3 tools/build_seed.py <db_query as_file dump of "runs"> [seed.enc.json]
The dump has one JSON object per line ({id, data, ...}); anything before the first "{" on a line is ignored."""
import json, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
from focuscrypt import encrypt

src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else "seed.enc.json"
runs = []
for line in open(src):
    i = line.find("{")
    if i < 0:
        continue
    try:
        o = json.loads(line[i:])
    except ValueError:
        continue
    d = o.get("data")
    if not isinstance(d, dict) or "ts" not in d:
        continue
    runs.append(dict(d, id=o["id"]))
runs.sort(key=lambda r: r["ts"], reverse=True)
json.dump(encrypt({"k": "focus-seed", "built": int(time.time() * 1000), "runs": runs}), open(dst, "w"))
print("seed:", len(runs), "runs, newest", runs[0]["ts"] if runs else "-")
