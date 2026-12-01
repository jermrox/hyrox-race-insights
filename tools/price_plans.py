"""Structured, source-checked pricing plans for each club.

    python tools/price_plans.py site/data/gyms.json            # all clubs
    python tools/price_plans.py site/data/gyms.json "crossfit rdu"   # one club, prints results

For each independent club website it fetches the club's own pricing pages through the Bright Data
Web Unlocker (BRIGHTDATA_API_KEY / BRIGHTDATA_ZONE), extracts plans as {name, price, period}, and
keeps a plan only if its exact price text appears on that page. Chain studios (one website shared by
several clubs: Orangetheory, F45, ISI, D1, Gold's) publish national marketing prices, so they are
marked "set by the studio" instead of showing numbers that may be wrong for a location.

Writes gyms.json fields:
  work/price_candidates.json   {club id: {plans: [{name, price, period, note, source, line}], ...}}
  gyms.json plansStatus        "unreviewed" (candidates found) | "chain" | "none-published" | "no-website" | "unreachable"
Candidates are only proposals: a person or the agent reviews them into content/pricing/verified.json.
"""
import datetime as dt, json, os, re, sys, time, urllib.parse, concurrent.futures as cf
from urllib.request import Request, urlopen

API = "https://api.brightdata.com/request"
PROBES = ["/pricing", "/membership", "/memberships", "/rates", "/join", "/pricing-plans", "/membership-options", "/prices"]
PRICE = re.compile(r"\$\s?(\d{1,4}(?:,\d{3})?(?:\.\d{2})?)(?!\d)")
PERIODS = [
    ("month", re.compile(r"(/\s?mo(nth)?\b|per\s+month|a\s+month|monthly|/month|every month|mo\.)", re.I)),
    ("year", re.compile(r"(/\s?y(ea)?r\b|per\s+year|annual(ly)?|yearly|a year)", re.I)),
    ("week", re.compile(r"(/\s?w(ee)?k\b|per\s+week|weekly|a week)", re.I)),
    ("class pack", re.compile(r"(\d+\s*[- ]?(class|session|visit|punch)(es|s)?\s*(pack|card|punch)?|class pack|punch card)", re.I)),
    ("drop-in", re.compile(r"(drop[- ]?in|single class|one class|per class|day pass|per visit|per session)", re.I)),
]
JUNK = re.compile(r"(personal training|private (session|training)|1[- ]?on[- ]?1|one[- ]on[- ]one|for \d+ minutes|\bages?\b|semi[- ]private|coaching call|meal|macro|shirt|tee\b|hoodie|apparel|merch|shipping|gift card|\bshop\b|cart|tax|save \$|\$\d+\s*off|% off|discount|refer|referral|\bfee\b.*waived|value of|worth \$|raised|donat|cancel|late fee|no[- ]show|enrollment fee|sign[- ]?up fee|initiation|deposit|copay|insurance|hsa|fsa|reimburs|nutrition|massage|physical therapy|\bPT\b session|wellness|camp|kids|youth|teen|birthday|rental|room)", re.I)
NAMEWORDS = re.compile(r"(unlimited|membership|member|month|class|pack|drop|session|plan|hyrox|open gym|founding|annual|student|military|couple|family|intro|trial|tier|basic|premium|elite|access|\d+\s*x|times? (a|per) week)", re.I)


CACHE = os.environ.get("PRICE_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work", "pages"))


def unlock(url, tries=2):
    """Fetch a page as markdown, re-using a copy fetched in the last 3 days (work/pages)."""
    import hashlib
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".md")
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < 3 * 86400:
        return open(f, encoding="utf-8").read()
    t = _fetch(url, tries)
    open(f, "w", encoding="utf-8").write(t)
    return t


def cached(url):
    import hashlib
    f = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".md")
    return open(f, encoding="utf-8").read() if os.path.exists(f) else ""


def _fetch(url, tries=2):
    payload = {"zone": os.environ.get("BRIGHTDATA_ZONE", "cli_unlocker"), "url": url, "format": "raw", "data_format": "markdown"}
    headers = {"Content-Type": "application/json"}
    if os.environ.get("BRIGHTDATA_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["BRIGHTDATA_API_KEY"]
    for i in range(tries):
        try:
            with urlopen(Request(API, json.dumps(payload).encode(), headers), timeout=90) as r:
                t = r.read().decode("utf-8", "replace")
                if len(t) >= 300 and not re.search(r"(page not found|404 error|can.t be found|doesn.t exist)", t[:3000], re.I):
                    return t
                return ""
        except Exception:
            time.sleep(1.5 + 2 * i)
    return ""


def clean(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[*_#>`|\\]+", " ", s)
    return re.sub(r"\s+", " ", s).strip(" -–—:·•")


def period_of(text):
    for name, rx in PERIODS:
        if rx.search(text):
            return name
    return None


def extract(md, source):
    """Plans whose price, name and billing period can all be read from the same line,
    or the name from the line directly above it. Headings further away are not trusted."""
    plans = []
    lines = [clean(l) for l in md.splitlines()]
    lines = [l for l in lines if l]
    for i, line in enumerate(lines):
        if not PRICE.search(line) or len(line) > 220:
            continue
        prev = lines[i - 1] if i else ""
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        for m in PRICE.finditer(line):
            val = float(m.group(1).replace(",", ""))
            if not 5 <= val <= 3000:
                continue
            before = line[: m.start()]
            after = clean(line[m.end():])
            note = "from" if re.search(r"(starting at|starts at|from|as low as)\s*$", before, re.I) else ""
            before = clean(re.sub(r"(starting at|starts at|from|as low as|only|just|for|is|are|:|-)\s*$", "", before, flags=re.I))
            per = period_of(after[:30]) or period_of(before[-40:]) or (period_of(nxt[:30]) if not PRICE.search(nxt) else None)
            m_for = re.match(r"^(?:/\s?\w+\s*)?(?:per \w+\s*)?for (.{3,50}?)(?:[.,;(]|$)", after, re.I)
            if 3 <= len(before) <= 70 and re.search(r"[A-Za-z]{3}", before):
                name = before
            elif m_for and NAMEWORDS.search(m_for.group(1)):
                name = clean(m_for.group(1))
            elif 3 <= len(prev) <= 60 and not PRICE.search(prev) and re.search(r"[A-Za-z]{3}", prev) and not re.search(r"[.!?]$", prev):
                name = prev
            else:
                continue
            if JUNK.search(name) or JUNK.search(line) or JUNK.search(prev if name == prev else ""):
                continue
            if re.match(r"^(starting|from|only|just|save|get|pay|price|cost|total)\b", name, re.I):
                continue
            if not (per or NAMEWORDS.search(name)):
                continue
            plans.append({"name": name[:70], "price": val, "period": per or "", "note": note, "source": source, "line": line[:180]})
    return plans


def dedupe(plans):
    seen, out = set(), []
    for p in plans:
        k = (re.sub(r"\W+", "", p["name"].lower())[:40], p["price"], p["period"])
        if k in seen:
            continue
        seen.add(k)
        out.append(p)
    # A page that lists 25+ prices is usually a schedule, shop or menu, not a membership table.
    return out[:24]


PRICE_LINK = re.compile(r"(pric|rate|member|join|plan|package|offer|intro|trial|drop[- ]?in|get[- ]?started|start[- ]?here|class[- ]?pass|punch|pass(es)?\b|hyrox|new[- ]?client|new[- ]?member|special|promo|first[- ]?class|free[- ]?class|pay)", re.I)
SKIP_LINK = re.compile(r"(blog/|/tag/|/category/|/author/|privacy|terms|waiver|careers|login|account|cart|checkout|\.(jpe?g|png|pdf|svg|webp)$)", re.I)


def discover(g, limit=10):
    """Same-site pages that look like pricing pages: from the homepage's links and the sitemap."""
    root = re.match(r"https?://[^/]+", g["website"]).group(0)
    host = urllib.parse.urlparse(root).netloc.lower().removeprefix("www.")
    found = []
    home = unlock(g["website"])
    for text, href in re.findall(r"\[([^\]]{0,80})\]\((https?://[^)\s]+|/[^)\s]*)", home):
        u = urllib.parse.urljoin(root + "/", href).split("#")[0]
        if urllib.parse.urlparse(u).netloc.lower().removeprefix("www.") != host or SKIP_LINK.search(u):
            continue
        if PRICE_LINK.search(text) or PRICE_LINK.search(urllib.parse.urlparse(u).path):
            found.append(u)
    sm = unlock(root + "/sitemap.xml")
    for u in re.findall(r"https?://[^\s<>()\[\]\"']+", sm):
        u = u.rstrip(".,")
        if urllib.parse.urlparse(u).netloc.lower().removeprefix("www.") == host and not SKIP_LINK.search(u) and PRICE_LINK.search(urllib.parse.urlparse(u).path) and not u.endswith(".xml"):
            found.append(u)
    out, seen = [], set()
    for u in found:
        k = u.rstrip("/").lower()
        if k not in seen and k != root.lower():
            seen.add(k)
            out.append(u)
    return out[:limit]


def candidates(g):
    root = re.match(r"https?://[^/]+", g["website"]).group(0)
    urls = [p["source"] for p in g.get("prices", []) if p.get("source", "").startswith("http")]
    urls += [g["plansSource"]] if g.get("plansSource") else []
    L = g.get("links") or {}
    for k in ("book", "trial", "hyrox"):
        if L.get(k) and re.match(r"https?://", L[k]):
            urls.append(L[k])
    urls += discover(g)
    urls += [g["website"]] + [root + p for p in PROBES]
    seen, out = set(), []
    for u in urls:
        k = u.rstrip("/").lower()
        if k not in seen:
            seen.add(k)
            out.append(u)
    return out[:18]


def one(g, chain_hosts):
    today = dt.date.today().isoformat()
    if not g.get("website"):
        return g["id"], {"plans": [], "plansStatus": "no-website", "plansChecked": today}
    host = urllib.parse.urlparse(g["website"]).netloc.lower().removeprefix("www.")
    if host in chain_hosts:
        return g["id"], {"plans": [], "plansStatus": "chain", "plansChecked": today}
    plans, reached = [], False
    for u in candidates(g):
        md = unlock(u)
        if not md:
            continue
        reached = True
        got = extract(md, u)
        if got:
            plans += got
    plans = dedupe(plans)
    status = "verified" if plans else ("none-published" if reached else "unreachable")
    return g["id"], {"plans": plans, "plansStatus": status, "plansChecked": today}


def main(path, only=None):
    data = json.load(open(path, encoding="utf-8"))
    gyms = data["gyms"]
    hosts = {}
    for g in gyms:
        if g.get("website"):
            hosts.setdefault(urllib.parse.urlparse(g["website"]).netloc.lower().removeprefix("www."), set()).add(g["id"])
    chain_hosts = {h for h, ids in hosts.items() if len(ids) > 1}
    todo = [g for g in gyms if not only or only.lower() in g["name"].lower()]
    with cf.ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(lambda g: one(g, chain_hosts), todo))
    if only:
        for g in todo:
            print(json.dumps({g["name"]: res[g["id"]]}, indent=1))
        return
    # Candidates go to a work file for review; the public data only gets each club's status.
    cand_path = os.path.join(CACHE, "..", "price_candidates.json")
    json.dump({gid: {"club": next(g["name"] for g in gyms if g["id"] == gid), **r} for gid, r in res.items()}, open(cand_path, "w", encoding="utf-8"), indent=1)
    for g in gyms:
        if g["id"] in res:
            g["plansStatus"] = "unreviewed" if res[g["id"]]["plansStatus"] == "verified" else res[g["id"]]["plansStatus"]
    json.dump(data, open(path, "w", encoding="utf-8"), separators=(",", ":"))
    from collections import Counter
    print(Counter(r["plansStatus"] for r in res.values()), sum(len(r["plans"]) for r in res.values()), "plans")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/data/gyms.json", sys.argv[2] if len(sys.argv) > 2 else None)
