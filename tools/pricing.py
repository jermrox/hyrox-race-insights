"""Apply hand-reviewed pricing (content/pricing/verified.json) to the club data.

Only reviewed plans are shown anywhere on the site. Everything else is labelled honestly:
  verified        plans reviewed against the club's own page (date and source kept)
  chain           a chain studio whose website shows national prices; ask the studio
  held            prices were found but held back (reason recorded in verified.json)
  unreviewed      the extractor found candidates that nobody has reviewed yet
  none-published  the club's website shows no prices
  unreachable / no-website
"""
import json, os

PER = {"month": "/mo", "week": "/wk", "year": "/yr", "class": " per class", "day": " per day", "pack": "", "once": ""}


def label(p):
    price = f"${p['price']:,.0f}" if float(p["price"]).is_integer() else f"${p['price']:,.2f}"
    return ("From " if p.get("note") == "from" else "") + price + PER.get(p.get("period", ""), "")


def apply(data_path, verified_path):
    data = json.load(open(data_path, encoding="utf-8"))
    ver = json.load(open(verified_path, encoding="utf-8"))
    clubs, held = ver.get("clubs", {}), ver.get("held_back", {})
    for g in data["gyms"]:
        v = clubs.get(g["id"])
        if v:
            g["plans"] = [{**p, "label": label(p)} for p in v["plans"]]
            g["plansStatus"], g["plansChecked"], g["plansSource"] = "verified", v["checked"], v["source"]
            g["prices"] = [{"text": f"{p['name']}: {label(p)}", "source": v["source"]} for p in v["plans"]]
            continue
        st = g.get("plansStatus")
        if g["id"] in held:
            st = "held"
        elif st == "verified":
            st = "unreviewed"
        g["plansStatus"] = st or "unreviewed"
        g["plans"], g["prices"] = [], []
        g.pop("plansSource", None)
    json.dump(data, open(data_path, "w", encoding="utf-8"), separators=(",", ":"))
    return sum(1 for g in data["gyms"] if g["plansStatus"] == "verified")
