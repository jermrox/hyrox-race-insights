---
name: hyrox-rdu-clubs
description: Weekly HYROX RDU club agent. Finds new or removed official HYROX Training Clubs in North Carolina, re-checks every club's membership prices against its own website, reviews new prices into content/pricing/verified.json, rebuilds the site and opens a pull request. Use when asked to refresh clubs, check or verify prices, find new HYROX affiliates, or run the weekly club update.
---

# HYROX RDU club agent

Two jobs, every week: keep the list to **official HYROX Training Clubs only**, and keep **membership prices correct**.
Nothing reaches the site unless it passes the checks below. When in doubt, leave it out and say why.

Network: club websites are fetched through the Bright Data Web Unlocker. In a Claude cloud session the key is
injected by the proxy; elsewhere set `BRIGHTDATA_API_KEY` (and `BRIGHTDATA_ZONE` if not `cli_unlocker`).

## 1. Official clubs

The club list comes only from the official HYROX Training Club finder (`tools/refresh_gyms.sh`, which needs
Playwright). Note: hyrox.com's terms restrict automated collection; the site owner has chosen to keep this
source. Do not add clubs from any other source, however official they claim to be.

```bash
bash tools/refresh_gyms.sh          # collect clubs, enrich, links, candidate prices (20-40 min)
python3 tools/club_diff.py          # added / removed clubs vs the last commit, and any club without a finder link
```

- `added`: check each new club's `finderUrl` opens its official finder listing. Mention every new club in the PR.
- `removed`: a club that disappears from the finder is no longer an official affiliate. Let it drop; list it in the PR.
- `unofficial` must be empty. If not, remove those clubs and say so.
- If the collector finds fewer than 50 clubs it keeps the old data. Report that instead of continuing.

## 2. Prices

Only `content/pricing/verified.json` puts prices on the site. `tools/price_plans.py` (run by refresh) proposes candidates.

```bash
python3 tools/price_plans.py site/data/gyms.json                      # if refresh_gyms.sh wasn't run
python3 tools/pricing_review.py site/data/gyms.json content/pricing/verified.json --fetch
```

The review prints three lists. Work through all of them:

- **stale**: a verified price no longer appears on the club's page. Open the source page (the cached copy is in
  `work/pages/`, named by the SHA-1 of the URL) and update the plan, or remove it if the plan is gone.
- **missing**: the source page couldn't be fetched. Try once more; if it still fails, leave the plans and note it.
- **candidates**: prices found for clubs that aren't reviewed yet. Review each one against the page text.

Rules for a plan to go into `verified.json`:
1. The exact dollar amount appears on the club's **own** website page you cite as `source`.
2. The plan name is the club's own name for it (tidied to sentence case), taken from the same pricing card, not a
   heading further up the page.
3. It is an adult membership, class pack or drop-in. Leave out kids/youth, personal training, nutrition,
   childcare, recovery-only add-ons, merchandise, fees and expiring promotions (those belong in deals, if anywhere).
4. `period` is one of `month`, `week`, `year`, `class`, `day`, `pack`, `once`. Use `note: "from"` when the page says
   "from" or "starting at".
5. If two pages of the same club disagree, use the pricing page and mention it in the PR.
6. Pages that look like an unedited website template (another gym's name, sign-up buttons to google.com,
   identical numbers across unrelated gyms) go under `held_back` with the reason, not under `clubs`.
7. Chain studios (Orangetheory, F45, ISI, D1, Gold's: one website for many clubs) are never priced from the brand
   site. They show "set by the studio".

Set `checked` to today's date for every club you reviewed or re-confirmed.

## 3. Build, check, publish

```bash
python3 tools/build_site.py
python3 -m pytest -q
python3 tools/pricing_review.py site/data/gyms.json content/pricing/verified.json   # stale must be empty
```

Open a few changed club pages (`python3 -m http.server -d site 8765` and Playwright, phone width too).
Commit `content/pricing/verified.json`, `site/` and any tool changes on a branch and open a pull request listing:
new and removed clubs, prices added, changed or held back (with reasons), and anything you couldn't check.
