/* HYROX RDU · shared site client: Supabase auth + data, used by every page.
   Reads window.SITE.supabaseUrl / supabaseAnonKey. Without them (or without network access) every call
   resolves to a friendly "not connected" result so pages still work as a read-only guide. */
window.RDU = (() => {
  const S = window.SITE || {};
  let client = null;
  try {
    if (S.supabaseUrl && S.supabaseAnonKey && window.supabase && window.supabase.createClient) {
      client = window.supabase.createClient(S.supabaseUrl, S.supabaseAnonKey, { auth: { persistSession: true, detectSessionInUrl: true } });
    }
  } catch (e) { client = null; }
  const OFF = { error: { message: "Accounts aren't switched on yet. Check back soon." } };
  const connected = () => !!client;

  async function user() {
    if (!client) return null;
    try { const { data } = await client.auth.getSession(); return data.session ? data.session.user : null; } catch { return null; }
  }
  function onAuth(cb) {
    if (!client) { cb(null); return; }
    user().then(cb);
    client.auth.onAuthStateChange((_e, session) => cb(session ? session.user : null));
  }
  async function signIn(email, redirectTo) {
    if (!client) return OFF;
    return client.auth.signInWithOtp({ email, options: { emailRedirectTo: redirectTo || location.href.split("#")[0] } });
  }
  async function signOut() { if (client) await client.auth.signOut(); }

  async function addLead(fields) {
    if (!client) return OFF;
    const row = {
      email: String(fields.email || "").trim(), name: (fields.name || "").trim() || null,
      interest: fields.interest || "newsletter", gym_id: fields.gym_id || null,
      message: (fields.message || "").trim() || null, source_page: location.pathname.slice(0, 200),
    };
    return client.from("leads").insert(row);
  }

  async function favorites() {
    if (!client) return [];
    const { data } = await client.from("favorites").select("gym_id");
    return (data || []).map(r => r.gym_id);
  }
  async function setFavorite(gymId, on) {
    if (!client) return OFF;
    return on ? client.from("favorites").upsert({ gym_id: gymId }) : client.from("favorites").delete().eq("gym_id", gymId);
  }

  async function overrides() {
    if (!client) return {};
    try {
      const { data } = await client.from("gym_overrides").select("*");
      return Object.fromEntries((data || []).map(r => [r.gym_id, r]));
    } catch { return {}; }
  }

  async function saveRace(r) {
    if (!client) return OFF;
    return client.from("saved_races").upsert(r, { onConflict: "user_id,race_id,category,athlete_name" });
  }
  async function savedRaces() {
    if (!client) return [];
    const { data } = await client.from("saved_races").select("*").order("created_at", { ascending: false });
    return data || [];
  }
  async function deleteRace(id) { if (client) return client.from("saved_races").delete().eq("id", id); }

  async function claims() {
    if (!client) return [];
    const { data } = await client.from("gym_claims").select("*").order("created_at", { ascending: false });
    return data || [];
  }
  async function submitClaim(c) { if (!client) return OFF; return client.from("gym_claims").insert(c); }
  async function saveOverride(o) { if (!client) return OFF; return client.from("gym_overrides").upsert(o); }

  /** Layer an owner's approved edits over the scraped listing. */
  function applyOverride(g, o) {
    if (!o) return g;
    const out = { ...g, ownerEdited: true };
    if (o.description) out.description = o.description;
    if (o.phone) out.phone = o.phone.replace(/\D/g, "").slice(-10);
    if (o.website) out.website = o.website;
    if (o.instagram) out.instagram = o.instagram.replace(/^@/, "");
    if (o.booking_url) out.bookingUrl = o.booking_url;
    if (Array.isArray(o.prices) && o.prices.length) out.prices = o.prices.map(t => ({ text: String(t.text || t), source: o.website || g.website || "" , owner: true }));
    if (Array.isArray(o.deals) && o.deals.length) out.deals = o.deals.map(t => ({ text: String(t.text || t), source: o.website || g.website || "", owner: true }));
    if (o.hours && Object.keys(o.hours).length) out.hours = o.hours;
    return out;
  }

  /** Top-bar account link: "Sign in" or the athlete's initial. */
  function mountAccountLink(el, base) {
    if (!el) return;
    if (!client) { el.hidden = true; return; }
    onAuth(u => {
      el.hidden = false;
      el.textContent = u ? "My account" : "Sign in";
      el.href = (base || "") + "account/";
    });
  }

  return { connected, user, onAuth, signIn, signOut, addLead, favorites, setFavorite, overrides, saveRace, savedRaces, deleteRace, claims, submitClaim, saveOverride, applyOverride, mountAccountLink };
})();
