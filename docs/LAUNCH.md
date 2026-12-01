# HYROX RDU launch checklist

Everything the site needs to go live at **hyroxrdu.com**, in order. Items marked ✅ are already done.
Each step says where to click; nothing here needs code.

| # | Step | Who | Time |
|---|------|-----|------|
| 1 | Merge PR #1 into `main` | You (GitHub) | 1 min |
| 2 | Turn on GitHub Pages | You (GitHub) | 2 min |
| 3 | DNS records at Namecheap | You (Namecheap) | 10 min |
| 4 | HTTPS | You (GitHub) | 1 min, after DNS |
| 5 | Supabase (accounts, owner portal, leads, stats) | You (Supabase + GitHub) | 15 min |
| 6 | Lead and question emails (Resend) | You (Supabase) | 10 min |
| 7 | Google Search Console + sitemap | You, then Claude | 5 min |
| 8 | Analytics (optional) | You (Google Analytics + GitHub) | 5 min |
| 9 | Bright Data key for the weekly refresh (optional) | You (GitHub) | 2 min |
| 10 | Before charging anyone | You | — |

---

## 1. Merge PR #1

GitHub → jermrox/hyrox-race-insights → Pull requests → #1 → **Ready for review** → **Merge**.
The deploy workflow only publishes from `main`.

## 2. GitHub Pages

Repository **Settings → Pages**:
- **Source:** GitHub Actions
- **Custom domain:** `hyroxrdu.com` → Save (the site already ships a `CNAME` file with this domain)

## 3. DNS at Namecheap

Namecheap → **Domain List** → hyroxrdu.com → **Manage** → **Advanced DNS**.

First **delete** the parking records: the `www` CNAME pointing to `parkingpage.namecheap.com` and any
**URL Redirect Record** on `@`.

Then add these records (Namecheap "Host" is the part before `.hyroxrdu.com`; `@` means the domain itself):

**Website (GitHub Pages)**

| Type | Host | Value |
|------|------|-------|
| A Record | `@` | `185.199.108.153` |
| A Record | `@` | `185.199.109.153` |
| A Record | `@` | `185.199.110.153` |
| A Record | `@` | `185.199.111.153` |
| CNAME Record | `www` | `jermrox.github.io.` |

**Email sending (Resend)** ✅ the domain is already created in your Resend account; it verifies once these exist.

| Type | Host | Value | Priority |
|------|------|-------|----------|
| TXT Record | `resend._domainkey` | `p=MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDFGR0/8KAQEZq1HRBVRDpHY71g5s3sA+HqlMHi7J9FQzAcRyPL0xg60sU1Hvd/ybR3fHKvNsYz4k8JPC3XsPY19V/qUD4TvVp81LRwiE/Wga1UHC+JpCu+8xWZao+QLxbpgxBLatvFO9LUT01/3BYWMtKp9GXag5Hn9tlJVO/iOwIDAQAB` | |
| MX Record (under **Mail Settings → Custom MX**) | `send` | `feedback-smtp.us-east-1.amazonses.com` | 10 |
| TXT Record | `send` | `v=spf1 include:amazonses.com ~all` | |
| CNAME Record | `rsend` | `send.forge.rmta.net` | |

Optional but recommended for deliverability: TXT Record, host `_dmarc`, value `v=DMARC1; p=none;`

**Search Console** (step 7 gives you this one): TXT Record, host `@`, value `google-site-verification=…`

DNS usually updates within an hour. Ask Claude to "check the hyroxrdu.com DNS" and it will confirm every record.

## 4. HTTPS

When the domain resolves, repository **Settings → Pages** → tick **Enforce HTTPS** (GitHub issues the certificate
automatically; it can take up to a day the first time).

## 5. Supabase

Follow `supabase/README.md` sections 1–3: create the project, run `supabase/schema.sql` in the SQL editor, set
**Authentication → URL configuration** (site URL `https://hyroxrdu.com`, redirect URLs `https://hyroxrdu.com/**`),
add repository variables `SUPABASE_URL` and `SUPABASE_ANON_KEY` (**Settings → Secrets and variables → Actions →
Variables**), then make yourself admin. Re-run the "Build and deploy site" workflow. This switches on accounts,
saved races and clubs, the owner portal, "Ask this club", listing stats and Featured clubs.

## 6. Lead and question emails

Every new lead (sign-ups, "Ask this club" questions, "Get featured" requests, help messages) is emailed to you,
and club questions are also emailed to the club's approved owner, with reply-to set to the athlete.

1. Resend → **API Keys** → create a key with **Sending access** for `hyroxrdu.com`.
2. Deploy the function (Supabase CLI, from the repo folder):
   ```
   supabase login
   supabase link --project-ref <your project ref>
   supabase functions deploy notify-lead --no-verify-jwt
   supabase secrets set RESEND_API_KEY=<key> NOTIFY_TO=<your inbox> WEBHOOK_SECRET=<any long random text>
   ```
3. Supabase → **Database → Webhooks → Create**: table `public.leads`, event **Insert**, type **Supabase Edge
   Function** `notify-lead`, HTTP header `x-webhook-secret: <the same WEBHOOK_SECRET>`.
4. Test: submit "Ask this club" on any club page; the email arrives in a few seconds.

Until the Resend domain verifies (step 3 DNS), emails can't be sent from `alerts@hyroxrdu.com`.

## 7. Google Search Console

1. search.google.com/search-console → **Add property** → **Domain** → `hyroxrdu.com`.
2. Copy the `google-site-verification=…` TXT value into Namecheap (step 3) and press **Verify**.
3. Tell Claude "submit the hyroxrdu.com sitemap": your connected Search Console account can then submit
   `https://hyroxrdu.com/sitemap.xml` (the club, city, blog and landing pages, 150+ URLs) and track indexing.

(Alternative if you'd rather not touch DNS: choose **URL prefix**, pick the **HTML tag** method, and put the
code from `content="…"` into the repository variable `GSC_VERIFICATION`, then redeploy.)

## 8. Analytics (optional)

The site already counts listing views and taps per club in Supabase (no cookies). For site-wide traffic:
Google Analytics → **Admin → Create → Property** "HYROX RDU" → **Web** stream for `https://hyroxrdu.com` →
copy the **Measurement ID** (`G-…`) into the repository variable `GA_MEASUREMENT_ID` and redeploy. It loads only
for visitors without Do Not Track / Global Privacy Control, with ad features off, and the privacy page updates
itself to say so.

## 9. Weekly refresh key (optional)

The Monday GitHub workflow refreshes clubs and news when the repository secret `BRIGHTDATA_API_KEY` is set
(**Settings → Secrets and variables → Actions → Secrets**). The scheduled Claude agent (Mondays 2:23 pm ET)
works without it because the key is on the Claude environment; it opens a draft PR with club and price changes.

## 10. Before charging anyone

- **The name.** HYROX's brand guidelines for licensees forbid "HYROX" in domain names. You're not a licensee,
  so general trademark law applies, but taking money on hyroxrdu.com raises the risk. Get a short opinion from a
  trademark lawyer before selling Featured listings, and have a neutral fallback domain ready.
- **Data source.** hyrox.com's terms restrict automated collection and commercial use. Moving clubs onto
  owner-claimed listings over time (the owner portal) reduces reliance on the finder.
- **Payments.** Featured listings are switched on by hand (`supabase/README.md` → "Feature a club"); add Stripe
  Payment Links when you set a price.

## Already done ✅

- Site: map, 107 club pages, 33 city pages, directory, NC index, matcher, free classes, calculator, compare,
  blog, for-gyms, account, owner portal, privacy, terms, 404, manifest, sitemap, robots.txt, structured data.
- Verified membership prices for 21 clubs (`content/pricing/verified.json`); chains marked "set by the studio".
- Resend domain `hyroxrdu.com` created (pending DNS).
- Weekly club and price agent scheduled; weekly GitHub refresh workflow.
