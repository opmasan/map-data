"""Build slim per-state JSON files from the HRSA health center sites CSV.

Usage: python3 scripts/build.py <csv> [--last-modified "<http date>"]
Standard library only. Refuses to write (exit 1, old files kept) when the input
looks incomplete: a required column is missing, fewer than MIN_TOTAL active
sites, or fewer than 90% of the previous build's total.
"""
import csv
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

MIN_TOTAL = 15000
MIN_RATIO = 0.90
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

# Output field -> accepted CSV headers (first match wins, case-insensitive).
FIELDS = {
    "name": ["Site Name"],
    "address": ["Site Address"],
    "city": ["Site City"],
    "state": ["Site State Abbreviation", "Site State"],
    "zip": ["Site Postal Code", "Site ZIP Code"],
    "phone": ["Site Telephone Number", "Site Phone Number"],
    "url": ["Site Web Address", "Site Website"],
    "location_type": ["Health Center Location Type Description"],
    "site_type": ["Health Center Service Delivery Site Location Setting Description"],
    # The live map colours "Administrative" sites by this field (HCC_TYP_DESC in the API).
    "hcc_type": ["Health Center Type Description"],
    "health_center": ["Health Center Name"],
    "lat": ["Geocoding Artifact Address Primary Y Coordinate", "Latitude"],
    "lon": ["Geocoding Artifact Address Primary X Coordinate", "Longitude"],
}
REQUIRED = ["name", "address", "city", "state", "lat", "lon"]
STATUS = ["Site Status Description"]


def fail(msg):
    print("build.py: " + msg, file=sys.stderr)
    sys.exit(1)


def pick(headers, names):
    low = {h.strip().lower(): h for h in headers}
    for n in names:
        if n.lower() in low:
            return low[n.lower()]
    return None


def main():
    args = sys.argv[1:]
    if not args:
        fail("usage: build.py <csv> [--last-modified <date>]")
    src = args[0]
    last_mod = args[args.index("--last-modified") + 1] if "--last-modified" in args else None

    with open(src, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        cols = {k: pick(headers, v) for k, v in FIELDS.items()}
        missing = [k for k in REQUIRED if not cols[k]]
        if missing:
            fail("missing columns %s; headers: %s" % (missing, headers))
        status_col = pick(headers, STATUS)
        by_state = {}
        for row in reader:
            if status_col and row.get(status_col, "").strip().lower() not in ("", "active"):
                continue
            rec = {k: (row.get(c) or "").strip() if c else "" for k, c in cols.items()}
            try:
                rec["lat"] = round(float(rec["lat"]), 6)
                rec["lon"] = round(float(rec["lon"]), 6)
            except ValueError:
                continue
            by_state.setdefault(rec["state"] or "XX", []).append(rec)

    total = sum(len(v) for v in by_state.values())
    if total < MIN_TOTAL:
        fail("only %d sites (minimum %d); keeping old files" % (total, MIN_TOTAL))
    meta_path = os.path.join(DATA, "meta.json")
    if os.path.exists(meta_path):
        prev = json.load(open(meta_path)).get("total", 0)
        if prev and total < prev * MIN_RATIO:
            fail("%d sites is below 90%% of the previous %d; keeping old files" % (total, prev))

    os.makedirs(DATA, exist_ok=True)
    tmp = tempfile.mkdtemp(dir=ROOT)
    for st, recs in by_state.items():
        recs.sort(key=lambda r: (r["city"], r["name"]))
        with open(os.path.join(tmp, "sites-%s.json" % st), "w") as f:
            json.dump(recs, f, separators=(",", ":"), ensure_ascii=False)
    meta = {
        "source": "https://data.hrsa.gov/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites.csv",
        "source_last_modified": last_mod,
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": total,
        "per_state": {k: len(v) for k, v in sorted(by_state.items())},
        "columns": cols,
    }
    with open(os.path.join(tmp, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    for name in os.listdir(DATA):
        if name.startswith("sites-") and name.endswith(".json"):
            os.remove(os.path.join(DATA, name))
    for name in os.listdir(tmp):
        os.replace(os.path.join(tmp, name), os.path.join(DATA, name))
    os.rmdir(tmp)
    print("built %d sites in %d state files" % (total, len(by_state)))


if __name__ == "__main__":
    main()
