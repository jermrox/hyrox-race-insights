"""Assemble the public website in ../site from the page templates.

    python tools/build_site.py

Brand name and options live in SITE below; change them here and rebuild.
"""
import json, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(HERE, "..", "site")

SITE = {
    "brand": "HYROX NC",
    "tagline": "Find your HYROX club in the Triangle",
    "domain": os.environ.get("SITE_DOMAIN", "hyroxnc.com"),   # the live custom domain set in GitHub Pages
    # Supabase project (Settings → API). The anon key is designed to be public; Row Level Security protects the data.
    # Set them as repository variables SUPABASE_URL and SUPABASE_ANON_KEY (Settings → Secrets and variables → Actions → Variables).
    "supabaseUrl": os.environ.get("SUPABASE_URL", ""),
    "supabaseAnonKey": os.environ.get("SUPABASE_ANON_KEY", ""),
    "tiles": True,          # real street map tiles (Esri gray canvas, OpenStreetMap data) on the public site
    "raceUrl": "race/",
    "pageSuffix": "",       # club page links end in a folder on the public site
    # Optional. Google Analytics 4 measurement ID (G-XXXXXXX): repository variable GA_MEASUREMENT_ID.
    # Loaded only for visitors whose browser doesn't send Do Not Track / Global Privacy Control; ad features off.
    # Either can also go in content/google.json ({"gaId": "...", "gscVerification": "..."}); IDs, not secrets.
    "gaId": os.environ.get("GA_MEASUREMENT_ID", ""),
    # Optional. Google Search Console HTML-tag verification code: repository variable GSC_VERIFICATION.
    "gscVerification": os.environ.get("GSC_VERIFICATION", ""),
}
_g = os.path.join(HERE, "..", "content", "google.json")
if os.path.exists(_g):
    for _k, _v in json.load(open(_g)).items():
        if _v and not SITE.get(_k):
            SITE[_k] = _v

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#000000">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" href="/favicon-96x96.png" sizes="96x96">
<link rel="icon" type="image/png" href="/favicon-192x192.png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png" sizes="180x180">
<meta property="og:title" content="HYROX NC">
<meta property="og:description" content="The North Carolina HYROX club index: every official HYROX Training Club with verified membership prices, intro offers, hours and booking links.">
<meta property="og:image" content="https://__DOMAIN__/brand/og-image.png">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<link rel="manifest" href="/manifest.webmanifest">
__EXTRA_HEAD__</head>
<body>
"""
FOOT = "\n</body>\n</html>\n"


_extra = ""
if SITE.get("gscVerification"):
    _extra += f'<meta name="google-site-verification" content="{SITE["gscVerification"]}">\n'
if SITE.get("gaId"):
    _ga = SITE["gaId"]
    _extra += ('<script>(function(){if(navigator.doNotTrack==="1"||window.doNotTrack==="1"||navigator.globalPrivacyControl===true)return;'
               f'var s=document.createElement("script");s.async=1;s.src="https://www.googletagmanager.com/gtag/js?id={_ga}";document.head.appendChild(s);'
               'window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}window.gtag=gtag;gtag("js",new Date());'
               f'gtag("config","{_ga}",{{allow_google_signals:false,allow_ad_personalization_signals:false}});}})();</script>\n')
HEAD = HEAD.replace("__EXTRA_HEAD__", _extra).replace("__DOMAIN__", SITE["domain"])


def read(name):
    return open(os.path.join(HERE, name), encoding="utf-8").read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


CONFIG_TAG = f"<script>window.SITE = {json.dumps(SITE)};</script>"

# Shared assets and custom domain
shutil.copytree(os.path.join(HERE, "assets"), os.path.join(SITE_DIR, "assets"), dirs_exist_ok=True)
shutil.copytree(os.path.join(HERE, "brand"), os.path.join(SITE_DIR, "brand"), dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.py", "icons"))
# Favicons and app icons at the site root: Google Search only shows a favicon it can fetch from a real URL.
for _f in os.listdir(os.path.join(HERE, "brand", "icons")):
    shutil.copy(os.path.join(HERE, "brand", "icons", _f), os.path.join(SITE_DIR, _f))
if SITE.get("domain"):
    write(os.path.join(SITE_DIR, "CNAME"), SITE["domain"] + "\n")

# Account and gym-owner pages
ANALYTICS_NOTE = ('  <h2>Analytics</h2>\n  <p>We use Google Analytics to count visits and see which pages are useful. It is not loaded if your browser sends Do Not Track or Global Privacy Control, and advertising features are switched off. Google may set cookies to tell visits apart.</p>\n'
                  if SITE.get("gaId") else "")
for name in ("account", "owners", "privacy", "terms"):
    sub = read(f"{name}.tpl.html").replace("<!--SITE_CONFIG-->", CONFIG_TAG).replace("<!--ANALYTICS_NOTE-->", ANALYTICS_NOTE)
    write(os.path.join(SITE_DIR, name, "index.html"), HEAD + sub + FOOT)

# Apply hand-reviewed membership prices before anything is built from the club data
import pricing
print("clubs with verified prices:", pricing.apply(os.path.join(SITE_DIR, "data", "gyms.json"), os.path.join(HERE, "..", "content", "pricing", "verified.json")))

# One page per club
import build_clubs
print("club and city pages:", build_clubs.build(SITE_DIR, HEAD, CONFIG_TAG, domain=SITE["domain"]))
print("blog posts:", build_clubs.build_blog(SITE_DIR, HEAD, os.path.join(HERE, "..", "content", "blog")))
import build_landing, build_insights
print("insights:", build_insights.build(SITE_DIR, HEAD, domain=SITE["domain"])["n"], "clubs")
print("landing pages:", build_landing.build(SITE_DIR, HEAD, os.path.join(HERE, "..", "content", "race_benchmarks.json"), domain=SITE["domain"]))
import build_resources
print("courses and resources:", build_resources.build(SITE_DIR, HEAD, os.path.join(HERE, "..", "content"), domain=SITE["domain"]))
import build_results
print("results pages:", build_results.build(SITE_DIR, HEAD, domain=SITE["domain"]))
import build_llms
print("llms.txt:", build_llms.build(SITE_DIR, domain=SITE["domain"]), "clubs")
CITY_LINKS = build_clubs.city_links(json.load(open(os.path.join(SITE_DIR, "data", "gyms.json")))["gyms"])

# Club finder (home page)
page = read("gyms_page.tpl.html")
page = page.replace("/*LEAFLET_CSS*/", read("leaflet.css") + "\n" + read("mc.css"))
page = page.replace("https://hyroxrdu.com/", f"https://{SITE['domain']}/").replace("<!--SITE_CONFIG-->", "").replace("<!--CITY_LINKS-->", CITY_LINKS)
page = page.replace("<script>window.SITE = Object.assign(", f"<script>window.SITE = {json.dumps(SITE)}; window.SITE = Object.assign(", 1)
page = page.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
# Home page only: tells Google the site name and logo to show in search results.
_d = SITE["domain"]
SITE_LD = json.dumps([
    {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["brand"], "alternateName": "HYROX North Carolina",
     "url": f"https://{_d}/"},
    {"@context": "https://schema.org", "@type": "Organization", "name": SITE["brand"], "url": f"https://{_d}/",
     "logo": f"https://{_d}/android-chrome-512x512.png"}])
write(os.path.join(SITE_DIR, "index.html"),
      HEAD.replace("</head>", f'<script type="application/ld+json">{SITE_LD}</script>\n</head>', 1) + page + FOOT)

# Race analyser
race = read("race_page.tpl.html")
race = race.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
race = race.replace("<title>Hyrox Race Insights</title>", f"<title>Race analyser · {SITE['brand']}</title>")
race = race.replace(f"<title>Race analyser · {SITE['brand']}</title>", f"<title>Race analyser · {SITE['brand']}</title>\n"
                    f'<meta name="description" content="Find your HYROX result from any race since 2018 and see where you gained and lost time against your category, event by event.">\n'
                    f'<link rel="canonical" href="https://{SITE["domain"]}/race/">', 1)
race = race.replace("family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700", "family=Hanken+Grotesk:wght@400;500;600;700&family=Bebas+Neue")
race = race.replace('--font-display: "Space Grotesk", "Inter", system-ui, sans-serif;', '--font-display: "Bebas Neue", "Oswald", "Arial Narrow", sans-serif;')
race = race.replace('--font-body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;', '--font-body: "Hanken Grotesk", "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;')
# Race-day theme: one committed dark look with race yellow, matching the club finder.
RACE_THEME = """
:root:root, :root:root[data-theme] {
  --bg: #0b0b0b; --surface: #161616; --fg: #ffffff; --muted: #a3a3a3; --line: #2e2e2e;
  --ink: #eafb04; --ink-fg: #000000; --faster: #338ced; --slower: #eb6263; --neutral: #6b6b6b; --mark: #eafb04;
  color-scheme: dark;
}
h1, h2, h3 { font-weight: 400; letter-spacing: 0.01em; } h1 { font-size: clamp(44px, 6vw, 72px); } .kpi .v, .split .v { font-weight: 400; font-size: 34px; }
.panel { border-radius: 6px; }
.sitebar { border-bottom-color: #eafb04 !important; }
.sitebar .s i { background: #eafb04 !important; } .sitebar .s i:nth-child(even) { background: #ffffff !important; }
.stats { border-top-color: #eafb04; }
select, input[type=text] { border-radius: 4px; }
"""
race = race.replace("</style>", RACE_THEME + ".savebtn { margin-left: auto; border-radius: 999px; border: 1.5px solid #eafb04; background: #eafb04; color: #000; font-weight: 800; padding: 8px 16px; cursor: pointer; font: inherit; font-weight: 800; }\n</style>", 1)
SAVE_JS = """
<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js"></script>
""" + CONFIG_TAG + """
<script src="../assets/rdu.js"></script>
<script>
document.addEventListener("race:render", () => {
  const who = document.querySelector("#report .who"); const r = window.currentRace;
  if (!who || !r || !window.RDU || !RDU.connected()) return;
  const b = document.createElement("button"); b.type = "button"; b.className = "savebtn"; b.textContent = r.example ? "Save a result to my account" : "Save to my account";
  b.disabled = !!r.example; if (r.example) b.title = "Search your own name first";
  b.onclick = async () => {
    const u = await RDU.user();
    if (!u) { location.href = "../account/?next=" + encodeURIComponent("race/"); return; }
    const { example, ...row } = r; const { error } = await RDU.saveRace(row);
    b.textContent = error ? "Couldn't save. Try again" : "Saved to your account";
  };
  who.appendChild(b);
});
</script>
"""
race = race.replace("</script>\n", "</script>\n", 1)
race = race.replace("h1, h2, h3 { font-family: var(--font-display); text-wrap: balance; margin: 0; letter-spacing: -0.01em; }",
                    "h1, h2, h3 { font-family: var(--font-display); text-wrap: balance; margin: 0; letter-spacing: 0.005em; text-transform: uppercase; }\n"
                    ".sitebar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding-bottom: 14px; border-bottom: 3px solid var(--fg); }\n"
                    ".sitebar a { color: inherit; text-decoration: none; font-weight: 600; font-size: 14px; }\n"
                    ".sitebar .b { font-family: var(--font-display); font-size: 26px; font-weight: 400; text-transform: uppercase; display: flex; align-items: center; gap: 8px; }\n"
                    ".sitebar .s { display: grid; grid-template-columns: repeat(16, 1fr); gap: 2px; width: 48px; height: 16px; }\n"
                    ".sitebar .s i { background: #0b7a55; border-radius: 1px; } .sitebar .s i:nth-child(even) { background: var(--fg); }\n"
                    ".sitebar nav { margin-left: auto; display: flex; gap: 14px; }")
race = race.replace('<div class="wrap">\n  <header>',
                    f'<div class="wrap">\n  <div class="sitebar"><a class="b" href="../"><img src="../brand/hyroxnc-wordmark-on-dark-800.png" alt="{SITE["brand"]}" width="800" height="100" style="height:30px;width:auto;display:block"></a>'
                    '<nav><a href="../">Club finder</a><a href="./" aria-current="page">Race analyser</a></nav></div>\n  <header>', 1)
race = race.replace("Analysis from <a href=\"https://github.com/jermrox/hyrox-race-insights\">Hyrox Race Insights</a>.",
                    "Analysis from <a href=\"https://github.com/jermrox/hyrox-race-insights\">Hyrox Race Insights</a>; results refresh weekly.")
race = race.replace("<h1>Hyrox Race Insights</h1>", "<h1>Race analyser</h1>")
race = race.replace("Seasons 8–9, ", "every HYROX season since 2018, ")
race = re.sub(r"snapshot of \d+ \w+ \d{4}", "refreshed weekly", race)
race = race.replace('<a href="./" aria-current="page">Race analyser</a></nav>', '<a href="./" aria-current="page">Race analyser</a><a href="../results/">Results</a><a href="../account/">My account</a></nav>')
write(os.path.join(SITE_DIR, "race", "index.html"), HEAD + race + SAVE_JS + FOOT)
# Web app manifest and a 404 page (GitHub Pages serves /404.html for any missing path)
write(os.path.join(SITE_DIR, "manifest.webmanifest"), json.dumps({
    "name": "HYROX NC", "short_name": "HYROX NC", "description": "The North Carolina HYROX club index",
    "start_url": "/", "display": "standalone", "background_color": "#0d0c11", "theme_color": "#0d0c11",
    "icons": [{"src": "/android-chrome-192x192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "/android-chrome-512x512.png", "sizes": "512x512", "type": "image/png"},
              {"src": "/maskable-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}, indent=1))
NOT_FOUND = """<title>Page not found · HYROX NC</title>
<meta name="robots" content="noindex">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Hanken+Grotesk:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="/assets/site.css">
<header class="topnav gut"><nav class="navpill wrap" aria-label="Main"><a class="brand" href="/"><img src="/brand/hyroxnc-wordmark-on-light-800.png" alt="HYROX NC home" width="800" height="100" style="height:28px;width:auto;display:block"></a>
<div class="navlinks"><a href="/clubs/">All clubs</a><a href="/insights/">Index</a></div></nav></header>
<main class="gut"><div class="wrap" style="display:grid;gap:18px;padding-block:40px">
<div class="eyebrow">404</div><h1>That page isn't here</h1>
<p class="muted">The club or page may have moved. Search every HYROX club in North Carolina instead.</p>
<form class="row" id="nf"><input name="q" placeholder="City, ZIP code or club" aria-label="Search clubs"><button class="pillbtn accent" type="submit">Search</button></form>
<div class="row"><a class="pillbtn ghost small" href="/clubs/">Every club</a><a class="pillbtn ghost small" href="/free-trials/">Free classes</a><a class="pillbtn ghost small" href="/insights/">The NC index</a></div>
</div></main>
<script>document.getElementById("nf").onsubmit = e => { e.preventDefault(); location.href = "/#search=" + encodeURIComponent(e.target.q.value); };</script>"""
write(os.path.join(SITE_DIR, "404.html"), HEAD + NOT_FOUND + FOOT)
# Sitemap: give every URL a last-modified date (club data date; blog posts use their own date).
_sm = os.path.join(SITE_DIR, "sitemap.xml")
if os.path.exists(_sm):
    import datetime as _dt
    _asof = json.load(open(os.path.join(SITE_DIR, "data", "gyms.json"))).get("asOf", "")
    try:
        _day = _dt.datetime.strptime(_asof, "%d %b %Y").date().isoformat()
    except ValueError:
        _day = _dt.date.today().isoformat()
    def _lastmod(m):
        u = m.group(1)
        d = re.search(r"/blog/(\d{4}-\d{2}-\d{2})-", u)
        return f"<url><loc>{u}</loc><lastmod>{d.group(1) if d else _day}</lastmod></url>"
    write(_sm, re.sub(r"<url><loc>([^<]+)</loc></url>", _lastmod, open(_sm).read()))
print("built", os.path.normpath(SITE_DIR))
