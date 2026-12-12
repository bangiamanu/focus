"""Decrypt runs the phone uploaded through the Focus log form.
Usage: FOCUS_PASS=... python3 tools/pull.py <rows.csv|rows.json> <out_dir> [<db dump of "runs">]
rows = the Focus runs sheet: its CSV export (Drive download_file_content, exportMimeType text/csv, saves to a file)
or a JSON list of rows ([timestamp, blob]); a header row is fine.
Writes out_dir/upserts/<id>.json (one run document each, ready for db_write_files set on runs/<id>),
out_dir/deletes.json (ids the phone deleted) and prints a summary. Rows that fail to decrypt are junk and skipped.
Test records (test: true) are reported and skipped. With a db dump, runs already identical in the database are skipped."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from focuscrypt import decrypt

src, out = sys.argv[1], sys.argv[2]
rows = list(csv.reader(open(src, newline=""))) if src.endswith(".csv") else json.load(open(src))
have = {}
if len(sys.argv) > 3:
    for line in open(sys.argv[3]):
        i = line.find("{")
        if i < 0:
            continue
        try:
            o = json.loads(line[i:])
        except ValueError:
            continue
        if isinstance(o.get("data"), dict):
            have[o["id"]] = o["data"]
latest, junk, tests = {}, 0, 0
for r in rows:
    if len(r) < 2 or not str(r[1]).startswith("{"):
        continue
    try:
        rec = decrypt(r[1])
    except Exception:
        junk += 1
        continue
    if rec.get("k") != "focus" or not rec.get("id"):
        junk += 1
        continue
    if rec.get("test"):
        tests += 1
        continue
    cur = latest.get(rec["id"])
    if cur is None or rec.get("ed", 0) >= cur.get("ed", 0):
        latest[rec["id"]] = rec
os.makedirs(os.path.join(out, "upserts"), exist_ok=True)
ups, dels = [], []
for rid, rec in latest.items():
    if rec.get("deleted"):
        if rid in have:
            dels.append(rid)
        continue
    run = dict(rec["run"])
    run.pop("id", None)
    if have.get(rid) == run:
        continue
    json.dump(run, open(os.path.join(out, "upserts", rid + ".json"), "w"))
    ups.append((rid, run.get("ts"), run.get("rating"), run.get("felt")))
json.dump(dels, open(os.path.join(out, "deletes.json"), "w"))
print(json.dumps({"records": len(latest), "new_or_changed": len(ups), "deletes": dels, "junk": junk, "tests": tests}))
for u in sorted(ups, key=lambda x: x[1] or ""):
    print(" ", *u)
