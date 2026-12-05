"""Find open HYROX repos, data and research, and write content/resources.json.

    python tools/find_resources.py            # search GitHub, merge with the curated list
    python tools/find_resources.py --offline  # rebuild from the curated list and last results

GitHub search runs through `gh api` (the REST search endpoint), so it needs a logged-in gh.
Only repos with a description and either a star, a license, or a curated entry are kept;
repos that only hold one person's plan or a class project rarely pass that bar. Curated
entries (content/resources_curated.json) always win: they fix the category and say how this
site uses the resource. Nothing here calls the HYROX API or scrapes hyrox.com.
"""
import json, os, re, subprocess, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
CUR = os.path.join(ROOT, "content", "resources_curated.json")
OUT = os.path.join(ROOT, "content", "resources.json")
QUERIES = ["hyrox", "hyrox results", "hyrox data", "hyrox analysis", "hyrox predictor", "hyrox split"]
CAT_RULES = [("data", r"scrap|dataset|results? (api|client)|loader|dataframe"),
             ("research", r"paper|study|awesome"),
             ("analysis", r"analy|stats|insight|dashboard|visuali"),
             ("training", r"train|coach|workout|garmin|strava|plan"),
             ("tools", r".")]


def search(q):
    cmd = ["gh", "api", "-X", "GET", "search/repositories", "-f", f"q={q}", "-f", "sort=stars", "-f", "per_page=100"]
    try:
        return json.loads(subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=True).stdout)["items"]
    except Exception as ex:  # rate limit or no gh: keep going with what we have
        print("search failed:", q, str(ex)[:120], file=sys.stderr)
        return []


def guess_cat(text):
    for cat, rx in CAT_RULES:
        if re.search(rx, text, re.I):
            return cat


def main(offline=False):
    cur = json.load(open(CUR))
    prev = {r["id"]: r for r in json.load(open(OUT))["items"]} if os.path.exists(OUT) else {}
    found = {}
    if not offline:
        for q in QUERIES:
            for it in search(q):
                found.setdefault(it["full_name"], it)
    items = []
    names = set(found) | set(cur["github"]) | {k for k, v in prev.items() if v["kind"] == "github"}
    skip = set(cur.get("skip", []))
    for name in names - skip:
        it, c, p = found.get(name), cur["github"].get(name), prev.get(name)
        if it:
            desc = (it.get("description") or "").strip()
            lic = (it.get("license") or {}).get("spdx_id") or "none"
            text = f"{name} {desc}"
            if not c and (not desc or "hyrox" not in text.lower() or it.get("archived") or it.get("fork")
                          or (it["stargazers_count"] < 1 and lic in ("none", "NOASSERTION"))):
                continue
            rec = {"id": name, "kind": "github", "name": name.split("/")[1], "owner": name.split("/")[0],
                   "url": it["html_url"], "desc": desc, "stars": it["stargazers_count"],
                   "license": None if lic in ("none", "NOASSERTION") else lic,
                   "updated": (it.get("pushed_at") or "")[:10], "cat": guess_cat(text)}
        elif p:
            rec = dict(p)
        elif c:
            rec = {"id": name, "kind": "github", "name": name.split("/")[1], "owner": name.split("/")[0],
                   "url": f"https://github.com/{name}", "desc": "", "stars": 0, "license": None, "updated": "", "cat": c["cat"]}
        else:
            continue
        if c:
            rec.update({k: v for k, v in c.items() if k in ("cat", "use", "pin", "desc")})
        items.append(rec)
    for w in cur["web"]:
        items.append({"id": w["url"], "kind": "web", "name": w["name"], "url": w["url"], "desc": w["desc"],
                      "license": w.get("license"), "cat": w["cat"], **({"use": w["use"]} if w.get("use") else {})})
    items.sort(key=lambda r: (not r.get("pin"), r["kind"] != "github", -r.get("stars", 0), r["name"].lower()))
    out = {"asOf": datetime.date.today().isoformat(), "queries": QUERIES, "items": items}
    json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"{len(items)} resources ({sum(r['kind'] == 'github' for r in items)} repos) -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main(offline="--offline" in sys.argv)
