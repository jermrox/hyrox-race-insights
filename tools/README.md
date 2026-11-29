# Website tools

Everything that builds the public website in `site/`.

| Step | Command | Needs |
| --- | --- | --- |
| Race results for the race analyser | `python tools/export_races.py site/race/data` | `pyrox-client` (runs automatically on every deploy) |
| Collect NC clubs from the HYROX Training Club finder | `node tools/collect_gyms.js` | Playwright + Chromium |
| Find websites, socials, prices and deals | `python tools/enrich_gyms.py nc_list.json enriched.json` | A Bright Data API key in `BRIGHTDATA_API_KEY` and a Web Unlocker zone in `BRIGHTDATA_ZONE` |
| Scrape each club's official website | `python tools/make_official_todo.py` then `python tools/enrich_gyms.py official_todo.json enriched_official.json` | Same as above |
| Merge into `site/data/gyms.json` | `python tools/build_gyms.py site/data` | Run in the folder holding the files above plus `site/data/nc_counties.geojson` |
| Build the pages | `python tools/build_site.py` | Nothing extra |

Run the club steps from a scratch folder (they write their working files to the current directory), copy
`site/data/nc_counties.geojson` there first, then commit the new `site/data/gyms.json`.

**Brand and options** are at the top of `build_site.py` (`SITE`): the site name, tagline, map tiles and the race analyser link.

**Only official clubs are listed.** `collect_gyms.js` reads the public HYROX finder in a browser exactly as a visitor would, so
every club on the site is an official HYROX Training Club. A club's own website and social links from its HYROX profile always win
over anything found by search, and prices and deals are only kept when they come from that official website.
