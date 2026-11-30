"""Assemble the public website in ../site from the page templates.

    python tools/build_site.py

Brand name and options live in SITE below; change them here and rebuild.
"""
import json, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(HERE, "..", "site")

SITE = {
    "brand": "HYROX RDU",
    "tagline": "Find your HYROX club in the Triangle",
    "domain": "hyroxrdu.com",
    # Supabase project (Settings → API). The anon key is designed to be public; Row Level Security protects the data.
    # Set them as repository variables SUPABASE_URL and SUPABASE_ANON_KEY (Settings → Secrets and variables → Actions → Variables).
    "supabaseUrl": os.environ.get("SUPABASE_URL", ""),
    "supabaseAnonKey": os.environ.get("SUPABASE_ANON_KEY", ""),
    "tiles": True,          # real street map tiles (Esri gray canvas, OpenStreetMap data) on the public site
    "raceUrl": "race/",
}

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#000000">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%23000000'/%3E%3Cg fill='%23ffed00'%3E%3Crect x='5' y='8' width='3' height='16'/%3E%3Crect x='13' y='8' width='3' height='16'/%3E%3Crect x='21' y='8' width='3' height='16'/%3E%3C/g%3E%3Cg fill='%23f4f6f2'%3E%3Crect x='9' y='8' width='3' height='16'/%3E%3Crect x='17' y='8' width='3' height='16'/%3E%3Crect x='25' y='8' width='2' height='16'/%3E%3C/g%3E%3C/svg%3E">
</head>
<body>
"""
FOOT = "\n</body>\n</html>\n"


def read(name):
    return open(os.path.join(HERE, name), encoding="utf-8").read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


CONFIG_TAG = f"<script>window.SITE = {json.dumps(SITE)};</script>"

# Shared assets and custom domain
shutil.copytree(os.path.join(HERE, "assets"), os.path.join(SITE_DIR, "assets"), dirs_exist_ok=True)
shutil.copytree(os.path.join(HERE, "img"), os.path.join(SITE_DIR, "img"), dirs_exist_ok=True)
if SITE.get("domain"):
    write(os.path.join(SITE_DIR, "CNAME"), SITE["domain"] + "\n")

# Account and gym-owner pages
for name in ("account", "owners", "privacy"):
    sub = read(f"{name}.tpl.html").replace("<!--SITE_CONFIG-->", CONFIG_TAG)
    write(os.path.join(SITE_DIR, name, "index.html"), HEAD + sub + FOOT)

# Club finder (home page)
page = read("gyms_page.tpl.html")
page = page.replace("/*LEAFLET_CSS*/", read("leaflet.css") + "\n" + read("mc.css"))
page = page.replace("<!--SITE_CONFIG-->", "")
page = page.replace("<script>window.SITE = Object.assign(", f"<script>window.SITE = {json.dumps(SITE)}; window.SITE = Object.assign(", 1)
page = page.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
write(os.path.join(SITE_DIR, "index.html"), HEAD + page + FOOT)

# Race analyser
race = read("race_page.tpl.html")
race = race.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
race = race.replace("<title>Hyrox Race Insights</title>", f"<title>Race analyser · {SITE['brand']}</title>")
race = race.replace("family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700", "family=Inter:wght@400;500;600;700&family=Archivo:wght@700;800;900")
race = race.replace('--font-display: "Space Grotesk", "Inter", system-ui, sans-serif;', '--font-display: "Archivo", "Arial Black", system-ui, sans-serif;')
# Race-day theme: one committed dark look with race yellow, matching the club finder.
RACE_THEME = """
:root:root, :root:root[data-theme] {
  --bg: #0b0b0b; --surface: #161616; --fg: #ffffff; --muted: #a3a3a3; --line: #2e2e2e;
  --ink: #ffed00; --ink-fg: #000000; --faster: #338ced; --slower: #eb6263; --neutral: #6b6b6b; --mark: #ffed00;
  color-scheme: dark;
}
h1, h2, h3 { font-weight: 900; }
.panel { border-radius: 6px; }
.sitebar { border-bottom-color: #ffed00 !important; }
.sitebar .s i { background: #ffed00 !important; } .sitebar .s i:nth-child(even) { background: #ffffff !important; }
.stats { border-top-color: #ffed00; }
select, input[type=text] { border-radius: 4px; }
"""
race = race.replace("</style>", RACE_THEME + ".savebtn { margin-left: auto; border-radius: 999px; border: 1.5px solid #ffed00; background: #ffed00; color: #000; font-weight: 800; padding: 8px 16px; cursor: pointer; font: inherit; font-weight: 800; }\n</style>", 1)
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
                    ".sitebar .b { font-family: var(--font-display); font-size: 19px; font-weight: 900; text-transform: uppercase; display: flex; align-items: center; gap: 8px; }\n"
                    ".sitebar .s { display: grid; grid-template-columns: repeat(16, 1fr); gap: 2px; width: 48px; height: 16px; }\n"
                    ".sitebar .s i { background: #0b7a55; border-radius: 1px; } .sitebar .s i:nth-child(even) { background: var(--fg); }\n"
                    ".sitebar nav { margin-left: auto; display: flex; gap: 14px; }")
race = race.replace('<div class="wrap">\n  <header>',
                    f'<div class="wrap">\n  <div class="sitebar"><a class="b" href="../"><span class="s" aria-hidden="true">{"<i></i>" * 16}</span>{SITE["brand"]}</a>'
                    '<nav><a href="../">Club finder</a><a href="./" aria-current="page">Race analyser</a></nav></div>\n  <header>', 1)
race = race.replace("Analysis from <a href=\"https://github.com/jermrox/hyrox-race-insights\">Hyrox Race Insights</a>.",
                    "Analysis from <a href=\"https://github.com/jermrox/hyrox-race-insights\">Hyrox Race Insights</a>; results refresh weekly.")
race = race.replace("<h1>Hyrox Race Insights</h1>", "<h1>Race analyser</h1>")
race = race.replace("Seasons 8–9, ", "the latest two seasons, ")
race = re.sub(r"snapshot of \d+ \w+ \d{4}", "refreshed weekly", race)
race = race.replace('<a href="./" aria-current="page">Race analyser</a></nav>', '<a href="./" aria-current="page">Race analyser</a><a href="../account/">My account</a></nav>')
write(os.path.join(SITE_DIR, "race", "index.html"), HEAD + race + SAVE_JS + FOOT)
print("built", os.path.normpath(SITE_DIR))
