"""Crawl HYROX news for the HYROX RDU blog.

    python tools/crawl_news.py site/data

Writes site/data/news.json with:
  races      upcoming HYROX races in North America from content/races.json (kept by hand from
             the official event pages, because hyrox.com's terms forbid scraping), with the
             distance from Raleigh. Set HYROX_CALENDAR_SCRAPE=1 only if you have permission.
  clubPosts  recent posts and pages about HYROX on North Carolina clubs' own websites
             (WordPress / Squarespace feeds, plus HYROX pages listed in their sitemaps)
  changes    what changed in our own club data since the last crawl (new clubs, new deals)

Everything is fetched through the Bright Data Web Unlocker (BRIGHTDATA_API_KEY, BRIGHTDATA_ZONE).
We keep headlines, dates, a short excerpt and the link back to the source, never full articles.
"""
import datetime as dt, html, json, math, os, re, sys, time, urllib.parse, concurrent.futures as cf
from urllib.request import Request, urlopen
from email.utils import parsedate_to_datetime

API = "https://api.brightdata.com/request"
RALEIGH = (35.7796, -78.6382)
# North American HYROX host cities (lat, lng)
CITIES = {
    "Nashville": (36.16, -86.78), "Atlanta": (33.75, -84.39), "Charlotte": (35.23, -80.84), "Raleigh": (35.78, -78.64),
    "Washington": (38.91, -77.04), "DC": (38.91, -77.04), "Richmond": (37.54, -77.44), "Miami": (25.76, -80.19),
    "Orlando": (28.54, -81.38), "Tampa": (27.95, -82.46), "Fort Lauderdale": (26.12, -80.14), "New York": (40.71, -74.0),
    "Boston": (42.36, -71.06), "Philadelphia": (39.95, -75.17), "Baltimore": (39.29, -76.61), "Chicago": (41.88, -87.63),
    "Minneapolis": (44.98, -93.27), "Dallas": (32.78, -96.8), "Houston": (29.76, -95.37), "Austin": (30.27, -97.74),
    "Phoenix": (33.45, -112.07), "Las Vegas": (36.17, -115.14), "Anaheim": (33.84, -117.91), "Los Angeles": (34.05, -118.24),
    "San Diego": (32.72, -117.16), "San Francisco": (37.77, -122.42), "Portland": (45.52, -122.68), "Seattle": (47.61, -122.33),
    "Denver": (39.74, -104.99), "Salt Lake": (40.76, -111.89), "Columbus": (39.96, -83.0), "Indianapolis": (39.77, -86.16),
    "St. Louis": (38.63, -90.2), "Kansas City": (39.1, -94.58), "Detroit": (42.33, -83.05), "New Orleans": (29.95, -90.07),
    "Vancouver": (49.28, -123.12), "Toronto": (43.65, -79.38), "Ottawa": (45.42, -75.7), "Montreal": (45.5, -73.57),
    "Cancun": (21.16, -86.85), "Monterrey": (25.69, -100.32), "Guadalajara": (20.66, -103.35), "Mexico City": (19.43, -99.13),
}
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
KEEP = re.compile(r"hyrox|simulation|race[- ]?prep|fitness race|wall ?balls?|sled push|skierg", re.I)


def unlock(url, fmt=None, tries=3):
    payload = {"zone": os.environ.get("BRIGHTDATA_ZONE", "cli_unlocker"), "url": url, "format": "raw"}
    if fmt:
        payload["data_format"] = fmt
    headers = {"Content-Type": "application/json"}
    if os.environ.get("BRIGHTDATA_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["BRIGHTDATA_API_KEY"]
    for i in range(tries):
        try:
            with urlopen(Request(API, json.dumps(payload).encode(), headers), timeout=90) as r:
                t = r.read().decode("utf-8", "replace")
                if len(t) >= 300:
                    return t
        except Exception:
            pass
        time.sleep(1.5 + 2 * i)
    return ""


def miles(a, b):
    r = math.radians
    h = math.sin(r(b[0] - a[0]) / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(r(b[1] - a[1]) / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def parse_date(s):
    m = re.search(r"(\d{1,2})\\?\.\s*([A-Za-z]{3})[a-z]*\.?\s*(\d{4})", s)
    if not m:
        return None
    return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()


def band(d):
    return "drive" if d < 600 else "short flight" if d < 1100 else "flight"


def tidy_posts(posts, gyms):
    """Drop chain-brand pages (a website shared by several clubs), duplicate URLs, and give bare titles a club name."""
    hosts = {}
    for g in gyms:
        if g.get("website"):
            hosts.setdefault(urllib.parse.urlparse(g["website"]).netloc.lower().removeprefix("www."), set()).add(g["id"])
    seen, out = set(), []
    for p in posts:
        key = p["url"].lower().rstrip("/")
        if len(hosts.get(urllib.parse.urlparse(p["url"]).netloc.lower().removeprefix("www."), ())) > 1 or key in seen:
            continue
        seen.add(key)
        if p["title"].strip().upper() in ("HYROX", "HYROX TRAINING", "HYROX CLASS", "HYROX CLASSES"):
            p["title"] = f'{p["title"].strip()} at {p["club"]}'
        out.append(p)
    return out


def curated_races():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "content", "races.json")
    out = []
    for r in json.load(open(path, encoding="utf-8")).get("races", []):
        if r["city"] not in CITIES or (r.get("end") or r["start"]) < dt.date.today().isoformat():
            continue
        d = miles(RALEIGH, CITIES[r["city"]])
        out.append({**r, "end": r.get("end") or r["start"], "miles": round(d), "band": band(d)})
    return sorted(out, key=lambda r: r["start"])


def races():
    if os.environ.get("HYROX_CALENDAR_SCRAPE") != "1":
        return curated_races()
    md = unlock("https://hyrox.com/find-my-race/", "markdown")
    out = []
    for m in re.finditer(r"^## \[(.+?)\]\((https://hyrox\.com/event/[^)]+)\)\s*\n+([^\n]+)", md, re.M):
        name, url, when = m.group(1).replace("\\", ""), m.group(2), m.group(3).replace("\\", "")
        if "youngstars" in name.lower():
            continue
        city = next((c for c in CITIES if re.search(r"\b" + re.escape(c) + r"\b", name, re.I)), None)
        if not city:
            continue
        parts = re.split(r"\s*[–-]\s*(?=\d)", when)
        start, end = parse_date(parts[0]), parse_date(parts[-1])
        if not start:
            continue
        d = miles(RALEIGH, CITIES[city])
        out.append({"name": name, "city": city, "start": start, "end": end or start, "url": url, "miles": round(d),
                    "band": band(d)})
    seen, uniq = set(), []
    for r in sorted(out, key=lambda r: r["start"]):
        if r["url"] not in seen and r["start"] >= dt.date.today().isoformat():
            seen.add(r["url"]); uniq.append(r)
    return uniq


def text(s, n=220):
    s = re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(s or "")))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


def feed_items(xml, club):
    items = []
    for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
        g = lambda tag: (re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", it, re.S) or [None, ""])[1]
        title = text(re.sub(r"<!\[CDATA\[|\]\]>", "", g("title")), 140)
        link = re.sub(r"<!\[CDATA\[|\]\]>", "", g("link")).strip()
        desc = re.sub(r"<!\[CDATA\[|\]\]>", "", g("description"))
        try:
            date = parsedate_to_datetime(g("pubDate").strip()).date().isoformat()
        except Exception:
            date = None
        if title and link.startswith("http") and KEEP.search(title + " " + desc):
            items.append({"club": club["name"], "clubId": club["id"], "city": club["city"], "title": title, "url": link,
                          "date": date, "excerpt": text(desc, 200), "kind": "post"})
    return items


def sitemap_pages(xml, club, depth=0):
    out = []
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
    if "<sitemapindex" in xml and depth == 0:
        for sm in [u for u in locs if re.search(r"(page|post|sitemap)", u)][:4]:
            out += sitemap_pages(unlock(sm), club, 1)
        return out
    for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
        loc = (re.search(r"<loc>\s*([^<\s]+)", block) or [None, ""])[1]
        if not re.search(r"hyrox", urllib.parse.unquote(urllib.parse.urlparse(loc).path), re.I):
            continue
        last = (re.search(r"<lastmod>\s*([0-9-]{10})", block) or [None, None])[1]
        slug = urllib.parse.unquote(urllib.parse.urlparse(loc).path.rstrip("/").rsplit("/", 1)[-1])
        title = re.sub(r"[-_]+", " ", slug).strip().title().replace("Hyrox", "HYROX")
        out.append({"club": club["name"], "clubId": club["id"], "city": club["city"], "title": title, "url": loc, "date": last, "excerpt": "", "kind": "page"})
    return out


def club_news(club):
    root = re.match(r"https?://[^/]+", club["website"]).group(0)
    items = []
    for path in ("/feed/", "/blog?format=rss"):
        x = unlock(root + path)
        if "<item>" in x:
            items += feed_items(x, club)
            break
    items += sitemap_pages(unlock(root + "/sitemap.xml"), club)
    seen, out = set(), []
    for i in items:
        key = i["url"].rstrip("/")
        if key not in seen:
            seen.add(key); out.append(i)
    return out


def changes(gyms, prev):
    if not prev:
        return {"newClubs": [], "newDeals": []}
    old = {g["id"]: g for g in prev.get("snapshot", [])}
    new_clubs = [g["id"] for g in gyms if g["id"] not in old]
    new_deals = [g["id"] for g in gyms if g["deals"] and g["id"] in old and not old[g["id"]].get("deal")]
    return {"newClubs": new_clubs, "newDeals": new_deals}


def main(data_dir):
    gyms = json.load(open(os.path.join(data_dir, "gyms.json"), encoding="utf-8"))["gyms"]
    path = os.path.join(data_dir, "news.json")
    prev = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None
    with cf.ThreadPoolExecutor(8) as ex:
        posts = [p for ps in ex.map(club_news, [g for g in gyms if g.get("website")]) for p in ps]
    cutoff = (dt.date.today() - dt.timedelta(days=540)).isoformat()
    posts = [p for p in posts if not p["date"] or p["date"] >= cutoff]
    posts.sort(key=lambda p: p["date"] or "0000", reverse=True)
    posts = tidy_posts(posts, gyms)
    rc = races()
    if not rc and prev:
        rc = prev.get("races", [])          # keep the last good calendar if the page failed
    out = {"asOf": dt.date.today().isoformat(), "races": rc, "clubPosts": posts[:120], "changes": changes(gyms, prev),
           "snapshot": [{"id": g["id"], "deal": bool(g["deals"])} for g in gyms]}
    json.dump(out, open(path, "w", encoding="utf-8"), separators=(",", ":"))
    print(f"{len(rc)} North American races, {len(posts)} club posts/pages from {len({p['clubId'] for p in posts})} clubs")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/data")
