"""Compare HYROX races: how fast was each course compared with the rest of its season?

    python tools/build_courses.py site/race/data content/courses.json

Reads the per-race files written by export_races.py (public results via pyrox-client)
and, for Open men and Open women, works out each race's median finish, median total
running time and median station time. Each race gets a "pace index": its median
finish divided by the median of all races that season (1.00 = typical, 0.95 = 5%
faster). Differences mix the course and the field, so the page says so.
"""
import json, os, statistics, sys

DATA, OUT = sys.argv[1], sys.argv[2]
RUNS = [0, 2, 4, 6, 8, 10, 12, 14]          # positions of the 8 runs in the 17 splits
STATIONS = [1, 3, 5, 7, 9, 11, 13, 15]
MIN_N = 80                                   # skip tiny fields
CATS = ["male|open", "female|open"]


def summary(rows):
    tot = [r[3] for r in rows if r[3]]
    runs, sta = [], []
    for r in rows:
        sp = r[4:21]
        if len(sp) == 17 and all(sp[i] for i in RUNS + STATIONS):
            runs.append(sum(sp[i] for i in RUNS))
            sta.append(sum(sp[i] for i in STATIONS))
    if len(tot) < MIN_N:
        return None
    return {"n": len(tot), "med": round(statistics.median(tot)),
            "run": round(statistics.median(runs)) if len(runs) >= MIN_N // 2 else None,
            "sta": round(statistics.median(sta)) if len(sta) >= MIN_N // 2 else None}


index = json.load(open(os.path.join(DATA, "index.json")))
races = []
for meta in index:
    path = os.path.join(DATA, f"{meta['id']}.json")
    if not os.path.exists(path):
        continue
    d = json.load(open(path))
    row = {"id": meta["id"], "season": meta["season"], "location": meta["location"], "year": meta["year"]}
    for c in CATS:
        s = summary(d.get(c, []))
        if s:
            row[c.split("|")[0]] = s
    if "male" in row or "female" in row:
        races.append(row)

# Season baselines: median of race medians, so one huge race doesn't set the bar.
for g in ("male", "female"):
    by_season = {}
    for r in races:
        if g in r:
            by_season.setdefault(r["season"], []).append(r[g]["med"])
    base = {s: statistics.median(v) for s, v in by_season.items() if len(v) >= 3}
    for r in races:
        if g in r and r["season"] in base:
            r[g]["idx"] = round(r[g]["med"] / base[r["season"]], 3)

for r in races:
    ix = [r[g]["idx"] for g in ("male", "female") if g in r and "idx" in r[g]]
    r["idx"] = round(sum(ix) / len(ix), 3) if ix else None

races = [r for r in races if r["idx"] is not None]
races.sort(key=lambda r: (-r["season"], r["idx"]))
json.dump({"source": "Public HYROX results via pyrox-client (MIT)", "minField": MIN_N, "races": races},
          open(OUT, "w"), separators=(",", ":"))
print(f"courses: {len(races)} races compared")
