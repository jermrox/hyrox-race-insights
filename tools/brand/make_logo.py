from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import os
OUT = "out"; os.makedirs(OUT, exist_ok=True)
YELLOW, INK, WHITE = "#FFED00", "#0D0C11", "#FFFFFF"
BEBAS, HANKEN = TTFont("f0.ttf"), TTFont("f1.ttf")

def text_path(font, text, size, x, y, tracking=0.0):
    """Outline `text` as one SVG path; (x, y) is the left baseline. Returns (d, advance width)."""
    gs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
    s = size / upm; pen = SVGPathPen(gs); cx = 0.0
    hmtx = font["hmtx"]
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None: cx += size * 0.25; continue
        tp = TransformPen(pen, (s, 0, 0, -s, x + cx, y))
        gs[gname].draw(tp)
        cx += hmtx[gname][0] * s + tracking * size
    return pen.getCommands(), cx - tracking * size

def bars(x0, y_base, height, bar_w, gap, light_bar, n=16):
    """n bars whose tops follow the two sides of a triangle: the race strip (8 runs, 8 stations) as the Triangle.
    Even bars are runs (light colour), odd bars are stations (yellow)."""
    W = n * bar_w + (n - 1) * gap
    apex_x, apex_y, base_y = x0 + W / 2, y_base - height, y_base
    def top(x):  # height of the triangle's edge above the base at x
        return apex_y + (abs(x - apex_x) / (W / 2)) * (base_y - apex_y) * 0.92
    out = []
    for i in range(n):
        xl = x0 + i * (bar_w + gap); xr = xl + bar_w
        yl, yr = top(xl), top(xr)
        if xl < apex_x < xr: pts = [(xl, base_y), (xl, yl), (apex_x, apex_y), (xr, yr), (xr, base_y)]
        else: pts = [(xl, base_y), (xl, yl), (xr, yr), (xr, base_y)]
        fill = YELLOW if i % 2 else light_bar
        out.append('<path d="M' + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + f' Z" fill="{fill}"/>')
    return "\n  ".join(out), W

def svg(w, h, body, title):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" role="img" aria-label="{title}"><title>{title}</title>\n  {body}\n</svg>\n'

def write(name, data): open(os.path.join(OUT, name), "w").write(data); print("wrote", name)

# 1) Mark alone (for dark backgrounds)
b, bw = bars(0, 100, 100, 7, 3.2, WHITE)
write("hyroxrdu-mark-dark.svg", svg(bw, 100, b, "HYROX RDU"))
b, bw = bars(0, 100, 100, 7, 3.2, INK)
write("hyroxrdu-mark-light.svg", svg(bw, 100, b, "HYROX RDU"))

# 2) App icon / favicon tile
T = 512; pad = 96
b, bw = bars(0, 0, 1, 1, 1, WHITE)
bw_unit = (T - 2 * pad) / (16 + 15 * 0.42)
b, bw = bars(pad, T - pad - 18, T - 2 * pad - 40, bw_unit, bw_unit * 0.42, WHITE)
write("hyroxrdu-icon.svg", svg(T, T, f'<rect width="{T}" height="{T}" rx="112" fill="{INK}"/>\n  ' + b, "HYROX RDU"))
cw = (T - 2 * 84) / (8 + 7 * 0.34)
b, _ = bars(84, T - 96, T - 2 * 96 + 10, cw, cw * 0.34, WHITE, n=8)
write("hyroxrdu-favicon.svg", svg(T, T, f'<rect width="{T}" height="{T}" rx="112" fill="{INK}"/>\n  ' + b, "HYROX RDU"))

# 3) Horizontal lockups
def lockup(name, word_color, bar_light, bg=None):
    H = 120; mark_h = 96
    b, bw = bars(0, 108, mark_h, 6.2, 2.8, bar_light)
    tx = bw + 26
    d1, w1 = text_path(BEBAS, "HYROX", 104, tx, 108, 0.01)
    d2, w2 = text_path(BEBAS, "RDU", 104, tx + w1 + 22, 108, 0.01)
    W = tx + w1 + 22 + w2 + 4
    body = (f'<rect width="{W:.0f}" height="{H}" fill="{bg}"/>\n  ' if bg else "") + b + \
           f'\n  <path d="{d1}" fill="{word_color}"/>\n  <path d="{d2}" fill="{YELLOW if word_color == WHITE else INK}"/>'
    if word_color != WHITE:  # on light backgrounds yellow text is unreadable: RDU stays ink, underlined by a yellow bar
        body += f'\n  <rect x="{tx + w1 + 22:.2f}" y="114" width="{w2:.2f}" height="6" fill="{YELLOW}"/>'
        H2 = 122
    else: H2 = H
    write(name, svg(W, H2, body, "HYROX RDU"))
lockup("hyroxrdu-logo-dark.svg", WHITE, WHITE)
lockup("hyroxrdu-logo-light.svg", INK, INK)

# 4) Stacked with tagline (dark)
W, H = 640, 470
b, bw = bars(0, 0, 1, 1, 1, WHITE)
bar_w = 14; gap = 6.5; mw = 16 * bar_w + 15 * gap
b, _ = bars((W - mw) / 2, 200, 180, bar_w, gap, WHITE)
d1, w1 = text_path(BEBAS, "HYROX", 150, 0, 360, 0.01); d2, w2 = text_path(BEBAS, "RDU", 150, 0, 360, 0.01)
total = w1 + 30 + w2; x0 = (W - total) / 2
d1, _ = text_path(BEBAS, "HYROX", 150, x0, 360, 0.01); d2, _ = text_path(BEBAS, "RDU", 150, x0 + w1 + 30, 360, 0.01)
tag = "TRIANGLE HYROX TRAINING GUIDE"
dt, wt = text_path(HANKEN, tag, 26, 0, 420, 0.18); dt, _ = text_path(HANKEN, tag, 26, (W - wt) / 2, 420, 0.18)
write("hyroxrdu-stacked-dark.svg", svg(W, H, f'<rect width="{W}" height="{H}" fill="{INK}"/>\n  {b}\n  <path d="{d1}" fill="{WHITE}"/>\n  <path d="{d2}" fill="{YELLOW}"/>\n  <path d="{dt}" fill="#9B9CA8"/>', "HYROX RDU, Triangle HYROX training guide"))

# 5) Social share image 1200x630
W, H = 1200, 630
b, _ = bars(96, 300, 170, 15, 7, WHITE)
d1, w1 = text_path(BEBAS, "HYROX", 190, 96, 500, 0.01); d2, w2 = text_path(BEBAS, "RDU", 190, 96 + w1 + 34, 500, 0.01)
ds, _ = text_path(HANKEN, "Every HYROX club in Raleigh, Durham & Chapel Hill", 34, 98, 566, 0.0)
write("og-image.svg", svg(W, H, f'<rect width="{W}" height="{H}" fill="{INK}"/>\n  <rect y="{H-14}" width="{W}" height="14" fill="{YELLOW}"/>\n  {b}\n  <path d="{d1}" fill="{WHITE}"/>\n  <path d="{d2}" fill="{YELLOW}"/>\n  <path d="{ds}" fill="#B9BAC4"/>', "HYROX RDU"))
