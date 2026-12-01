"""Pricing review queue for the HYROX RDU agent.

    python tools/pricing_review.py site/data/gyms.json content/pricing/verified.json [--fetch]

Prints, as JSON:
  stale       verified plans whose price no longer appears on the club's source page (re-check these)
  candidates  clubs where the extractor (tools/price_plans.py) found prices that aren't reviewed yet
  missing     verified clubs whose source page could not be fetched this time
With --fetch the source pages are re-fetched through the Bright Data Web Unlocker (cached 3 days in
work/pages); without it only cached pages are used.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import price_plans


def amount_on_page(price, page):
    p = f"{price:,.2f}".rstrip("0").rstrip(".") if not float(price).is_integer() else f"{int(price):,}"
    forms = {p, p.replace(",", ""), f"{float(price):.2f}"}
    return any(re.search(r"\$\s?" + re.escape(f) + r"(?![\d])", page) for f in forms)


def main(data_path, ver_path, fetch=False):
    gyms = {g["id"]: g for g in json.load(open(data_path, encoding="utf-8"))["gyms"]}
    ver = json.load(open(ver_path, encoding="utf-8"))
    stale, missing, cands = [], [], []
    for gid, v in ver["clubs"].items():
        get = price_plans.unlock if fetch else price_plans.cached
        page = " ".join(get(u) for u in [v["source"]] + v.get("also", []))
        if not page:
            missing.append({"club": v["club"], "source": v["source"]})
            continue
        gone = [p for p in v["plans"] if not amount_on_page(p["price"], page)]
        if gone:
            stale.append({"club": v["club"], "id": gid, "source": v["source"], "notFound": [f'{p["name"]} ${p["price"]}' for p in gone]})
    cpath = os.path.join(price_plans.CACHE, "..", "price_candidates.json")
    cand = json.load(open(cpath, encoding="utf-8")) if os.path.exists(cpath) else {}
    for gid, c in cand.items():
        if gid in ver["clubs"] or gid in ver.get("held_back", {}) or not c.get("plans"):
            continue
        cands.append({"club": c["club"], "id": gid, "plans": [f'{p["name"]} | ${p["price"]} {p["period"]} | {p["line"][:120]} | {p["source"]}' for p in c["plans"][:10]]})
    print(json.dumps({"stale": stale, "missing": missing, "candidates": cands}, indent=1))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    main(a[0] if a else "site/data/gyms.json", a[1] if len(a) > 1 else "content/pricing/verified.json", "--fetch" in sys.argv)
