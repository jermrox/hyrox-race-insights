"""Merge collected gym data into site/data/gyms.json.

Run from a working folder that holds the outputs of collect_gyms.js (nc_list.json, nc_gyms.json),
enrich_gyms.py (enriched.json, enriched_official.json) and nc_counties.geojson:
    python build_gyms.py ../site/data
"""
import json, re, os, sys, datetime

geo = json.load(open("nc_counties.geojson"))
details = {g["hyroxEntityId"]: g for g in json.load(open("nc_gyms.json"))} if os.path.exists("nc_gyms.json") else {}
base = json.load(open("nc_list.json"))
enr = json.load(open("enriched.json")) if os.path.exists("enriched.json") else {}
enr_off = json.load(open("enriched_official.json")) if os.path.exists("enriched_official.json") else {}


def in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]; xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def county_of(lng, lat):
    for f in geo["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            if in_ring(lng, lat, poly[0]) and not any(in_ring(lng, lat, h) for h in poly[1:]):
                return f["properties"]["name"]
    return None


def gym_type(name):
    n = name.lower()
    for rx, t in [(r"crossfit", "Also a CrossFit box"), (r"\bf45\b", "Also an F45 studio"), (r"\botf\b|orangetheory|orange theory", "Also an Orangetheory studio"),
                  (r"ymca|\by\b", "Also a YMCA"), (r"hustle house", "Also a Hustle House"), (r"\bisi\b", "Also an ISI Elite studio"), (r"sweat440", "Also a SWEAT440 studio"),
                  (r"anytime fitness|life time|lifetime|gold'?s gym|planet fitness|\bvasa\b|crunch|o2 fitness|10 ?fitness", "Also a big-box gym")]:
        if re.search(rx, n):
            return t
    return "Independent HYROX gym"


CITY_FIX = {"wakeforest": "Wake Forest", "cotswold": "Charlotte", "south park": "Charlotte", "southpark": "Charlotte", "ballantyne": "Charlotte"}


def fix_city(c):
    c = re.sub(r"\s+", " ", c or "").strip()
    return CITY_FIX.get(c.lower(), " ".join(w[:1].upper() + w[1:] for w in c.split(" ")) if c.islower() else c)


def phone(p):
    d = re.sub(r"\D", "", p or "")
    if len(d) == 11 and d[0] == "1":
        d = d[1:]
    return d if len(d) == 10 else None


NAV = re.compile(r"(franchise|opens in a new tab|\bshop\b.*\bschedule\b|schedule\s*(pricing|about)|about us\s*contact|hsa/fsa\s*contact|cookie|privacy|terms of|subscribe to|newsletter|copyright|©)", re.I)
REAL_DEAL = re.compile(r"(free (class|week|trial|session|intro|first|consult)|first (class|week|session|month)|trial|intro(ductory)? (offer|special|class|price|pack|session)|\d+\s?% off|\bpromo(tion)?s?\b|special offer|no (sign[- ]?up|enrollment|joining) fee|founding member|limited time|new member|black friday|\$\d)", re.I)


def tidy(t):
    t = re.sub(r"\\", "", t)
    t = re.sub(r"\s+", " ", t).strip(" -–|")
    return t


def clean_prices(items):
    out, seen = [], set()
    for it in items:
        parts = [x for x in re.split(r"(?<=[a-z0-9!.)])(?=[A-Z][a-z])", tidy(it["text"])) if "$" in x]
        if not parts:
            continue
        t = parts[0].strip()
        amts = [float(a.replace(",", "")) for a in re.findall(r"\$\s?(\d{1,4}(?:[.,]\d{2})?)", t)]
        if not amts or max(amts) <= 0 or NAV.search(t) or len(t) < 4:
            continue
        k = t.lower()[:50]
        if k in seen:
            continue
        seen.add(k); out.append({"text": t, "source": it["source"]})
    return out[:5]


def deal_kind(t):
    m = REAL_DEAL.search(t)
    k = m.group(0).lower() if m else ""
    if "trial" in k or "free" in k or "intro" in k or "first" in k:
        return "intro"
    return k


def clean_deals(items, prices):
    out, kinds = [], set()
    for it in items:
        # Split glued navigation words ("free weekSchedule") and keep the part that holds the offer.
        parts = re.split(r"(?<=[a-z!.)])(?=[A-Z][a-z])|\s[·|]\s", tidy(it["text"]))
        hit = [p for p in parts if REAL_DEAL.search(p)]
        if not hit:
            continue
        t = max(hit, key=len).strip()
        if NAV.search(t) or len(t.split()) < 3 or len(t) > 170:
            continue
        if re.search(r"(sauna|massage|thera ?gun|testimonial|daycare|my mom|loneliness|mental health|may vary|vary by|be the first to know|many gyms|stop by|newsletter|^(yes|no)\b|^promotions?\s*[—–-])", t, re.I):
            continue
        k = deal_kind(t)
        if k in kinds:
            # keep the more informative of two same-kind offers
            prev = next(o for o in out if deal_kind(o["text"]) == k)
            if len(t) > len(prev["text"]) and len(t) <= 140:
                prev.update(text=t, source=it["source"])
            continue
        kinds.add(k); out.append({"text": t, "source": it["source"]})
    return out[:3]


GENERIC = {"crossfit", "fitness", "training", "gym", "club", "athletic", "athletics", "performance", "strength", "conditioning",
           "elite", "center", "studio", "health", "the", "and", "llc", "inc", "north", "south", "east", "west", "carolina", "hyrox",
           "orangetheory", "otf", "f45", "isi", "ymca", "station", "rec", "lab", "house", "powerlifting", "functional", "ideal"}
CHAIN_DOMAINS = re.compile(r"(orangetheory\.com|f45training\.com|isielitetraining\.com|d1training\.com|goldsgym\.com|ymca|hustlehousefitness\.com|sweat440\.com|athleticrepublic\.com)", re.I)


def tokens(name, city):
    words = re.findall(r"[a-z0-9]+", name.lower())
    city_words = set(re.findall(r"[a-z]+", (city or "").lower()))
    return [w for w in words if len(w) >= 3 and w not in GENERIC and w not in city_words]


def matches(name, city, handle_or_domain):
    if not handle_or_domain:
        return False
    h = re.sub(r"[^a-z0-9]", "", handle_or_domain.lower())
    toks = tokens(name, city)
    if toks:
        return any(t in h for t in toks)
    squashed = re.sub(r"[^a-z0-9]", "", name.lower())
    return squashed[:8] in h


out = []
for g in base:
    gid = g["hyroxEntityId"]
    d = details.get(gid, {}).get("detail", {}) or {}
    page = details.get(gid, {}).get("pageUrl") or f"https://hyrox-training-finder.hyrox.com/gym/{gid}"
    addr = d.get("address") or g["address"]
    co = (addr.get("geoCoordinates") or {})
    lat, lng = co.get("lat", g["geoCoordinates"]["lat"]), co.get("lon", g["geoCoordinates"]["lon"])
    county = county_of(lng, lat)
    if not county:
        continue  # outside North Carolina (e.g. SC suburbs of Charlotte)
    e = dict(enr.get(gid, {}))
    nm, ct = g["gymName"], addr.get("city", "")
    site_host = re.sub(r"^www\.", "", re.sub(r"^https?://", "", e.get("website") or "").split("/")[0])
    if e.get("website") and not (CHAIN_DOMAINS.search(site_host) or matches(nm, ct, site_host)):
        # Search result doesn't look like this gym's own site: drop it and everything scraped from it.
        for k in ("website", "facebook", "tiktok", "prices", "deals", "phone"):
            e.pop(k, None)
    if e.get("instagram") and not matches(nm, ct, e["instagram"]) and not CHAIN_DOMAINS.search(site_host or "-"):
        e.pop("instagram")
    # Official links the gym gave HYROX win over anything found by search.
    sm = d.get("socialMedia") or {}
    off_site = sm.get("website")
    if off_site and not off_site.startswith("http"):
        off_site = "https://" + off_site
    hostof = lambda u: re.sub(r"^www\.", "", re.sub(r"^https?://", "", u or "").split("/")[0].lower())
    official = {}
    if off_site:
        official["website"] = True
        if hostof(e.get("website")) != hostof(off_site):
            for k in ("prices", "deals", "facebook", "tiktok"):
                e.pop(k, None)
        e["website"] = off_site
        eo = enr_off.get(gid)
        if eo:
            for k in ("prices", "deals", "tiktok", "facebook", "phone"):
                if eo.get(k):
                    e[k] = eo[k]
    for k in ("instagram", "facebook", "youtube"):
        v = (sm.get(k) or "").strip()
        if v:
            v = re.sub(r"^https?://(www\.)?(instagram|facebook|youtube)\.com/", "", v).strip("/@ ").split("/")[0].split("?")[0]
            if v:
                e[k] = v
                official[k] = True
    contact = addr.get("contactDetails") or g["address"].get("contactDetails") or {}
    out.append({
        "id": gid, "name": g["gymName"].strip(), "type": gym_type(g["gymName"]),
        "street": addr.get("street", ""), "city": fix_city(addr.get("city", "")),  "zip": addr.get("postalCode", ""), "county": county,
        "lat": lat, "lng": lng,
        "phone": phone(contact.get("phone")) or phone(e.get("phone")), "email": contact.get("email"),
        "website": e.get("website"), "instagram": e.get("instagram"), "facebook": e.get("facebook"), "tiktok": e.get("tiktok"),
        "prices": clean_prices(e.get("prices", [])), "deals": clean_deals(e.get("deals", []), clean_prices(e.get("prices", []))),
        "youtube": e.get("youtube"), "official": official, "htcx": bool(g.get("htcx")),
        "specialities": [k for k, v in (d.get("specialities") or {}).items() if v],
        "hours": d.get("openingHours") or None, "amenities": d.get("amenities") or {},
        "description": (d.get("gymDescription") or "").strip()[:900], "finderUrl": page,
    })

asof = datetime.date.today().strftime("%-d %b %Y")
OUT = sys.argv[1] if len(sys.argv) > 1 else "site/data"
os.makedirs(OUT, exist_ok=True)
json.dump({"asOf": asof, "gyms": sorted(out, key=lambda x: x["name"])}, open(os.path.join(OUT, "gyms.json"), "w"), separators=(",", ":"))
json.dump(geo, open(os.path.join(OUT, "nc_counties.geojson"), "w"), separators=(",", ":"))
from collections import Counter
print("gyms", len(out), "| counties", len({g["county"] for g in out}))
print(Counter(g["type"] for g in out).most_common())
for k in ("website", "instagram", "phone", "hours"):
    print(k, sum(1 for g in out if g[k]))
print("prices", sum(1 for g in out if g["prices"]), "deals", sum(1 for g in out if g["deals"]))
