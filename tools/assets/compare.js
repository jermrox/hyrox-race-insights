/* HYROX RDU · compare tray. Any button with data-compare="<club id>" data-name="<name>" adds or
   removes that club (up to three). The tray sits at the bottom of the screen and opens /compare/.
   Picks are kept in this browser only (localStorage). Also records recently viewed clubs. */
(() => {
  const KEY = "rdu:compare", MAX = 3;
  const root = window.RDU_ROOT || "", suffix = window.RDU_SUFFIX || "";
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
  const write = v => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { } };
  let list = read();

  const css = document.createElement("style");
  css.textContent = `.cmptray{position:fixed;z-index:1200;left:50%;bottom:calc(16px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);display:flex;align-items:center;gap:10px;flex-wrap:wrap;justify-content:center;max-width:calc(100vw - 24px);padding:10px 10px 10px 16px;border-radius:999px;background:#fff;color:#0d0c11;box-shadow:0 18px 50px rgb(0 0 0 / .5);font-weight:700;font-size:14px}
.cmptray .chipx{display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border-radius:999px;background:#f1f1f4;font-size:13px;max-width:180px}
.cmptray .chipx span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cmptray .chipx button{border:0;background:none;cursor:pointer;font-size:15px;line-height:1;padding:0 2px;color:#6b6b75}
.cmptray a{background:#0d0c11;color:#fff;text-decoration:none;padding:9px 16px;border-radius:999px;white-space:nowrap}
.cmptray a[aria-disabled=true]{opacity:.4;pointer-events:none}
.cmpbtn[aria-pressed=true]{background:var(--accent,#eafb04)!important;color:#0d0c11!important;border-color:var(--accent,#eafb04)!important}
@media (prefers-reduced-motion:no-preference){.cmptray{animation:cmpIn .25s ease-out}@keyframes cmpIn{from{transform:translate(-50%,16px);opacity:0}}}`;
  document.head.appendChild(css);
  const tray = document.createElement("div"); tray.className = "cmptray"; tray.setAttribute("role", "region"); tray.setAttribute("aria-label", "Clubs to compare");
  document.body.appendChild(tray);

  function render() {
    document.querySelectorAll("[data-compare]").forEach(b => {
      const on = list.some(x => x.id === b.dataset.compare);
      b.setAttribute("aria-pressed", on); b.textContent = on ? "✓ Comparing" : "+ Compare";
    });
    tray.hidden = !list.length || /\/compare\//.test(location.pathname);
    tray.innerHTML = list.map(x => `<span class="chipx"><span>${esc(x.name)}</span><button type="button" data-rm="${esc(x.id)}" aria-label="Remove ${esc(x.name)}">×</button></span>`).join("")
      + `<a href="${root}compare/${suffix}#${encodeURIComponent(list.map(x => x.id).join(","))}" aria-disabled="${list.length < 2}">${list.length < 2 ? "Add one more" : `Compare ${list.length}`} →</a>`;
  }
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-compare]");
    if (b) {
      e.preventDefault(); e.stopPropagation();
      const id = b.dataset.compare;
      if (list.some(x => x.id === id)) list = list.filter(x => x.id !== id);
      else { if (list.length >= MAX) list.shift(); list.push({ id, name: b.dataset.name || id }); }
      write(list); render(); return;
    }
    const rm = e.target.closest("[data-rm]");
    if (rm) { list = list.filter(x => x.id !== rm.dataset.rm); write(list); render(); }
  }, true);
  addEventListener("storage", ev => { if (ev.key === KEY) { list = read(); render(); } });
  render();

  window.RDUCompare = { list: () => list.slice(), refresh: render };
  // Recently viewed clubs (club pages carry #gymdata)
  const gd = document.getElementById("gymdata");
  if (gd) {
    try {
      const g = JSON.parse(gd.textContent), R = (JSON.parse(localStorage.getItem("rdu:recent")) || []).filter(x => x.id !== g.id);
      R.unshift({ id: g.id, name: g.name, path: location.pathname.split("/clubs/")[1] || "" });
      localStorage.setItem("rdu:recent", JSON.stringify(R.slice(0, 6)));
    } catch { }
  }
})();
