"""Index every result in site/race/data by athlete name, so one search covers every race.

    python tools/build_athletes.py site/race/data site/results/a

Writes meta.json (race ids and category keys) and one shard per three-letter surname prefix.
An entry is [name, nationality, race index, category index, total seconds, age group].
Individuals are filed under each word of their surname (the part before the comma);
team results (doubles, relay) under each member's last name. Shards are three-letter
prefixes, so a search needs three letters of a surname (or a whole two-letter one).
A search loads the shard of each word typed and keeps entries that contain every word,
so word order never matters. Runs at deploy, right after tools/export_races.py.
"""
import json, os, re, sys, unicodedata
from collections import defaultdict

TEAM = ("doubles", "relay")


def fold(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def shard(word):
    """Three-letter prefix; a two-letter surname (Ma, Li, Wu) is its own shard."""
    w = re.sub(r"[\W_]", "", word)
    if w and ord(w[0]) >= 0x2E80:   # Chinese, Japanese, Korean: one character is already specific
        return w[:1]
    return w[:3] if len(w) >= 2 else None


def main(src, out):
    index = json.load(open(os.path.join(src, "index.json")))
    races = [r["id"] for r in index]
    cats, cat_i = [], {}
    shards = defaultdict(list)
    n = 0
    for ri, rid in enumerate(races):
        path = os.path.join(src, f"{rid}.json")
        if not os.path.exists(path):
            continue
        data = json.load(open(path))
        for cat, rows in data.items():
            if cat not in cat_i:
                cat_i[cat] = len(cats); cats.append(cat)
            ci, team = cat_i[cat], cat.split("|")[1].endswith(TEAM)
            for r in rows:
                name = r[0]
                if team:   # "Alby Smith, Tom Murphy": file under each member's last word
                    words = [p.split()[-1] for p in fold(name).split(",") if p.split()]
                else:      # "Smith-Adams, Jamie": every word of the surname
                    words = re.split(r"[\s-]+", fold(name.split(",")[0]))
                keys = {k for k in map(shard, words) if k}
                if not keys:   # initial-only surname ("S, Dayalan", "曾, 瀞儀"): file under the other names
                    keys = {k for k in map(shard, re.split(r"[\s,-]+", fold(name))) if k}
                if not keys:
                    continue
                e = [name, r[1], ri, ci, r[3], r[2]]
                for k in keys:
                    shards[k].append(e)
                n += 1
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".json"):
            os.remove(os.path.join(out, f))
    for k, entries in shards.items():
        with open(os.path.join(out, f"{k}.json"), "w") as f:
            json.dump(entries, f, separators=(",", ":"), ensure_ascii=False)
    meta = {"races": races, "cats": cats, "results": n, "shards": sorted(shards)}
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"), separators=(",", ":"))
    return n, len(shards)


if __name__ == "__main__":
    n, s = main(sys.argv[1], sys.argv[2])
    print(f"athlete index: {n:,} results in {s} shards")
