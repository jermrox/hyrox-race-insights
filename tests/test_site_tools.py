"""Tests for the static-site tools: blog Markdown, link cleaning, race list, news tidying, page build."""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import build_clubs, crawl_news, link_gyms  # noqa: E402


def test_markdown_renders_headings_lists_links_and_escapes():
    html = build_clubs.md_to_html("## Title\n\nA **bold** [link](https://x.com) <script>\n\n- one\n- two")
    assert "<h2>Title</h2>" in html and "<strong>bold</strong>" in html
    assert 'href="https://x.com"' in html and "target=_blank" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert html.count("<li>") == 2


def test_link_tidy_drops_locale_and_account_pages():
    out = link_gyms.tidy({"book": "https://f45training.com/ae/", "trial": "https://gym.com/free-trial",
                          "contact": "https://gym.com/membership-pause-request"})
    assert out == {"trial": "https://gym.com/free-trial"}


def test_links_of_prefers_path_and_keeps_booking_platforms():
    page = ('<a href="/programs/hyrox">Programs</a><a href="/drop-in">Visit</a>'
            '<a href="https://app.wodify.com/x">Classes</a><a href="https://other.com/hyrox">x</a>')
    out = link_gyms.links_of("https://gym.com/", page)
    assert out["hyrox"] == "https://gym.com/programs/hyrox"
    assert out["trial"] == "https://gym.com/drop-in"
    assert out["book"].startswith("https://app.wodify.com")
    assert "other.com" not in json.dumps(out)


def test_distance_bands():
    assert crawl_news.band(355) == "drive" and crawl_news.band(700) == "short flight" and crawl_news.band(2000) == "flight"


def test_curated_races_are_sorted_and_future():
    races = crawl_news.curated_races()
    assert races == sorted(races, key=lambda r: r["start"])
    assert all(r["city"] in crawl_news.CITIES and r["band"] for r in races)


def test_tidy_posts_drops_chain_sites_and_names_bare_titles():
    gyms = [{"id": "a", "website": "https://www.chain.com/a"}, {"id": "b", "website": "https://chain.com/b"},
            {"id": "c", "website": "https://indie.com"}]
    posts = [{"url": "https://chain.com/hyrox", "clubId": "a", "club": "Chain A", "title": "HYROX"},
             {"url": "https://indie.com/hyrox/", "clubId": "c", "club": "Indie", "title": "HYROX"},
             {"url": "https://indie.com/hyrox", "clubId": "c", "club": "Indie", "title": "HYROX"}]
    out = crawl_news.tidy_posts(posts, gyms)
    assert len(out) == 1 and out[0]["title"] == "HYROX at Indie"


def test_built_pages_exist_for_every_club_and_city():
    site = os.path.join(os.path.dirname(__file__), "..", "site")
    gyms = json.load(open(os.path.join(site, "data", "gyms.json")))["gyms"]
    for g in gyms:
        assert os.path.exists(os.path.join(site, "clubs", build_clubs.slug(g["name"]), "index.html"))
    for c in {g["city"] for g in gyms}:
        assert os.path.exists(os.path.join(site, "cities", build_clubs.slug(c), "index.html"))
    sm = open(os.path.join(site, "sitemap.xml")).read()
    assert sm.count("<loc>") >= len(gyms) + 3 and "/blog/" in sm


def test_landing_pages_built_and_in_sitemap():
    site = os.path.join(os.path.dirname(__file__), "..", "site")
    for k in ("start", "free-trials", "calculator", "for-gyms", "compare"):
        assert os.path.exists(os.path.join(site, k, "index.html")), k
    sm = open(os.path.join(site, "sitemap.xml")).read()
    assert "/start/" in sm and "/calculator/" in sm and "/free-trials/" in sm


def test_race_benchmarks_are_sane():
    b = json.load(open(os.path.join(os.path.dirname(__file__), "..", "content", "race_benchmarks.json")))
    for cat in ("male|open", "female|open"):
        assert b[cat]["n"] > 1000 and len(b[cat]["pct"]) == 51
        assert b[cat]["pct"] == sorted(b[cat]["pct"])
        assert b[cat]["fast"]["total"] < b[cat]["mid"]["total"] < b[cat]["steady"]["total"]
        assert len(b[cat]["mid"]["stations"]) == 8


def test_insights_metrics_add_up():
    import build_insights
    site = os.path.join(os.path.dirname(__file__), "..", "site")
    gyms = json.load(open(os.path.join(site, "data", "gyms.json")))["gyms"]
    M = build_insights.metrics(gyms)
    assert sum(r["clubs"] for r in M["rows"]) == len(gyms) == M["n"]
    assert sum(v for _, v in M["types"]) == len(gyms)
    assert all(0 <= v <= len(gyms) for _, v in M["online"])
    assert os.path.exists(os.path.join(site, "insights", "index.html"))


def test_verified_prices_are_well_formed_and_applied():
    root = os.path.join(os.path.dirname(__file__), "..")
    ver = json.load(open(os.path.join(root, "content", "pricing", "verified.json")))
    gyms = {g["id"]: g for g in json.load(open(os.path.join(root, "site", "data", "gyms.json")))["gyms"]}
    for gid, v in ver["clubs"].items():
        assert gid in gyms and v["source"].startswith("http") and v["checked"]
        for p in v["plans"]:
            assert p["period"] in ("month", "week", "year", "class", "day", "pack", "once") and 0 < p["price"] < 5000
        assert gyms[gid]["plansStatus"] == "verified" and len(gyms[gid]["plans"]) == len(v["plans"])
    # nothing unreviewed is shown
    for gid, g in gyms.items():
        if gid not in ver["clubs"]:
            assert not g.get("plans") and not g.get("prices")


def test_price_extractor_reads_names_on_the_same_line():
    import price_plans
    md = "### Unlimited\n$169 / month\n\nDrop-in: $20 a class\n\nKids class $65/month\n\n$125/month for 2x a week"
    plans = price_plans.extract(md, "https://x.com/pricing")
    names = {(p["name"], p["price"]) for p in plans}
    assert ("Unlimited", 169.0) in names and ("Drop-in", 20.0) in names
    assert not any(p["price"] == 65 for p in plans)          # kids pricing is dropped
    assert ("2x a week", 125.0) in names                      # name after the price


def test_club_diff_flags_unofficial():
    import club_diff, tempfile
    d = tempfile.mkdtemp()
    a, b = os.path.join(d, "a.json"), os.path.join(d, "b.json")
    json.dump({"gyms": [{"id": "1", "name": "A", "city": "X", "finderUrl": "https://hyrox-training-finder.hyrox.com/a"}]}, open(a, "w"))
    json.dump({"gyms": [{"id": "1", "name": "A", "city": "X", "finderUrl": "https://hyrox-training-finder.hyrox.com/a"}, {"id": "2", "name": "B", "city": "Y", "finderUrl": ""}]}, open(b, "w"))
    out = club_diff.main(a, b)
    assert out["added"] == ["B (Y)"] and out["unofficial"] == ["B"]
