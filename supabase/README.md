# HYROX RDU · backend setup (Supabase + hyroxrdu.com)

The website is static (GitHub Pages). Everything people submit (sign-ups, questions, accounts, saved races, saved clubs,
gym-owner claims and listing edits) lives in a free Supabase project. Until the project is connected, the site still works
as a read-only guide and the forms say "opens soon".

## 1. Create the Supabase project (5 minutes)

1. Sign up at [supabase.com](https://supabase.com) and create a project (any name, e.g. `hyroxrdu`; pick the US East region).
2. Open **SQL Editor → New query**, paste all of [`schema.sql`](schema.sql) and click **Run**. It is safe to run again later.
3. Open **Authentication → URL Configuration**:
   - **Site URL:** `https://hyroxrdu.com`
   - **Redirect URLs:** add `https://hyroxrdu.com/**` and `https://www.hyroxrdu.com/**`
4. Open **Authentication → Providers → Email** and keep **Email** enabled (sign-in uses magic links, no passwords).
   For real traffic, set up custom SMTP under **Authentication → Emails** so sign-in emails come from your domain
   (Supabase's built-in sender is limited to a few emails per hour).

## 2. Connect the website

In **Supabase → Project Settings → API**, copy the **Project URL** and the **anon public** key.
The anon key is meant to be public: the database's Row Level Security rules decide what it can do.
**Never** put the `service_role` key in the website or in GitHub variables.

In GitHub: **Settings → Secrets and variables → Actions → Variables → New repository variable**:

| Name | Value |
| --- | --- |
| `SUPABASE_URL` | `https://<your-project>.supabase.co` |
| `SUPABASE_ANON_KEY` | the anon public key |

Then run **Actions → Deploy website → Run workflow**. Forms, sign-in and the owner portal switch on.

## 3. Make yourself the admin

Sign in once on `https://hyroxrdu.com/account/`, then in **SQL Editor** run:

```sql
update public.profiles set is_admin = true
where id = (select id from auth.users where email = 'you@example.com');
```

## 4. Day-to-day

**Read sign-ups and questions:** Table Editor → `leads` (export to CSV from there).

**Approve a gym owner's claim:** Table Editor → `gym_claims`, check the evidence, then set `status` to `approved`
(or `rejected`). Or in SQL:

```sql
update public.gym_claims set status = 'approved', reviewed_at = now() where id = 123;
```

Once approved, the owner's edits in `/owners/` go live on the club's page with an "Updated by the club" badge.

**Remove an owner edit:** delete the club's row in `gym_overrides`.

**Feature a club (paid or launch-partner placement):** featured clubs list first, carry a "Featured" badge on the
map and their club page. Owners ask from the portal ("Get featured"), which lands in `leads` with interest
`gym-owner`. To switch one on (the club id is the `HGY_...` id in `site/data/gyms.json`):

```sql
insert into public.featured_listings (gym_id, starts_on, ends_on, note)
values ('HGY_xxx', current_date, current_date + 30, 'Paid Dec 2026');
```

It stops showing on its own after `ends_on`. Delete the row to stop it early.

**Listing stats:** `club_events` holds anonymous counts (views, link taps, questions) per club. Approved owners
see their own totals in the portal; as admin you can run, for example:

```sql
select gym_id, kind, count(*) from public.club_events where created_at > now() - interval '30 days'
group by 1, 2 order by 3 desc;
```

## 5. Weekly data refresh

The *Deploy website* workflow re-scrapes every Monday when the repository has a Bright Data key:

- **Secrets → `BRIGHTDATA_API_KEY`**: your Bright Data API key
- **Variables → `BRIGHTDATA_ZONE`**: your Web Unlocker zone name (default `web_unlocker1`)

You can also refresh on demand: **Actions → Deploy website → Run workflow → tick "Re-scrape clubs"**.

## 6. Point hyroxrdu.com at the site

The complete, ordered launch list (DNS for the site, Resend email and Search Console, HTTPS, lead emails, analytics) is in `docs/LAUNCH.md`.

The site publishes a `CNAME` file for `hyroxrdu.com`. At your domain registrar's DNS settings add:

| Type | Host | Value |
| --- | --- | --- |
| A | `@` | `185.199.108.153` |
| A | `@` | `185.199.109.153` |
| A | `@` | `185.199.110.153` |
| A | `@` | `185.199.111.153` |
| CNAME | `www` | `jermrox.github.io` |

Then in GitHub **Settings → Pages**: set **Source** to **GitHub Actions**, enter `hyroxrdu.com` as the custom domain,
wait for the DNS check to pass, and tick **Enforce HTTPS**. DNS changes can take up to a day to spread.

## What each table holds

| Table | What | Who can read | Who can write |
| --- | --- | --- | --- |
| `leads` | Newsletter sign-ups and "Ask us" questions | Admins | Anyone (insert only) |
| `profiles` | One row per account | The account holder, admins | The account holder (name only) |
| `favorites` | Saved clubs | Their owner | Their owner |
| `saved_races` | Saved race results | Their owner | Their owner |
| `gym_claims` | Owner claims and their status | The claimant, admins | Claimant submits; admins approve |
| `gym_overrides` | Owner edits shown on the site | Everyone | Approved owners of that club, admins |
