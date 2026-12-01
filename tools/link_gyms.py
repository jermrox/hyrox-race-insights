"""Find the useful pages on each club's own website: booking, class schedule, HYROX classes,
free trial / intro offer, contact, plus the site's own one-line description.

    python tools/link_gyms.py site/data/gyms.json

Fetches each club's home page through the Bright Data Web Unlocker (BRIGHTDATA_API_KEY,
BRIGHTDATA_ZONE) and writes the results back into gyms.json as `links` and `siteBlurb`.
Only links that point at the club's own site or a known booking platform are kept.
"""
import html, json, os, re, sys, time, urllib.parse, concurrent.futures as cf
from urllib.request import Request, urlopen

API = "https://api.brightdata.com/request"
BOOKING_HOSTS = re.compile(r"(mindbodyonline|clients\.mindbody|wodify|pushpress|zenplanner|marianatek|glofox|wellnessliving|arketa|gymdesk|sugarwod|triib|wodboard|teamup|momence|bsport|exercise\.com|trainerize|clubready|abcfitness|orangetheory\.com/.+/book|f45training\.com/.+/(timetable|schedule)|calendly|acuityscheduling|vagaro)", re.I)
BAD_PATH = re.compile(r"(pause|cancel|freeze|login|log-in|signin|account|cart|checkout|privacy|terms|waiver|careers|jobs|blog/|franchis|wp-content|\.(jpe?g|png|pdf|svg)$)", re.I)
KINDS = [
    ("hyrox", re.compile(r"hyrox", re.I)),
    ("trial", re.compile(r"(free[- ]?(class|trial|week|session|workout)|first[- ]?(class|workout)[- ]?free|try[- ]?(us|a[- ]class|it)|intro(ductory)?[- ]?(offer|class|session|special)?|get[- ]?started|new[- ]?member|drop[- ]?in|claim[- ]?(your|offer))", re.I)),
    ("schedule", re.compile(r"(schedule|timetable|class[- ]?times|calendar)", re.I)),
    ("book", re.compile(r"(book|reserve|sign[- ]?up|register|join[- ]?(now|today|us)?\b|memberships?|pricing|rates)", re.I)),
    ("contact", re.compile(r"(contact|visit[- ]?us|location|find[- ]?us)", re.I)),
]


def unlock(url, tries=3):
    body = json.dumps({"zone": os.environ.get("BRIGHTDATA_ZONE", "cli_unlocker"), "url": url, "format": "raw"}).encode()
    headers = {"Content-Type": "application/json"}
    if os.environ.get("BRIGHTDATA_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["BRIGHTDATA_API_KEY"]
    for i in range(tries):
        try:
            with urlopen(Request(API, body, headers), timeout=90) as r:
                text = r.read().decode("utf-8", "replace")
                if len(text) >= 500:
                    return text
        except Exception:
            pass
        time.sleep(1.5 + i * 2)
    return ""


def host(u):
    return urllib.parse.urlparse(u).netloc.lower().removeprefix("www.")


def blurb(page):
    for rx in (r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']{30,400})', r'<meta[^>]+content=["\']([^"\']{30,400})["\'][^>]+name=["\']description',
               r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']{30,400})'):
        m = re.search(rx, page, re.I)
        if m:
            t = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()
            if not re.search(r"(lorem ipsum|wix\.com|squarespace|just another wordpress|coming soon)", t, re.I):
                return t
    return None


def links_of(base, page):
    own = host(base)
    by_path, by_text = {}, {}
    for m in re.finditer(r'<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', page, re.I | re.S):
        href, text = m.group(1).strip(), re.sub(r"<[^>]+>", " ", m.group(2))
        text = re.sub(r"\s+", " ", html.unescape(text)).strip()[:60]
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        url = urllib.parse.urljoin(base, href).split("#")[0]
        if not url.startswith("http"):
            continue
        h = host(url)
        ext_booking = bool(BOOKING_HOSTS.search(url))
        if h != own and not h.endswith("." + own) and not ext_booking:
            continue
        path = urllib.parse.unquote(urllib.parse.urlparse(url).path.rstrip("/"))
        if (h == own and not path) or BAD_PATH.search(path) or re.fullmatch(r"/[a-z]{2}(-[a-z]{2})?", path, re.I):
            continue
        if ext_booking:
            by_path.setdefault("book", url)
            continue
        for kind, rx in KINDS:
            if rx.search(path.rsplit("/", 1)[-1] or path):
                by_path.setdefault(kind, url); break
        else:
            for kind, rx in KINDS:
                if len(text) < 40 and rx.search(text):
                    by_text.setdefault(kind, url); break
    found = {**by_text, **by_path}
    seen = {}
    for k in [k for k, _ in KINDS]:
        if k in found and found[k] in seen.values():
            del found[k]
        elif k in found:
            seen[k] = found[k]
    return found


def tidy(links):
    """Drop links that fail the same checks used when scraping (lets old data be re-cleaned)."""
    out = {}
    for k, u in (links or {}).items():
        path = urllib.parse.urlparse(u).path.rstrip("/")
        if BAD_PATH.search(path) or re.fullmatch(r"/[a-z]{2}(-[a-z]{2})?", path, re.I):
            continue
        out[k] = u
    return out


def one(g):
    if not g.get("website"):
        return g["id"], None
    page = unlock(g["website"])
    if not page:
        return g["id"], None
    return g["id"], {"links": links_of(g["website"], page), "siteBlurb": blurb(page)}


def main(path):
    data = json.load(open(path, encoding="utf-8"))
    gyms = data["gyms"]
    if len(sys.argv) > 2:
        gyms = [g for g in gyms if sys.argv[2].lower() in g["name"].lower()]
    with cf.ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(one, gyms))
    hits = 0
    for g in data["gyms"]:
        r = res.get(g["id"])
        if r:
            g["links"] = r["links"]
            g["siteBlurb"] = r["siteBlurb"]
            hits += bool(r["links"])
    if len(sys.argv) > 2:
        print(json.dumps({g["name"]: res.get(g["id"]) for g in gyms}, indent=1))
        return
    json.dump(data, open(path, "w", encoding="utf-8"), separators=(",", ":"))
    print(f"links found for {hits} of {sum(1 for g in data['gyms'] if g.get('website'))} club websites")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/data/gyms.json")
