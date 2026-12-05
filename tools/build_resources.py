"""Two pages built from committed JSON, so they are complete static HTML:

/race/courses/  fastest and slowest HYROX courses (content/courses.json, from tools/build_courses.py)
/resources/     open HYROX repos, data and research (content/resources.json, from tools/find_resources.py)
"""
import json, os
from build_clubs import CSS, FONTS, FOOTER, nav, e

R_CSS = """
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }
.hero2 { display: grid; gap: 10px; max-width: 760px; }
.hero2 h1 { font-size: clamp(40px, 7vw, 76px); line-height: .95; }
.hero2 p { color: var(--muted); font-size: 17px; margin: 0; }
.kpis3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; }
.kpi3 { padding: 18px 20px; border-radius: 18px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 4px; }
.kpi3 b { font-family: var(--font-display); font-weight: 400; font-size: 46px; line-height: .9; font-variant-numeric: tabular-nums; }
.kpi3 span { color: var(--muted); font-size: 14px; }
.duo { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.pan { padding: 22px; border-radius: 20px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 12px; align-content: start; }
.pan h2 { font-size: 28px; } .pan ol { margin: 0; padding-left: 22px; display: grid; gap: 6px; }
.pan li span { color: var(--muted); font-variant-numeric: tabular-nums; }
.ctl { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.ctl select, .ctl input { font: inherit; padding: 10px 14px; border-radius: 12px; border: 1px solid var(--line); background: var(--surface); color: inherit; min-height: 44px; }
.ctl select { width: auto; flex: 0 0 auto; } .ctl input { flex: 1 1 220px; width: auto; }
.tw { overflow-x: auto; border-radius: 18px; border: 1px solid var(--line); background: var(--surface); }
.tw table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
.tw th, .tw td { padding: 10px 14px; text-align: left; border-bottom: 1px solid var(--line); white-space: nowrap; }
.tw th button { all: unset; cursor: pointer; font-weight: 700; } .tw th button:focus-visible { outline: 2px solid var(--accent); }
.tw td.n, .tw th.n { text-align: right; }
.fast { color: #1f9d55; } .slow { color: #d9480f; }
.rgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.rcard { padding: 18px; border-radius: 18px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 8px; align-content: start; color: inherit; text-decoration: none; }
.rcard:hover, .rcard:focus-visible { background: var(--raised); }
.rcard h3 { font-size: 19px; font-family: inherit; font-weight: 700; overflow-wrap: anywhere; }
.rcard p { margin: 0; color: var(--muted); font-size: 14px; }
.rmeta { display: flex; flex-wrap: wrap; gap: 6px; font-size: 12px; }
.rmeta span { padding: 3px 8px; border-radius: 999px; border: 1px solid var(--line); color: var(--muted); }
.rmeta .use { border-color: var(--accent); color: inherit; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chips button { font: inherit; padding: 8px 14px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface); color: inherit; cursor: pointer; min-height: 40px; }
.chips button[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: #0e0d10; }
@media (max-width: 760px) { .duo { grid-template-columns: 1fr; } }
"""

CATS = [("data", "Results data"), ("analysis", "Analysis"), ("tools", "Race tools"), ("training", "Training"), ("research", "Research")]


def place(slug):
    return " ".join(w.upper() if len(w) <= 2 or w in ("emea", "usa", "nyc", "dc") else w.capitalize() for w in slug.replace("-", " ").split())


def hms(s):
    s = int(round(s)); return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def pct(idx):
    d = round((1 - idx) * 100, 1)
    return (f'<span class="fast">{d:.1f}% faster</span>' if d > 0 else f'<span class="slow">{-d:.1f}% slower</span>' if d < 0 else "average")


def shell(title, desc, canon, root, current, body, script=""):
    return f"""<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}{R_CSS}</style>
{nav(root, "", current)}
<main class="gut"><div class="wrap" style="display:grid;gap:26px">{body}</div></main>
{FOOTER}
<script>window.RDU_ROOT = {json.dumps(root)}; window.RDU_SUFFIX = "";</script>
<script src="{root}assets/search.js"></script>
{script}
"""


def courses_page(data, domain):
    races = data["races"]
    seasons = sorted({r["season"] for r in races}, reverse=True)
    latest = [r for r in races if r["season"] == seasons[0]]
    fast, slow = latest[:8], latest[::-1][:8]
    li = lambda r: f'<li>{e(place(r["location"]))} {r["year"]} <span>· {pct(r["idx"])}</span></li>'
    def g(r, k, f):
        x = r.get(k)
        return (f'<td class="n" data-v="{x[f]}">' + (hms(x[f]) if f == "med" else f"{x[f]:,}") + "</td>") if x else '<td class="n" data-v="0">–</td>'
    tot = lambda r: sum(r[k]["n"] for k in ("male", "female") if k in r)
    rows = "".join(
        f'<tr data-s="{r["season"]}"><td>{e(place(r["location"]))}</td><td class="n" data-v="{r["year"]}">{r["year"]}</td>'
        f'<td class="n" data-v="{r["season"]}">S{r["season"]}</td><td class="n" data-v="{r["idx"]}">{r["idx"]:.3f} · {pct(r["idx"])}</td>'
        + g(r, "male", "med") + g(r, "female", "med") + f'<td class="n" data-v="{tot(r)}">{tot(r):,}</td></tr>'
        for r in races)
    opts = "".join(f'<option value="{s}"{" selected" if s == seasons[0] else ""}>Season {s}</option>' for s in seasons)
    body = f"""<section class="hero2"><span class="eyebrow">Race data</span><h1>Fastest and slowest HYROX courses</h1>
<p>Every HYROX venue is a little different: run lap length, floor, turns and the field that shows up. We compare each race's median Open finish with the typical race that season, for men and women, so you can see which courses run fast.</p></section>
<div class="kpis3"><div class="kpi3"><b>{len(races)}</b><span>races compared</span></div><div class="kpi3"><b>{len(seasons)}</b><span>seasons</span></div>
<div class="kpi3"><b>{data["minField"]}+</b><span>Open finishers per gender, minimum</span></div></div>
<div class="duo"><section class="pan"><h2>Fastest, season {seasons[0]}</h2><ol>{"".join(map(li, fast))}</ol></section>
<section class="pan"><h2>Slowest, season {seasons[0]}</h2><ol>{"".join(map(li, slow))}</ol></section></div>
<section style="display:grid;gap:12px"><h2>Every race</h2>
<div class="ctl"><label class="sr-only" for="cs">Season</label><select id="cs"><option value="">All seasons</option>{opts}</select>
<label class="sr-only" for="cq">Search city</label><input id="cq" type="search" placeholder="Search a city"></div>
<div class="tw"><table id="ctab"><thead><tr><th scope="col"><button data-k="0">Race</button></th><th scope="col" class="n"><button data-k="1">Year</button></th><th scope="col" class="n"><button data-k="2">Season</button></th>
<th scope="col" class="n" aria-sort="ascending"><button data-k="3">Course index</button></th><th scope="col" class="n"><button data-k="4">Men median</button></th><th scope="col" class="n"><button data-k="5">Women median</button></th><th scope="col" class="n"><button data-k="6">Open finishers</button></th></tr></thead>
<tbody>{rows}</tbody></table></div></section>
<section class="pan"><h2>How to read this</h2>
<p class="note">Course index = the race's median Open finish divided by the median of all race medians that season, averaged across men and women (one of them when only one field is big enough). Below 1.000 means people finished faster than at a typical race. A fast index mixes the course with the field: a race full of experienced athletes also runs fast, so treat it as a guide, not a measurement of the floor. Times come from the public results via <a href="https://github.com/vmatei2/pyrox-client">pyrox-client</a> (MIT). Want to see your own splits? Use the <a href="../">race analyser</a>. More open HYROX data is on the <a href="../../resources/">resources page</a>.</p></section>"""
    script = """<script>(() => {
  const tb = document.querySelector("#ctab tbody"), s = document.getElementById("cs"), q = document.getElementById("cq");
  const f = () => { const v = s.value, t = q.value.trim().toLowerCase();
    for (const r of tb.rows) r.hidden = (v && r.dataset.s !== v) || (t && !r.cells[0].textContent.toLowerCase().includes(t)); };
  s.onchange = q.oninput = f; f();
  document.querySelectorAll("#ctab th button").forEach(b => b.onclick = () => {
    const k = +b.dataset.k, th = b.parentElement, asc = th.getAttribute("aria-sort") !== "ascending";
    document.querySelectorAll("#ctab th").forEach(x => x.removeAttribute("aria-sort")); th.setAttribute("aria-sort", asc ? "ascending" : "descending");
    [...tb.rows].sort((a, c) => { const v = k ? (+a.cells[k].dataset.v - +c.cells[k].dataset.v) : a.cells[0].textContent.localeCompare(c.cells[0].textContent); return asc ? v : -v; })
      .forEach(r => tb.appendChild(r));
  });
})();</script>"""
    desc = f"Which HYROX races run fastest? {len(races)} races across {len(seasons)} seasons compared by median Open finish time, men and women."
    return shell("Fastest and slowest HYROX courses · HYROX NC", desc, f"https://{domain}/race/courses/", "../../", "", body, script)


def card(r):
    meta = []
    if r["kind"] == "github":
        meta.append(f'<span>GitHub · {e(r["owner"])}</span>')
        if r.get("stars"): meta.append(f'<span>★ {r["stars"]}</span>')
    else:
        meta.append("<span>Website</span>")
    meta.append(f'<span>{e(r["license"] or "no license stated")}</span>')
    if r.get("updated"): meta.append(f'<span>updated {r["updated"]}</span>')
    use = f'<div class="rmeta"><span class="use">On this site: {e(r["use"])}</span></div>' if r.get("use") else ""
    return (f'<a class="rcard" data-c="{r["cat"]}" href="{e(r["url"])}" rel="noopener"><h3>{e(r["name"])}</h3>'
            f'<p>{e(r["desc"] or "No description given.")}</p><div class="rmeta">{"".join(meta)}</div>{use}</a>')


def resources_page(data, domain):
    items = data["items"]
    repos = sum(r["kind"] == "github" for r in items)
    open_lic = sum(bool(r.get("license")) and r["kind"] == "github" for r in items)
    chips = '<button aria-pressed="true" data-c="">All</button>' + "".join(
        f'<button aria-pressed="false" data-c="{k}">{v} ({sum(r["cat"] == k for r in items)})</button>' for k, v in CATS)
    body = f"""<section class="hero2"><span class="eyebrow">Open HYROX</span><h1>HYROX data, code and research</h1>
<p>Open-source projects, datasets and studies built on HYROX race results, gathered in one place. This site's race tools are built on some of them; the cards say which.</p></section>
<div class="kpis3"><div class="kpi3"><b>{len(items)}</b><span>resources</span></div><div class="kpi3"><b>{repos}</b><span>GitHub projects</span></div>
<div class="kpi3"><b>{open_lic}</b><span>with an open-source license</span></div></div>
<div class="chips" role="group" aria-label="Filter by type">{chips}</div>
<div class="rgrid" id="rg">{"".join(map(card, items))}</div>
<section class="pan"><h2>About this list</h2>
<p class="note">Found with a GitHub search for HYROX projects (last run {data["asOf"]}) plus a hand-checked list. Projects without a description, or that hold one person's plan, are left out. Check each project's license before you reuse its code: "no license stated" means the author keeps all rights. HYROX NC is not connected to these projects. Know one we missed? Tell us through the <a href="../account/">account page</a>.</p></section>"""
    script = """<script>(() => {
  const bs = document.querySelectorAll(".chips button"), cs = document.querySelectorAll("#rg .rcard");
  bs.forEach(b => b.onclick = () => { bs.forEach(x => x.setAttribute("aria-pressed", x === b));
    cs.forEach(c => c.hidden = !!b.dataset.c && c.dataset.c !== b.dataset.c); });
})();</script>"""
    desc = f"{len(items)} open HYROX resources: results data, analysis code, race tools, training apps and research, with licenses."
    return shell("Open HYROX data, code and research · HYROX NC", desc, f"https://{domain}/resources/", "../", "", body, script)


def _write(site_dir, rel, head, title, html):
    path = os.path.join(site_dir, rel, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h = head.replace('<meta property="og:title" content="HYROX NC">', f'<meta property="og:title" content="{e(title)}">')
    open(path, "w", encoding="utf-8").write(h + html + "\n</body>\n</html>\n")


def build(site_dir, head, content_dir, domain="hyroxnc.com"):
    out = {}
    cj, rj = os.path.join(content_dir, "courses.json"), os.path.join(content_dir, "resources.json")
    if os.path.exists(cj):
        d = json.load(open(cj)); _write(site_dir, "race/courses", head, "Fastest and slowest HYROX courses", courses_page(d, domain)); out["courses"] = len(d["races"])
    if os.path.exists(rj):
        d = json.load(open(rj)); _write(site_dir, "resources", head, "Open HYROX data, code and research", resources_page(d, domain)); out["resources"] = len(d["items"])
    sm = os.path.join(site_dir, "sitemap.xml")
    if os.path.exists(sm):
        x = open(sm).read()
        for p, k in (("/race/courses/", "courses"), ("/resources/", "resources")):
            if k in out and f"https://{domain}{p}</loc>" not in x:
                x = x.replace("</urlset>", f"  <url><loc>https://{domain}{p}</loc></url>\n</urlset>")
        open(sm, "w").write(x)
    return out
