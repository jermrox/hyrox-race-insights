"""Export HYROX race results (via pyrox-client) into compact per-race JSON files for the race analyser.

    python export_races.py site/race/data [season ...]   # default: every season
"""
import json, math, sys, os, concurrent.futures as cf
import pyrox, pandas as pd
c = pyrox.PyroxClient()
OUT = sys.argv[1]
EV = ["run1_time","skiErg_time","run2_time","sledPush_time","run3_time","sledPull_time","run4_time","burpeeBroadJump_time","run5_time","rowErg_time","run6_time","farmersCarry_time","run7_time","sandbagLunges_time","run8_time","wallBalls_time","roxzone_time"]
def sec(v):
    if v is None or (isinstance(v,float) and math.isnan(v)) or v<=0: return None
    return int(round(v*60))
races = c.list_races()
SEASONS = [int(x) for x in sys.argv[2:]] or sorted(c.list_seasons())
MIN_TOTAL = 40 * 60   # faster than any real HYROX finish: test entries and timing glitches
os.makedirs(OUT, exist_ok=True)
races = races[races.season.isin(SEASONS)]
def one(row):
    s, loc, yr = int(row.season), row.location, int(row.year)
    for attempt in range(3):   # the results API drops the odd request; retry before giving up on a race
        try: df = c.get_race(season=s, location=loc, year=yr); break
        except Exception as e:
            if attempt == 2: return None, f"{s} {loc} {yr}: {e}"
    cats = {}
    for (g,d), grp in df.groupby(["gender","division"]):
        rows=[]
        for r in grp.itertuples(index=False):
            r=r._asdict(); tt=sec(r.get("total_time"))
            if not r.get("name") or tt is None or tt < MIN_TOTAL: continue
            ag = r.get("age_group"); nat=r.get("nationality")
            rows.append([str(r["name"]), nat if isinstance(nat,str) else "", ag if isinstance(ag,str) else "", tt]+[sec(r.get(e)) for e in EV])
        if rows: cats[f"{g}|{d}"]=rows
    fid=f"s{s}-{loc}-{yr}"
    with open(os.path.join(OUT,f"{fid}.json"),"w") as f: json.dump(cats,f,separators=(",",":"))
    return {"id":fid,"season":s,"location":loc,"year":yr,"cats":{k:len(v) for k,v in cats.items()}}, None
idx=[]; errs=[]
with cf.ThreadPoolExecutor(6) as ex:
    for res,err in ex.map(one,[r for r in races.itertuples()]):
        if res: idx.append(res)
        if err: errs.append(err)
json.dump(sorted(idx,key=lambda r:(-r["season"],r["location"],r["year"])),open(os.path.join(OUT,"index.json"),"w"),separators=(",",":"))
print("races",len(idx),"errors",len(errs)); print("\n".join(errs[:10]))
