"""Build assets/og-image.png, the 1200x630 link-preview card. Run: python3 tools/build_og_image.py"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 630
BG, GOLD, ROSE, CREAM, MUTED = (18, 12, 16), (212, 175, 119), (224, 168, 173), (243, 235, 228), (196, 168, 154)

CANDIDATES = {
    'sans': [
        '/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf',
        '/usr/share/fonts/truetype/macos/Inter-Medium.ttf',
        '/usr/share/fonts/truetype/macos/Inter-Regular.ttf',
    ],
    'italic': [
        '/usr/share/fonts/truetype/sand-box/google/Playfair Display/PlayfairDisplay-Italic-VariableFont_wght.ttf',
        '/usr/share/fonts/truetype/sand-box/google/Cormorant Garamond/CormorantGaramond-Italic-VariableFont_wght.ttf',
        '/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf',
        '/usr/share/fonts/truetype/macos/Inter-Italic.ttf',
    ],
}


def font(kind, size):
    for path in CANDIDATES[kind]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise SystemExit('no %s font found' % kind)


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


def fit(kind, text, start, minimum):
    size = start
    while size > minimum:
        f = font(kind, size)
        if d.textlength(text, font=f) <= W - 160:
            return f
        size -= 2
    return font(kind, minimum)


series_lines = [
    "Love at Second Sight  ·  Letters to My Cousin",
    "Aurondarklord's Malfoid Fics  ·  CatholicComedy's Malfoid Stories",
    "BoringBattlecry's Malfoid Stories",
]
author_line = '@Veydrick  ·  @jardiniernormie  ·  @Aurondarklord  ·  @catholic_comedy  ·  @DodgerWing  ·  @BoringBattlecry'
kicker = font('sans', 26)
title = fit('italic', 'Malfoid story reader', 84, 56)
sub = fit('italic', series_lines[1], 30, 18)
by = fit('sans', author_line, 24, 16)
small = font('sans', 22)

center('A N   U N O F F I C I A L   R E A D E R', 96, kicker, GOLD)
center('Malfoid story reader', 148, title, ROSE)
cy = 286
d.line((W / 2 - 180, cy, W / 2 - 22, cy), fill=GOLD, width=2)
d.line((W / 2 + 22, cy, W / 2 + 180, cy), fill=GOLD, width=2)
d.polygon([(W / 2, cy - 8), (W / 2 + 8, cy), (W / 2, cy + 8), (W / 2 - 8, cy)], fill=GOLD)
center(series_lines[0], 318, sub, CREAM)
center(series_lines[1], 362, sub, CREAM)
center(series_lines[2], 406, sub, CREAM)
center(author_line, 462, by, CREAM)
center('rguillimanxiii.github.io/malfoid-reader', 524, small, MUTED)

out = os.path.join(ROOT, 'assets', 'og-image.png')
img.save(out, optimize=True)
print(out, os.path.getsize(out))
