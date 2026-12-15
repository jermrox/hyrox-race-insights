// HYROX NC results: athlete search across every race, athlete history, and full race leaderboards.
// Data: race/data/index.json and race/data/<race>.json (exported from public results via pyrox-client),
// results/a/<shard>.json (tools/build_athletes.py). window.RES_ROOT points at the site root.
(() => {
  const ROOT = window.RES_ROOT || "/";
  const CAT = { male: "Men", female: "Women", mixed: "Mixed" };
  const DIV = { open: "Open", pro: "Pro", doubles: "Doubles", pro_doubles: "Pro Doubles", relay: "Relay", adaptive: "Adaptive" };
  const catName = k => { const [g, d] = k.split("|"); return `${CAT[g] || g} ${DIV[d] || d}`; };
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = s => { if (s == null) return "–"; s = Math.round(s); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return h ? `${h}:${String(m).padStart(2, "0")}:${String(x).padStart(2, "0")}` : `${m}:${String(x).padStart(2, "0")}`; };
  const ACR = new Set(["emea", "usa", "nyc", "dc", "gp", "apac"]);
  const place = loc => loc.split("-").map(w => w.length <= 2 || ACR.has(w) ? w.toUpperCase() : w[0].toUpperCase() + w.slice(1)).join(" ");
  const fold = s => s.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
  const shardKey = w => { w = w.replace(/[^\p{L}\p{N}]/gu, ""); if (!w) return null; if (w.codePointAt(0) >= 0x2E80) return [...w][0]; return w.length >= 2 ? w.slice(0, 3) : null; };
  const analyse = (rid, cat, name, t) => `${ROOT}race/?race=${encodeURIComponent(rid)}&cat=${encodeURIComponent(cat)}&name=${encodeURIComponent(name)}&t=${t}`;
  const raceLink = rid => `${ROOT}results/${rid}/`;
  const getJSON = async u => { const r = await fetch(u); if (!r.ok) throw new Error(r.status); return r.json(); };

  // ---------- athlete search ----------
  const box = document.getElementById("asearch");
  if (box) {
    const input = box.querySelector("input"), out = document.getElementById("aresults"), hist = document.getElementById("ahistory");
    let meta = null, races = null, timer, seq = 0;
    const shards = new Map();
    const loadMeta = async () => {
      if (!meta) [meta, races] = await Promise.all([getJSON(`${ROOT}results/a/meta.json`), getJSON(`${ROOT}race/data/index.json`)]);
      races = races.reduce ? Object.fromEntries(races.map(r => [r.id, r])) : races;
    };
    const loadShard = k => {
      if (!shards.has(k)) shards.set(k, meta.shards.includes(k) ? getJSON(`${ROOT}results/a/${encodeURIComponent(k)}.json`).catch(() => []) : Promise.resolve([]));
      return shards.get(k);
    };
    async function find(q) {
      await loadMeta();
      const words = fold(q).replace(/,/g, " ").split(/\s+/).filter(Boolean);
      const keys = [...new Set(words.map(shardKey).filter(Boolean))];
      if (!keys.length) return null;
      const seen = new Set(), hits = [];
      for (const list of await Promise.all(keys.map(loadShard)))
        for (const e of list) {
          const id = e.slice(0, 5).join("\u0001");
          if (seen.has(id)) continue; seen.add(id);
          const h = fold(e[0]).replace(/,/g, " ");
          if (words.every(w => h.includes(w))) hits.push(e);
        }
      return hits;
    }
    // Whole-word matches ("li wei" -> "Li, Wei") rank above partial ones ("Oliver, Weiss").
    function people(hits, words) {
      const g = new Map();
      for (const e of hits) { const k = e[0] + "\u0001" + e[1]; if (!g.has(k)) g.set(k, []); g.get(k).push(e); }
      const whole = p => { const t = fold(p[0][0]).split(/[\s,-]+/); return words.every(w => t.includes(w)) ? 0 : 1; };
      return [...g.values()].sort((a, b) => whole(a) - whole(b) || b.length - a.length || Math.min(...a.map(e => e[4])) - Math.min(...b.map(e => e[4])));
    }
    function showHistory(list) {
      const rows = list.map(e => ({ e, r: races[meta.races[e[2]]], cat: meta.cats[e[3]] }))
        .filter(x => x.r).sort((a, b) => b.r.season - a.r.season || b.r.year - a.r.year || a.r.location.localeCompare(b.r.location));
      const best = {};
      rows.forEach(x => { if (!(x.cat in best) || x.e[4] < best[x.cat]) best[x.cat] = x.e[4]; });
      const [name, nat] = list[0];
      hist.innerHTML = `<div class="pan"><h2>${esc(name)}${nat ? ` <span class="muted" style="font-size:18px">${esc(nat)}</span>` : ""}</h2>
        <p class="note">${rows.length} result${rows.length === 1 ? "" : "s"} across ${new Set(rows.map(x => x.r.season)).size} season(s). ★ marks the best time in each category. Same-name athletes are grouped together, so check the races are yours.</p>
        <div class="tw"><table><thead><tr><th>Race</th><th class="n">Season</th><th>Category</th><th>Age group</th><th class="n">Time</th><th></th></tr></thead><tbody>
        ${rows.map(({ e, r, cat }) => `<tr><td><a href="${raceLink(r.id)}">${esc(place(r.location))} ${r.year}</a></td><td class="n">S${r.season}</td><td>${esc(catName(cat))}</td><td>${esc(e[5] || "–")}</td>
          <td class="n">${best[cat] === e[4] ? "★ " : ""}${fmt(e[4])}</td><td><a href="${analyse(r.id, cat, e[0], e[4])}">Analyse</a></td></tr>`).join("")}
        </tbody></table></div></div>`;
      hist.hidden = false; hist.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    async function run() {
      const q = input.value.trim(), my = ++seq;
      if (q.length < 2 && !(q.codePointAt(0) >= 0x2E80)) { out.innerHTML = `<p class="note">Type at least 3 letters of a surname.</p>`; return; }
      out.innerHTML = `<p class="note">Searching…</p>`;
      let hits; try { hits = await find(q); } catch (e) { if (my === seq) out.innerHTML = `<p class="note">Search couldn't load. Check your connection and try again.</p>`; return; }
      if (my !== seq) return;
      if (!hits) { out.innerHTML = `<p class="note">Type at least 3 letters of a surname.</p>`; return; }
      const ps = people(hits, fold(q).replace(/,/g, " ").split(/\s+/).filter(Boolean));
      if (!ps.length) { out.innerHTML = `<p class="note">No athlete found. Try the surname alone, or check the spelling on your race result.</p>`; return; }
      out.innerHTML = `<p class="note">${ps.length > 40 ? `Top 40 of ${ps.length.toLocaleString()} athletes. Add a first name to narrow it down.` : `${ps.length} athlete${ps.length === 1 ? "" : "s"}`}</p><div class="alist">` +
        ps.slice(0, 40).map((p, i) => { const b = p.reduce((a, e) => e[4] < a[4] ? e : a); return `<button type="button" data-i="${i}"><b>${esc(p[0][0])}</b><span>${esc(p[0][1] || "")} · ${p.length} race${p.length === 1 ? "" : "s"} · best ${fmt(b[4])}</span></button>`; }).join("") + "</div>";
      out.onclick = ev => { const b = ev.target.closest("button[data-i]"); if (b) showHistory(ps[+b.dataset.i]); };
    }
    input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 250); });
    box.addEventListener("submit", e => { e.preventDefault(); clearTimeout(timer); run(); });
    const q0 = new URLSearchParams(location.search).get("q"); if (q0) { input.value = q0; run(); }
  }

  // ---------- race leaderboard ----------
  const lb = document.getElementById("board");
  if (lb) {
    const rid = lb.dataset.race, catSel = document.getElementById("bcat"), agSel = document.getElementById("bag"), filt = document.getElementById("bq"),
      body = lb.querySelector("tbody"), more = document.getElementById("bmore"), info = document.getElementById("binfo");
    const sum = (r, idx) => idx.reduce((a, i) => r[4 + i] == null ? NaN : a + r[4 + i], 0);
    const RUNS = [0, 2, 4, 6, 8, 10, 12, 14], STAT = [1, 3, 5, 7, 9, 11, 13, 15];
    let data, rows = [], shown = 100;
    const draw = () => {
      const q = fold(filt.value.trim()), ag = agSel.value;
      const list = rows.filter(x => (!ag || x.r[2] === ag) && (!q || fold(x.r[0]).includes(q) || (x.r[1] || "").toLowerCase() === q));
      info.textContent = `${list.length.toLocaleString()} of ${rows.length.toLocaleString()} finishers`;
      body.innerHTML = list.slice(0, shown).map(({ r, rank, agRank }) => {
        const ru = sum(r, RUNS), st = sum(r, STAT);
        return `<tr><td class="n">${rank}</td><td><a href="${analyse(rid, catSel.value, r[0], r[3])}">${esc(r[0])}</a></td><td>${esc(r[1] || "")}</td><td>${esc(r[2] || "–")}</td><td class="n">${agRank || "–"}</td>
          <td class="n"><b>${fmt(r[3])}</b></td><td class="n">${isNaN(ru) ? "–" : fmt(ru)}</td><td class="n">${isNaN(st) ? "–" : fmt(st)}</td><td class="n">${fmt(r[20])}</td></tr>`;
      }).join("");
      more.hidden = list.length <= shown;
    };
    const pickCat = () => {
      const raw = [...(data[catSel.value] || [])].sort((a, b) => a[3] - b[3]), agc = {};
      rows = raw.map((r, i) => ({ r, rank: i + 1, agRank: r[2] ? (agc[r[2]] = (agc[r[2]] || 0) + 1) : 0 }));
      const ags = [...new Set(raw.map(r => r[2]).filter(Boolean))].sort();
      agSel.innerHTML = `<option value="">All age groups</option>` + ags.map(a => `<option>${esc(a)}</option>`).join("");
      shown = 100; draw();
    };
    getJSON(`${ROOT}race/data/${rid}.json`).then(d => {
      data = d;
      const order = ["male|open", "female|open", "male|pro", "female|pro", "male|doubles", "female|doubles", "mixed|doubles", "male|pro_doubles", "female|pro_doubles", "mixed|pro_doubles", "male|relay", "female|relay", "mixed|relay"];
      const rank = k => { const i = order.indexOf(k); return i < 0 ? 99 : i; };
      const keys = Object.keys(d).sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
      catSel.innerHTML = keys.map(k => `<option value="${k}">${catName(k)} · ${d[k].length.toLocaleString()}</option>`).join("");
      const want = new URLSearchParams(location.search).get("cat"); if (keys.includes(want)) catSel.value = want;
      pickCat();
    }).catch(() => { info.textContent = "The full results couldn't load. Reload the page to try again."; });
    catSel.onchange = pickCat; agSel.onchange = () => { shown = 100; draw(); };
    filt.oninput = () => { shown = 100; draw(); };
    more.onclick = () => { shown += 200; draw(); };
  }
})();
