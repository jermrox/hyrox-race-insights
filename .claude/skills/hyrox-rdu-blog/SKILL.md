---
name: hyrox-rdu-blog
description: Crawl HYROX news with Bright Data and publish a post on the HYROX RDU blog (hyroxrdu.com/blog). Use when asked to update the blog, write this week's HYROX roundup, crawl HYROX news, or refresh races and club posts.
---

# HYROX RDU blog: crawl, write, publish

The blog page is built from three things:
- `content/races.json`: upcoming official HYROX races in North America, kept by hand. hyrox.com's terms of use forbid scraping, so do not crawl hyrox.com. Open the official event pages yourself and add or update races (name, city, start, end, url). The city must be one of the keys in `CITIES` in `tools/crawl_news.py`; add it there with its coordinates if it's new. Remove nothing by hand: past races drop off automatically.
- `site/data/news.json`: crawled data (HYROX posts and pages on NC clubs' own websites, and what changed in our club data). Made by `tools/crawl_news.py`.
- `content/blog/*.md`: posts we write. Each becomes `/blog/<file-name>/`.

## 1. Crawl

Needs the Bright Data Web Unlocker. In a Claude cloud session the key is injected by the network proxy; elsewhere set `BRIGHTDATA_API_KEY` (and `BRIGHTDATA_ZONE` if not `cli_unlocker`).

```bash
python3 tools/crawl_news.py site/data        # about 300 requests, 3 to 8 minutes
python3 tools/link_gyms.py site/data/gyms.json   # optional: refresh club booking/HYROX/trial links
```

Check the output line, then look at the data before writing:

```bash
python3 -c "import json;d=json.load(open('site/data/news.json'));print(d['asOf'],len(d['races']),len(d['clubPosts']),d['changes'])"
```

If `clubPosts` is empty, a feed or the unlocker failed; re-run once before writing.

## 2. Write one post

Create `content/blog/YYYY-MM-DD-short-title.md`:

```markdown
---
title: HYROX races you can drive to from Raleigh
date: 2026-11-30
summary: One or two sentences for the card and search results.
tag: Races
---

Body in simple Markdown: paragraphs, ## and ### headings, - lists, **bold**, [links](https://...).
Link our own pages with {root}clubs/<club-slug>/{suffix} or {root}cities/<city-slug>/{suffix}.
```

Rules for the writing:
- Use only facts in `news.json`, `site/data/gyms.json` or pages you opened and link. No invented dates, prices or quotes.
- Never copy an article. Headline, date, a one-line summary in our own words and a link to the source is the limit.
- Link every race to its official hyrox.com page and every club to its club page on our site.
- Don't crawl or bulk-fetch hyrox.com or the HYROX finder for the blog; their terms forbid it. Reading an event page to check a date is fine.
- Keep the "not affiliated with HYROX" stance: say "official HYROX race" or "HYROX Training Club", never imply we are HYROX.
- Good recurring posts: weekly roundup (new deals in `changes.newDeals`, new clubs in `changes.newClubs`, next drive-able race, 3 club posts worth reading); "Races you can drive to this season"; city guides ("HYROX in Durham"); first-timer guides that link to clubs with free trials (`links.trial`).
- Set `draft: true` in the front matter to keep a post off the site.

## 3. Build, check, publish

```bash
python3 tools/build_site.py
python3 -m pytest -q
```

Open `site/blog/index.html` and the new post (for example with `python3 -m http.server -d site 8765` and Playwright) and check the races, links and layout on a phone width. Then commit `content/blog/`, `site/` and `site/data/news.json` on the working branch and push; GitHub Pages deploys from the workflow. The weekly workflow also runs the crawler when the `BRIGHTDATA_API_KEY` secret is set, so the race list and club posts stay fresh between posts.
