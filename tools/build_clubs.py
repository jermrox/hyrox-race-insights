"""Static pages for search: one per club (/clubs/<name>/), one per city (/cities/<city>/),
a directory of every club (/clubs/), plus sitemap.xml and robots.txt.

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
.plans { width: 100%; border-collapse: collapse; }
.plans th, .plans td { padding: 12px 0; border-bottom: 1px solid var(--line); text-align: left; font-weight: 600; vertical-align: top; }
.plans td { text-align: right; white-space: nowrap; font-family: var(--font-display); font-weight: 400; font-size: 24px; color: var(--accent); padding-left: 14px; }
.plans tr:last-child th, .plans tr:last-child td { border-bottom: 0; }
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


.sitesearch { position: relative; flex: 1 1 220px; max-width: 360px; margin-left: 8px; }
.sitesearch input { background: #f1f1f4; color: #0d0c11; border: 1px solid transparent; border-radius: 999px; padding: 10px 14px 10px 38px; font-size: 14px; }
.sitesearch input:focus { outline: none; border-color: #0d0c11; background: #fff; }
.sitesearch::before { content: ""; position: absolute; left: 14px; top: 50%; width: 13px; height: 13px; border: 2px solid #6b6b75; border-radius: 50%; transform: translateY(-62%); pointer-events: none; }
.sitesearch::after { content: ""; position: absolute; left: 26px; top: 58%; width: 6px; height: 2px; background: #6b6b75; transform: rotate(45deg); pointer-events: none; }
.sresults { position: absolute; z-index: 300; top: calc(100% + 8px); left: 0; right: 0; min-width: 280px; background: #fff; color: #0d0c11; border-radius: 14px; box-shadow: 0 20px 50px rgb(0 0 0 / 0.45); padding: 6px; max-height: 380px; overflow-y: auto; }
.sresults a { display: grid; grid-template-columns: 44px minmax(0, 1fr) auto; gap: 8px; align-items: baseline; padding: 9px 10px; border-radius: 10px; text-decoration: none; color: inherit; font-size: 14px; }
.sresults a:hover, .sresults a[aria-selected=true] { background: #f1f1f4; }
.sresults .k { font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: #6b6b75; }
.sresults .n { font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sresults .m { font-size: 12px; color: #6b6b75; white-space: nowrap; }
.sresults a.all { display: block; font-weight: 700; border-top: 1px solid #ececf1; margin-top: 4px; }
.hxband { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 16px; align-items: center; padding: 18px 20px; border-radius: 16px; background: var(--accent); color: var(--accent-fg); text-decoration: none; }
.hxband b { font-family: var(--font-display); font-size: 30px; font-weight: 400; line-height: 1; }
.hxband span { font-weight: 600; } .hxband .go { font-weight: 800; white-space: nowrap; }
.quote { border-left: 4px solid var(--accent); padding: 4px 0 4px 16px; font-size: 18px; line-height: 1.5; margin: 0; }
.ask { display: grid; gap: 10px; }
.ask .row2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.status { display: inline-block; font-weight: 700; padding: 5px 12px; border-radius: 999px; background: var(--raised); justify-self: start; font-size: 14px; }
.status.open { color: #0d0c11; background: var(--ok); }
.ownernote { font-size: 13px; font-weight: 700; color: var(--ok); }
.act[aria-pressed=true] { border-color: var(--accent); }
.lede { font-size: 19px; color: #d8d8de; max-width: 680px; margin: 0; }
.btnrow { display: flex; gap: 10px; flex-wrap: wrap; }
.cgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.ccard { display: grid; gap: 8px; align-content: start; padding: 20px; border-radius: 18px; background: var(--surface); border: 1px solid var(--line); text-decoration: none; transition: border-color 0.15s, transform 0.15s; }
.ccard:hover { border-color: var(--accent); transform: translateY(-3px); }
.ccard { position: relative; } .ccard .cover { position: absolute; inset: 0; z-index: 1; border-radius: 18px; } .ccard .cmpbtn, .ccard a.pillbtn { position: relative; z-index: 2; }
.ccard .cmpbtn { color: var(--fg); border-color: var(--line); }
.ccard h3 { font-size: 28px; } .ccard .a { color: var(--muted); font-size: 14px; }
.ccard .d { color: var(--accent); font-weight: 700; font-size: 14px; }
.ccard .more { font-weight: 800; font-size: 14px; margin-top: 4px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { padding: 8px 14px; border-radius: 999px; background: var(--surface); border: 1px solid var(--line); text-decoration: none; font-weight: 700; font-size: 14px; }
.chip:hover { border-color: var(--accent); } .chip span { color: var(--muted); font-weight: 500; margin-left: 4px; }
.dir h2 { font-size: 40px; margin-top: 10px; scroll-margin-top: 110px; }
.dirlist { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 8px; }
.dirlist a { display: grid; gap: 2px; padding: 14px 16px; border-radius: 12px; background: var(--surface); border: 1px solid var(--line); text-decoration: none; }
.dirlist a:hover { border-color: var(--accent); } .dirlist b { font-weight: 700; } .dirlist span { color: var(--muted); font-size: 13px; } .dirlist .d { color: var(--accent); }
.clubhero > .acts, .clubhero > .lede + .btnrow { max-width: none; }
@media (max-width: 760px) { .navpill { flex-wrap: wrap; row-gap: 4px; } .navpill .navlinks { margin-left: auto; } .navlinks a { padding: 8px 6px; font-size: 13px; } .navlinks a:nth-child(2), .navlinks a:last-child { display: none; } .clubhero h1 { font-size: clamp(40px, 12vw, 64px); } .where { font-size: 15px; } .lede { font-size: 16px; } .sitesearch { order: 3; flex-basis: 100%; max-width: none; margin: 4px 0 2px; } .hxband { grid-template-columns: minmax(0, 1fr); } .ask .row2 { grid-template-columns: minmax(0, 1fr); } .cgrid { grid-template-columns: minmax(0, 1fr); } }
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
    "hyrox": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M5 4l14 16M19 4 5 20"/></svg>',
    "trial": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 12v9H4v-9M2 7h20v5H2zM12 21V7M12 7S9 2 6.5 3.5 8 7 12 7zm0 0s3-5 5.5-3.5S16 7 12 7z"/></svg>',
    "clock": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "save": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"/></svg>',
    "share": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
}




def act(href, icon, label, sub="", primary=False, ext=True, attrs=""):
    target = ' target="_blank" rel="noopener"' if ext else ""
    return f'<a class="act{" primary" if primary else ""}" href="{e(href)}"{target}{attrs}>{ICON[icon]}<span>{e(label)}{f"<small>{e(sub)}</small>" if sub else ""}</span></a>'


def book_label(u):
    return ("Memberships & pricing", "Their membership page") if re.search(r"(pric|rate|member|join|plan)", u, re.I) else ("Book a class", "Their booking page")


FONTS = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Hanken+Grotesk:wght@400;500;600;700;800&display=swap">"""


def nav(root, suffix, current=""):
    cur = lambda k: ' aria-current="page"' if k == current else ""
    return f"""<header class="topnav gut"><nav class="navpill wrap" aria-label="Main">
  <a class="brand" href="{root}"><img src="{root}brand/hyroxnc-wordmark-on-light-800.png" alt="HYROX NC home" width="800" height="100" style="height:28px;width:auto;display:block"></a>
  <form class="sitesearch" role="search" data-base="{root}" data-suffix="{suffix}"><input type="search" placeholder="Search clubs or cities" aria-label="Search clubs or cities" autocomplete="off" aria-expanded="false"><div class="sresults" role="listbox" hidden></div></form>
  <div class="navlinks"><a href="{root}insights/{suffix}"{cur("insights")}>Index</a><a href="{root}#clubs">Map</a><a href="{root}clubs/{suffix}"{cur("dir")}>All clubs</a><a href="{root}results/"{cur("results")}>Results</a><a href="{root}blog/{suffix}"{cur("blog")}>Blog</a><a href="{root}account/{suffix}">Account</a></div>
</nav></header>"""


FOOTER = """<footer class="gut"><div class="wrap">HYROX NC is an independent community guide and is not affiliated with HYROX. Club details come from the official HYROX finder and each club's own website. <a href="/resources/">Open HYROX data</a> · <a href="/race/courses/">Course comparison</a> · <a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a></div></footer>
<div class="toast" id="toast" role="status" hidden></div>"""


def club_page(g, gyms, asof, root, suffix, config):
    s = slug(g["name"])
    L = g.get("links") or {}
    addr = f'{g["street"]}, {g["city"]}, NC {g.get("zip") or ""}'.strip()
    dirs = f'https://www.google.com/maps/dir/?api=1&destination={g["lat"]},{g["lng"]}'
    acts = []
    if g.get("website"):
        acts.append(act(g["website"], "web", "Visit their website", src_label(g["website"]).split("/")[0], primary=True, attrs=" data-website"))
    if L.get("trial"):
        acts.append(act(L["trial"], "trial", "Try a class", "Intro, trial or drop-in"))
    if g.get("bookingUrl") and not L.get("book"):
        acts.append(act(g["bookingUrl"], "book", "Book a class", "Their booking page", attrs=" data-book"))
    if L.get("book"):
        acts.append(act(L["book"], "book", *book_label(L["book"]), attrs=" data-book"))
    if L.get("schedule"):
        acts.append(act(L["schedule"], "clock", "Class schedule", "Times and classes"))
    if g.get("phone"):
        acts.append(act(f'tel:+1{g["phone"]}', "call", "Call", fmt_phone(g["phone"]), ext=False, attrs=" data-phone"))
    acts.append(act(dirs, "dir", "Directions", g["city"]))
    for k, label, url in SOCIAL:
        if g.get(k):
            acts.append(act(url.format(g[k]), "social", label, ("@" if k != "facebook" else "") + g[k]))
    if g.get("email"):
        acts.append(act(f'mailto:{g["email"]}', "mail", "Email", g["email"], ext=False))
    if L.get("contact"):
        acts.append(act(L["contact"], "mail", "Contact page", "On their website"))
    acts.append(act(f"{root}#{s}", "map", "See on the map", "Club finder", ext=False))
    if g.get("finderUrl"):
        acts.append(act(g["finderUrl"], "hx", "HYROX listing", "Official finder"))
    acts.append(f'<button class="act" type="button" id="save" aria-pressed="false" data-account="{root}account/{suffix}">{ICON["save"]}<span><span id="saveT">Save club</span><small>To your account</small></span></button>')
    acts.append(f'<button class="act cmpbtn" type="button" data-compare="{e(g["id"])}" data-name="{e(g["name"])}">+ Compare</button>')
    acts.append(f'<button class="act" type="button" id="share">{ICON["share"]}<span>Share<small>Copy the link</small></span></button>')

    hx = (f'<a class="hxband" href="{e(L["hyrox"])}" target="_blank" rel="noopener"><b>HYROX at {e(g["name"])}</b>'
          f'<span>Their HYROX classes, programming and race prep, on their own website.</span><span class="go">Open their HYROX page →</span></a>') if L.get("hyrox") else ""

    sec = []
    sec.append(f'<section class="card" id="dealsSec"{"" if g["deals"] else " hidden"}><h2>Intro deals</h2><ul class="offers" id="deals">' + "".join(
        f'<li>{e(d["text"])}<br><a href="{e(d["source"])}" target="_blank" rel="noopener">Source: {e(src_label(d["source"]))}</a></li>' for d in g["deals"]) + "</ul></section>")
    st = g.get("plansStatus", "unreviewed")
    memb = f' <a href="{e(L["book"])}" target="_blank" rel="noopener">Their membership page →</a>' if L.get("book") else ""
    if st == "verified" and g.get("plans"):
        pr = ('<table class="plans"><tbody>' + "".join(f'<tr><th scope="row">{e(p["name"])}</th><td>{e(p["label"])}</td></tr>' for p in g["plans"]) + "</tbody></table>"
              f'<p class="note">✓ Checked {e(g.get("plansChecked", asof))} against <a href="{e(g["plansSource"])}" target="_blank" rel="noopener">{e(src_label(g["plansSource"]))}</a>. Prices change, so confirm with the club before you sign up. <a href="#askForm">Spot a wrong price?</a></p>')
    else:
        msg = {"chain": "Pricing is set by each studio. The brand's website shows national offers that may not match this location, so we don't list them. Ask the studio for its rates.",
               "held": "We found prices on their website but couldn't confirm they're current, so we're not showing them yet.",
               "none-published": "This club doesn't publish membership prices online. Call or message them for rates.",
               "no-website": "No website found for this club yet. Call them for membership rates.",
               "unreachable": "We couldn't reach this club's website to check prices. Call or message them for rates."}.get(st, "We haven't verified this club's prices yet. Call or message them for rates.")
        pr = f'<p class="muted">{msg}{memb}</p>'
    sec.append(f'<section class="card"><h2>Membership prices</h2><div id="prices">{pr}</div></section>')

    kv = [f'<dt>Address</dt><dd>{e(addr)}<br><a href="{e(dirs)}" target="_blank" rel="noopener">Get directions</a></dd>']
    if g.get("phone"):
        kv.append(f'<dt>Phone</dt><dd><a href="tel:+1{e(g["phone"])}" data-phone>{e(fmt_phone(g["phone"]))}</a></dd>')
    if g.get("email"):
        kv.append(f'<dt>Email</dt><dd><a href="mailto:{e(g["email"])}">{e(g["email"])}</a></dd>')
    if g.get("website"):
        kv.append(f'<dt>Website</dt><dd><a href="{e(g["website"])}" target="_blank" rel="noopener" data-website>{e(src_label(g["website"]))}</a></dd>')
    for k, label, url in SOCIAL:
        if g.get(k):
            kv.append(f'<dt>{label}</dt><dd><a href="{e(url.format(g[k]))}" target="_blank" rel="noopener">{"@" if k != "facebook" else ""}{e(g[k])}</a></dd>')
    sec.append(f'<section class="card"><h2>Contact</h2><dl class="kv">{"".join(kv)}</dl></section>')

    rows = "".join(f'<span data-day="{d}">{d.capitalize()}</span><span data-day="{d}">{", ".join(fmt_slot(x) for x in (g.get("hours") or {}).get(d, [])) or "Closed"}</span>' for d in DAYS)
    sec.append(f'<section class="card"{"" if g.get("hours") else " hidden"}><h2>Opening hours</h2><div class="hours" id="hours">{rows}</div></section>')

    blurb = g.get("siteBlurb")
    if blurb and g.get("website"):
        sec.append(f'<section class="card"><h2>In their words</h2><blockquote class="quote">{e(blurb)}</blockquote><a class="note" href="{e(g["website"])}" target="_blank" rel="noopener">From {e(src_label(g["website"]).split("/")[0])} →</a></section>')
    sec.append(f'<section class="card" id="aboutSec"{"" if g.get("description") else " hidden"}><h2>About the club</h2><p class="desc" id="about">{e(g.get("description") or "")}</p></section>')
    if g.get("specialities"):
        sec.append('<section class="card"><h2>Good for</h2><div class="tags">' + "".join(f'<span class="tag">{e(SPEC.get(k, k))}</span>' for k in g["specialities"]) + "</div></section>")
    amen = [AMEN.get(k, k) for k, v in (g.get("amenities") or {}).items() if v]
    if amen:
        sec.append('<section class="card"><h2>Amenities</h2><div class="tags">' + "".join(f'<span class="tag">{e(a)}</span>' for a in amen) + "</div></section>")

    sec.append(f"""<section class="card"><h2>Ask {e(g["name"])}</h2><p class="note">Questions about classes, HYROX coaching or the intro offer? Send it here.</p>
<form class="ask" id="askForm" novalidate>
  <div class="row2"><input id="askName" placeholder="Your name" autocomplete="name" maxlength="120" aria-label="Your name"><input id="askEmail" type="email" required placeholder="you@example.com" autocomplete="email" aria-label="Your email"></div>
  <textarea id="askMsg" rows="3" maxlength="1500" placeholder="Hi! Do you run HYROX classes for beginners?" aria-label="Your question"></textarea>
  <div class="row"><button class="pillbtn accent" type="submit">Send question</button><span class="formnote" id="askNote" aria-live="polite"></span></div>
</form></section>""")

    near = sorted((x for x in gyms if x["id"] != g["id"]), key=lambda x: miles((g["lat"], g["lng"]), (x["lat"], x["lng"])))[:6]
    sec.append('<section class="card"><h2>Nearby clubs</h2><ul class="near">' + "".join(
        f'<li><a href="{root}clubs/{slug(x["name"])}/{suffix}"><b>{e(x["name"])}</b><span>{miles((g["lat"], g["lng"]), (x["lat"], x["lng"])):.1f} mi · {e(x["city"])}</span></a></li>' for x in near)
        + f'</ul><a class="note" href="{root}cities/{slug(g["city"])}/{suffix}">All HYROX clubs in {e(g["city"])} →</a></section>')

    tags = '<span class="tag official" id="featured" hidden>★ Featured club</span><span class="tag official">Official HYROX Training Club</span>' + ('<span class="tag">HTCx certified</span>' if g.get("htcx") else "") + f'<span class="tag">{e(type_label(g["type"]))}</span>'
    ld = {"@context": "https://schema.org", "@type": "SportsActivityLocation", "name": g["name"],
          "address": {"@type": "PostalAddress", "streetAddress": g["street"], "addressLocality": g["city"], "addressRegion": "NC", "postalCode": g.get("zip") or "", "addressCountry": "US"},
          "geo": {"@type": "GeoCoordinates", "latitude": g["lat"], "longitude": g["lng"]}}
    if g.get("phone"):
        ld["telephone"] = "+1" + g["phone"]
    if g.get("website"):
        ld["url"] = g["website"]
    same = [url.format(g[k]) for k, _, url in SOCIAL if g.get(k)]
    if same:
        ld["sameAs"] = same
    if g.get("hours"):
        ld["openingHoursSpecification"] = [{"@type": "OpeningHoursSpecification", "dayOfWeek": d.capitalize(), "opens": sl.split("-")[0], "closes": sl.split("-")[1]} for d in DAYS for sl in g["hours"].get(d, [])]
    crumbs_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "HYROX clubs", "item": f"https://{DOMAIN}/clubs/"},
        {"@type": "ListItem", "position": 2, "name": g["city"], "item": f"https://{DOMAIN}/cities/{slug(g['city'])}/"},
        {"@type": "ListItem", "position": 3, "name": g["name"], "item": f"https://{DOMAIN}/clubs/{s}/"}]}
    deal = f' Intro offer: {g["deals"][0]["text"]}.' if g["deals"] else ""
    meta = f'{g["name"]} is an official HYROX Training Club in {g["city"]}, NC. Address, phone, hours, prices, HYROX classes and links.{deal}'
    data = {k: g.get(k) for k in ("id", "name", "phone", "email", "website", "bookingUrl", "hours", "deals", "prices", "description", "instagram", "links")}

    return f"""<title>{e(g["name"])} · HYROX gym in {e(g["city"])}, NC · HYROX NC</title>
<meta name="description" content="{e(meta[:300])}">
<link rel="canonical" href="https://{DOMAIN}/clubs/{s}/">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld).replace("</", "<\\/")}</script>
<script type="application/ld+json">{json.dumps(crumbs_ld).replace("</", "<\\/")}</script>
<script type="application/json" id="gymdata">{json.dumps(data).replace("</", "<\\/")}</script>
{config}
<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js"></script>
<script src="{root}assets/rdu.js"></script>

{nav(root, suffix)}

<main class="gut"><div class="wrap" style="display:grid;gap:22px">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{root}clubs/{suffix}">All clubs</a><span aria-hidden="true">/</span><a href="{root}cities/{slug(g["city"])}/{suffix}">{e(g["city"])}</a><span aria-hidden="true">/</span><span aria-current="page">{e(g["name"])}</span></nav>
  <section class="clubhero">
    {logo_tile(g, root, "clogo lg")}
    <div class="tags">{tags}</div>
    <h1>{e(g["name"])}</h1>
    <div class="where">{e(addr)} · {e(g["county"])} County</div>
    <div class="status" id="status" hidden></div>
    <div class="ownernote" id="ownerNote" hidden>✓ Updated by the club</div>
    <div class="acts">{"".join(acts)}</div>
  </section>
  {hx}
  <div class="grid2">{"".join(sec)}</div>
  <p class="note">Own this club? <a href="{root}owners/{suffix}">Claim your listing</a> to update prices, offers and hours.</p>
</div></main>

{FOOTER}
<script>window.RDU_ROOT = {json.dumps(root)}; window.RDU_SUFFIX = {json.dumps(suffix)};</script>
<script src="{root}assets/search.js"></script>
<script src="{root}assets/compare.js"></script>
<script src="{root}assets/club.js"></script>
"""


def logo_tile(x, root, cls="clogo"):
    """The club's own logo (from its website) on a light or dark tile; empty when we have none."""
    lg = x.get("logo")
    if not lg:
        return ""
    return (f'<span class="{cls}{" lt" if lg.get("tone") == "light" else ""}"><img src="{root}{e(lg["src"])}" alt="{e(x["name"])} logo" '
            f'width="{lg.get("w", 200)}" height="{lg.get("h", 100)}" loading="lazy" decoding="async"></span>')


def club_card(x, root, suffix):
    L = x.get("links") or {}
    tags = (["HYROX classes"] if L.get("hyrox") else []) + (["Free trial"] if L.get("trial") else []) + (["Verified prices"] if x["prices"] else []) + [type_label(x["type"])]
    return (f'<div class="ccard"><a class="cover" href="{root}clubs/{slug(x["name"])}/{suffix}" aria-label="{e(x["name"])}"></a>{logo_tile(x, root, "clogo sm")}<h3>{e(x["name"])}</h3><span class="a">{e(x["street"])}, {e(x["city"])}</span>'
            + (f'<span class="d">{e(x["deals"][0]["text"][:110])}</span>' if x["deals"] else "")
            + '<span class="tags">' + "".join(f'<span class="tag">{e(t)}</span>' for t in tags) + '</span>'
            + f'<span class="row" style="justify-content:space-between"><span class="more">View club →</span><button class="pillbtn ghost small cmpbtn" type="button" data-compare="{e(x["id"])}" data-name="{e(x["name"])}">+ Compare</button></span></div>')


def city_page(city, gyms, root, suffix, config):
    here = sorted([g for g in gyms if g["city"] == city], key=lambda g: (-len(g["deals"]), g["name"]))
    lat = sum(g["lat"] for g in here) / len(here); lng = sum(g["lng"] for g in here) / len(here)
    cities = {}
    for g in gyms:
        cities.setdefault(g["city"], []).append(g)
    near = sorted((c for c in cities if c != city), key=lambda c: miles((lat, lng), (cities[c][0]["lat"], cities[c][0]["lng"])))[:10]
    deals = sum(1 for g in here if g["deals"]); hx = sum(1 for g in here if (g.get("links") or {}).get("hyrox"))
    n = len(here); s = slug(city)
    lede = (f'{n} official HYROX Training Club{"s" if n != 1 else ""} in {e(city)}'
            + (f', {deals} with an intro deal' if deals else "") + (f' and {hx} with a dedicated HYROX class page' if hx else "")
            + ". Compare offers, prices and hours, then go straight to the club to book.")
    import census
    C = census.load() or {}
    pop = (C.get("cities") or {}).get(city)
    cpop = ((C.get("counties") or {}).get(here[0]["county"]) or {}).get("pop")
    ccount = sum(1 for g in gyms if g["county"] == here[0]["county"])
    if pop:
        facts = f'{e(city)} has about {pop:,} residents: {census.per100k(n, pop)} club{"s" if census.per100k(n, pop) != 1 else ""} per 100,000 people (the state average is {census.per100k(len(gyms), C["state"])}).'
    elif cpop:
        facts = f'{e(here[0]["county"])} County has about {cpop:,} residents and {ccount} HYROX club{"s" if ccount != 1 else ""}: {census.per100k(ccount, cpop)} per 100,000 people (the state average is {census.per100k(len(gyms), C["state"])}).'
    else:
        facts = ""
    facts = f'<p class="muted" style="margin:0;font-size:14px">{facts} <span style="font-size:12px">Population: {e(C["source"])}.</span></p>' if facts else ""
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": f"HYROX gyms in {city}, NC",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"https://{DOMAIN}/clubs/{slug(g['name'])}/", "name": g["name"]} for i, g in enumerate(here)]}
    return f"""<title>HYROX gyms in {e(city)}, NC · {n} official clubs · HYROX NC</title>
<meta name="description" content="Every official HYROX Training Club in {e(city)}, NC: {n} club{"s" if n != 1 else ""} with intro deals, prices, hours, HYROX classes and links to book.">
<link rel="canonical" href="https://{DOMAIN}/cities/{s}/">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld).replace("</", "<\\/")}</script>

{nav(root, suffix)}

<main class="gut"><div class="wrap" style="display:grid;gap:26px">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{root}clubs/{suffix}">All clubs</a><span aria-hidden="true">/</span><span aria-current="page">{e(city)}</span></nav>
  <section class="clubhero">
    <div class="eyebrow">{e(here[0]["county"])} County · North Carolina</div>
    <h1>HYROX gyms in {e(city)}</h1>
    <p class="lede">{lede}</p>
    {facts}
    <div class="btnrow"><a class="pillbtn accent" href="{root}#city-{s}">See them on the map</a><a class="pillbtn ghost" href="{root}clubs/{suffix}">Every NC club</a></div>
  </section>
  <div class="cgrid">{"".join(club_card(g, root, suffix) for g in here)}</div>
  <section style="display:grid;gap:12px"><h2>Nearby cities</h2><div class="chips">{"".join(f'<a class="chip" href="{root}cities/{slug(c)}/{suffix}">{e(c)}<span>{len(cities[c])}</span></a>' for c in near)}</div></section>
</div></main>

{FOOTER}
<script>window.RDU_ROOT = {json.dumps(root)}; window.RDU_SUFFIX = {json.dumps(suffix)};</script>
<script src="{root}assets/search.js"></script>
<script src="{root}assets/compare.js"></script>
"""


def directory_page(gyms, root, suffix, config):
    cities = {}
    for g in sorted(gyms, key=lambda g: g["name"].lower()):
        cities.setdefault(g["city"], []).append(g)
    order = sorted(cities, key=lambda c: (-len(cities[c]), c))
    groups = "".join(
        f'<section class="dir" data-city="{e(c.lower())}"><h2 id="{slug(c)}"><a href="{root}cities/{slug(c)}/{suffix}" style="text-decoration:none">{e(c)}</a> <span class="muted" style="font-size:22px">{len(cities[c])}</span></h2><ul class="dirlist">'
        + "".join(f'<li data-q="{e((x["name"] + " " + x["city"] + " " + (x.get("zip") or "") + " " + x["county"]).lower())}"><a href="{root}clubs/{slug(x["name"])}/{suffix}"><b>{e(x["name"])}</b><span>{e(x["street"])}</span>{f"<span class=d>{e(x['deals'][0]['text'][:80])}</span>" if x["deals"] else ""}</a></li>' for x in cities[c])
        + "</ul></section>" for c in order)
    return f"""<title>Every HYROX gym in North Carolina · {len(gyms)} official clubs · HYROX NC</title>
<meta name="description" content="The full list of {len(gyms)} official HYROX Training Clubs in North Carolina, by city: Raleigh, Durham, Chapel Hill, Charlotte, Wilmington and more.">
<link rel="canonical" href="https://{DOMAIN}/clubs/">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}</style>

{nav(root, suffix, "dir")}

<main class="gut"><div class="wrap" style="display:grid;gap:24px">
  <section class="clubhero">
    <div class="eyebrow">Directory</div>
    <h1>Every HYROX gym in North Carolina</h1>
    <p class="lede">{len(gyms)} official HYROX Training Clubs across {len(cities)} cities. Filter the list, open a city, or jump to a club page.</p>
    <input id="filter" type="search" placeholder="Filter by club, city, county or ZIP" aria-label="Filter clubs" style="max-width:520px">
  </section>
  <div class="chips">{"".join(f'<a class="chip" href="#{slug(c)}">{e(c)}<span>{len(cities[c])}</span></a>' for c in order)}</div>
  <p class="note" id="none" hidden>No clubs match. Try a city name or ZIP.</p>
  {groups}
</div></main>

{FOOTER}
<script src="{root}assets/search.js"></script>
<script>
(() => {{
  const f = document.getElementById("filter");
  f.oninput = () => {{
    const w = f.value.trim().toLowerCase().split(/\\s+/).filter(Boolean); let any = false;
    document.querySelectorAll(".dir").forEach(sec => {{
      let n = 0;
      sec.querySelectorAll("li").forEach(li => {{ const ok = w.every(x => li.dataset.q.includes(x)); li.hidden = !ok; n += ok; }});
      sec.hidden = !n; any = any || n > 0;
    }});
    document.getElementById("none").hidden = any;
  }};
}})();
</script>
"""


def city_links(gyms, root="", suffix=""):
    """Static 'browse by city' links for the home page."""
    cities = {}
    for g in gyms:
        cities[g["city"]] = cities.get(g["city"], 0) + 1
    return "".join(f'<a class="citychip" href="{root}cities/{slug(c)}/{suffix}">{e(c)}<span>{n}</span></a>' for c, n in sorted(cities.items(), key=lambda kv: (-kv[1], kv[0])))


DOMAIN = "hyroxnc.com"


def build(site_dir, head, config="", root="../../", suffix="", domain="hyroxnc.com"):
    global DOMAIN
    DOMAIN = domain
    data = json.load(open(os.path.join(site_dir, "data", "gyms.json"), encoding="utf-8"))
    gyms = data["gyms"]
    slugs = [slug(g["name"]) for g in gyms]
    assert len(set(slugs)) == len(slugs), "two clubs share a page address"

    def out(rel, text, title=None):
        h = head
        if title:
            h = h.replace('<meta property="og:title" content="HYROX NC">', f'<meta property="og:title" content="{e(title)}">')
        path = os.path.join(site_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(h + text + "\n</body>\n</html>\n")

    for g in gyms:
        out(f"clubs/{slug(g['name'])}/index.html", club_page(g, gyms, data["asOf"], root, suffix, config), f"{g['name']} · HYROX NC")
    cities = sorted({g["city"] for g in gyms})
    for c in cities:
        out(f"cities/{slug(c)}/index.html", city_page(c, gyms, root, suffix, config), f"HYROX gyms in {c}, NC")
    out("clubs/index.html", directory_page(gyms, root[3:] if root.startswith("../") else root, suffix, config), "Every HYROX gym in North Carolina")

    urls = [f"https://{DOMAIN}/", f"https://{DOMAIN}/clubs/", f"https://{DOMAIN}/race/"]
    urls += [f"https://{DOMAIN}/cities/{slug(c)}/" for c in cities] + [f"https://{DOMAIN}/clubs/{s}/" for s in slugs]
    open(os.path.join(site_dir, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                                       + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    open(os.path.join(site_dir, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /account/\nDisallow: /owners/\nSitemap: https://{DOMAIN}/sitemap.xml\n")
    return len(gyms), len(cities)


# ---------------------------------------------------------------- blog
BLOG_CSS = """
.post { max-width: 760px; display: grid; gap: 16px; font-size: 18px; line-height: 1.65; color: #e4e4ea; }
.post h2 { font-size: 40px; margin-top: 18px; color: #fff; } .post h3 { font-size: 28px; color: #fff; }
.post a { color: var(--accent); } .post ul { margin: 0; padding-left: 22px; display: grid; gap: 6px; }
.post p { margin: 0; } .post strong { color: #fff; }
.meta { color: var(--muted); font-size: 14px; display: flex; gap: 10px; flex-wrap: wrap; }
.pgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 14px; }
.pcard { display: grid; gap: 10px; align-content: start; padding: 22px; border-radius: 18px; background: var(--surface); border: 1px solid var(--line); text-decoration: none; transition: border-color 0.15s, transform 0.15s; }
.pcard:hover { border-color: var(--accent); transform: translateY(-3px); }
.pcard h3 { font-size: 30px; } .pcard p { margin: 0; color: #cfcfd6; }
.races { display: grid; gap: 8px; }
.race { display: grid; grid-template-columns: 92px minmax(0, 1fr) auto; gap: 14px; align-items: center; padding: 14px 16px; border-radius: 14px; background: var(--surface); border: 1px solid var(--line); }
.race .dt { font-family: var(--font-display); font-size: 26px; line-height: 0.95; color: var(--accent); }
.race .dt small { display: block; font-family: var(--font-body); font-size: 12px; color: var(--muted); }
.race b { font-weight: 700; } .race .s { color: var(--muted); font-size: 13px; }
.race a { white-space: nowrap; font-weight: 800; font-size: 14px; }
.band { font-size: 11px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; padding: 3px 8px; border-radius: 999px; background: var(--raised); color: var(--muted); margin-left: 6px; }
.band.drive { background: var(--accent); color: var(--accent-fg); }
.feed { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.feed li { padding: 14px 16px; border-radius: 12px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 4px; }
.feed .t { font-weight: 700; } .feed .s { color: var(--muted); font-size: 13px; } .feed .x { color: #cfcfd6; font-size: 14px; }
.cols { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); gap: 28px; align-items: start; }
@media (max-width: 900px) { .cols { grid-template-columns: minmax(0, 1fr); } .race { grid-template-columns: 70px minmax(0, 1fr); } .race > a { grid-column: 2; } }
"""


def md_to_html(md):
    def inline(t):
        t = e(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}"{" target=_blank rel=noopener" if m.group(2).startswith("http") else ""}>{m.group(1)}</a>', t)
        return t
    out, lst = [], []
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = block.strip().splitlines()
        if all(re.match(r"\s*[-*] ", l) for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(re.sub(r'^\s*[-*] ', '', l))}</li>" for l in lines) + "</ul>")
        elif lines[0].startswith("### "):
            out.append(f"<h3>{inline(lines[0][4:])}</h3>" + (f"<p>{inline(' '.join(lines[1:]))}</p>" if lines[1:] else ""))
        elif lines[0].startswith("## "):
            out.append(f"<h2>{inline(lines[0][3:])}</h2>" + (f"<p>{inline(' '.join(lines[1:]))}</p>" if lines[1:] else ""))
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out)


def load_posts(content_dir):
    posts = []
    if not os.path.isdir(content_dir):
        return posts
    for f in sorted(os.listdir(content_dir)):
        if not f.endswith(".md"):
            continue
        raw = open(os.path.join(content_dir, f), encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        if not m:
            continue
        meta = dict(re.findall(r"^(\w+):\s*(.+)$", m.group(1), re.M))
        meta["slug"] = f[:-3]
        meta["body"] = m.group(2)
        if meta.get("draft", "").lower() != "true":
            posts.append(meta)
    return sorted(posts, key=lambda p: p.get("date", ""), reverse=True)


def fmt_day(iso):
    d = __import__("datetime").date.fromisoformat(iso)
    return d.strftime("%-d %b %Y")


def race_rows(races, root, limit=None):
    rows = []
    for r in races[:limit]:
        d = __import__("datetime").date.fromisoformat(r["start"])
        rows.append(f'<div class="race"><div class="dt">{d.strftime("%-d %b")}<small>{d.year}</small></div><div><b>{e(r["name"])}</b>'
                    f'<span class="band {"drive" if r["band"] == "drive" else ""}">{e(r["band"])}</span><div class="s">{e(r["city"])} · about {r["miles"]:,} mi from Raleigh</div></div>'
                    f'<a href="{e(r["url"])}" target="_blank" rel="noopener">Tickets →</a></div>')
    return '<div class="races">' + "".join(rows) + "</div>"


def feed_rows(items, gyms_by_id, root, suffix, limit=12):
    li = []
    for p in items[:limit]:
        g = gyms_by_id.get(p["clubId"])
        club = f'<a href="{root}clubs/{slug(g["name"])}/{suffix}">{e(p["club"])}</a>' if g else e(p["club"])
        li.append(f'<li><a class="t" href="{e(p["url"])}" target="_blank" rel="noopener">{e(p["title"])}</a>'
                  f'<span class="s">{club} · {e(p["city"])}{" · " + fmt_day(p["date"]) if p.get("date") else ""}</span>'
                  + (f'<span class="x">{e(p["excerpt"])}</span>' if p.get("excerpt") else "") + "</li>")
    return '<ul class="feed">' + "".join(li) + "</ul>" if li else '<p class="muted">No club posts found this week.</p>'


def blog_index(posts, news, gyms, root, suffix):
    by_id = {g["id"]: g for g in gyms}
    drive = [r for r in news.get("races", []) if r["band"] == "drive"]
    other = [r for r in news.get("races", []) if r["band"] != "drive"]
    cards = "".join(f'<a class="pcard" href="{root}blog/{p["slug"]}/{suffix}"><span class="meta">{fmt_day(p["date"])}{" · " + e(p["tag"]) if p.get("tag") else ""}</span><h3>{e(p["title"])}</h3><p>{e(p.get("summary", ""))}</p><span class="more" style="font-weight:800">Read →</span></a>' for p in posts)
    return f"""<title>HYROX NC Blog · HYROX news, races and club updates for North Carolina</title>
<meta name="description" content="HYROX news for Raleigh, Durham and North Carolina: races you can drive to, new club deals, and HYROX posts from NC clubs.">
<link rel="canonical" href="https://{DOMAIN}/blog/">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}{BLOG_CSS}</style>

{nav(root, suffix, "blog")}

<main class="gut"><div class="wrap" style="display:grid;gap:30px">
  <section class="clubhero">
    <div class="eyebrow">The HYROX NC blog</div>
    <h1>HYROX news for North Carolina</h1>
    <p class="lede">Races you can drive to, new deals at Triangle clubs, and what NC HYROX clubs are posting. Updated every week{f" · last crawl {fmt_day(news['asOf'])}" if news.get("asOf") else ""}.</p>
  </section>
  {f'<div class="pgrid">{cards}</div>' if cards else ""}
  <div class="cols">
    <section style="display:grid;gap:12px"><h2>Races you can drive to</h2>{race_rows(drive, root) if drive else '<p class="muted">No races within driving distance on the calendar right now.</p>'}
      {f'<h2 style="margin-top:14px">More North American races</h2>{race_rows(other, root, 10)}' if other else ""}
      <p class="note">Race list from the official HYROX calendar. Tickets and dates are on hyrox.com.</p></section>
    <section style="display:grid;gap:12px"><h2>From NC clubs</h2>{feed_rows(news.get("clubPosts", []), by_id, root, suffix)}
      <p class="note">HYROX posts and pages from North Carolina clubs' own websites. Headlines link to the club.</p></section>
  </div>
</div></main>

{FOOTER}
<script>window.RDU_ROOT = {json.dumps(root)}; window.RDU_SUFFIX = {json.dumps(suffix)};</script>
<script src="{root}assets/search.js"></script>
<script src="{root}assets/compare.js"></script>
"""


def blog_post(p, news, gyms, root, suffix):
    drive = [r for r in news.get("races", []) if r["band"] == "drive"][:4]
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "datePublished": p["date"],
          "description": p.get("summary", ""), "publisher": {"@type": "Organization", "name": "HYROX NC"}, "mainEntityOfPage": f"https://{DOMAIN}/blog/{p['slug']}/"}
    body = md_to_html(p["body"].replace("{root}", root).replace("{suffix}", suffix))
    return f"""<title>{e(p["title"])} · HYROX NC</title>
<meta name="description" content="{e(p.get("summary", "")[:300])}">
<link rel="canonical" href="https://{DOMAIN}/blog/{p["slug"]}/">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}{BLOG_CSS}</style>
<script type="application/ld+json">{json.dumps(ld).replace("</", "<\\/")}</script>

{nav(root, suffix, "blog")}

<main class="gut"><div class="wrap" style="display:grid;gap:24px">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{root}blog/{suffix}">Blog</a><span aria-hidden="true">/</span><span aria-current="page">{e(p["title"])}</span></nav>
  <div class="cols">
    <article class="post"><span class="meta">{fmt_day(p["date"])}{" · " + e(p["tag"]) if p.get("tag") else ""}</span><h1 style="font-size:clamp(44px,6vw,76px)">{e(p["title"])}</h1>{body}</article>
    <aside style="display:grid;gap:12px"><h2>Races you can drive to</h2>{race_rows(drive, root) if drive else '<p class="muted">None on the calendar right now.</p>'}
      <a class="pillbtn accent" href="{root}#clubs" style="justify-self:start">Find a club to train at</a></aside>
  </div>
</div></main>

{FOOTER}
<script>window.RDU_ROOT = {json.dumps(root)}; window.RDU_SUFFIX = {json.dumps(suffix)};</script>
<script src="{root}assets/search.js"></script>
<script src="{root}assets/compare.js"></script>
"""


def build_blog(site_dir, head, content_dir, root="../", suffix=""):
    gyms = json.load(open(os.path.join(site_dir, "data", "gyms.json"), encoding="utf-8"))["gyms"]
    np = os.path.join(site_dir, "data", "news.json")
    news = json.load(open(np, encoding="utf-8")) if os.path.exists(np) else {}
    try:  # the hand-kept race list wins, so a race added there shows up without a crawl
        import crawl_news
        news["races"] = crawl_news.curated_races()
    except Exception:
        pass
    posts = load_posts(content_dir)

    def out(rel, text, title):
        path = os.path.join(site_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        h = head.replace('<meta property="og:title" content="HYROX NC">', f'<meta property="og:title" content="{e(title)}">')
        open(path, "w", encoding="utf-8").write(h + text + "\n</body>\n</html>\n")

    out("blog/index.html", blog_index(posts, news, gyms, root, suffix), "HYROX NC Blog")
    sub = "../" + root
    for p in posts:
        out(f"blog/{p['slug']}/index.html", blog_post(p, news, gyms, sub, suffix), p["title"])
    sm = os.path.join(site_dir, "sitemap.xml")
    if os.path.exists(sm):
        x = open(sm).read()
        extra = f"  <url><loc>https://{DOMAIN}/blog/</loc></url>\n" + "".join(f"  <url><loc>https://{DOMAIN}/blog/{p['slug']}/</loc></url>\n" for p in posts)
        open(sm, "w").write(x.replace("</urlset>", extra + "</urlset>"))
    return len(posts)
