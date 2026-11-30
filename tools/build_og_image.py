"""Build assets/og-image.png, the 1200x630 link-preview card. Run: python3 tools/build_og_image.py"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = '/usr/share/fonts/truetype/sand-box/google/'
W, H = 1200, 630
BG, GOLD, ROSE, CREAM, MUTED = (18, 12, 16), (212, 175, 119), (224, 168, 173), (243, 235, 228), (196, 168, 154)

def font(path, size, wght=None):
    f = ImageFont.truetype(G + path, size)
    if wght is not None:
        try:
            f.set_variation_by_axes([wght] if 'opsz' not in path else [14 if size < 40 else 32, wght])
        except Exception:
            pass
    return f

img = Image.new('RGB', (W, H), BG)
glow = Image.new('RGB', (W, H), BG)
gd = ImageDraw.Draw(glow)
gd.ellipse((180, -40, 1020, 520), fill=(58, 28, 36))
gd.ellipse((400, 280, 900, 700), fill=(40, 28, 22))
glow = glow.filter(ImageFilter.GaussianBlur(140))
img = Image.blend(img, glow, 0.85)
d = ImageDraw.Draw(img)

d.rectangle((36, 36, W - 37, H - 37), outline=(58, 42, 48), width=2)
d.rectangle((48, 48, W - 49, H - 49), outline=(212, 175, 119), width=1)

def center(text, y, f, fill):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)

kicker = font('Inter/Inter-VariableFont_opsz,wght.ttf', 26, 500)
title = font('Playfair Display/PlayfairDisplay-Italic-VariableFont_wght.ttf', 96, 600)
try:
    title = font('Playfair Display/PlayfairDisplay-Italic-VariableFont_wght.ttf', 96, 600)
except Exception:
    title = font('Cormorant Garamond/CormorantGaramond-Italic-VariableFont_wght.ttf', 110, 600)
sub = font('Cormorant Garamond/CormorantGaramond-Italic-VariableFont_wght.ttf', 44, 500)
small = font('Inter/Inter-VariableFont_opsz,wght.ttf', 24, 400)

center('A N   U N O F F I C I A L   R E A D E R', 130, kicker, GOLD)
center('Love at Second Sight', 200, title, ROSE)
cy = 360
d.line((W / 2 - 180, cy, W / 2 - 22, cy), fill=GOLD, width=2)
d.line((W / 2 + 22, cy, W / 2 + 180, cy), fill=GOLD, width=2)
d.polygon([(W / 2, cy - 8), (W / 2 + 8, cy), (W / 2, cy + 8), (W / 2 - 8, cy)], fill=GOLD)
center('Chapters by @Veydrick, in story order', 400, sub, CREAM)
center('rguillimanxiii.github.io/love-at-second-sight-reader', 520, small, MUTED)

out = os.path.join(ROOT, 'assets', 'og-image.png')
img.save(out, optimize=True)
print(out, os.path.getsize(out))
