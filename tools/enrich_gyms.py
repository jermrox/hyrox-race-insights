"""Enrich NC HYROX clubs via the Bright Data Web Unlocker API: website, Instagram, phone, prices, packages, deals.

    BRIGHTDATA_API_KEY=... BRIGHTDATA_ZONE=web_unlocker1 python enrich_gyms.py nc_list.json enriched.json
"""
import json, os, re, sys, time, urllib.parse, concurrent.futures as cf
from urllib.request import Request, urlopen

API = "https://api.brightdata.com/request"
SKIP = re.compile(r"(brightdata|bright\.com|luminati|wellnessliving|glofox|marianatek|mindbodyonline|linktr\.ee|wellhub|gympass|classpass|zenplanner|pushpress|wodify|fitreserve|sweatpals|peerspace|mapcarta|cylex|google|gstatic|ggpht|gvt1|doubleclick|youtube|yelp\.|mindbody|facebook\.|instagram\.|tiktok|waze|mapquest|tripadvisor|yellowpages|classpass|hyrox|linkedin|twitter\.|x\.com|apple\.com|bing\.|wikipedia|indeed|glassdoor|nextdoor|groupon|bbb\.org|chamberofcommerce|uptowncharlotte|charlottesgotalot|reddit|patch\.com|zoominfo|foursquare|manta\.com|birdeye|schema\.org|w3\.org)", re.I)
PRICE_PAGE = re.compile(r"(pric|membership|rates|join|plans|packages|offer|intro|special|get-started|trial|first|new-?member|deal|promo)", re.I)
MONEY = re.compile(r"\$\s?\d{1,4}(?:[.,]\d{2})?")
DEAL = re.compile(r"(free (?:class|week|trial|session|intro|first)|first (?:class|week|session) free|intro(?:ductory)? (?:offer|special|class|price|pack)|\d+% off|\bpromo(?:tion)?s?\b|special offer|trial|no (?:sign[- ]?up|enrollment|joining) fee|founding member|limited time|new member special|drop[- ]?in)", re.I)


def unlock(url, fmt="markdown", tries=4):
    body = json.dumps({"zone": os.environ.get("BRIGHTDATA_ZONE", "cli_unlocker"), "url": url, "format": "raw", "data_format": fmt}).encode()
    headers = {"Content-Type": "application/json"}
    if os.environ.get("BRIGHTDATA_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["BRIGHTDATA_API_KEY"]
    for i in range(tries):
        try:
            with urlopen(Request(API, body, headers), timeout=90) as r:
                text = r.read().decode("utf-8", "replace")
                if len(text) >= 200:
                    return text
        except Exception:
            pass
        time.sleep(1.5 + i * 2)
    return ""


def google(q):
    md = unlock("https://www.google.com/search?" + urllib.parse.urlencode({"q": q, "hl": "en", "gl": "us", "num": "10"}))
    return [u.rstrip(".,") for u in re.findall(r"https?://[^\s)\"'\]]+", md)]


def root(u):
    p = urllib.parse.urlparse(u)
    return f"{p.scheme}://{p.netloc}"


def clean_line(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[*_#>`|]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def snippets(md, rx, limit, maxlen=160):
    out, seen = [], set()
    for line in md.splitlines():
        t = clean_line(line)
        if not t or len(t) > 400 or not rx.search(t):
            continue
        t = t[:maxlen]
        key = t.lower()[:60]
        if key in seen:
            continue
        seen.add(key)
        out.append(t)
        if len(out) >= limit:
            break
    return out


def enrich(g):
    name, city = g["gymName"], g["address"].get("city", "")
    res = {"id": g["hyroxEntityId"]}
    urls = [] if g.get("officialSite") else google(f"{name} {city} NC gym")
    site = g.get("officialSite") or next((u for u in urls if not SKIP.search(urllib.parse.urlparse(u).netloc) and "." in urllib.parse.urlparse(u).netloc
                 and not re.search(r"\.(png|jpe?g|gif|webp|svg|css|js)(\?|$)", urllib.parse.urlparse(u).path, re.I)), None)
    if site:
        home = root(site)
        res["website"] = site if len(site) < 120 else home
        md = unlock(site)
        if len(md) < 300 and site != home:
            md = unlock(home)
        links = re.findall(r"\]\((https?://[^)\s]+|/[^)\s]*)\)", md)
        links = [urllib.parse.urljoin(home, l) for l in links]
        same = [l for l in links if urllib.parse.urlparse(l).netloc == urllib.parse.urlparse(home).netloc]
        city_slug = city.lower().replace(" ", "-")
        cands = [l for l in same if PRICE_PAGE.search(urllib.parse.urlparse(l).path)]
        cands += [l for l in same if city_slug and city_slug in urllib.parse.urlparse(l).path.lower()]
        for net, key in (("instagram.com/", "instagram"), ("facebook.com/", "facebook"), ("tiktok.com/@", "tiktok")):
            hit = next((l for l in links if net in l and not re.search(r"/(p|reel|share|sharer|explore|intent)/", l)), None)
            if hit:
                h = re.sub(r"[?#].*$", "", hit).rstrip("/").split("/")[-1].lstrip("@")
                if h and h.lower() not in ("hyrox", "hyroxnorthamerica", "squarespace", "wix"):
                    res[key] = h
        tel = re.search(r"tel:\+?1?[-. ]?\(?(\d{3})\)?[-. ]?(\d{3})[-. ]?(\d{4})", md)
        if tel:
            res["phone"] = "".join(tel.groups())
        pages = [(site, md)]
        for l in list(dict.fromkeys(cands))[:3]:
            pages.append((l, unlock(l)))
        prices, deals = [], []
        for url, text in pages:
            for s in snippets(text, MONEY, 6):
                if len(prices) < 6:
                    prices.append({"text": s, "source": url})
            for s in snippets(text, DEAL, 4):
                if len(deals) < 4 and not any(s[:50] == d["text"][:50] for d in deals):
                    deals.append({"text": s, "source": url})
        res["prices"], res["deals"] = prices, deals
        res["pricingPages"] = [u for u, _ in pages[1:]]
    if "instagram" not in res:
        ig_urls = [u for u in urls if "instagram.com/" in u] or [u for u in google(f"{name} {city} instagram") if "instagram.com/" in u]
        for u in ig_urls:
            m = re.match(r"https?://(?:www\.)?instagram\.com/([A-Za-z0-9_.]+)/?", u)
            if m and m.group(1).lower() not in ("p", "reel", "explore", "accounts", "stories", "popular", "hyroxnorthamerica", "hyrox"):
                res["instagram"] = m.group(1)
                break
    return res


if __name__ == "__main__":
    gyms = json.load(open(sys.argv[1]))
    out = {}
    if os.path.exists(sys.argv[2]):
        out = json.load(open(sys.argv[2]))
    todo = [g for g in gyms if g["hyroxEntityId"] not in out]
    with cf.ThreadPoolExecutor(6) as ex:
        futs = [ex.submit(enrich, g) for g in todo]
        for i, f in enumerate(cf.as_completed(futs), 1):
            try:
                r = f.result()
            except Exception as err:
                print("error", err, flush=True); continue
            out[r["id"]] = r
            json.dump(out, open(sys.argv[2], "w"))
            if i % 5 == 0:
                print("enriched", len(out), "of", len(gyms), flush=True)
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    print("done", len(out))
