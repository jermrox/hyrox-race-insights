---
name: hyrox-open-data
description: Find open HYROX data, code, APIs and research (GitHub repos, datasets, studies, results sites) and build what is useful into hyroxnc.com, including the /resources/ directory and the /race/courses/ course comparison. Use when asked to find HYROX repos or datasets, refresh the resources page, add a new HYROX data source, recompute course rankings, or "scrape everything open about HYROX and put it on the site", even if the user doesn't say "resources".
---

# HYROX open data: find it, vet it, build it in

Two pages come out of this work. Both are static HTML built from committed JSON, so search engines see every number:

| Page | Data file | Refreshed by |
|---|---|---|
| `/resources/` | `content/resources.json` | `tools/find_resources.py` (+ `content/resources_curated.json`) |
| `/race/courses/` | `content/courses.json` | `tools/build_courses.py` |

`tools/build_resources.py` renders both pages. `tools/build_site.py` calls it. The pages are linked from the race analyser, the footer, `llms.txt` and the sitemap.

## Ground rules

These exist for legal or trust reasons. Keep them even if a source looks tempting.

- **Don't call the HYROX API or scrape hyrox.com.** Their terms forbid it. Race results come from the public results via `pyrox-client` (MIT), which `tools/export_races.py` already uses.
- **Don't get round a site that blocks automated requests.** Skip it, or list it as a link only.
- **Respect licenses.** Link to anything. Copy code only from MIT, BSD, Apache-2.0 or CC0 projects, and credit them. "No license" means all rights reserved: take the idea, write our own code, and say where the idea came from. The course page does this for `dutchdutchdutch/hyroxcoursecorrect`.
- **Keep "HYROX NC is an independent community guide and is not affiliated with HYROX."** The footer carries it on every page.
- **No secrets in the repo**, env vars or chat. Never put the Supabase service_role key in the site.

## 1. Find

```bash
python tools/find_resources.py            # GitHub search + curated list -> content/resources.json
python tools/find_resources.py --offline  # rebuild from the curated list and last results only
```

The script searches GitHub through `gh api -X GET search/repositories` with the queries in `QUERIES`. It keeps a repo only if:
- it mentions HYROX;
- it has a description;
- it isn't archived or a fork;
- it has a star or an open license.

Per-repo endpoints (`gh api repos/...`) are often blocked in cloud sessions. Search returns stars, license and update date, so the script doesn't need them.

For sources outside GitHub (results sites, Kaggle, papers), search the web yourself: Firecrawl search, WebSearch, PubMed or Consensus for studies. Open each candidate and check what it actually is before you list it.

## 2. Vet

Then edit `content/resources_curated.json`. It always wins over the search:
- `github.{owner/repo}` sets `cat` (data, analysis, tools, training or research). It can also set `desc` when the repo has none, `use` when this site uses it, and `pin` to put it first.
- `skip` lists repos that matched "hyrox" but aren't HYROX resources: unrelated apps, gym websites, one person's training plan, class projects.
- `web` holds non-GitHub sources with name, url, cat, license, desc and optional use. Only add a URL you opened and checked; never guess a link.

Run with `--offline` after editing. Skim the output for noise: names in other languages are fine if the project is real.

## 3. Build into the site

If a source has data we can compute from, build a page or a feature from our own data rather than embedding theirs. The course page shows the pattern:
1. Write a `tools/build_<thing>.py` that reads `site/race/data/*.json`. Rows are `[name, nat, age_group, total_sec, 17 splits]`, splits in order run1, ski, run2, sledpush, run3, sledpull, run4, bbj, run5, row, run6, farmers, run7, lunges, run8, wallballs, roxzone.
2. Have it write a small committed `content/<thing>.json`.
3. Render the page in `tools/build_resources.py` (or a sibling builder):
   - use `build_clubs`' `CSS, FONTS, FOOTER, nav, e` and `assets/site.css`;
   - include a title, meta description and canonical;
   - add it to the sitemap and a line in `tools/build_llms.py`.
4. Say how the number is computed, what it can't tell you, and credit the data source on the page.

`site/race/data/` is gitignored; the deploy workflow exports it after the build. To refresh courses locally:

```bash
python tools/export_races.py site/race/data   # if site/race/data is missing
python tools/build_courses.py site/race/data content/courses.json
```

Course index = the race's median Open finish ÷ the median of that season's race medians. It is averaged over men and women, with at least 80 finishers per gender and 3 races per season. A low index mixes course and field: championship races (EMEA, Elite) look fast because the field is strong. The page says so.

## 4. Check and ship

```bash
python tools/build_site.py && python -m pytest -q
cd site && python -m http.server 8803   # then open /resources/ and /race/courses/
```

Check in a browser at 1280px and 390px:
- the filters, search and sort work;
- there's no horizontal page scroll;
- there are no console errors.

Then commit on the session's branch, push, open a draft PR and subscribe to it. Merge only when the user asks.

Finish with a short report:
- how many resources there are and how many are new;
- what you skipped and why;
- any page you added and what its numbers mean.
