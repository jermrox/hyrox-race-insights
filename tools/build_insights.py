"""/insights/: the North Carolina HYROX club index as metrics.

Everything is computed from site/data/gyms.json at build time, so the page is complete static
HTML (good for search) and every number on it can be traced to the club data. Single-series bar
charts in one hue, ranked, with hover/focus tooltips and a sortable city table as the table view.
"""
import json, os, re
from build_clubs import CSS, FONTS, FOOTER, nav, slug, e, type_label

INS_CSS = """
.kpis2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
.kpi2 { padding: 20px 22px; border-radius: 18px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 4px; }
.kpi2 b { font-family: var(--font-display); font-weight: 400; font-size: 60px; line-height: 0.9; font-variant-numeric: tabular-nums; }
.kpi2 span { color: var(--muted); font-size: 14px; } .kpi2 small { color: var(--muted); font-size: 12px; }
.panels { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.panel2 { padding: 22px; border-radius: 20px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 14px; align-content: start; }
.panel2 h2 { font-size: 30px; } .panel2 .sub { color: var(--muted); font-size: 14px; margin: -8px 0 0; }
.bars { display: grid; gap: 2px; }
.brow { display: grid; grid-template-columns: 150px minmax(0, 1fr) 54px; gap: 12px; align-items: center; padding: 5px 6px; border-radius: 8px; color: inherit; text-decoration: none; outline-offset: 0; }
.brow:hover, .brow:focus-visible { background: var(--raised); }
.brow .l { font-size: 14px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.brow .t { height: 14px; background: transparent; }
.brow .f { display: block; height: 100%; background: #eafb04; border-radius: 0 4px 4px 0; min-width: 2px; transform-origin: 0 50%; }
.brow .v { text-align: right; font-variant-numeric: tabular-nums; font-weight: 700; font-size: 14px; }
.brow.dim .f { background: #8f8f9b; }
.axisnote { font-size: 12px; color: var(--muted); }
.tip { position: fixed; z-index: 2000; pointer-events: none; background: #fff; color: #0d0c11; padding: 8px 12px; border-radius: 10px; font-size: 13px; box-shadow: 0 12px 30px rgb(0 0 0 / 0.45); max-width: 260px; }
.tip b { display: block; }
.ttable { width: 100%; border-collapse: collapse; font-size: 14px; }
.ttable th, .ttable td { padding: 11px 12px; border-bottom: 1px solid var(--line); text-align: right; font-variant-numeric: tabular-nums; }
.ttable th:first-child, .ttable td:first-child { text-align: left; }
.ttable th { color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 700; }
.ttable th button { all: unset; cursor: pointer; } .ttable th button:focus-visible { outline: 2px solid var(--accent); }
.ttable th[aria-sort] button::after { content: " ↓"; } .ttable th[aria-sort=ascending] button::after { content: " ↑"; }
.ttable td a { color: var(--fg); font-weight: 700; } .ttable tr:hover td { background: var(--raised); }
.tablewrap { overflow-x: auto; border-radius: 18px; border: 1px solid var(--line); background: var(--surface); }
@media (prefers-reduced-motion: no-preference) { .brow .f { animation: grow 0.7s cubic-bezier(0.2, 0.7, 0.2, 1) both; } @keyframes grow { from { transform: scaleX(0); } } }
@media (max-width: 900px) { .kpis2 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .panels { grid-template-columns: minmax(0, 1fr); } .brow { grid-template-columns: 110px minmax(0, 1fr) 44px; } .kpi2 b { font-size: 46px; } }
"""


def tmin(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m


def metrics(gyms):
    n = len(gyms)
    L = lambda g, k: bool((g.get("links") or {}).get(k))
    cities, types = {}, {}
    for g in gyms:
        cities.setdefault(g["city"], []).append(g)
        types[type_label(g["type"])] = types.get(type_label(g["type"]), 0) + 1
    hours = [g for g in gyms if g.get("hours")]
    early = sum(1 for g in hours if any(tmin(s.split("-")[0]) <= 360 for d in g["hours"].values() for s in d))
    late = sum(1 for g in hours if any((tmin(s.split("-")[1]) or 1440) >= 1170 for d in g["hours"].values() for s in d))
    sat = sum(1 for g in hours if g["hours"].get("saturday"))
    sun = sum(1 for g in hours if g["hours"].get("sunday"))
    online = [("Website", sum(1 for g in gyms if g.get("website"))), ("Phone", sum(1 for g in gyms if g.get("phone"))),
              ("Instagram", sum(1 for g in gyms if g.get("instagram"))), ("Booking or membership page", sum(1 for g in gyms if g.get("bookingUrl") or L(g, "book"))),
              ("HYROX class page", sum(1 for g in gyms if L(g, "hyrox"))), ("Intro offer", sum(1 for g in gyms if g["deals"])),
              ("Free trial or drop-in", sum(1 for g in gyms if L(g, "trial"))), ("Verified prices", sum(1 for g in gyms if g["prices"])),
              ("Opening hours", len(hours)), ("Class schedule", sum(1 for g in gyms if L(g, "schedule")))]
    rows = []
    for c, gs in cities.items():
        rows.append({"city": c, "county": gs[0]["county"], "clubs": len(gs), "offers": sum(1 for g in gs if g["deals"] or L(g, "trial")),
                     "hyrox": sum(1 for g in gs if L(g, "hyrox")), "prices": sum(1 for g in gs if g["prices"]),
                     "indep": sum(1 for g in gs if g["type"] == "Independent HYROX gym")})
    rows.sort(key=lambda r: (-r["clubs"], r["city"]))
    tri = ["Wake", "Durham", "Orange", "Chatham", "Johnston"]
    return {"n": n, "cities": len(cities), "counties": len({g["county"] for g in gyms}),
            "triangle": sum(1 for g in gyms if g["county"] in tri),
            "offers": sum(1 for g in gyms if g["deals"] or L(g, "trial")), "hyrox": sum(1 for g in gyms if L(g, "hyrox")),
            "prices": sum(1 for g in gyms if g["prices"]), "indep": types.get("Independent", 0),
            "types": sorted(types.items(), key=lambda kv: -kv[1]), "online": sorted(online, key=lambda kv: -kv[1]),
            "hours": [("Open before 6 am", early), ("Open after 7:30 pm", late), ("Open Saturday", sat), ("Open Sunday", sun)], "hoursN": len(hours),
            "rows": rows}


def bars(items, total, unit, link=None, pct=False, limit=None):
    items = items[:limit] if limit else items
    top = max(v for _, v in items) or 1
    out = []
    for k, v in items:
        tip = f"{v} of {total} clubs ({round(100 * v / total)}%)" if pct else f"{v} {unit}{'' if v == 1 else 's'} · {round(100 * v / total)}% of NC clubs"
        tag = "a" if link else "div"
        href = f' href="{link(k)}"' if link else ""
        out.append(f'<{tag} class="brow" tabindex="0"{href} data-tip="{e(k)}|{e(tip)}"><span class="l">{e(k)}</span><span class="t"><span class="f" style="width:{100 * v / (total if pct else top):.1f}%"></span></span><span class="v">{f"{round(100 * v / total)}%" if pct else v}</span></{tag}>')
    return '<div class="bars">' + "".join(out) + "</div>"


def density(gyms):
    """Clubs per 100k residents by county, and the biggest counties with no club (Census Vintage estimates)."""
    import census
    C = census.load()
    if not C:
        return None
    by = {}
    for g in gyms:
        by[g["county"]] = by.get(g["county"], 0) + 1
    rows = sorted(((c, k, C["counties"][c]["pop"], census.per100k(k, C["counties"][c]["pop"])) for c, k in by.items() if c in C["counties"]), key=lambda r: -r[3])
    gaps = sorted(((c, v["pop"], v["growth"]) for c, v in C["counties"].items() if c not in by), key=lambda r: -r[1])[:8]
    return {"rows": rows, "gaps": gaps, "state": C["state"], "year": C["year"], "source": C["source"], "cities": C["cities"],
            "per": census.per100k(len(gyms), C["state"]), "every": round(C["state"] / len(gyms), -3)}


def page(gyms, asof, root, suffix, domain):
    M = metrics(gyms)
    n = M["n"]
    D = density(gyms)
    kp = [(n, "HYROX Training Clubs", f"in {M['cities']} cities and {M['counties']} counties"),
          (M["offers"], "with a free trial or intro offer", f"{round(100 * M['offers'] / n)}% of clubs"),
          (M["hyrox"], "with a HYROX class page", f"{round(100 * M['hyrox'] / n)}% of clubs"),
          (M["triangle"], "in the Triangle", "Wake, Durham, Orange, Chatham and Johnston counties")]
    if D:
        kp.append((D["per"], "clubs per 100,000 North Carolinians", f"about one for every {D['every']:,.0f} residents"))
    kpis = "".join(f'<div class="kpi2"><b class="num" data-count="{v}">{v}</b><span>{e(l)}</span><small>{e(s)}</small></div>' for v, l, s in kp)
    city_items = [(r["city"], r["clubs"]) for r in M["rows"]]
    cpop = D["cities"] if D else {}
    percap = lambda r: (round(r["clubs"] / cpop[r["city"]] * 100000, 1) if cpop.get(r["city"]) else None) if D else None
    dens = ""
    if D:
        top = D["rows"][:12]
        dens = f"""<section class="panel2" aria-labelledby="c6"><h2 id="c6">Clubs per 100,000 residents</h2><p class="sub">By county, against {D["year"]} Census population. Statewide: {D["per"]}.</p>
    <div class="bars">{"".join(f'<div class="brow" tabindex="0" data-tip="{e(c)} County|{k} club{"s" if k != 1 else ""} for {p:,} residents"><span class="l">{e(c)}</span><span class="t"><span class="f" style="width:{100 * v / top[0][3]:.1f}%"></span></span><span class="v">{v}</span></div>' for c, k, p, v in top)}</div></section>
  <section class="panel2" aria-labelledby="c7"><h2 id="c7">Biggest counties with no club</h2><p class="sub">Where a new HYROX Training Club would have the area to itself. Growth is since 2020.</p>
    <div class="bars">{"".join(f'<div class="brow" tabindex="0" data-tip="{e(c)} County|{p:,} residents, {g:+}% since 2020, no HYROX club"><span class="l">{e(c)}</span><span class="t"><span class="f" style="width:{100 * p / D["gaps"][0][1]:.1f}%;background:var(--muted)"></span></span><span class="v">{p / 1000:,.0f}k</span></div>' for c, p, g in D["gaps"])}</div></section>"""
    table = "".join(
        f'<tr><td><a href="{root}cities/{slug(r["city"])}/{suffix}">{e(r["city"])}</a> <span class="muted" style="font-size:12px">{e(r["county"])}</span></td>'
        f'<td data-v="{r["clubs"]}">{r["clubs"]}</td><td data-v="{r["offers"]}">{r["offers"]}</td><td data-v="{r["hyrox"]}">{r["hyrox"]}</td><td data-v="{r["prices"]}">{r["prices"]}</td><td data-v="{r["indep"]}">{r["indep"]}</td>'
        + (f'<td data-v="{pc}">{pc}</td>' if (pc := percap(r)) is not None else '<td data-v="-1" class="muted">n/a</td>') + '</tr>'
        for r in M["rows"])
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": "North Carolina HYROX Training Club index",
          "description": f"Counts of the {n} official HYROX Training Clubs in North Carolina by city, club type, published information and opening hours.",
          "url": f"https://{domain}/insights/", "dateModified": asof, "creator": {"@type": "Organization", "name": "HYROX RDU"}}
    body = f"""
<section class="clubhero">
  <div class="eyebrow">The NC HYROX index · updated {e(asof)}</div>
  <h1>HYROX in North Carolina, by the numbers</h1>
  <p class="lede">Every official HYROX Training Club in the state, counted: where they are, what kind of gym they are, and what they publish online. Tap any bar to open that list.</p>
</section>
<div class="kpis2">{kpis}</div>
<div class="panels">
  <section class="panel2" aria-labelledby="c1"><h2 id="c1">Clubs by city</h2><p class="sub">Top 15 of {M["cities"]} cities. Tap a city for its clubs.</p>
    {bars(city_items, n, "club", link=lambda c: f"{root}cities/{slug(c)}/{suffix}", limit=15)}</section>
  <section class="panel2" aria-labelledby="c2"><h2 id="c2">What clubs publish online</h2><p class="sub">Share of the {n} clubs, from their HYROX listing and their own website.</p>
    {bars(M["online"], n, "club", pct=True)}</section>
  <section class="panel2" aria-labelledby="c3"><h2 id="c3">Club types</h2><p class="sub">{M["indep"]} of {n} are independent gyms; the rest also run as a box, studio or chain.</p>
    {bars(M["types"], n, "club")}</section>
  <section class="panel2" aria-labelledby="c4"><h2 id="c4">When clubs are open</h2><p class="sub">Of the {M["hoursN"]} clubs that publish opening hours.</p>
    {bars(M["hours"], M["hoursN"], "club", pct=True)}</section>
  {dens}
</div>
<section style="display:grid;gap:12px" aria-labelledby="c5">
  <h2 id="c5">Every city</h2>
  <p class="muted" style="margin:0">Sort by any column. Offers counts clubs with an intro offer or a free trial or drop-in page.</p>
  <div class="tablewrap"><table class="ttable" id="ctab">
    <thead><tr><th scope="col"><button type="button" data-k="0">City</button></th><th scope="col" aria-sort="descending"><button type="button" data-k="1">Clubs</button></th><th scope="col"><button type="button" data-k="2">Offers</button></th><th scope="col"><button type="button" data-k="3">HYROX pages</button></th><th scope="col"><button type="button" data-k="4">Verified prices</button></th><th scope="col"><button type="button" data-k="5">Independent</button></th>{'<th scope="col"><button type="button" data-k="6">Per 100k people</button></th>' if D else ''}</tr></thead>
    <tbody>{table}</tbody></table></div>
</section>
<p class="note">Counts come from the club data behind this site: the public HYROX Training Club finder for locations, types and hours, and each club's own website for offers, prices and links. Checked {e(asof)}.{f" Population: {e(D['source'])} (public domain); towns that are not incorporated show n/a." if D else ""}</p>
<div class="tip" id="tip" hidden></div>"""
    script = """<script>
(() => {
  const tip = document.getElementById("tip");
  const show = (el, x, y) => { const [a, b] = el.dataset.tip.split("|"); tip.innerHTML = `<b></b><span></span>`; tip.firstChild.textContent = a; tip.lastChild.textContent = b; tip.hidden = false;
    const r = tip.getBoundingClientRect(); tip.style.left = Math.min(innerWidth - r.width - 8, x + 14) + "px"; tip.style.top = Math.max(8, y - r.height - 10) + "px"; };
  document.querySelectorAll("[data-tip]").forEach(el => {
    el.addEventListener("pointermove", e => show(el, e.clientX, e.clientY));
    el.addEventListener("pointerleave", () => tip.hidden = true);
    el.addEventListener("focus", () => { const r = el.getBoundingClientRect(); show(el, r.left + r.width / 2, r.top); });
    el.addEventListener("blur", () => tip.hidden = true);
  });
  const tb = document.querySelector("#ctab tbody");
  document.querySelectorAll("#ctab th button").forEach(b => b.onclick = () => {
    const k = +b.dataset.k, th = b.parentElement, asc = th.getAttribute("aria-sort") === "descending";
    document.querySelectorAll("#ctab th").forEach(x => x.removeAttribute("aria-sort")); th.setAttribute("aria-sort", asc ? "ascending" : "descending");
    const rows = [...tb.rows].sort((r1, r2) => { const a = r1.cells[k], c = r2.cells[k]; const v = k ? (+a.dataset.v - +c.dataset.v) : a.textContent.localeCompare(c.textContent); return asc ? v : -v; });
    rows.forEach(r => tb.appendChild(r));
  });
})();
</script>"""
    return f"""<title>HYROX in North Carolina by the numbers · {n} clubs, {M["cities"]} cities · HYROX RDU</title>
<meta name="description" content="The NC HYROX index: {n} official HYROX Training Clubs in {M['cities']} cities. Clubs by city and type, intro offers, HYROX class pages, verified membership prices and opening hours.">
<link rel="canonical" href="https://{domain}/insights/">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}{INS_CSS}</style>
<script type="application/ld+json">{json.dumps(ld)}</script>
{nav(root, suffix, "insights")}
<main class="gut"><div class="wrap" style="display:grid;gap:26px">{body}</div></main>
{FOOTER}
<script>window.RDU_ROOT = {json.dumps(root)}; window.RDU_SUFFIX = {json.dumps(suffix)};</script>
<script src="{root}assets/search.js"></script>
<script src="{root}assets/compare.js"></script>
{script}
"""


def build(site_dir, head, root="../", suffix="", domain="hyroxnc.com"):
    data = json.load(open(os.path.join(site_dir, "data", "gyms.json"), encoding="utf-8"))
    path = os.path.join(site_dir, "insights", "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h = head.replace('<meta property="og:title" content="HYROX RDU">', '<meta property="og:title" content="HYROX in North Carolina, by the numbers · HYROX RDU">')
    open(path, "w", encoding="utf-8").write(h + page(data["gyms"], data["asOf"], root, suffix, domain) + "\n</body>\n</html>\n")
    sm = os.path.join(site_dir, "sitemap.xml")
    if os.path.exists(sm):
        x = open(sm).read()
        if "/insights/" not in x:
            open(sm, "w").write(x.replace("</urlset>", f"  <url><loc>https://{domain}/insights/</loc></url>\n</urlset>"))
    return metrics(data["gyms"])
