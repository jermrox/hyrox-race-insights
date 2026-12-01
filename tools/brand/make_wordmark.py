import sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
src, out = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert("RGB")).astype(float)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
lum = a.max(axis=2) / 255.0
yel = np.clip((np.minimum(r, g) - b) / 120, 0, 1)          # how yellow a pixel is
ycols = np.where((yel > 0.6).any(axis=0))[0]
# the yellow box starts where a column is mostly yellow
colfrac = (yel > 0.6).mean(axis=0)
box_left = int(np.where(colfrac > 0.15)[0].min())
H, W = lum.shape
X = np.arange(W)[None, :].repeat(H, 0)
inbox = np.zeros((H, W), bool)
# box region: right of box_left and between the yellow rows' extent, filled per row between first and last yellow pixel
for y in range(H):
    xs = np.where(yel[y] > 0.6)[0]
    xs = xs[xs >= box_left - 60]
    if len(xs): inbox[y, xs.min():xs.max() + 1] = True
bg = ~inbox                                                  # everything outside the yellow box is background or white text
alpha = np.where(bg, np.clip((lum - 0.12) / 0.75, 0, 1), 1.0)
def save(name, text_rgb, ink):
    ycol = np.array([255, 237, 0.0]); text_rgb = np.array(text_rgb, float); ink = np.array(ink, float)
    col = np.where(bg[..., None], yel[..., None] * ycol + (1 - yel[..., None]) * text_rgb,
                   np.clip(lum[..., None] * 1.2, 0, 1) * ycol + (1 - np.clip(lum[..., None] * 1.2, 0, 1)) * ink)
    o = np.dstack([col, alpha * 255]).clip(0, 255).astype("uint8")
    im = Image.fromarray(o, "RGBA")
    im = im.crop(im.getbbox())
    im.save(f"{out}/hyroxnc-{name}.png")
    w = 800; im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(f"{out}/hyroxnc-{name}-800.png")
    return im
print(save("wordmark-on-dark", [255, 255, 255], [13, 12, 17]).size)
save("wordmark-on-light", [13, 12, 17], [13, 12, 17])
