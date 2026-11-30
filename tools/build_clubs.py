"""One static page per club at site/clubs/<slug>/index.html.

Called from build_site.py. Each page carries everything the club finder knows about the club,
with big links to the club's own website, phone, directions, socials and booking page, so a
club can be shared, bookmarked and found by search engines.
"""
import html, json, math, os, re

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
AMEN = {"showers": "Showers", "parking": "Parking", "lockers": "Lockers", "towels": "Towels", "wifi": "Wi-Fi", "bikeStorage": "Bike storage", "mats": "Mats"}
SPEC = {"beginnerFriendly": "Beginner friendly", "seniors": "Seniors", "LGBTQ+": "LGBTQ+ friendly", "adaptive": "Adaptive athletes",
        "childPrograms": "Kids programs", "postNatal": "Postnatal", "womenOnlySessions": "Women-only sessions"}
SOCIAL = [("instagram", "Instagram", "https://www.instagram.com/{}/"), ("facebook", "Facebook", "https://www.facebook.com/{}"),
          ("tiktok", "TikTok", "https://www.tiktok.com/@{}"), ("youtube", "YouTube", "https://www.youtube.com/@{}")]


def slug(name):
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", name.lower()))


e = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def fmt_phone(p):
    return f"({p[:3]}) {p[3:6]}-{p[6:]}" if p and len(p) == 10 else (p or "")


def fmt_time(t):
    h, m = map(int, t.split(":"))
    h = 0 if h == 24 else h
    ap = "PM" if h >= 12 else "AM"
    hh = h % 12 or 12
    return f"{hh}:{m:02d} {ap}" if m else f"{hh} {ap}"


def fmt_slot(s):
    a, b = s.split("-")
    return f"{fmt_time(a)} – {fmt_time(b)}"


def src_label(u):
    m = re.match(r"https?://(www\.)?([^/?#]+)(/[^?#]*)?", u or "")
    if not m:
        return u
    path = (m.group(3) or "").rstrip("/")
    return m.group(2) + path


def miles(a, b):
    R, r = 3958.8, math.radians
    dlat, dlng = r(b[0] - a[0]), r(b[1] - a[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def type_label(t):
    return re.sub(r"^Also (a|an) ", "", t).replace("Independent HYROX gym", "Independent")


CSS = """
.crumbs { font-size: 14px; color: var(--muted); display: flex; gap: 8px; flex-wrap: wrap; }
.crumbs a { color: var(--muted); text-decoration: none; } .crumbs a:hover { color: var(--fg); text-decoration: underline; }
.clubhero { display: grid; gap: 14px; padding: 28px; border-radius: 24px; background: var(--surface); border: 1px solid var(--line); position: relative; overflow: hidden; }
.clubhero::after { content: ""; position: absolute; right: -60px; top: -60px; width: 220px; height: 220px; background: var(--accent); transform: skewX(-18deg); opacity: 0.9; border-radius: 0 0 0 40px; }
.clubhero > * { position: relative; z-index: 1; max-width: 760px; }
.clubhero h1 { font-size: clamp(44px, 7vw, 88px); }
.tags { display: flex; flex-wrap: wrap; gap: 6px; }
.tag { font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 999px; background: var(--raised); border: 1px solid var(--line); color: var(--muted); }
.tag.official { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
.where { font-size: 17px; color: var(--muted); }
.status { font-weight: 700; } .status.open { color: var(--ok); }
.acts { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 10px; }
.act { display: flex; align-items: center; gap: 10px; padding: 16px 18px; border-radius: 14px; background: var(--raised); border: 1px solid var(--line); color: var(--fg); text-decoration: none; font-weight: 700; font-size: 15px; cursor: pointer; font-family: inherit; transition: transform 0.15s, border-color 0.15s; }
.act:hover { border-color: var(--accent); transform: translateY(-2px); }
.act .i { width: 22px; height: 22px; flex: none; }
.act small { display: block; font-weight: 500; font-size: 12px; color: var(--muted); }
.act.primary { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
.act.primary small { color: rgb(13 12 17 / 0.7); }
.offers { list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }
.offers li { padding: 14px 16px; border-radius: 12px; background: var(--raised); border-left: 4px solid var(--accent); font-weight: 600; }
.offers.p li { border-left-color: #8ab4ff; }
.offers a { font-size: 12px; font-weight: 500; color: var(--muted); }
.kv { display: grid; grid-template-columns: 110px minmax(0, 1fr); gap: 10px 14px; margin: 0; }
.kv dt { color: var(--muted); font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; padding-top: 2px; }
.kv dd { margin: 0; overflow-wrap: anywhere; } .kv a { color: var(--fg); }
.hours span { padding: 4px 0; } .hours .today { color: var(--accent); font-weight: 800; }
.near { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.near a { display: flex; justify-content: space-between; gap: 12px; padding: 12px 14px; border-radius: 12px; background: var(--raised); text-decoration: none; border: 1px solid transparent; }
.near a:hover { border-color: var(--accent); }
.near b { font-weight: 700; } .near span { color: var(--muted); font-size: 13px; white-space: nowrap; }
.desc { white-space: pre-line; color: #d8d8de; }
@media (max-width: 760px) { .clubhero { padding: 22px; } .clubhero::after { width: 70px; height: 70px; right: -30px; top: -30px; } .acts { grid-template-columns: repeat(2, minmax(0, 1fr)); } .act { padding: 14px; font-size: 14px; } }
"""

ICON = {
    "web": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/></svg>',
    "call": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2"/></svg>',
    "dir": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/></svg>',
    "book": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
    "mail": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "social": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>',
    "map": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 4-6 2v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/></svg>',
    "hx": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 20 10 4h4l-6 16zM14 20l6-16"/></svg>',
    "share": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
}


def act(href, icon, label, sub="", primary=False, ext=True):
    target = ' target="_blank" rel="noopener"' if ext else ""
    return f'<a class="act{" primary" if primary else ""}" href="{e(href)}"{target}>{ICON[icon]}<span>{e(label)}{f"<small>{e(sub)}</small>" if sub else ""}</span></a>'


def page(g, gyms, asof, home, suffix):
    s = slug(g["name"])
    addr = f'{g["street"]}, {g["city"]}, NC {g.get("zip") or ""}'.strip()
    dirs = f'https://www.google.com/maps/dir/?api=1&destination={g["lat"]},{g["lng"]}'
    acts = []
    if g.get("website"):
        acts.append(act(g["website"], "web", "Learn more", src_label(g["website"]).split("/")[0], primary=True))
    if g.get("bookingUrl"):
        acts.append(act(g["bookingUrl"], "book", "Book a class", "Club's booking page"))
    if g.get("phone"):
        acts.append(act(f'tel:+1{g["phone"]}', "call", "Call", fmt_phone(g["phone"]), ext=False))
    acts.append(act(dirs, "dir", "Directions", g["city"]))
    for k, label, url in SOCIAL:
        if g.get(k):
            acts.append(act(url.format(g[k]), "social", label, ("@" if k != "facebook" else "") + g[k]))
    if g.get("email"):
        acts.append(act(f'mailto:{g["email"]}', "mail", "Email", g["email"], ext=False))
    acts.append(act(f"{home}#{s}", "map", "See on the map", "Club finder", ext=False))
    if g.get("finderUrl"):
        acts.append(act(g["finderUrl"], "hx", "HYROX listing", "Official finder"))
    acts.append(f'<button class="act" type="button" id="share">{ICON["share"]}<span>Share<small>Copy the link</small></span></button>')

    sec = []
    if g["deals"]:
        sec.append('<section class="card"><h2>Intro deals</h2><ul class="offers">' + "".join(
            f'<li>{e(d["text"])}<br><a href="{e(d["source"])}" target="_blank" rel="noopener">Source: {e(src_label(d["source"]))}</a></li>' for d in g["deals"]) + "</ul></section>")
    pr = ('<ul class="offers p">' + "".join(f'<li>{e(p["text"])}<br><a href="{e(p["source"])}" target="_blank" rel="noopener">Source: {e(src_label(p["source"]))}</a></li>' for p in g["prices"]) + "</ul>"
          if g["prices"] else f'<p class="muted">{"This club does not publish prices online. Call or message them for membership rates." if g.get("website") else "No website found for this club yet."}</p>')
    sec.append(f'<section class="card"><h2>Prices and packages</h2>{pr}<p class="note">From the club\'s own website, checked {e(asof)}. Prices change, so confirm with the club.</p></section>')

    kv = [f'<dt>Address</dt><dd>{e(addr)}<br><a href="{e(dirs)}" target="_blank" rel="noopener">Get directions</a></dd>']
    if g.get("phone"):
        kv.append(f'<dt>Phone</dt><dd><a href="tel:+1{e(g["phone"])}">{e(fmt_phone(g["phone"]))}</a></dd>')
    if g.get("email"):
        kv.append(f'<dt>Email</dt><dd><a href="mailto:{e(g["email"])}">{e(g["email"])}</a></dd>')
    if g.get("website"):
        kv.append(f'<dt>Website</dt><dd><a href="{e(g["website"])}" target="_blank" rel="noopener">{e(src_label(g["website"]))}</a></dd>')
    for k, label, url in SOCIAL:
        if g.get(k):
            kv.append(f'<dt>{label}</dt><dd><a href="{e(url.format(g[k]))}" target="_blank" rel="noopener">{"@" if k != "facebook" else ""}{e(g[k])}</a></dd>')
    sec.append(f'<section class="card"><h2>Contact</h2><dl class="kv">{"".join(kv)}</dl></section>')

    if g.get("hours"):
        rows = "".join(f'<span data-day="{d}">{d.capitalize()}</span><span data-day="{d}">{", ".join(fmt_slot(x) for x in g["hours"].get(d, [])) or "Closed"}</span>' for d in DAYS)
        sec.append(f'<section class="card"><h2>Opening hours</h2><div class="hours">{rows}</div></section>')
    if g.get("specialities"):
        sec.append('<section class="card"><h2>Good for</h2><div class="tags">' + "".join(f'<span class="tag">{e(SPEC.get(k, k))}</span>' for k in g["specialities"]) + "</div></section>")
    amen = [AMEN.get(k, k) for k, v in (g.get("amenities") or {}).items() if v]
    if amen:
        sec.append('<section class="card"><h2>Amenities</h2><div class="tags">' + "".join(f'<span class="tag">{e(a)}</span>' for a in amen) + "</div></section>")
    if g.get("description"):
        sec.append(f'<section class="card"><h2>About the club</h2><p class="desc">{e(g["description"])}</p></section>')

    near = sorted((x for x in gyms if x["id"] != g["id"]), key=lambda x: miles((g["lat"], g["lng"]), (x["lat"], x["lng"])))[:5]
    sec.append('<section class="card"><h2>Nearby clubs</h2><ul class="near">' + "".join(
        f'<li><a href="../{slug(x["name"])}/{suffix}"><b>{e(x["name"])}</b><span>{miles((g["lat"], g["lng"]), (x["lat"], x["lng"])):.1f} mi · {e(x["city"])}</span></a></li>' for x in near) + "</ul></section>")

    tags = '<span class="tag official">Official HYROX Training Club</span>' + ('<span class="tag">HTCx certified</span>' if g.get("htcx") else "") + f'<span class="tag">{e(type_label(g["type"]))}</span>'
    ld = {"@context": "https://schema.org", "@type": "SportsActivityLocation", "name": g["name"],
          "address": {"@type": "PostalAddress", "streetAddress": g["street"], "addressLocality": g["city"], "addressRegion": "NC", "postalCode": g.get("zip") or ""},
          "geo": {"@type": "GeoCoordinates", "latitude": g["lat"], "longitude": g["lng"]}}
    if g.get("phone"):
        ld["telephone"] = "+1" + g["phone"]
    if g.get("website"):
        ld["url"] = g["website"]
    same = [url.format(g[k]) for k, _, url in SOCIAL if g.get(k)]
    if same:
        ld["sameAs"] = same
    deal = f' Intro offer: {g["deals"][0]["text"]}.' if g["deals"] else ""
    meta = f'{g["name"]} is an official HYROX Training Club in {g["city"]}, NC. Address, phone, hours, prices and links.{deal}'

    return f"""<title>{e(g["name"])} · HYROX club in {e(g["city"])}, NC · HYROX RDU</title>
<meta name="description" content="{e(meta[:300])}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Hanken+Grotesk:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="../../assets/site.css">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld).replace("</", "<\\/")}</script>

<header class="topnav gut"><nav class="navpill wrap" aria-label="Main">
  <a class="brand" href="{home}"><img src="../../brand/hyroxrdu-wordmark-on-light-800.png" alt="HYROX RDU" width="800" height="95" style="height:28px;width:auto;display:block"></a>
  <div class="navlinks"><a href="{home}#clubs">All clubs</a><a href="{home}account/{suffix}">Account</a></div>
</nav></header>

<main class="gut"><div class="wrap" style="display:grid;gap:22px">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{home}#clubs">All clubs</a><span aria-hidden="true">/</span><span>{e(g["county"])} County</span><span aria-hidden="true">/</span><span aria-current="page">{e(g["name"])}</span></nav>
  <section class="clubhero">
    <div class="tags">{tags}</div>
    <h1>{e(g["name"])}</h1>
    <div class="where">{e(addr)} · {e(g["county"])} County</div>
    <div class="status" id="status" hidden></div>
    <div class="acts">{"".join(acts)}</div>
  </section>
  <div class="grid2">{"".join(sec)}</div>
  <p class="note">Own this club? <a href="{home}owners/{suffix}">Claim your listing</a> to update prices, offers and hours.</p>
</div></main>

<footer class="gut"><div class="wrap">HYROX RDU is an independent community guide and is not affiliated with HYROX. Club details come from the official HYROX finder and each club's own website.</div></footer>
<div class="toast" id="toast" role="status" hidden></div>
<script>
(() => {{
  const H = {json.dumps(g.get("hours") or None)};
  const D = ["sunday","monday","tuesday","wednesday","thursday","friday","saturday"];
  const now = new Date(), today = D[now.getDay()], mins = now.getHours() * 60 + now.getMinutes();
  document.querySelectorAll(`[data-day="${{today}}"]`).forEach(x => x.classList.add("today"));
  if (H) {{
    const toM = t => {{ const [a, b] = t.split(":").map(Number); return a * 60 + b; }};
    const open = (H[today] || []).some(s => {{ const [a, b] = s.split("-"); return mins >= toM(a) && mins < (toM(b) || 1440); }});
    const st = document.getElementById("status"); st.hidden = false; st.className = "status" + (open ? " open" : "");
    st.textContent = open ? "Open now" : "Closed right now";
  }}
  const toast = m => {{ const t = document.getElementById("toast"); t.textContent = m; t.hidden = false; setTimeout(() => t.hidden = true, 2200); }};
  document.getElementById("share").onclick = async () => {{
    try {{ if (navigator.share) {{ await navigator.share({{ title: {json.dumps(g["name"])}, url: location.href }}); return; }} }} catch {{}}
    try {{ await navigator.clipboard.writeText(location.href); toast("Link copied"); }} catch {{ toast(location.href); }}
  }};
}})();
</script>
"""


def build(site_dir, head, home="../../", suffix=""):
    data = json.load(open(os.path.join(site_dir, "data", "gyms.json"), encoding="utf-8"))
    gyms = data["gyms"]
    slugs = [slug(g["name"]) for g in gyms]
    assert len(set(slugs)) == len(slugs), "two clubs share a page address"
    for g in gyms:
        h = head.replace('<meta property="og:title" content="HYROX RDU">', f'<meta property="og:title" content="{e(g["name"])} · HYROX RDU">')
        out = os.path.join(site_dir, "clubs", slug(g["name"]), "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(h + page(g, gyms, data["asOf"], home, suffix) + "\n</body>\n</html>\n")
    return len(gyms)
