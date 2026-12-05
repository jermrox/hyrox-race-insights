"""Fetch each club's logo from its own website and store a tidy copy under site/logos/.

    python tools/fetch_logos.py site/data/gyms.json            # only clubs without a logo yet
    python tools/fetch_logos.py site/data/gyms.json --all      # refetch everything

For each club it reads the home page and tries, in order:
  1. the logo named in the page's structured data (schema.org "logo"),
  2. an <img> in the page that is marked as the logo (class, id, alt or file name),
  3. the site's app icon (apple-touch-icon or a large <link rel="icon">).
HYROX partner badges and social-media icons are skipped. Sites that refuse the request
are left alone (no unblocking services). content/logo_overrides.json can point a club at a
specific logo URL or skip it, for sites where the home page guess is wrong. Each logo is trimmed, scaled to fit 480x200 and
saved as PNG. gyms.json gets "logo": {"src", "from", "tone"}; tone is "light" when the
logo is mostly white and needs a dark tile behind it.
"""
import io, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "site", "logos")
UA = "Mozilla/5.0 (compatible; HYROXNC-logo-check/1.0; +https://hyroxnc.com/)"
SKIP = re.compile(r"hyrox|facebook|instagram|twitter|tiktok|youtube|linkedin|yelp|google|apple-pay|visa|mastercard|badge|award|partner|mindbody|wodify|pushpress|zen-?planner|gravatar|placeholder|blank|spacer|pixel|hero|facility|banner|slide|background|[-_]bg[-_.]|photo", re.I)
LOGOISH = re.compile(r"logo|brand|site-?title|header-?image", re.I)


def get(url, **kw):
    return requests.get(url, headers={"User-Agent": UA, "Accept": "*/*"}, timeout=20, **kw)


def candidates(html, base, name):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    # 1. structured data
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
        except Exception:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            d = stack.pop()
            if isinstance(d, list):
                stack.extend(d); continue
            if not isinstance(d, dict):
                continue
            if "@graph" in d:
                stack.extend(d["@graph"])
            lg = d.get("logo")
            if isinstance(lg, dict):
                lg = lg.get("url") or lg.get("contentUrl")
            if isinstance(lg, str) and lg:
                out.append(("jsonld", urljoin(base, lg)))
    # 2. images marked as the logo
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) > 2 and w not in ("hyrox", "the", "fitness", "training", "gym", "club")]
    strong, weak = [], []  # images named "logo" first, then images that only sit in a logo-ish spot
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or img.get("data-image") or ""
        srcset = img.get("srcset") or img.get("data-srcset") or ""
        if srcset:
            parts = [p.strip().split(" ")[0] for p in srcset.split(",") if p.strip()]
            src = parts[-1] if parts else src
        if not src or src.startswith("data:"):
            continue
        attrs = " ".join([" ".join(img.get("class") or []), img.get("id") or "", img.get("alt") or "", src])
        parents = " ".join(" ".join(p.get("class") or []) + " " + (p.get("id") or "") for p in img.parents if getattr(p, "get", None))[:400]
        if SKIP.search(src) or SKIP.search(img.get("alt") or ""):
            continue
        alt = (img.get("alt") or "").lower()
        if re.search(r"logo", attrs, re.I):
            strong.append(("img", urljoin(base, src)))
        elif LOGOISH.search(attrs) or LOGOISH.search(parents) or (words and alt and sum(w in alt for w in words) >= max(1, len(words) // 2)):
            weak.append(("img", urljoin(base, src)))
    out += strong + weak
    # 3. app icons
    icons = []
    for l in soup.find_all("link"):
        rel = " ".join(l.get("rel") or []).lower()
        if "icon" not in rel or not l.get("href"):
            continue
        sz = 0
        m = re.match(r"(\d+)x\d+", l.get("sizes") or "")
        if m:
            sz = int(m.group(1))
        elif "apple-touch-icon" in rel:
            sz = 180
        icons.append((sz, urljoin(base, l["href"])))
    for sz, u in sorted(icons, reverse=True):
        if sz >= 120 or u.lower().endswith(".svg"):
            out.append(("icon", u))
    seen, uniq = set(), []
    for k, u in out:
        if u not in seen:
            seen.add(u); uniq.append((k, u))
    return uniq


def load_image(url):
    r = get(url)
    if r.status_code != 200 or len(r.content) < 200:
        return None
    ctype = r.headers.get("content-type", "")
    body = r.content
    if "svg" in ctype or url.lower().split("?")[0].endswith(".svg") or body[:200].lstrip().startswith((b"<svg", b"<?xml")):
        import cairosvg
        body = cairosvg.svg2png(bytestring=body, output_width=512)
    im = Image.open(io.BytesIO(body))
    im.load()
    return im.convert("RGBA")


def tidy(im):
    # Treat a solid white or solid corner colour as background and trim it.
    px = im.getpixel((0, 0))
    if px[3] > 0 and all(im.getpixel(c)[:3] == px[:3] for c in [(im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]):
        bg = Image.new("RGBA", im.size, px)
        box = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 18 else 0).getbbox()
    else:
        box = im.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    if box:
        im = im.crop(box)
    im.thumbnail((480, 200), Image.LANCZOS)  # wide wordmarks keep their detail
    return im


def pixels(im):
    return list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())


def tone(im):
    # A logo that is mostly white on transparency needs a dark tile behind it.
    vis = [p for p in pixels(im) if p[3] > 128]
    if not vis or len(vis) > 0.9 * im.width * im.height:
        return "dark"
    whiteish = sum(1 for r, g, b, _ in vis if min(r, g, b) > 215)
    return "light" if whiteish / len(vis) > 0.4 else "dark"


def looks_like_photo(im):
    # Photos have no transparency, no flat background and thousands of colours.
    if im.getchannel("A").getextrema()[0] < 250:
        return False
    small = im.convert("RGB").resize((64, 64))
    corners = [small.getpixel(c) for c in [(0, 0), (63, 0), (0, 63), (63, 63)]]
    flat = max(max(abs(a - b) for a, b in zip(c, corners[0])) for c in corners) < 24
    colours = len(set((r >> 3, g >> 3, b >> 3) for r, g, b in pixels(small)))
    return not flat and colours > 700


OVERRIDES = json.load(open(os.path.join(ROOT, "content", "logo_overrides.json"))) if os.path.exists(os.path.join(ROOT, "content", "logo_overrides.json")) else {}


def save(g, kind, url):
    try:
        im = load_image(url)
    except Exception:
        return None
    if im is None or min(im.size) < 40 or (kind != "override" and looks_like_photo(im)):
        return None
    im = tidy(im)
    if min(im.size) < 24 or (kind != "override" and im.width / max(im.height, 1) > 10):
        return None
    im.save(os.path.join(OUT_DIR, f"{g['id']}.png"), optimize=True)
    return {"src": f"logos/{g['id']}.png", "from": url, "kind": kind, "tone": tone(im), "w": im.width, "h": im.height}


def fetch_one(g):
    ov = OVERRIDES.get(g["id"], {})
    if ov.get("skip"):
        return g["id"], None, "skipped by content/logo_overrides.json"
    if ov.get("url"):
        logo = save(g, "override", ov["url"])
        return g["id"], logo, "override" if logo else "override image failed"
    site = g.get("website")
    if not site:
        return g["id"], None, "no website"
    try:
        r = get(site)
    except Exception as e:
        return g["id"], None, f"site unreachable ({type(e).__name__})"
    if r.status_code != 200:
        return g["id"], None, f"site returned {r.status_code}"
    for kind, url in candidates(r.text, r.url, g["name"])[:8]:
        logo = save(g, kind, url)
        if logo:
            return g["id"], logo, kind
    return g["id"], None, "no usable logo on the home page"


def main(path, refetch=False):
    data = json.load(open(path))
    os.makedirs(OUT_DIR, exist_ok=True)
    todo = [g for g in data["gyms"] if refetch or not g.get("logo")]
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(fetch_one, todo))
    by_id = {g["id"]: g for g in data["gyms"]}
    misses = []
    for gid, logo, why in results:
        if logo:
            by_id[gid]["logo"] = logo
        else:
            by_id[gid].pop("logo", None)
            if os.path.exists(os.path.join(OUT_DIR, f"{gid}.png")):
                os.remove(os.path.join(OUT_DIR, f"{gid}.png"))
            misses.append(f"{by_id[gid]['name']}: {why}")
    json.dump(data, open(path, "w"), separators=(",", ":"))
    got = sum(1 for g in data["gyms"] if g.get("logo"))
    print(f"logos: {got}/{len(data['gyms'])} clubs")
    for m in sorted(misses):
        print("  no logo -", m)


if __name__ == "__main__":
    main(sys.argv[1], "--all" in sys.argv)
