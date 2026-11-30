/* HYROX RDU · site-wide search box for club, city and directory pages.
   <form class="sitesearch" data-base="../../" data-suffix=""> with an <input> and a <div class="sresults">.
   Suggests clubs, cities and counties from data/gyms.json and goes straight to their pages. */
(() => {
  const slug = s => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  document.querySelectorAll("form.sitesearch").forEach(form => {
    const base = form.dataset.base || "", suffix = form.dataset.suffix || "";
    const input = form.querySelector("input"), box = form.querySelector(".sresults");
    let gyms = null, hits = [], idx = -1;
    const load = () => gyms ? Promise.resolve(gyms) : fetch(base + "data/gyms.json").then(r => r.json()).then(d => (gyms = d.gyms));
    input.addEventListener("focus", load, { once: true });
    function build(q) {
      q = q.trim().toLowerCase(); if (q.length < 2 || !gyms) return [];
      const out = [];
      const words = q.split(/\s+/);
      [...new Set(gyms.map(g => g.city))].filter(c => c.toLowerCase().includes(q)).slice(0, 4)
        .forEach(c => out.push({ k: "City", n: `${c}, NC`, m: `${gyms.filter(g => g.city === c).length} clubs`, href: `${base}cities/${slug(c)}/${suffix}` }));
      gyms.filter(g => words.every(w => `${g.name} ${g.city} ${g.zip} ${g.county} ${g.type}`.toLowerCase().includes(w))).slice(0, 7)
        .forEach(g => out.push({ k: "Club", n: g.name, m: `${g.city}${g.deals.length ? " · intro deal" : ""}`, href: `${base}clubs/${slug(g.name)}/${suffix}` }));
      return out;
    }
    function show() {
      hits = build(input.value); idx = -1;
      box.innerHTML = hits.map((h, i) => `<a role="option" href="${esc(h.href)}" data-i="${i}"><span class="k">${h.k}</span><span class="n">${esc(h.n)}</span><span class="m">${esc(h.m)}</span></a>`).join("")
        + (input.value.trim().length >= 2 ? `<a role="option" class="all" href="${esc(base + suffix)}#search=${encodeURIComponent(input.value.trim())}">Search the map for “${esc(input.value.trim())}” →</a>` : "");
      box.hidden = !input.value.trim(); input.setAttribute("aria-expanded", !box.hidden);
    }
    input.addEventListener("input", () => load().then(show));
    input.addEventListener("keydown", e => {
      const opts = box.querySelectorAll("a");
      if ((e.key === "ArrowDown" || e.key === "ArrowUp") && opts.length) {
        e.preventDefault(); idx = (idx + (e.key === "ArrowDown" ? 1 : -1) + opts.length) % opts.length;
        opts.forEach((o, i) => o.setAttribute("aria-selected", i === idx));
      } else if (e.key === "Escape") box.hidden = true;
    });
    form.addEventListener("submit", e => {
      e.preventDefault();
      const opts = box.querySelectorAll("a"); const pick = opts[idx >= 0 ? idx : 0];
      if (pick) location.href = pick.getAttribute("href");
    });
    document.addEventListener("click", e => { if (!form.contains(e.target)) box.hidden = true; });
  });
})();
