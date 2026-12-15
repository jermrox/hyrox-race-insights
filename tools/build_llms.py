"""Files for AI search and answer engines (the llms.txt convention, https://llmstxt.org).

    /llms.txt       what the site is, and its key pages
    /llms-full.txt  every club as plain Markdown: address, type, links, intro offers and verified prices
Also adds explicit rules to robots.txt for AI crawlers so answer engines can cite the club pages.
"""
import json, os
from build_clubs import slug

AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
           "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot"]


def build(site_dir, domain="hyroxnc.com"):
    data = json.load(open(os.path.join(site_dir, "data", "gyms.json"), encoding="utf-8"))
    gyms, asof = sorted(data["gyms"], key=lambda g: (g["city"], g["name"])), data["asOf"]
    u = lambda p: f"https://{domain}/{p}"
    cities = sorted({g["city"] for g in gyms})
    head = f"""# HYROX NC

> The independent index of every official HYROX Training Club in North Carolina: {len(gyms)} clubs in {len(cities)} cities, with addresses, club types, opening hours, intro offers, free trials, HYROX class pages and membership prices checked against each club's own website. Updated {asof}.

HYROX NC is an independent community guide and is not affiliated with HYROX. Club locations come from the public HYROX Training Club finder; prices are shown only after a person has checked them on the club's own pricing page, with the date checked.
"""
    short = head + f"""
## Key pages

- [Map and search]({u("")}): every club on a map, filterable by city, offer, free trial and price
- [All clubs]({u("clubs/")}): A to Z directory grouped by city
- [NC HYROX index]({u("insights/")}): clubs by city and county, clubs per 100,000 residents, what clubs publish
- [HYROX results]({u("results/")}): every HYROX result since 2018, searchable by athlete, with a page per race (winners, top 10, full results)
- [Fastest and slowest HYROX courses]({u("race/courses/")}): every race compared by median Open finish against its season, men and women
- [Open HYROX resources]({u("resources/")}): open-source HYROX repos, results datasets and research, with licenses
- [Free trials]({u("free-trials/")}): clubs with a free class or drop-in
- [Compare clubs]({u("compare/")}): side by side prices, offers and hours
- [Race time calculator]({u("calculator/")}): finish time benchmarks from open HYROX results
- [Upcoming races]({u("race/")}): HYROX races within reach of North Carolina
- [Blog]({u("blog/")})

## Cities

""" + "\n".join(f"- [{c}]({u(f'cities/{slug(c)}/')})" for c in cities) + f"""

## Full data

- [Every club in Markdown]({u("llms-full.txt")})
- [Club data as JSON]({u("data/gyms.json")})
"""
    rows = []
    for g in gyms:
        L = g.get("links") or {}
        lines = [f"## {g['name']}", "",
                 f"- City: {g['city']}, {g['county']} County, NC",
                 f"- Address: {', '.join(x for x in [g.get('street'), g['city'], 'NC', g.get('zip')] if x)}",
                 f"- Type: {g['type']}",
                 f"- Page: {u(f'clubs/{slug(g['name'])}/')}"]
        for label, val in [("Website", g.get("website")), ("HYROX classes", L.get("hyrox")), ("Free trial", L.get("trial")),
                           ("Book or join", g.get("bookingUrl") or L.get("book")), ("Phone", g.get("phone")), ("Instagram", g.get("instagram"))]:
            if val:
                lines.append(f"- {label}: {val}")
        if g.get("deals"):
            lines.append("- Intro offer: " + "; ".join(d["text"] for d in g["deals"][:2]))
        if g.get("plansStatus") == "verified" and g.get("plans"):
            lines.append(f"- Membership prices (checked {g['plansChecked']} on {g['plansSource']}):")
            lines += [f"  - {p['name']}: {p['label']}" for p in g["plans"]]
        elif g.get("plansStatus") == "chain":
            lines.append("- Membership prices: set by each studio; ask this location")
        else:
            lines.append("- Membership prices: not published or not yet checked; ask the club")
        if g.get("hours"):
            lines.append("- Hours: " + "; ".join(f"{d.title()} {', '.join(s)}" for d, s in g["hours"].items() if s))
        rows.append("\n".join(lines))
    full = head + "\n" + "\n\n".join(rows) + "\n"
    open(os.path.join(site_dir, "llms.txt"), "w", encoding="utf-8").write(short)
    open(os.path.join(site_dir, "llms-full.txt"), "w", encoding="utf-8").write(full)
    rp = os.path.join(site_dir, "robots.txt")
    robots = open(rp).read() if os.path.exists(rp) else f"User-agent: *\nAllow: /\nSitemap: https://{domain}/sitemap.xml\n"
    if "GPTBot" not in robots:
        robots += "\n# AI search and answer engines may read and cite the club pages\n" + "".join(
            f"User-agent: {b}\nAllow: /\nDisallow: /account/\nDisallow: /owners/\n\n" for b in AI_BOTS)
        open(rp, "w").write(robots)
    return len(gyms)
