"""Population for North Carolina counties and cities (US Census Bureau Vintage 2024 estimates, public domain).

    python tools/census.py            # downloads the two CSVs and writes content/census_nc.json

Source files (no API key needed):
  https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv
  https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024_37.csv
Refresh once a year when the Census publishes a new vintage (change YEAR and the URLs).
"""
import csv, io, json, os, re, urllib.request

YEAR = 2024
COUNTY_URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv"
CITY_URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024_37.csv"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "content", "census_nc.json")


def rows(url):
    raw = urllib.request.urlopen(url, timeout=60).read().decode("latin-1")
    return list(csv.DictReader(io.StringIO(raw)))


def main():
    counties = {}
    for r in rows(COUNTY_URL):
        if r["STATE"] == "37" and r["SUMLEV"] == "050":
            name = r["CTYNAME"].replace(" County", "")
            p20, p24 = int(r["POPESTIMATE2020"]), int(r[f"POPESTIMATE{YEAR}"])
            counties[name] = {"pop": p24, "growth": round((p24 - p20) / p20 * 100, 1)}
    cities = {}
    for r in rows(CITY_URL):
        if r["SUMLEV"] == "162":                      # incorporated places
            name = re.sub(r" (city|town|village)$", "", r["NAME"])
            cities[name] = int(r[f"POPESTIMATE{YEAR}"])
    state = next(int(r[f"POPESTIMATE{YEAR}"]) for r in rows(CITY_URL) if r["SUMLEV"] == "040")
    json.dump({"source": f"US Census Bureau, Vintage {YEAR} population estimates", "year": YEAR, "state": state,
               "counties": counties, "cities": cities}, open(OUT, "w"), separators=(",", ":"))
    print(len(counties), "counties,", len(cities), "cities, state", state)


if __name__ == "__main__":
    main()


_CACHE = None


def load():
    """The saved census figures, or None if content/census_nc.json is missing."""
    global _CACHE
    if _CACHE is None:
        _CACHE = json.load(open(OUT)) if os.path.exists(OUT) else {}
    return _CACHE or None


def per100k(clubs, pop):
    return round(clubs / pop * 100000, 1) if pop else None
