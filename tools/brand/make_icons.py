"""Make every favicon and app icon from hyroxnc-icon-512.png.

Writes tools/brand/icons/. build_site.py copies these to the site root, so they
live at stable, crawlable URLs (/favicon.ico, /favicon-48x48.png, ...). Google
Search shows a site's favicon only when it can fetch it from a real URL; a
data: URI is never used.

Run: python tools/brand/make_icons.py
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "icons")
BG = (14, 13, 16, 255)  # the icon's own dark tile

src = Image.open(os.path.join(HERE, "hyroxnc-icon-512.png")).convert("RGBA")


def sized(px, im=src):
    return im.resize((px, px), Image.LANCZOS)


def full_bleed(px, scale=1.0):
    """Square tile with no transparent corners (iOS and Android crop their own shape)."""
    tile = Image.new("RGBA", (512, 512), BG)
    # Keep the yellow badge, drop the rounded corners by painting it over a solid tile.
    inner = src.resize((int(512 * scale), int(512 * scale)), Image.LANCZOS)
    off = (512 - inner.width) // 2
    tile.alpha_composite(inner, (off, off))
    return tile.resize((px, px), Image.LANCZOS).convert("RGB")


os.makedirs(OUT, exist_ok=True)
# Browser tabs and Google Search (Google wants a square icon, ideally a multiple of 48px)
src.save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
for px in (16, 32, 48, 96, 144, 192):
    sized(px).save(os.path.join(OUT, f"favicon-{px}x{px}.png"), optimize=True)
# Home-screen icons
full_bleed(180).save(os.path.join(OUT, "apple-touch-icon.png"), optimize=True)
full_bleed(192).save(os.path.join(OUT, "android-chrome-192x192.png"), optimize=True)
full_bleed(512).save(os.path.join(OUT, "android-chrome-512x512.png"), optimize=True)
# Maskable: the badge sits inside the 80% safe zone so any mask shape keeps it whole
full_bleed(512, scale=0.8).save(os.path.join(OUT, "maskable-512x512.png"), optimize=True)
print("icons written to", OUT)
