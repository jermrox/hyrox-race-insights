#!/usr/bin/env bash
# Refresh site/data/gyms.json: collect clubs from the HYROX finder, then scrape websites with Bright Data.
# Needs Playwright (Chromium) and BRIGHTDATA_API_KEY / BRIGHTDATA_ZONE in the environment.
# Leaves the existing data in place if anything looks wrong.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/work"
rm -rf "$WORK" && mkdir -p "$WORK" && cd "$WORK"
cp "$ROOT/site/data/nc_counties.geojson" .
node "$ROOT/tools/collect_gyms.js"
COUNT=$(python3 -c "import json;print(len(json.load(open('nc_list.json'))))")
if [ "$COUNT" -lt 50 ]; then echo "Only $COUNT clubs collected; keeping the current data."; exit 0; fi
python3 "$ROOT/tools/enrich_gyms.py" nc_list.json enriched.json
python3 "$ROOT/tools/make_official_todo.py"
python3 "$ROOT/tools/enrich_gyms.py" official_todo.json enriched_official.json
python3 "$ROOT/tools/build_gyms.py" "$ROOT/site/data"
python3 "$ROOT/tools/link_gyms.py" "$ROOT/site/data/gyms.json"
python3 "$ROOT/tools/price_plans.py" "$ROOT/site/data/gyms.json"
python3 "$ROOT/tools/fetch_logos.py" "$ROOT/site/data/gyms.json" || echo "Logo fetch failed; clubs show initials instead."
echo "Club data refreshed: $COUNT clubs collected."
