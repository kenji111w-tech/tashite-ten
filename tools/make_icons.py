"""テンスクエアのアイコン（オリジナルの図形）: python3 tools/make_icons.py"""
from PIL import Image, ImageDraw, ImageFont
import os
S = 1024
img = Image.new("RGB", (S, S), (12, 15, 17))
d = ImageDraw.Draw(img)
font = None
for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
    if os.path.exists(f):
        font = ImageFont.truetype(f, 150)
        break
vals = [[5, 2, 8, 1], [7, 3, 4, 6], [9, 1, 6, 2], [3, 8, 2, 7]]
cs, ox, oy = 220, 72, 72
for r in range(4):
    for c in range(4):
        x, y = ox + c * cs, oy + r * cs
        sel = (r, c) in [(1, 0), (1, 1)]
        d.rounded_rectangle([x + 8, y + 8, x + cs - 8, y + cs - 8], radius=30, fill=(29, 58, 53) if sel else (26, 32, 38))
        t = str(vals[r][c])
        col = (95, 201, 176) if sel else (205, 214, 218)
        if font:
            bb = d.textbbox((0, 0), t, font=font)
            d.text((x + cs / 2 - (bb[2] - bb[0]) / 2 - bb[0], y + cs / 2 - (bb[3] - bb[1]) / 2 - bb[1]), t, font=font, fill=col)
d.rounded_rectangle([ox - 4, oy + cs - 4, ox + 2 * cs + 4, oy + 2 * cs + 4], radius=40, outline=(95, 201, 176), width=22)
out = os.path.join(os.path.dirname(__file__), "..", "icons")
os.makedirs(out, exist_ok=True)
for n in (180, 192, 512):
    img.resize((n, n), Image.LANCZOS).save(os.path.join(out, f"icon-{n}.png"), optimize=True)
print("ok")
