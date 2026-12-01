// HYROX RDU · notify-lead
// Emails you (and the club's approved owner, when the question is about a claimed club) every time a row
// is added to public.leads: "Ask this club" questions, sign-ups, "Get featured" requests, help messages.
//
// Wire-up (see docs/LAUNCH.md): deploy this function, set its secrets, then add a Database Webhook on
// INSERT into public.leads that POSTs to this function with the header  x-webhook-secret: <WEBHOOK_SECRET>.
//
// Secrets:  RESEND_API_KEY   NOTIFY_TO (your inbox)   WEBHOOK_SECRET
// Optional: NOTIFY_FROM (default "HYROX RDU <alerts@hyroxnc.com>", needs the Resend domain verified), SITE_URL (default https://hyroxnc.com)
// Provided by Supabase automatically: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY (never exposed to the browser)
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.45.4";

const env = (k: string, d = "") => Deno.env.get(k) ?? d;
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));

async function send(to: string[], subject: string, html: string, replyTo?: string) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${env("RESEND_API_KEY")}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: env("NOTIFY_FROM", "HYROX RDU <alerts@hyroxnc.com>"), to, subject, html, reply_to: replyTo }),
  });
  if (!r.ok) throw new Error(`Resend ${r.status}: ${await r.text()}`);
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return new Response("POST only", { status: 405 });
  if (!env("WEBHOOK_SECRET") || req.headers.get("x-webhook-secret") !== env("WEBHOOK_SECRET")) return new Response("forbidden", { status: 403 });
  const body = await req.json().catch(() => null);
  const lead = body?.record;
  if (!lead?.email) return new Response("no lead", { status: 400 });

  const db = createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"), { auth: { persistSession: false } });
  const rows = [
    ["Interest", lead.interest], ["From", `${lead.name ? lead.name + " · " : ""}${lead.email}`], ["Club", lead.gym_id],
    ["Page", lead.source_page], ["Message", lead.message],
  ].filter(([, v]) => v).map(([k, v]) => `<tr><td style="padding:4px 12px 4px 0;color:#666">${k}</td><td style="padding:4px 0">${esc(v)}</td></tr>`).join("");
  const html = `<div style="font-family:system-ui,sans-serif;font-size:15px"><h2 style="margin:0 0 12px">New ${esc(lead.interest)} on HYROX RDU</h2><table>${rows}</table><p style="color:#666;font-size:13px">Reply to this email to answer ${esc(lead.email)} directly.</p></div>`;

  const sent: string[] = [];
  if (env("NOTIFY_TO")) { await send([env("NOTIFY_TO")], `HYROX RDU · ${lead.interest}${lead.gym_id ? " · club question" : ""}`, html, lead.email); sent.push("admin"); }

  // Pass "Ask this club" questions straight to the club's approved owner(s).
  if (lead.gym_id && lead.interest === "find-a-club") {
    const { data: claims } = await db.from("gym_claims").select("user_id,gym_name").eq("gym_id", lead.gym_id).eq("status", "approved");
    for (const c of claims ?? []) {
      const { data } = await db.auth.admin.getUserById(c.user_id);
      const to = data?.user?.email;
      if (!to) continue;
      const msg = String(lead.message ?? "").replace(/^\[[^\]]*\]\s*/, "");
      await send([to], `New question for ${c.gym_name ?? "your club"} from HYROX RDU`,
        `<div style="font-family:system-ui,sans-serif;font-size:15px"><p>${esc(lead.name || "An athlete")} asked about ${esc(c.gym_name ?? "your club")} on ${esc(new URL(env("SITE_URL", "https://hyroxnc.com")).hostname)}:</p><blockquote style="border-left:4px solid #eafb04;margin:0;padding:6px 12px">${esc(msg)}</blockquote><p>Reply to this email to answer them directly. You can also see all questions in the <a href="${env("SITE_URL", "https://hyroxnc.com")}/owners/">owner portal</a>.</p></div>`,
        lead.email);
      sent.push("owner");
    }
  }
  return Response.json({ ok: true, sent });
});
