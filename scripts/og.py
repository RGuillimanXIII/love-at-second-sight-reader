#!/usr/bin/env python3
"""Draw one 1200x630 link-preview PNG per series.

Writes og/<series-id>.png. The card shows the series title, the author
handle, and the site name. It never draws story text.

  python3 scripts/og.py           # create any image that is missing
  python3 scripts/og.py --force   # redraw every series image

update.py --build calls ensure() for a missing image. update.py --og
redraws them all. Pillow is imported only when an image is actually drawn.

An article series uses Chapter 1's cover_url when that chapter has one,
otherwise the first chapter cover, darkened. A failed download falls back
to a generated gradient. Silver and Mud uses a generated silver-and-earth
parchment card, not a story photo. Flirt, and any other series without a
cover, uses a generated design. A new series gets an image the next time
one is missing.
"""
import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'chapters.json')
OG_DIR = os.path.join(ROOT, 'og')
W, H = 1200, 630

SAFE_ID = re.compile(r'^[a-z0-9-]+$')
# Karla's Malfoid Shorts is not a series. Never write a card for it.
REMOVED_IDS = frozenset(('karlas-malfoid-shorts', 'malfoid-shorts'))
REMOVED_USERNAMES = frozenset(('karlaboban97',))

# A vendored photo, not a letter page. Silver and Mud does not use one:
# its card is drawn, so a story photo is not the series image.
LOCAL_PHOTO = {
    # Year 1, panel 1. The author's own art, not a generated character.
    'harrydraconias-malfoid-comics': 'harrydraconias-malfoid-comics/media/2125758455105372604-1.jpg',
}

GOLD = (212, 175, 119)
ROSE = (224, 168, 173)
CREAM = (243, 235, 228)
MUTED = (196, 168, 154)

# layout is how the lockup sits. photo_dark is how far the cover is pushed
# toward `veil` so the type stays readable.
PRESETS = {
    'love-at-second-sight': {
        'layout': 'bottom', 'title': ROSE, 'accent': GOLD, 'ink': CREAM,
        'muted': MUTED, 'veil': (22, 8, 14), 'photo_dark': 0.40, 'mark': 'diamond',
    },
    'aurondarklords-malfoid-fics': {
        'layout': 'left', 'title': CREAM, 'accent': (214, 140, 96), 'ink': CREAM,
        'muted': (186, 164, 150), 'veil': (14, 16, 20), 'photo_dark': 0.28, 'mark': 'bar',
    },
    'sanctuarium': {
        'layout': 'center', 'title': (236, 220, 184), 'accent': GOLD, 'ink': CREAM,
        'muted': (206, 196, 176), 'veil': (6, 8, 18), 'photo_dark': 0.50, 'mark': 'diamond',
        # The chapter cover prints its own title along the bottom. Keep the
        # upper part of that image so the card does not repeat it.
        'keep_top': 0.68,
    },
    'silver-and-mud': {
        'layout': 'letter', 'title': (244, 246, 248), 'accent': (198, 206, 214), 'ink': (236, 232, 224),
        'muted': (196, 178, 154), 'veil': (28, 18, 12), 'photo_dark': 0.12, 'mark': 'diamond',
        # A light pool behind the title. The parchment at the edges stays visible.
        'scrim_floor': 24, 'scrim_ceil': 150, 'scrim_falloff': 150,
    },
    'flirt': {
        'layout': 'glow', 'title': (243, 214, 218), 'accent': (232, 176, 186), 'ink': CREAM,
        'muted': (214, 176, 184), 'veil': (22, 8, 16), 'glow': (92, 28, 48),
        'photo_dark': 0.0, 'mark': 'circle',
    },
    'boringbattlecrys-malfoid-stories': {
        'layout': 'left', 'title': (214, 228, 216), 'accent': (168, 196, 176), 'ink': CREAM,
        'muted': (176, 196, 184), 'veil': (8, 18, 16), 'photo_dark': 0.46, 'mark': 'bar',
        # Keep the upper part of a cover that prints its own caption.
        'keep_top': 0.72,
    },
    'harrydraconias-malfoid-comics': {
        'layout': 'bottom', 'title': (232, 236, 226), 'accent': (176, 196, 154), 'ink': CREAM,
        'muted': (196, 206, 186), 'veil': (8, 20, 14), 'photo_dark': 0.36, 'mark': 'diamond',
    },
}

ITALIC_CANDIDATES = [
    '/usr/share/fonts/truetype/noto/NotoSerifDisplay-Italic.ttf',
    '/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
]
SANS_CANDIDATES = [
    '/usr/share/fonts/truetype/macos/Inter-Medium.ttf',
    '/usr/share/fonts/truetype/macos/Inter-Regular.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
]


def rel_path(series):
    """Repo-relative PNG path. The id is already a lowercase page path."""
    sid = series.get('id') or ''
    if sid in REMOVED_IDS or not SAFE_ID.match(sid):
        sys.exit('refusing og path for series id %s' % sid)
    author = ((series.get('author') or {}).get('username') or '')
    if author.lower() in REMOVED_USERNAMES:
        sys.exit('refusing og image for @%s' % author)
    return 'og/%s.png' % sid


def alt_text(series, site_title='Malfoid story reader'):
    handle = (series.get('author') or {}).get('username') or ''
    title = series.get('title') or series.get('id') or 'Series'
    return '%s by @%s — %s' % (title, handle, site_title or 'Malfoid story reader')


def _font_path(kind):
    for path in (ITALIC_CANDIDATES if kind == 'italic' else SANS_CANDIDATES):
        if os.path.isfile(path):
            return path
    sys.exit('no %s font found for series og images' % kind)


def _pil():
    try:
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
    except ImportError:
        sys.exit('Pillow is required to draw series og images (python3 -m pip install Pillow)')
    return Image, ImageDraw, ImageFilter, ImageFont


def _png_size(path):
    with open(path, 'rb') as f:
        sig = f.read(8)
        if sig != b'\x89PNG\r\n\x1a\n':
            raise ValueError('not a png')
        length = int.from_bytes(f.read(4), 'big')
        if f.read(4) != b'IHDR':
            raise ValueError('png has no IHDR')
        data = f.read(length)
    return int.from_bytes(data[0:4], 'big'), int.from_bytes(data[4:8], 'big')


def image_ok(path):
    if not os.path.isfile(path):
        return False
    try:
        return _png_size(path) == (W, H)
    except (OSError, ValueError):
        return False


def _cover_url(series):
    """Chapter 1's cover when it has one, else the first cover in story order."""
    chapters = series.get('chapters') or []
    first = None
    for ch in chapters:
        url = ch.get('cover_url')
        if not isinstance(url, str) or not url:
            continue
        if first is None:
            first = url
        if ch.get('chapter') in (1, '1'):
            return url
    return first


def _open_image(path, Image):
    try:
        im = Image.open(path)
        im.load()
        return im
    except (OSError, ValueError) as exc:
        print('warning: could not read %s (%s)' % (path, exc))
        return None


def _download(url, Image):
    if not isinstance(url, str) or not url.startswith('https://'):
        print('warning: refusing non-https cover URL')
        return None
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'malfoid-reader og'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read(12_000_000)
        import io
        im = Image.open(io.BytesIO(data))
        im.load()
        return im
    except Exception as exc:
        print('warning: cover download failed (%s)' % exc)
        return None


def _silver_and_mud_plate(Image, ImageDraw, ImageFilter):
    """Original card art: dark earth, a parchment letter, and a plain silver seal.

    No story text and no borrowed mark. The series title is drawn later.
    """
    from PIL import ImageChops
    img = Image.new('RGB', (W, H))
    px = img.load()
    for y in range(H):
        t = y / float(H - 1)
        # Night earth at the top, wetter mud toward the bottom.
        r = int(16 + 48 * (t ** 1.2))
        g = int(10 + 26 * t)
        b = int(7 + 11 * t)
        for x in range(W):
            n = ((x * 13 + y * 29) * 17 + (x ^ (y * 3))) & 255
            grain = (n - 128) // 22
            clod = -12 if n < 16 else 0
            px[x, y] = (
                max(0, min(255, r + grain + clod)),
                max(0, min(255, g + (grain // 2) + (clod // 2))),
                max(0, min(255, b + (grain // 3))),
            )
    mist = Image.new('RGB', (W, H), (0, 0, 0))
    md = ImageDraw.Draw(mist)
    md.ellipse((-140, -200, 680, 360), fill=(78, 84, 92))
    md.ellipse((640, 340, 1400, 900), fill=(62, 36, 18))
    mist = mist.filter(ImageFilter.GaussianBlur(78))
    img = ImageChops.add(img, mist, scale=1.7, offset=0)

    # A second sheet, offset, so the stack reads as more than one letter.
    draw = ImageDraw.Draw(img)
    draw.polygon([
        (132, 108), (1004, 92), (1030, 150), (990, 534), (168, 546),
    ], fill=(78, 58, 38))

    # The top-right corner is cut so the dog-ear has a place to sit.
    paper = [
        (168, 86), (930, 78), (1012, 172), (1034, 188),
        (1022, 516), (984, 556), (198, 548), (154, 492), (148, 146),
    ]
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.polygon([(x + 12, y + 16) for x, y in paper], fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img.convert('RGBA'), shadow)

    sheet = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(sheet)
    pd.polygon(paper, fill=(214, 196, 158, 255))
    for i, y0 in enumerate(range(110, 530, 8)):
        tone = 206 + ((i * 11) % 16)
        pd.line((170, y0, 1000, y0 + 1), fill=(tone, tone - 16, tone - 40, 28), width=1)
    for y0 in range(188, 490, 28):
        pd.line((220, y0, 940, y0), fill=(132, 104, 70, 80), width=1)
    inset = [
        (198, 118), (900, 108), (978, 196),
        (990, 486), (956, 518), (226, 512), (186, 468), (180, 164),
    ]
    pd.line(inset + [inset[0]], fill=(214, 220, 226, 210), width=2)
    # Folded corner. The reverse of the sheet is a cool silver-gray, not a mark.
    pd.polygon([(930, 78), (1036, 70), (1012, 172)], fill=(228, 230, 232, 245))
    pd.line([(930, 78), (1012, 172)], fill=(168, 176, 186, 255), width=2)
    pd.line([(930, 78), (1036, 70), (1012, 172)], fill=(120, 108, 84, 180), width=1)
    # Plain silver seal: a ring and a highlight, with no device inside it.
    cx, cy, rad = 860, 446, 34
    pd.ellipse((cx - rad - 3, cy - rad + 2, cx + rad + 1, cy + rad + 6), fill=(90, 74, 52, 90))
    pd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(214, 220, 228, 255))
    pd.ellipse((cx - rad + 7, cy - rad + 7, cx + rad - 7, cy + rad - 7), fill=(156, 164, 176, 255))
    pd.ellipse((cx - 16, cy - 18, cx + 4, cy - 2), fill=(248, 250, 252, 230))
    img = Image.alpha_composite(img, sheet).convert('RGB')
    return img


def choose_background(series, Image):
    """Return (image or None, basis label). Never reads a chapter body."""
    sid = series.get('id')
    local = LOCAL_PHOTO.get(sid)
    if local:
        im = _open_image(os.path.join(ROOT, local), Image)
        if im is not None:
            return im, 'photo %s' % local
        print('warning: %s is missing; using a generated background' % local)
        return None, 'gradient'
    if series.get('kind') == 'extracted':
        return None, 'gradient'
    url = _cover_url(series)
    if url:
        im = _download(url, Image)
        if im is not None:
            return im, 'cover %s' % url
        return None, 'gradient (cover download failed)'
    return None, 'gradient'


def _preset(series, has_photo):
    sid = series.get('id') or ''
    if sid in PRESETS:
        return PRESETS[sid]
    import colorsys
    digest = hashlib.sha256(sid.encode('utf-8')).hexdigest()
    hue = int(digest[:2], 16) / 255.0

    def hsv(s, v):
        r, g, b = colorsys.hsv_to_rgb(hue, s, v)
        return (int(r * 255), int(g * 255), int(b * 255))

    layouts = ('bottom', 'left', 'center')
    layout = layouts[int(digest[2:4], 16) % 3]
    if not has_photo:
        layout = 'glow'
    return {
        'layout': layout,
        'title': hsv(0.28, 0.95),
        'accent': hsv(0.45, 0.82),
        'ink': CREAM,
        'muted': hsv(0.15, 0.78),
        'veil': hsv(0.40, 0.12),
        'photo_dark': 0.45,
        'mark': 'diamond',
    }


def _cover_fill(im, Image):
    im = im.convert('RGB')
    sw, sh = im.size
    scale = max(W / float(sw), H / float(sh))
    nw = max(W, int(round(sw * scale)))
    nh = max(H, int(round(sh * scale)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - W) // 2
    top = (nh - H) // 2
    return im.crop((left, top, left + W, top + H))


def _fit_photo(im, Image, ImageFilter, keep_top=1.0):
    """Fill the card with the photo. keep_top drops a cover's own bottom caption."""
    im = im.convert('RGB')
    if keep_top < 1:
        sw, sh = im.size
        im = im.crop((0, 0, sw, max(1, int(sh * keep_top))))
    filled = _cover_fill(im, Image)
    # A light blur keeps a hard crop from looking like a cutout.
    return filled.filter(ImageFilter.GaussianBlur(0.6))


def _glow(veil, accent, Image, ImageDraw, ImageFilter, spread=0.88):
    img = Image.new('RGB', (W, H), veil)
    glow = Image.new('RGB', (W, H), veil)
    d = ImageDraw.Draw(glow)
    hot = tuple(min(255, int(c * 0.45 + a * 0.85)) for c, a in zip(veil, accent))
    d.ellipse((-60, -120, 820, 560), fill=hot)
    d.ellipse((380, 140, 1320, 820), fill=accent)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    return Image.blend(img, glow, spread)


def _vertical_scrim(im, color, Image, start=0.40, end_alpha=230):
    mask = Image.new('L', (1, H))
    px = mask.load()
    for y in range(H):
        t = y / float(H - 1)
        if t <= start:
            alpha = 0
        else:
            u = (t - start) / (1.0 - start)
            u = u * u * (3 - 2 * u)
            alpha = int(end_alpha * u)
        px[0, y] = alpha
    mask = mask.resize((W, H))
    dark = Image.new('RGB', (W, H), color)
    return Image.composite(dark, im, mask)


def _left_scrim(im, color, Image, width_frac=0.50):
    mask = Image.new('L', (W, 1))
    px = mask.load()
    cut = int(W * width_frac)
    fade = int(W * 0.14)
    for x in range(W):
        if x < cut:
            px[x, 0] = 232
        elif x < cut + fade:
            px[x, 0] = int(232 * (1 - (x - cut) / float(fade)))
        else:
            px[x, 0] = 0
    mask = mask.resize((W, H))
    dark = Image.new('RGB', (W, H), color)
    return Image.composite(dark, im, mask)


def _radial_scrim(im, color, Image, floor=110, ceil=242, falloff=105):
    sw, sh = 160, 84
    small = Image.new('L', (sw, sh))
    px = small.load()
    cx = (sw - 1) / 2.0
    cy = (sh - 1) / 2.0
    for y in range(sh):
        for x in range(sw):
            dx = (x - cx) / cx
            # Bias the dark pool slightly downward so a cover's own caption,
            # which usually sits along the bottom, drops out.
            dy = (y - cy * 0.92) / cy
            r = (dx * dx * 0.78 + dy * dy) ** 0.5
            alpha = int(max(floor, min(ceil, 255 - r * falloff)))
            px[x, y] = alpha
    mask = small.resize((W, H), Image.Resampling.LANCZOS)
    dark = Image.new('RGB', (W, H), color)
    return Image.composite(dark, im, mask)


def _line_height(font):
    ascent, descent = font.getmetrics()
    return ascent + descent


def _wrap(draw, text, font, max_w):
    words = (text or '').split()
    if not words:
        return ['']
    lines, cur = [], words[0]
    for word in words[1:]:
        trial = cur + ' ' + word
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def _title_lines(draw, text, ImageFont, italic_path, max_w, max_size, min_size):
    size = max_size
    while size >= min_size:
        font = ImageFont.truetype(italic_path, size)
        if draw.textlength(text, font=font) <= max_w:
            return font, [text]
        size -= 2
    size = min(max_size, 72)
    while size >= min_size:
        font = ImageFont.truetype(italic_path, size)
        lines = _wrap(draw, text, font, max_w)
        widest = max(draw.textlength(line, font=font) for line in lines)
        if len(lines) <= 3 and widest <= max_w:
            return font, lines
        size -= 2
    font = ImageFont.truetype(italic_path, min_size)
    return font, _wrap(draw, text, font, max_w)


def _shadow_text(draw, xy, text, font, fill):
    x, y = xy
    draw.text((x + 1, y + 2), text, font=font, fill=(8, 4, 8))
    draw.text((x, y), text, font=font, fill=fill)


def _draw_mark(draw, cx, y, color, kind):
    if kind == 'circle':
        draw.ellipse((cx - 8, y - 8, cx + 8, y + 8), outline=color, width=2)
        draw.ellipse((cx - 2, y - 2, cx + 2, y + 2), fill=color)
        return
    if kind == 'bar':
        draw.rectangle((cx - 36, y - 2, cx + 36, y + 2), fill=color)
        return
    draw.polygon([(cx, y - 7), (cx + 7, y), (cx, y + 7), (cx - 7, y)], fill=color)


def _rule(draw, cx, y, color, kind, half=150):
    gap = 18
    draw.line((cx - half, y, cx - gap, y), fill=color, width=2)
    draw.line((cx + gap, y, cx + half, y), fill=color, width=2)
    _draw_mark(draw, cx, y, color, kind)


def _frame(draw, color, inset, width=2):
    draw.rectangle((inset, inset, W - inset - 1, H - inset - 1), outline=color, width=width)


def _stack_height(items):
    total = 0
    for font, lines, gap in items:
        lh = _line_height(font)
        total += len(lines) * lh + gap
    return total


def _paint_centered(draw, items, top, cx):
    y = top
    for font, lines, fill, gap in items:
        lh = _line_height(font)
        for line in lines:
            width = draw.textlength(line, font=font)
            _shadow_text(draw, (cx - width / 2.0, y), line, font, fill)
            y += lh
        y += gap
    return y


def _paint_left(draw, items, left, top):
    y = top
    for font, lines, fill, gap in items:
        lh = _line_height(font)
        for line in lines:
            _shadow_text(draw, (left, y), line, font, fill)
            y += lh
        y += gap
    return y


def _compose(series, site_title, photo, Image, ImageDraw, ImageFilter, ImageFont):
    preset = _preset(series, photo is not None)
    layout = preset['layout']
    italic = _font_path('italic')
    sans = _font_path('sans')
    if photo is not None and layout != 'glow':
        base = _fit_photo(photo, Image, ImageFilter, preset.get('keep_top', 1.0))
        veil = Image.new('RGB', (W, H), preset['veil'])
        base = Image.blend(base, veil, preset['photo_dark'])
    else:
        glow = preset.get('glow', preset['accent'])
        base = _glow(preset['veil'], glow, Image, ImageDraw, ImageFilter,
                     0.72 if layout == 'glow' else 0.58)
    if layout == 'bottom':
        base = _vertical_scrim(base, preset['veil'], Image, start=0.30, end_alpha=242)
    elif layout == 'left':
        base = _left_scrim(base, preset['veil'], Image, width_frac=0.50)
    elif layout in ('center', 'letter'):
        base = _radial_scrim(
            base, preset['veil'], Image,
            floor=preset.get('scrim_floor', 110),
            ceil=preset.get('scrim_ceil', 242),
            falloff=preset.get('scrim_falloff', 105))
        if layout == 'center':
            # Hide a title already printed on the cover, under our own lockup.
            base = _vertical_scrim(base, preset['veil'], Image, start=0.58, end_alpha=230)
    draw = ImageDraw.Draw(base)
    accent = preset['accent']
    if layout == 'letter':
        _frame(draw, accent, 28, 2)
        _frame(draw, (232, 220, 204), 42, 1)
    else:
        _frame(draw, accent, 28, 2)
        _frame(draw, tuple(max(0, c // 3) for c in accent), 40, 1)

    title = series.get('title') or series.get('id')
    handle = '@' + ((series.get('author') or {}).get('username') or '')
    site = site_title or 'Malfoid story reader'
    max_w = 460 if layout == 'left' else 980
    max_size = 108 if layout == 'glow' and len(title) < 16 else 76
    title_font, title_lines = _title_lines(draw, title, ImageFont, italic, max_w, max_size, 36)
    site_font = ImageFont.truetype(italic, 30 if layout != 'left' else 26)
    by_font = ImageFont.truetype(sans, 32 if layout != 'left' else 28)

    # Title, handle, and site name. Nothing from the story body.
    if layout == 'left':
        items = [
            (site_font, [site], preset['muted'], 28),
            (title_font, title_lines, preset['title'], 16),
            (by_font, [handle], accent, 0),
        ]
        _paint_left(draw, items, 78, 150)
        draw.rectangle((48, 78, 54, H - 78), fill=accent)
    else:
        if layout == 'bottom':
            items = [
                (title_font, title_lines, preset['title'], 18),
                (by_font, [handle], preset['ink'], 14),
                (site_font, [site], preset['muted'], 0),
            ]
            block = _stack_height([(f, lines, 18 if i == 0 else 14 if i == 1 else 0)
                                   for i, (f, lines, _fill, _gap) in enumerate(items)])
            # The rule sits between the title and the handle, so add its gap.
            top = H - 72 - block - 36
            y = _paint_centered(draw, [(title_font, title_lines, preset['title'], 4)], top, W / 2.0)
            y += 22
            _rule(draw, W / 2.0, y, accent, preset['mark'], half=120)
            _paint_centered(draw, [
                (by_font, [handle], preset['ink'], 10),
                (site_font, [site], preset['muted'], 0),
            ], y + 22, W / 2.0)
        else:
            items = [
                (site_font, [site], preset['muted'], 22),
                (title_font, title_lines, preset['title'], 8),
            ]
            block = _stack_height([
                (site_font, [site], 22),
                (title_font, title_lines, 8),
                (by_font, [handle], 0),
            ]) + 36
            top = (H - block) / 2.0 - 8
            y = _paint_centered(draw, items, top, W / 2.0)
            y += 10
            _rule(draw, W / 2.0, y, accent, preset['mark'], half=110 if layout == 'glow' else 140)
            _paint_centered(draw, [(by_font, [handle], preset['ink'], 0)], y + 20, W / 2.0)
    return base


def render_series(series, site_title):
    Image, ImageDraw, ImageFilter, ImageFont = _pil()
    if series.get('id') == 'silver-and-mud':
        photo = _silver_and_mud_plate(Image, ImageDraw, ImageFilter)
        basis = 'silver and mud'
    else:
        photo, basis = choose_background(series, Image)
    image = _compose(series, site_title, photo, Image, ImageDraw, ImageFilter, ImageFont)
    return image, basis


def _dest_for(series):
    rel = rel_path(series)
    dest = os.path.join(ROOT, rel)
    folder = os.path.realpath(OG_DIR)
    if os.path.realpath(dest) != os.path.join(folder, os.path.basename(dest)):
        sys.exit('unsafe og path: %s' % rel)
    return dest


def ensure(d, force=False):
    """Write any missing series card. With force, redraw every series."""
    site_title = ((d.get('site') or {}).get('title')) or 'Malfoid story reader'
    written = []
    pending = []
    for series in d.get('series') or []:
        dest = _dest_for(series)
        if force or not image_ok(dest):
            pending.append((series, dest))
    if not pending:
        return written
    os.makedirs(OG_DIR, exist_ok=True)
    for series, dest in pending:
        image, basis = render_series(series, site_title)
        tmp = dest + '.tmp'
        image.save(tmp, 'PNG', optimize=True)
        os.replace(tmp, dest)
        rel = rel_path(series)
        print('%s %s' % (rel, basis))
        written.append((rel, basis))
    return written


def main():
    ap = argparse.ArgumentParser(description='Draw og/<series-id>.png for each series.')
    ap.add_argument('--force', action='store_true', help='redraw every series image')
    args = ap.parse_args()
    with open(DATA, encoding='utf-8') as f:
        d = json.load(f)
    if 'series' not in d:
        sys.exit('chapters.json has no series list')
    made = ensure(d, force=args.force)
    if not made:
        print('series og images already present')


if __name__ == '__main__':
    main()
