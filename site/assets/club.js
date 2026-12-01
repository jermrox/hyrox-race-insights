/* HYROX RDU · club page runtime.
   The page is complete static HTML; this adds what needs the database or the clock:
   open-now status, owner edits from Supabase, save to account, "ask this club" and share. */
(() => {
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let g = JSON.parse($("gymdata").textContent);
  const D = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
  const W = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
  const toast = m => { const t = $("toast"); t.textContent = m; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => t.hidden = true, 2400); };
  const fmtT = t => { let [h, m] = t.split(":").map(Number); if (h === 24) h = 0; const ap = h >= 12 ? "PM" : "AM"; const hh = h % 12 || 12; return m ? `${hh}:${String(m).padStart(2, "0")} ${ap}` : `${hh} ${ap}`; };
  const fmtPhone = p => p && p.length === 10 ? `(${p.slice(0, 3)}) ${p.slice(3, 6)}-${p.slice(6)}` : p;
  const live = window.RDU && RDU.connected();

  function status() {
    const st = $("status"); if (!g.hours) { st.hidden = true; return; }
    const now = new Date(), mins = now.getHours() * 60 + now.getMinutes(), today = D[now.getDay()];
    const toM = t => { const [a, b] = t.split(":").map(Number); return a * 60 + b; };
    const slots = (g.hours[today] || []).map(s => s.split("-"));
    const cur = slots.find(([a, b]) => mins >= toM(a) && mins < (toM(b) || 1440));
    const next = slots.find(([a]) => toM(a) > mins);
    st.hidden = false; st.className = "status" + (cur ? " open" : "");
    st.textContent = cur ? `Open now · closes ${fmtT(cur[1])}` : next ? `Closed · opens ${fmtT(next[0])}` : "Closed today";
    document.querySelectorAll(".today").forEach(x => x.classList.remove("today"));
    document.querySelectorAll(`[data-day="${today}"]`).forEach(x => x.classList.add("today"));
  }

  // Owner edits approved in the gym-owner portal show here straight away.
  function applyOwner() {
    $("ownerNote").hidden = false;
    const li = (items, cls) => items.map(x => `<li>${esc(x.text)}${x.source ? `<br><a href="${esc(x.source)}" target="_blank" rel="noopener">From the club</a>` : ""}</li>`).join("");
    if (g.deals.length) { $("dealsSec").hidden = false; $("deals").innerHTML = li(g.deals); }
    if (g.prices.length) $("prices").innerHTML = `<ul class="offers p">${li(g.prices)}</ul>`;
    if (g.description) { $("aboutSec").hidden = false; $("about").textContent = g.description; }
    if (g.hours) $("hours").innerHTML = W.map(d => `<span data-day="${d}">${d[0].toUpperCase() + d.slice(1)}</span><span data-day="${d}">${(g.hours[d] || []).map(s => s.split("-").map(fmtT).join(" – ")).join(", ") || "Closed"}</span>`).join("");
    if (g.phone) document.querySelectorAll("[data-phone]").forEach(a => { a.href = "tel:+1" + g.phone; const s = a.querySelector("small") || a; s.textContent = fmtPhone(g.phone); });
    if (g.website) document.querySelectorAll("[data-website]").forEach(a => a.href = g.website);
    if (g.bookingUrl) document.querySelectorAll("[data-book]").forEach(a => { a.href = g.bookingUrl; a.hidden = false; });
    status();
  }

  async function boot() {
    status();
    if (!live) return;
    RDU.track(g.id, "view", null, "club page");
    RDU.featured().then(f => { if (f[g.id]) $("featured").hidden = false; });
    document.addEventListener("click", e => {
      const a = e.target.closest("a[href]"); if (!a || !a.closest(".clubhero, .hxband, .card")) return;
      const href = a.getAttribute("href"); if (!/^(https?:|tel:|mailto:)/.test(href) || href.includes(location.host)) return;
      RDU.track(g.id, "click", RDU.linkKind(g, href), "club page");
    });
    const ov = await RDU.overrides();
    if (ov[g.id]) { g = RDU.applyOverride(g, ov[g.id]); applyOwner(); }
    RDU.onAuth(async u => {
      const favs = u ? await RDU.favorites() : [];
      const on = favs.includes(g.id); $("save").setAttribute("aria-pressed", on); $("saveT").textContent = on ? "Saved" : "Save club";
    });
  }

  $("save").onclick = async () => {
    if (!live) { toast("Accounts open soon"); return; }
    const u = await RDU.user();
    if (!u) { location.href = $("save").dataset.account + "?next=" + encodeURIComponent(location.pathname.replace(/^\//, "")); return; }
    const on = $("save").getAttribute("aria-pressed") !== "true";
    const { error } = await RDU.setFavorite(g.id, on);
    if (error) { toast("Couldn't save that. Try again."); return; }
    $("save").setAttribute("aria-pressed", on); $("saveT").textContent = on ? "Saved" : "Save club"; toast(on ? "Saved to your account" : "Removed");
  };

  $("share").onclick = async () => {
    try { if (navigator.share) { await navigator.share({ title: g.name, url: location.href }); return; } } catch { }
    try { await navigator.clipboard.writeText(location.href); toast("Link copied"); } catch { toast(location.href); }
  };

  // Ask the club: goes to our inbox when the database is connected, otherwise straight to the club.
  $("askForm").onsubmit = async e => {
    e.preventDefault();
    const em = $("askEmail"), msg = $("askMsg"), note = $("askNote");
    if (!em.value || !em.checkValidity()) { note.textContent = "Enter a valid email so they can reply."; em.focus(); return; }
    if (!msg.value.trim()) { note.textContent = "Add your question."; msg.focus(); return; }
    if (live) {
      note.textContent = "Sending…";
      RDU.track(g.id, "lead", "ask form", "club page");
      const { error } = await RDU.addLead({ email: em.value, name: $("askName").value, interest: "find-a-club", gym_id: g.id, message: `[${g.name}] ${msg.value}` });
      if (!error) { note.textContent = "Sent. We'll pass it to the club and you'll hear back by email."; $("askForm").reset(); return; }
    }
    if (g.email) { location.href = `mailto:${g.email}?subject=${encodeURIComponent("HYROX question from " + location.hostname)}&body=${encodeURIComponent(msg.value + "\n\n" + ($("askName").value || "") + "\n" + em.value)}`; note.textContent = "Opening your email app…"; return; }
    note.innerHTML = g.links && g.links.contact ? `Message them on their <a href="${esc(g.links.contact)}" target="_blank" rel="noopener">contact page</a>.` : g.phone ? `Call them on <a href="tel:+1${esc(g.phone)}">${esc(fmtPhone(g.phone))}</a>.` : "Use the links above to reach the club.";
  };

  boot();
})();
