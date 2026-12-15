"""/results/ and one page per race (/results/<race-id>/), from the race data exported at deploy.

The race data comes from the public HYROX results via pyrox-client (tools/export_races.py).
Each race page is static HTML with the field size, winners, medians and top 10 for the main
categories, so search engines can read it; the full leaderboard loads from the same JSON the
race analyser uses. If site/race/data is missing (a local build without the download), the
pages are skipped.
"""
import json, os, statistics
from build_clubs import e
from build_resources import shell, place, hms

RES_CSS = """
.asearch { display: flex; gap: 10px; flex-wrap: wrap; }
.asearch input { flex: 1 1 260px; font: inherit; font-size: 18px; padding: 14px 16px; border-radius: 14px; border: 1px solid var(--line); background: var(--surface); color: inherit; min-height: 52px; }
.asearch button, .btn2 { font: inherit; font-weight: 700; padding: 12px 20px; border-radius: 14px; border: 0; background: var(--accent); color: #0e0d10; cursor: pointer; min-height: 48px; }
.alist { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 8px; }
.alist button { all: unset; cursor: pointer; display: grid; gap: 2px; padding: 12px 14px; border-radius: 14px; background: var(--surface); border: 1px solid var(--line); }
.alist button:hover, .alist button:focus-visible { background: var(--raised); outline: 2px solid var(--accent); }
.alist span { color: var(--muted); font-size: 13px; }
.seasons { display: grid; gap: 18px; }
.seasons h3 { font-size: 22px; margin-bottom: 8px; }
.rlinks { display: flex; flex-wrap: wrap; gap: 6px; }
.rlinks a { padding: 6px 12px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface); color: inherit; text-decoration: none; font-size: 14px; }
.rlinks a:hover, .rlinks a:focus-visible { border-color: var(--accent); }
.top10 { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
.top10 ol { margin: 0; padding-left: 24px; display: grid; gap: 4px; font-variant-numeric: tabular-nums; }
.top10 li span { color: var(--muted); }
.crumb { font-size: 14px; color: var(--muted); } .crumb a { color: inherit; }
"""

MAIN = ["male|open", "female|open", "male|pro", "female|pro", "male|doubles", "female|doubles", "mixed|doubles"]
CAT = {"male": "Men", "female": "Women", "mixed": "Mixed"}
DIV = {"open": "Open", "pro": "Pro", "doubles": "Doubles", "pro_doubles": "Pro Doubles", "relay": "Relay", "adaptive": "Adaptive"}
cat_name = lambda k: f'{CAT.get(k.split("|")[0], k)} {DIV.get(k.split("|")[1], k)}'


def race_title(r):
    return f'{place(r["location"])} {r["year"]}'


def race_page(r, data, domain):
    rid, root = r["id"], "../../"
    cats = [k for k in MAIN if k in data] + sorted(k for k in data if k not in MAIN)
    n = sum(len(v) for v in data.values())
    nats = len({x[1] for v in data.values() for x in v if x[1]})
    summ = "".join(
        f'<tr><td>{cat_name(k)}</td><td class="n">{len(data[k]):,}</td><td>{e(min(data[k], key=lambda x: x[3])[0])}</td>'
        f'<td class="n">{hms(min(x[3] for x in data[k]))}</td><td class="n">{hms(statistics.median(x[3] for x in data[k]))}</td></tr>' for k in cats)
    tops = "".join(
        f'<section class="pan"><h2>{cat_name(k)}: top 10</h2><ol>' + "".join(
            f'<li>{e(x[0])} <span>· {hms(x[3])}{" · " + e(x[1]) if x[1] else ""}</span></li>' for x in sorted(data[k], key=lambda x: x[3])[:10]) + "</ol></section>"
        for k in cats[:4] if k in MAIN)
    win = {k: min(data[k], key=lambda x: x[3]) for k in ("male|open", "female|open") if k in data}
    lead = " ".join(f'{cat_name(k)} was won by {e(x[0])} in {hms(x[3])}.' for k, x in win.items())
    body = f"""<p class="crumb"><a href="../">Results</a> › Season {r["season"]}</p>
<section class="hero2"><span class="eyebrow">HYROX results · Season {r["season"]}</span><h1>HYROX {e(race_title(r))} results</h1>
<p>{n:,} finishers from {nats} countries across {len(data)} categories. {lead}</p></section>
<div class="tw"><table><thead><tr><th>Category</th><th class="n">Finishers</th><th>Winner</th><th class="n">Winning time</th><th class="n">Median</th></tr></thead><tbody>{summ}</tbody></table></div>
<div class="top10">{tops}</div>
<section style="display:grid;gap:12px"><h2>Full results</h2>
<div class="ctl"><label class="sr-only" for="bcat">Category</label><select id="bcat"></select><label class="sr-only" for="bag">Age group</label><select id="bag"></select>
<label class="sr-only" for="bq">Find a name or country code</label><input id="bq" type="search" placeholder="Find a name or country code (USA)"></div>
<p class="note" id="binfo">Loading full results…</p>
<div class="tw"><table id="board" data-race="{e(rid)}"><thead><tr><th class="n">#</th><th>Athlete</th><th>Country</th><th>Age group</th><th class="n">AG #</th><th class="n">Time</th><th class="n">Runs</th><th class="n">Stations</th><th class="n">Roxzone</th></tr></thead><tbody></tbody></table></div>
<button class="btn2" id="bmore" type="button" hidden>Show more</button>
<p class="note">Tap a name to see that athlete's splits against the field in the <a href="{root}race/">race analyser</a>. Runs = the eight 1 km runs; Stations = the eight workouts; Roxzone = transition time. Results come from the public HYROX results via <a href="https://github.com/vmatei2/pyrox-client">pyrox-client</a>; HYROX NC is not affiliated with HYROX.</p></section>"""
    title = f'HYROX {race_title(r)} results · Season {r["season"]} · HYROX NC'
    desc = f'HYROX {race_title(r)} results: {n:,} finishers, winners, top 10 and full searchable results with splits for every category.'
    ld = {"@context": "https://schema.org", "@type": "SportsEvent", "name": f"HYROX {race_title(r)}", "sport": "HYROX",
          "location": {"@type": "Place", "name": place(r["location"])}, "url": f"https://{domain}/results/{rid}/",
          "startDate": str(r["year"])}
    return shell(title, desc, f"https://{domain}/results/{rid}/", root, "", body,
                 f'<style>{RES_CSS}</style><script type="application/ld+json">{json.dumps(ld)}</script>'
                 f'<script>window.RES_ROOT = "{root}";</script><script src="{root}assets/results.js"></script>')


def hub_page(index, stats, domain):
    root = "../"
    seasons = sorted({r["season"] for r in index}, reverse=True)
    lists = "".join(
        f'<div><h3>Season {s}</h3><div class="rlinks">' + "".join(
            f'<a href="{r["id"]}/">{e(race_title(r))}</a>' for r in sorted((x for x in index if x["season"] == s), key=lambda x: (x["location"], x["year"]))) + "</div></div>"
        for s in seasons)
    body = f"""<section class="hero2"><span class="eyebrow">HYROX results</span><h1>Every HYROX result, searchable</h1>
<p>Find any athlete across every HYROX race since 2018, see their full race history, and browse complete results for each race with splits, age-group places and country.</p></section>
<div class="kpis3"><div class="kpi3"><b>{stats["results"]:,}</b><span>results</span></div><div class="kpi3"><b>{len(index)}</b><span>races</span></div>
<div class="kpi3"><b>{len(seasons)}</b><span>seasons</span></div><div class="kpi3"><b>{stats["nations"]}</b><span>countries</span></div></div>
<section style="display:grid;gap:12px"><h2>Find an athlete</h2>
<form class="asearch" id="asearch" role="search"><label class="sr-only" for="aq">Athlete name</label><input id="aq" type="search" placeholder="Surname, or first and last name" autocomplete="off"><button type="submit">Search</button></form>
<div id="aresults" aria-live="polite"><p class="note">Search by surname (at least 3 letters). Add a first name to narrow it down.</p></div></section>
<div id="ahistory" hidden></div>
<section style="display:grid;gap:12px"><h2>Browse by race</h2><div class="seasons">{lists}</div></section>
<p class="note">Results come from the public HYROX results via <a href="https://github.com/vmatei2/pyrox-client">pyrox-client</a> and refresh with every site update. HYROX NC is an independent community guide and is not affiliated with HYROX. See something wrong with your own result? The official result on HYROX's results site is the record.</p>"""
    return shell("HYROX results: every race, every athlete · HYROX NC",
                 f"Search {stats['results']:,} HYROX results from {len(index)} races since 2018. Athlete race history, full results, winners and splits.",
                 f"https://{domain}/results/", root, "", body,
                 f'<style>{RES_CSS}</style><script>window.RES_ROOT = "{root}";</script><script src="{root}assets/results.js"></script>')


def build(site_dir, head, domain="hyroxnc.com"):
    src = os.path.join(site_dir, "race", "data")
    ip = os.path.join(src, "index.json")
    if not os.path.exists(ip):
        return {"skipped": "no race data"}
    index = json.load(open(ip))
    nations, results, urls = set(), 0, []

    def write(rel, title, html):
        path = os.path.join(site_dir, rel, "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        h = head.replace('<meta property="og:title" content="HYROX NC">', f'<meta property="og:title" content="{e(title)}">')
        open(path, "w", encoding="utf-8").write(h + html + "\n</body>\n</html>\n")

    for r in index:
        p = os.path.join(src, f'{r["id"]}.json')
        if not os.path.exists(p):
            continue
        data = json.load(open(p))
        if not data:
            continue
        results += sum(len(v) for v in data.values())
        nations |= {x[1] for v in data.values() for x in v if x[1] and "," not in x[1]}
        write(f'results/{r["id"]}', f'HYROX {race_title(r)} results', race_page(r, data, domain))
        urls.append(f'/results/{r["id"]}/')
    write("results", "Every HYROX result, searchable", hub_page(index, {"results": results, "nations": len(nations)}, domain))
    sm = os.path.join(site_dir, "sitemap.xml")
    if os.path.exists(sm):
        x = open(sm).read()
        add = "".join(f"  <url><loc>https://{domain}{u}</loc></url>\n" for u in ["/results/"] + urls if f"https://{domain}{u}</loc>" not in x)
        open(sm, "w").write(x.replace("</urlset>", add + "</urlset>"))
    return {"races": len(urls), "results": results}
