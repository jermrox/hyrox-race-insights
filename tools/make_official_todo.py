"""List clubs whose official website (from their HYROX profile) still needs a prices/deals scrape.

    python make_official_todo.py   # reads nc_gyms.json + enriched.json, writes official_todo.json
Then: python enrich_gyms.py official_todo.json enriched_official.json
"""
import json, re, urllib.parse

host = lambda u: re.sub(r"^www\.", "", urllib.parse.urlparse(u).netloc.lower()) if u else ""
details = json.load(open("nc_gyms.json"))
enriched = json.load(open("enriched.json"))
todo = []
for g in details:
    site = ((g.get("detail") or {}).get("socialMedia") or {}).get("website")
    if not site:
        continue
    if not site.startswith("http"):
        site = "https://" + site
    e = enriched.get(g["hyroxEntityId"], {})
    if host(e.get("website")) != host(site) or not (e.get("pricingPages") or e.get("prices")):
        todo.append({"hyroxEntityId": g["hyroxEntityId"], "gymName": g["gymName"], "address": g["address"], "officialSite": site})
json.dump(todo, open("official_todo.json", "w"))
print("official-site scrapes needed:", len(todo))
