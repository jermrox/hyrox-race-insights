"""Landing pages and shared interactions for HYROX RDU.

  /start/        New to HYROX: the race explained station by station, plus a 3-question club matcher
  /free-trials/  every club with a free class, trial, drop-in or intro offer, filterable by city
  /calculator/   HYROX finish-time calculator built on real open-division splits (content/race_benchmarks.json)
  /for-gyms/     why a club should claim its listing (stats, questions, featured placement)
  /compare/      side-by-side comparison of up to three clubs (the compare tray lives in assets/compare.js)
"""
import json, os
from build_clubs import CSS, FONTS, FOOTER, nav, slug, e, type_label, DAYS

STATIONS = [
    ("SkiErg", "1,000 m", "A full-body pull on the ski machine. Long, steady strokes beat frantic ones; it's the first station, so don't empty the tank."),
    ("Sled Push", "50 m", "Four lengths pushing a loaded sled. Low hips, short fast steps, arms locked. Carpet friction makes this harder than in most gyms."),
    ("Sled Pull", "50 m", "Hand-over-hand rope pull while you stay behind a line, then walk back and repeat. Use your legs and a wide stance."),
    ("Burpee Broad Jumps", "80 m", "A burpee then a two-footed jump forward, over and over. Find a rhythm you can hold without stopping."),
    ("Rowing", "1,000 m", "Legs, then body, then arms. A chance to settle your breathing before the hardest third of the race."),
    ("Farmers Carry", "200 m", "Two kettlebells, walked as fast as your grip allows. Short quick steps; put them down before your grip fails, not after."),
    ("Sandbag Lunges", "100 m", "Walking lunges with a sandbag on your shoulders, back knee touching the floor each rep."),
    ("Wall Balls", "100 reps", "Squat and throw the ball to a target. Break the 100 into sets from the start, for example 25-20-20-15-10-10."),
]

SHORT = ["SkiErg", "Sled Push", "Sled Pull", "Burpees", "Rowing", "Farmers", "Lunges", "Wall Balls"]

LANDING_CSS = """
.hero2 { display: grid; gap: 16px; padding: 36px 32px; border-radius: 28px; background: radial-gradient(120% 140% at 100% 0%, rgb(234 251 4 / 0.18), transparent 55%), var(--surface); border: 1px solid var(--line); }
.hero2 h1 { font-size: clamp(48px, 8vw, 104px); }
.steps { display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); gap: 6px; }
.stp { display: grid; gap: 4px; padding: 14px 10px; border-radius: 14px; background: var(--surface); border: 1px solid var(--line); color: var(--fg); cursor: pointer; text-align: left; font: inherit; transition: transform 0.15s, border-color 0.15s, background 0.15s; }
.stp:hover { transform: translateY(-3px); border-color: var(--accent); }
.stp[aria-selected=true] { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
.stp b { font-family: var(--font-display); font-size: 30px; font-weight: 400; line-height: 1; }
.stp span { font-size: 12px; font-weight: 700; line-height: 1.2; }
.stp small { font-size: 11px; opacity: 0.7; }
.stdetail { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 20px; align-items: center; padding: 22px 24px; border-radius: 18px; background: var(--raised); border-left: 6px solid var(--accent); min-height: 120px; }
.stdetail h3 { font-size: 36px; } .stdetail p { margin: 6px 0 0; color: #d8d8de; }
.stdetail .tm { text-align: right; } .stdetail .tm b { font-family: var(--font-display); font-weight: 400; font-size: 48px; color: var(--accent); line-height: 1; display: block; } .stdetail .tm span { font-size: 12px; color: var(--muted); }
.quiz { display: grid; gap: 18px; padding: 26px; border-radius: 22px; background: var(--surface); border: 1px solid var(--line); }
.qstep { display: grid; gap: 12px; } .qstep h3 { font-size: 30px; } .qstep .n { color: var(--accent); }
.opts { display: flex; flex-wrap: wrap; gap: 8px; }
.opt { padding: 11px 16px; border-radius: 999px; border: 1.5px solid var(--line); background: var(--raised); color: var(--fg); font: inherit; font-weight: 700; font-size: 14px; cursor: pointer; transition: border-color 0.15s, background 0.15s; }
.opt:hover { border-color: var(--accent); } .opt[aria-pressed=true] { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
.progress2 { height: 6px; border-radius: 999px; background: var(--raised); overflow: hidden; } .progress2 i { display: block; height: 100%; background: var(--accent); width: 0; transition: width 0.3s; }
.match { display: grid; gap: 6px; padding: 18px 20px; border-radius: 16px; background: var(--raised); border: 1px solid var(--line); text-decoration: none; }
.match:hover { border-color: var(--accent); } .match h4 { margin: 0; font-family: var(--font-display); font-weight: 400; font-size: 28px; }
.match .why { display: flex; flex-wrap: wrap; gap: 6px; } .match .why span { font-size: 12px; font-weight: 700; padding: 3px 9px; border-radius: 999px; background: rgb(234 251 4 / 0.14); color: var(--accent); }
.calc { display: grid; grid-template-columns: minmax(0, 1fr) minmax(300px, 400px); gap: 22px; align-items: start; }
.sliders { display: grid; gap: 10px; }
.sl { display: grid; grid-template-columns: 150px minmax(0, 1fr) 64px; gap: 12px; align-items: center; padding: 10px 14px; border-radius: 12px; background: var(--surface); border: 1px solid var(--line); }
.sl label { color: var(--fg); text-transform: none; letter-spacing: 0; font-size: 14px; font-weight: 700; }
.sl input[type=range] { padding: 0; background: none; border: 0; accent-color: #eafb04; }
.sl output { font-variant-numeric: tabular-nums; font-weight: 800; text-align: right; }
.result { position: sticky; top: 100px; display: grid; gap: 14px; padding: 24px; border-radius: 22px; background: var(--surface); border: 1px solid var(--line); }
.result .big { font-family: var(--font-display); font-size: 84px; line-height: 0.9; color: var(--accent); font-variant-numeric: tabular-nums; }
.bar { display: flex; height: 22px; border-radius: 8px; overflow: hidden; background: var(--raised); }
.bar i { display: block; height: 100%; transition: width 0.2s; }
.legend2 { display: flex; flex-wrap: wrap; gap: 10px; font-size: 12px; color: var(--muted); } .legend2 span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; background: var(--c); vertical-align: -1px; }
.pctl { font-size: 18px; font-weight: 700; } .pctl b { color: var(--accent); }
.seg2 { display: inline-flex; padding: 4px; border-radius: 999px; background: var(--raised); gap: 2px; flex-wrap: wrap; }
.seg2 button { border: 0; background: none; color: var(--fg); font: inherit; font-weight: 700; font-size: 13px; padding: 8px 14px; border-radius: 999px; cursor: pointer; }
.seg2 button[aria-pressed=true] { background: var(--accent); color: var(--accent-fg); }
.feat3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.feat3 > div { padding: 22px; border-radius: 18px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 8px; align-content: start; }
.feat3 b { font-family: var(--font-display); font-size: 28px; font-weight: 400; } .feat3 p { margin: 0; color: #cfcfd6; }
.tiers { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.tier { padding: 26px; border-radius: 22px; background: var(--surface); border: 1px solid var(--line); display: grid; gap: 12px; align-content: start; }
.tier.hot { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent) inset; }
.tier .p { font-family: var(--font-display); font-size: 56px; line-height: 1; } .tier ul { margin: 0; padding-left: 20px; display: grid; gap: 6px; color: #d8d8de; }
.faq2 details { border-bottom: 1px solid var(--line); padding: 14px 0; } .faq2 summary { cursor: pointer; font-weight: 700; font-size: 17px; } .faq2 p { color: #cfcfd6; margin: 10px 0 0; }
.ctable { width: 100%; border-collapse: collapse; min-width: 640px; } .cwrapx { overflow-x: auto; border-radius: 18px; border: 1px solid var(--line); }
.ctable th, .ctable td { padding: 14px 16px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; font-size: 14px; }
.ctable th { color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; width: 150px; background: var(--surface); }
.ctable thead td { font-family: var(--font-display); font-size: 26px; background: var(--surface); }
.ctable a { color: var(--accent); }
.yes { color: var(--ok); font-weight: 700; } .no { color: var(--muted); }
.filters2 { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
@media (max-width: 900px) { .steps { grid-template-columns: repeat(4, minmax(0, 1fr)); } .calc { grid-template-columns: minmax(0, 1fr); } .result { position: static; } .feat3, .tiers { grid-template-columns: minmax(0, 1fr); } .sl { grid-template-columns: 110px minmax(0, 1fr) 56px; } .stdetail { grid-template-columns: minmax(0, 1fr); } .stdetail .tm { text-align: left; } .hero2 { padding: 26px 22px; } }
"""


def page(title, desc, canonical, root, suffix, body, script="", current=""):
    return f"""<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://{DOMAIN}/{canonical}">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<style>{CSS}{LANDING_CSS}</style>
{nav(root, suffix, current)}
<main class="gut"><div class="wrap" style="display:grid;gap:30px">
{body}
</div></main>
{FOOTER}
<script>window.RDU_ROOT = {json.dumps(root)}; window.RDU_SUFFIX = {json.dumps(suffix)};</script>
<script src="{root}assets/search.js"></script>
<script src="{root}assets/compare.js"></script>
{script}
"""


def fmt(sec):
    sec = int(round(sec)); h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def start_page(gyms, bench, root, suffix):
    mid = bench["male|open"]["mid"]["stations"]; fmid = bench["female|open"]["mid"]["stations"]
    steps = "".join(f'<button class="stp" type="button" role="tab" aria-selected="{"true" if i == 0 else "false"}" data-i="{i}"><small>Station {i + 1}</small><b>{e(SHORT[i])}</b><span>{e(d)}</span></button>' for i, (n, d, _) in enumerate(STATIONS))
    cities = sorted({g["city"] for g in gyms}, key=lambda c: -sum(1 for g in gyms if g["city"] == c))[:12]
    data = {"stations": STATIONS, "male": mid, "female": fmid}
    body = f"""
<section class="hero2">
  <div class="eyebrow">New to HYROX</div>
  <h1>Your first HYROX starts here</h1>
  <p class="lede">HYROX is 8 km of running split into eight 1 km runs, with a workout station after each one. Anyone can enter; most people finish in 75 to 105 minutes. Here's the whole race in one minute, and the club near you that suits a beginner.</p>
  <div class="btnrow"><a class="pillbtn accent" href="#match">Match me with a club</a><a class="pillbtn ghost" href="{root}calculator/{suffix}">Estimate my finish time</a></div>
</section>
<section style="display:grid;gap:14px" aria-labelledby="raceT">
  <h2 id="raceT">The race, station by station</h2>
  <p class="muted" style="margin:0">Every station comes after a 1 km run. Tap a station to see what it is and how long a typical open-division finisher takes.</p>
  <div class="steps" role="tablist">{steps}</div>
  <div class="stdetail" id="stdetail" role="tabpanel" aria-live="polite"></div>
  <p class="note">Typical times are the middle of the open division (medians of the 45th to 55th percentile) across {bench["male|open"]["n"] + bench["female|open"]["n"]:,} finishes in our race analyser.</p>
</section>
<section class="quiz" id="match" aria-labelledby="qT">
  <div class="progress2" aria-hidden="true"><i id="qbar"></i></div>
  <h2 id="qT">Find your first club</h2>
  <div class="qstep" data-q="city"><h3><span class="n">1.</span> Where will you train?</h3><div class="opts">{"".join(f'<button class="opt" type="button" data-v="{e(c)}">{e(c)}</button>' for c in cities)}<button class="opt" type="button" data-v="near">Near me</button></div></div>
  <div class="qstep" data-q="want"><h3><span class="n">2.</span> What matters most?</h3><div class="opts">
    <button class="opt" type="button" data-v="trial">A free first class</button><button class="opt" type="button" data-v="hyrox">Dedicated HYROX classes</button>
    <button class="opt" type="button" data-v="beginner">Beginner friendly</button><button class="opt" type="button" data-v="price">Prices published</button></div></div>
  <div class="qstep" data-q="when"><h3><span class="n">3.</span> When do you like to train?</h3><div class="opts">
    <button class="opt" type="button" data-v="early">Before 7 am</button><button class="opt" type="button" data-v="evening">After 6 pm</button>
    <button class="opt" type="button" data-v="weekend">Weekends</button><button class="opt" type="button" data-v="any">Any time</button></div></div>
  <div id="matches" style="display:grid;gap:10px"></div>
</section>
<script type="application/json" id="startdata">{json.dumps(data)}</script>"""
    script = """<script>
(() => {
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const D = JSON.parse($("startdata").textContent);
  const mmss = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
  function showStation(i) {
    document.querySelectorAll(".stp").forEach(b => b.setAttribute("aria-selected", +b.dataset.i === i));
    const [n, d, tip] = D.stations[i];
    $("stdetail").innerHTML = `<div><span class="eyebrow">Station ${i + 1} · after run ${i + 1}</span><h3>${esc(n)} · ${esc(d)}</h3><p>${esc(tip)}</p></div><div class="tm"><b>${mmss(D.male[i])}</b><span>typical men's open</span><br><b style="font-size:34px">${mmss(D.female[i])}</b><span>typical women's open</span></div>`;
  }
  document.querySelector(".steps").addEventListener("click", e => { const b = e.target.closest(".stp"); if (b) showStation(+b.dataset.i); });
  document.querySelector(".steps").addEventListener("keydown", e => {
    if (!/Arrow(Left|Right)/.test(e.key)) return; const cur = +document.querySelector(".stp[aria-selected=true]").dataset.i;
    const n = (cur + (e.key === "ArrowRight" ? 1 : 7)) % 8; showStation(n); document.querySelector(`.stp[data-i="${n}"]`).focus();
  });
  showStation(0);

  const ans = {}; let gyms = null, me = null;
  const load = () => gyms ? Promise.resolve(gyms) : fetch(RDU_ROOT + "data/gyms.json").then(r => r.json()).then(d => gyms = d.gyms);
  const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const miles = (a, b) => { const r = x => x * Math.PI / 180; const h = Math.sin(r(b[0] - a[0]) / 2) ** 2 + Math.cos(r(a[0])) * Math.cos(r(b[0])) * Math.sin(r(b[1] - a[1]) / 2) ** 2; return 7917.6 * Math.asin(Math.sqrt(h)); };
  const tmin = t => { const [h, m] = t.split(":").map(Number); return h * 60 + m; };
  function fits(g, when) {
    const H = g.hours; if (!H || when === "any") return null;
    const all = Object.entries(H);
    if (when === "weekend") return !!((H.saturday || []).length || (H.sunday || []).length);
    if (when === "early") return all.some(([, s]) => s.some(x => tmin(x.split("-")[0]) <= 360));
    if (when === "evening") return all.some(([, s]) => s.some(x => (tmin(x.split("-")[1]) || 1440) >= 1170));
  }
  function score(g) {
    let s = 0; const why = [];
    const L = g.links || {};
    if (ans.want === "trial") { if (L.trial || g.deals.length) { s += 3; why.push(L.trial ? "Free trial or drop-in" : "Intro offer"); } }
    if (ans.want === "hyrox") { if (L.hyrox) { s += 3; why.push("HYROX class page"); } }
    if (ans.want === "beginner") { if ((g.specialities || []).includes("beginnerFriendly")) { s += 3; why.push("Beginner friendly"); } }
    if (ans.want === "price") { if (g.prices.length) { s += 3; why.push("Prices online"); } }
    const f = fits(g, ans.when); if (f) { s += 2; why.push({ early: "Opens early", evening: "Open late", weekend: "Open weekends" }[ans.when]); } else if (f === false) s -= 1;
    if (L.hyrox && ans.want !== "hyrox") { s += 0.5; why.push("HYROX classes"); }
    if (g.deals.length && ans.want !== "trial") { s += 0.5; }
    return { s, why };
  }
  async function results() {
    await load();
    let pool = gyms, ref = null;
    if (ans.city === "near" && me) { ref = me; pool = gyms.filter(g => miles(me, [g.lat, g.lng]) < 25); }
    else if (ans.city && ans.city !== "near") { pool = gyms.filter(g => g.city === ans.city); if (pool.length < 3) { const c = pool[0] || gyms.find(g => g.city === ans.city); ref = [c.lat, c.lng]; pool = gyms.filter(g => miles(ref, [g.lat, g.lng]) < 15); } }
    const ranked = pool.map(g => ({ g, ...score(g), d: ref ? miles(ref, [g.lat, g.lng]) : null })).sort((a, b) => b.s - a.s || (a.d ?? 0) - (b.d ?? 0)).slice(0, 3);
    $("matches").innerHTML = ranked.length ? `<h3 style="font-size:30px">Your best matches</h3>` + ranked.map(({ g, why, d }) => `<a class="match" href="${RDU_ROOT}clubs/${slug(g.name)}/${RDU_SUFFIX}"><h4>${esc(g.name)}</h4><span class="muted">${esc(g.street)}, ${esc(g.city)}${d != null ? ` · ${d.toFixed(1)} mi` : ""}</span><span class="why">${(why.length ? why : ["Official HYROX Training Club"]).map(w => `<span>${esc(w)}</span>`).join("")}</span>${g.deals.length ? `<span style="color:var(--accent);font-weight:700;font-size:14px">${esc(g.deals[0].text.slice(0, 110))}</span>` : ""}</a>`).join("")
      + `<a class="note" href="${RDU_ROOT}free-trials/${RDU_SUFFIX}">See every free class and intro offer →</a>`
      : `<p class="muted">No clubs found there yet. <a href="${RDU_ROOT}clubs/${RDU_SUFFIX}">Browse every club</a>.</p>`;
    $("matches").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "nearest" });
  }
  document.querySelectorAll(".qstep").forEach(step => step.addEventListener("click", e => {
    const b = e.target.closest(".opt"); if (!b) return;
    step.querySelectorAll(".opt").forEach(o => o.setAttribute("aria-pressed", o === b));
    ans[step.dataset.q] = b.dataset.v;
    $("qbar").style.width = (Object.keys(ans).length / 3 * 100) + "%";
    if (step.dataset.q === "city" && b.dataset.v === "near" && navigator.geolocation) {
      b.textContent = "Finding you…";
      navigator.geolocation.getCurrentPosition(p => { me = [p.coords.latitude, p.coords.longitude]; b.textContent = "Near me ✓"; if (Object.keys(ans).length === 3) results(); }, () => { b.textContent = "Near me (location off)"; ans.city = "Raleigh"; });
    }
    load();
    if (Object.keys(ans).length === 3) results();
  }));
})();
</script>"""
    return page("New to HYROX? Start here · Find a beginner-friendly club in NC · HYROX RDU",
                "What HYROX is, station by station, with typical times from real races, and a 3-question matcher that finds a beginner-friendly HYROX club near you in North Carolina.",
                "start/", root, suffix, body, script, "start")


def trials_page(gyms, root, suffix):
    rows = [g for g in gyms if g["deals"] or (g.get("links") or {}).get("trial")]
    rows.sort(key=lambda g: (g["city"], g["name"]))
    cities = sorted({g["city"] for g in rows}, key=lambda c: -sum(1 for g in rows if g["city"] == c))

    def card(g):
        L = g.get("links") or {}
        offer = g["deals"][0]["text"] if g["deals"] else "Free trial, intro class or drop-in on their website"
        btn = L.get("trial") or (g["deals"][0]["source"] if g["deals"] else g.get("website"))
        return (f'<div class="ccard" data-city="{e(g["city"])}" data-id="{e(g["id"])}"><span class="eyebrow" style="font-size:11px">{e(g["city"])}</span><h3>{e(g["name"])}</h3>'
                f'<span class="d" style="font-size:16px">{e(offer[:150])}</span><span class="a">{e(g["street"])}</span>'
                f'<div class="btnrow">' + (f'<a class="pillbtn accent small" href="{e(btn)}" target="_blank" rel="noopener">Claim on their site</a>' if btn else "")
                + f'<a class="pillbtn ghost small" href="{root}clubs/{slug(g["name"])}/{suffix}">Club page</a>'
                f'<button class="pillbtn ghost small cmpbtn" type="button" data-compare="{e(g["id"])}" data-name="{e(g["name"])}">+ Compare</button></div></div>')
    body = f"""
<section class="hero2">
  <div class="eyebrow">Try before you join</div>
  <h1>Free HYROX classes and intro offers in North Carolina</h1>
  <p class="lede">{len(rows)} official HYROX Training Clubs list a free class, trial, drop-in or intro offer on their own website. Pick your city, then claim it straight from the club.</p>
</section>
<div class="filters2" role="group" aria-label="Filter by city"><button class="opt" type="button" data-city="" aria-pressed="true">All cities <span class="muted">{len(rows)}</span></button>{"".join(f'<button class="opt" type="button" data-city="{e(c)}" aria-pressed="false">{e(c)} <span class="muted">{sum(1 for g in rows if g["city"] == c)}</span></button>' for c in cities)}</div>
<div class="cgrid" id="trials">{"".join(card(g) for g in rows)}</div>
<p class="note">Offers are copied from each club's own website on the date of our last check and can change. Confirm with the club before you go.</p>"""
    script = """<script>
document.querySelector(".filters2").addEventListener("click", e => {
  const b = e.target.closest("[data-city]"); if (!b) return;
  document.querySelectorAll(".filters2 .opt").forEach(o => o.setAttribute("aria-pressed", o === b));
  document.querySelectorAll("#trials .ccard").forEach(c => c.hidden = !!b.dataset.city && c.dataset.city !== b.dataset.city);
  try { history.replaceState(null, "", b.dataset.city ? "#" + encodeURIComponent(b.dataset.city) : location.pathname); } catch {}
});
if (location.hash) { const c = decodeURIComponent(location.hash.slice(1)); const b = [...document.querySelectorAll(".filters2 [data-city]")].find(x => x.dataset.city === c); if (b) b.click(); }
</script>"""
    return page(f"Free HYROX classes and intro offers in NC · {len(rows)} clubs · HYROX RDU",
                f"{len(rows)} HYROX Training Clubs in North Carolina with a free first class, trial, drop-in or intro offer. Raleigh, Durham, Chapel Hill, Charlotte and more.",
                "free-trials/", root, suffix, body, script, "trials")


def calculator_page(bench, root, suffix):
    body = f"""
<section class="hero2">
  <div class="eyebrow">Race-time calculator</div>
  <h1>What will you finish in?</h1>
  <p class="lede">Set your run pace and a time for each station. We add the Roxzone (the transitions) and compare your total with {bench["male|open"]["n"] + bench["female|open"]["n"]:,} real open-division finishes.</p>
</section>
<div class="calc">
  <div style="display:grid;gap:14px">
    <div class="row"><div class="seg2" role="group" aria-label="Division"><button type="button" data-div="male|open" aria-pressed="true">Men's open</button><button type="button" data-div="female|open" aria-pressed="false">Women's open</button></div>
      <div class="seg2" role="group" aria-label="Start from"><button type="button" data-p="fast">Fast</button><button type="button" data-p="mid" aria-pressed="true">Typical</button><button type="button" data-p="steady">Steady</button></div></div>
    <div class="sliders" id="sliders"></div>
  </div>
  <aside class="result" aria-live="polite">
    <span class="eyebrow">Estimated finish</span>
    <div class="big" id="total">–</div>
    <div class="pctl" id="pctl"></div>
    <div class="bar" id="bar"></div>
    <div class="legend2"><span style="--c:#eafb04">Running</span><span style="--c:#ffffff">Stations</span><span style="--c:#6b6b75">Roxzone</span></div>
    <div id="cmp" class="note"></div>
    <div class="btnrow"><button class="pillbtn small" type="button" id="shareCalc">Share my plan</button><a class="pillbtn accent small" href="{root}start/{suffix}#match">Find a club to train at</a></div>
  </aside>
</div>
<p class="note">Fast, Typical and Steady load the medians of the 15th–25th, 45th–55th and 75th–85th percentiles of finishers. Roxzone is total race time minus the runs and stations.</p>
<script type="application/json" id="bench">{json.dumps(bench)}</script>"""
    script = """<script>
(() => {
  const $ = id => document.getElementById(id);
  const B = JSON.parse($("bench").textContent);
  const NAMES = ["SkiErg 1,000 m", "Sled Push 50 m", "Sled Pull 50 m", "Burpee Broad Jumps", "Rowing 1,000 m", "Farmers Carry 200 m", "Sandbag Lunges 100 m", "Wall Balls 100"];
  const fmt = s => { s = Math.round(s); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return h ? `${h}:${String(m).padStart(2, "0")}:${String(x).padStart(2, "0")}` : `${m}:${String(x).padStart(2, "0")}`; };
  let div = "male|open";
  const rows = [["run", "Run pace (per km)", 210, 600], ...NAMES.map((n, i) => ["s" + i, n, 30, 900]), ["rox", "Roxzone (total)", 120, 1200]];
  $("sliders").innerHTML = rows.map(([k, l, a, b]) => `<div class="sl"><label for="r_${k}">${l}</label><input id="r_${k}" type="range" min="${a}" max="${b}" step="5"><output id="o_${k}"></output></div>`).join("");
  function load(p) {
    const P = B[div][p]; $("r_run").value = P.run; P.stations.forEach((v, i) => $("r_s" + i).value = v); $("r_rox").value = P.rox; calc();
    document.querySelectorAll("[data-p]").forEach(b => b.setAttribute("aria-pressed", b.dataset.p === p));
  }
  function calc() {
    const run = +$("r_run").value * 8, st = NAMES.reduce((a, _, i) => a + +$("r_s" + i).value, 0), rox = +$("r_rox").value, tot = run + st + rox;
    rows.forEach(([k]) => $("o_" + k).textContent = fmt(+$("r_" + k).value));
    $("total").textContent = fmt(tot);
    const pc = B[div].pct; let i = pc.findIndex(t => t >= tot); if (i < 0) i = pc.length - 1;
    const faster = Math.max(1, Math.min(99, 100 - i * 2));
    $("pctl").innerHTML = `Faster than about <b>${faster}%</b> of ${div.startsWith("male") ? "men's" : "women's"} open finishers`;
    $("bar").innerHTML = `<i style="width:${run / tot * 100}%;background:#eafb04"></i><i style="width:${st / tot * 100}%;background:#ffffff"></i><i style="width:${rox / tot * 100}%;background:#6b6b75"></i>`;
    const mid = B[div].mid, worst = NAMES.map((n, i) => [n, +$("r_s" + i).value - mid.stations[i]]).sort((a, b) => b[1] - a[1])[0];
    $("cmp").textContent = worst[1] > 20 ? `Biggest gain available: ${worst[0]}, ${fmt(worst[1])} slower than a typical finisher.` : "Every station is at or ahead of a typical finisher.";
    try { history.replaceState(null, "", "#" + [div.split("|")[0][0], ...rows.map(([k]) => $("r_" + k).value)].join(",")); } catch {}
  }
  $("sliders").addEventListener("input", calc);
  document.querySelectorAll("[data-div]").forEach(b => b.onclick = () => { div = b.dataset.div; document.querySelectorAll("[data-div]").forEach(x => x.setAttribute("aria-pressed", x === b)); load(document.querySelector("[data-p][aria-pressed=true]")?.dataset.p || "mid"); });
  document.querySelectorAll("[data-p]").forEach(b => b.onclick = () => load(b.dataset.p));
  $("shareCalc").onclick = async () => { const u = location.href; try { if (navigator.share) { await navigator.share({ title: "My HYROX race plan", url: u }); return; } } catch {} try { await navigator.clipboard.writeText(u); $("shareCalc").textContent = "Link copied"; } catch { $("shareCalc").textContent = u; } };
  const h = location.hash.slice(1).split(",");
  if (h.length === rows.length + 1) { div = h[0] === "f" ? "female|open" : "male|open"; document.querySelectorAll("[data-div]").forEach(x => x.setAttribute("aria-pressed", x.dataset.div === div)); rows.forEach(([k], i) => $("r_" + k).value = h[i + 1]); document.querySelectorAll("[data-p]").forEach(b => b.setAttribute("aria-pressed", "false")); calc(); }
  else load("mid");
})();
</script>"""
    return page("HYROX finish-time calculator · Based on real race splits · HYROX RDU",
                "Estimate your HYROX finish time from your run pace and station times, and see how it compares with real open-division finishers.",
                "calculator/", root, suffix, body, script, "calc")


def gyms_page(gyms, root, suffix):
    n_links = sum(1 for g in gyms if g.get("links"))
    body = f"""
<section class="hero2">
  <div class="eyebrow">For HYROX Training Clubs</div>
  <h1>Turn searches into members</h1>
  <p class="lede">Athletes across North Carolina use HYROX RDU to compare clubs, find intro offers and book a first class. Your club already has a page. Claim it to control what they see and to know what it's doing for you.</p>
  <div class="btnrow"><a class="pillbtn accent" href="{root}owners/{suffix}">Claim your club, free</a><a class="pillbtn ghost" href="#featured">Get featured</a></div>
</section>
<section class="feat3">
  <div><b>Your page, your words</b><p>Publish your prices, intro offer, opening hours, booking link and description. Changes go live as soon as we've verified you own the club.</p></div>
  <div><b>See what it brings in</b><p>Views of your listing, taps on your website, booking, phone and directions, and questions sent, for the last 30 days.</p></div>
  <div><b>Questions to your inbox</b><p>Athletes ask about beginner classes, HYROX coaching and your offer from your page. You read and reply from the portal.</p></div>
</section>
<section style="display:grid;gap:14px" id="featured">
  <h2>Two ways to be listed</h2>
  <div class="tiers">
    <div class="tier"><span class="eyebrow">Claimed</span><div class="p">Free</div><ul><li>Edit prices, offers, hours and links</li><li>30-day listing stats</li><li>Questions from athletes</li><li>"Updated by the club" badge</li></ul><a class="pillbtn small" href="{root}owners/{suffix}" style="justify-self:start">Claim your club</a></div>
    <div class="tier hot"><span class="eyebrow">Featured</span><div class="p">Coming soon</div><ul><li>Listed first in the club list and city pages</li><li>Featured badge on the map and your club page</li><li>A spot in the weekly blog roundup</li><li>Everything in Claimed</li></ul><a class="pillbtn accent small" href="{root}owners/{suffix}" style="justify-self:start">Register interest in the portal</a></div>
  </div>
</section>
<section class="faq2" aria-labelledby="gfaq"><h2 id="gfaq">Questions from gym owners</h2>
  <details><summary>Is HYROX RDU part of HYROX?</summary><p>No. HYROX RDU is an independent community guide. Only official HYROX Training Clubs are listed, and we link to your official HYROX listing.</p></details>
  <details><summary>Where does my current listing come from?</summary><p>Your address, contact details and hours come from your public HYROX Training Club listing. Prices, offers and links come from your own website. {n_links} clubs already have their booking, trial or HYROX class pages linked.</p></details>
  <details><summary>How do you verify owners?</summary><p>Sign in with your work email, tell us your role and how we can confirm it. We check and approve claims, usually within two business days.</p></details>
  <details><summary>Can I remove my listing?</summary><p>Yes. Ask from the portal and we'll take it down or correct it.</p></details>
</section>"""
    return page("For gym owners · Claim your HYROX Training Club listing · HYROX RDU",
                "Claim your club's page on HYROX RDU: publish prices and offers, see listing views and clicks, answer athletes' questions, and get featured.",
                "for-gyms/", root, suffix, body, "", "gyms")


def compare_page(root, suffix):
    body = """
<section class="hero2" style="gap:10px">
  <div class="eyebrow">Compare clubs</div>
  <h1 style="font-size:clamp(44px,6vw,80px)">Side by side</h1>
  <p class="lede" id="cmpLede">Add up to three clubs with the “+ Compare” buttons on club, city and free-trial pages.</p>
</section>
<div class="cwrapx"><table class="ctable" id="ctable"></table></div>"""
    script = """<script>
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const W = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
  const ids = (decodeURIComponent(location.hash.slice(1)) || "").split(",").filter(Boolean).slice(0, 3);
  const pick = ids.length ? ids : (window.RDUCompare ? RDUCompare.list().map(x => x.id) : []);
  if (!pick.length) { document.getElementById("ctable").innerHTML = `<tbody><tr><td>No clubs picked yet. <a href="${RDU_ROOT}clubs/${RDU_SUFFIX}">Browse clubs</a> or <a href="${RDU_ROOT}free-trials/${RDU_SUFFIX}">free trials</a> and tap “+ Compare”.</td></tr></tbody>`; return; }
  fetch(RDU_ROOT + "data/gyms.json").then(r => r.json()).then(d => {
    const G = pick.map(id => d.gyms.find(g => g.id === id)).filter(Boolean);
    document.getElementById("cmpLede").textContent = G.map(g => g.name).join(" vs ");
    const yes = (v, t) => v ? `<span class="yes">✓ ${t || ""}</span>` : `<span class="no">—</span>`;
    const link = (u, t) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${t} →</a>` : `<span class="no">—</span>`;
    const hrs = g => g.hours ? W.filter(x => (g.hours[x] || []).length).length + " days a week" + (W.some(x => (g.hours[x] || []).some(s => +s.split(":")[0] < 6)) ? ", opens before 6 am" : "") : `<span class="no">Not listed</span>`;
    const R = [
      ["Area", g => `${esc(g.city)} · ${esc(g.county)} County`],
      ["Type", g => esc(g.type.replace(/^Also (a|an) /, "").replace("Independent HYROX gym", "Independent"))],
      ["Intro offer", g => g.deals.length ? esc(g.deals[0].text.slice(0, 140)) : `<span class="no">None listed</span>`],
      ["Prices online", g => g.prices.length ? esc(g.prices.slice(0, 2).map(p => p.text.slice(0, 70)).join(" · ")) : `<span class="no">Not published</span>`],
      ["HYROX classes", g => link((g.links || {}).hyrox, "Their HYROX page")],
      ["Free trial", g => link((g.links || {}).trial, "Trial or drop-in")],
      ["Booking", g => link(g.bookingUrl || (g.links || {}).book, "Book or join")],
      ["Hours", hrs],
      ["Beginner friendly", g => yes((g.specialities || []).includes("beginnerFriendly"))],
      ["Showers", g => yes(g.amenities && g.amenities.showers)],
      ["Contact", g => [g.phone ? `<a href="tel:+1${esc(g.phone)}">Call</a>` : "", g.instagram ? `<a href="https://www.instagram.com/${esc(g.instagram)}/" target="_blank" rel="noopener">Instagram</a>` : "", g.website ? `<a href="${esc(g.website)}" target="_blank" rel="noopener">Website</a>` : ""].filter(Boolean).join(" · ")],
    ];
    document.getElementById("ctable").innerHTML = `<thead><tr><th></th>${G.map(g => `<td><a href="${RDU_ROOT}clubs/${slug(g.name)}/${RDU_SUFFIX}" style="color:inherit;text-decoration:none">${esc(g.name)}</a></td>`).join("")}</tr></thead><tbody>${R.map(([l, f]) => `<tr><th>${l}</th>${G.map(g => `<td>${f(g)}</td>`).join("")}</tr>`).join("")}</tbody>`;
  });
})();
</script>"""
    return page("Compare HYROX clubs side by side · HYROX RDU", "Compare up to three HYROX Training Clubs in North Carolina: offers, prices, HYROX classes, trials, hours and amenities.",
                "compare/", root, suffix, body, script, "compare")


DOMAIN = "hyroxrdu.com"


def build(site_dir, head, bench_path, root="../", suffix="", domain="hyroxrdu.com"):
    global DOMAIN
    DOMAIN = domain
    gyms = json.load(open(os.path.join(site_dir, "data", "gyms.json"), encoding="utf-8"))["gyms"]
    bench = json.load(open(bench_path, encoding="utf-8"))
    pages = {"start": start_page(gyms, bench, root, suffix), "free-trials": trials_page(gyms, root, suffix),
             "calculator": calculator_page(bench, root, suffix), "for-gyms": gyms_page(gyms, root, suffix), "compare": compare_page(root, suffix)}
    titles = {"start": "New to HYROX? Start here", "free-trials": "Free HYROX classes in NC", "calculator": "HYROX finish-time calculator", "for-gyms": "For gym owners", "compare": "Compare HYROX clubs"}
    for k, html in pages.items():
        path = os.path.join(site_dir, k, "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        h = head.replace('<meta property="og:title" content="HYROX RDU">', f'<meta property="og:title" content="{e(titles[k])} · HYROX RDU">')
        open(path, "w", encoding="utf-8").write(h + html + "\n</body>\n</html>\n")
    sm = os.path.join(site_dir, "sitemap.xml")
    if os.path.exists(sm):
        x = open(sm).read()
        add = "".join(f"  <url><loc>https://{DOMAIN}/{k}/</loc></url>\n" for k in pages if k != "compare")
        if "/start/" not in x:
            open(sm, "w").write(x.replace("</urlset>", add + "</urlset>"))
    return len(pages)
