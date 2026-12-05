#!/usr/bin/env python3
"""Malfoid story reader: maintain chapters.json and regenerate index.html.

chapters.json holds one entry per series. Love at Second Sight chapters are
X Article cards. Silver and Mud and Flirt are the extracted series.
Letter text and media live in silver-and-mud/letters.json. Flirt chapter
text and any pictures live in flirt/letters.json. Each entry has its own page
(part-N, or year-N/chapter-M) with the text, pictures, and a link to the
original post. Each of those pages also includes a hidden official embed of
every source post on the page, so the view is credited to the author. The
series page is the table of contents and does not embed. Article bodies are
never stored.
HarryDraconia's Malfoid Comics (kind "comic") is a table of contents plus one
page per year part or chapter. Those pages show the author's panels in order
and the short caption that labels the page. They do not copy post prose.
Each comic page includes the same hidden embed for every post whose panels
it shows. The series page does not.
The panels live under the series media_dir. The sidecar holds captions and
media records, not a story body.
No other series may store a post body.

Karla's Malfoid Shorts (@KarlaBoban97, author id 2009643135618756609) is
removed. Posts from that account are ignored. The script does not recreate
karlas-malfoid-shorts or malfoid-shorts, and --build deletes those paths.

Usage:
  python3 scripts/update.py --build
      Regenerate index.html, each series page, and each extracted entry page
      from chapters.json. Entry pages are part-N/ or year-N/chapter-M/ under
      the series. Comic pages are year-N/part-M/ or year-N/chapter-M/. A page
      that shows a post's text or panels includes a hidden official embed of
      each of that page's post ids. The series page lists entries and does
      not embed them. Each built page also gets the ordered chapter catalog
      for reading progress (assets/progress.js?v=<file hash>). A missing
      og/<series-id>.png is drawn with Pillow (scripts/og.py). That draw can
      download a chapter cover. An image already on disk is left alone, so a
      rebuild stays offline.
  python3 scripts/update.py --og
      Redraw every series link-preview image, then rebuild the pages.
  python3 scripts/update.py --fetch-media
      Download missing media for the extracted series into its media directory,
      record bytes and sha256, then rebuild. This is the only network step.
  python3 scripts/update.py --self-test
      Check the no-body safeguard and the Silver and Mud and Flirt rendering. Writes nothing.
  python3 scripts/update.py RESP.json [RESP2.json ...]
      Ingest raw X API v2 responses (search results; the MCP wrapper text
      around the JSON is fine). Posts are routed by author id.
      Newly ingested entries are never marked needs_review.
      @Veydrick posts whose X Article title is "Love at Second Sight Chapter N"
      are added in chapter order. needs_review is not set.
      @jardiniernormie posts whose text starts with "Letters to my cousin - Part N"
      (any case, hyphen or en/em dash or colon, flexible spacing, decimals
      such as 4.5) are added to Silver and Mud in part order without needs_review, using the
      latest edit id. A bare "Part N" is not a part. Quote posts are kept.
      A later edit replaces that part and does not set needs_review.
      For the extracted series, the letter text and media are written to the
      sidecar (note_tweet when present, otherwise text). A later edit replaces
      that part's text and media. The quoted post is not stored as a letter.
      @KarlaBoban97 posts are ignored. A saved response for that account does
      not create a series, a page, or a redirect.
      @Aurondarklord posts are placed by the article title. An original post
      with an X Article whose title is not an exact non_fic_article_titles
      entry becomes an article card with no needs_review flag. The story name
      is the title text before the first colon, or the whole title when there
      is no colon. The card is inserted at the end of the arc whose articles
      already use that story name. If none do, a new arc titled with the story
      name is added and the card is placed there. It is never put in a "new"
      or not-yet-placed arc. The cover is stored only from article cover media,
      the same way Love at Second Sight stores one. Article plain text is
      never stored. A long-form post, including a long story that quotes
      another post, is skipped with reason "not an X Article" and is not
      embedded. Retweets, list posts, quote-only chronology labels, short
      replies, announcement posts, index replies, and master lists are
      skipped. Move an article with --move when it belongs somewhere else.
      @catholic_comedy posts are story X Articles only. A title matching
      "Sanctuarium, Chapter N" or the typo "Santuarium, Chapter N" is placed
      in the Sanctuarium arc, in chapter order, including a display title
      that adds a colon subtitle. "Malfoid, Book One (Sanctuarium): Chapter
      Fifteen: …" is the same chapter: the chapter may be a digit or an
      English word, and Santuarium in the parentheses is the same typo.
      The display title is "Sanctuarium, Chapter N: subtitle". That match
      does not use the colon-prefix rule. The index article title in
      non_fic_article_titles is skipped. Any other new story article is
      placed in the section for its own story name, or a new section named
      for that story, never a holding section.
      Non-articles are skipped and are not embedded. Article plain text and
      preview text are dropped before a chapter is stored.
      @BoringBattlecry posts are story X Articles only. The story name is
      the title's story prefix: text before ", part N", " -- ", or
      " - Part N" / " - Epilogue", or the quoted name in Part N of "Story".
      "An Ordinary Sunday" is the same story as "An Average Sunday". The
      card joins the arc whose articles already use that prefix, at the end
      of the arc, or starts a section named for the story. A sequel with a
      new title stays its own section. Nothing is placed in a holding arc.
      Non-articles are skipped. The display title is the official article
      title. Article plain text and preview text are dropped before a
      chapter is stored.
      @DodgerWing posts are Flirt chapters only when the note text matches a
      Year/Chapter #Malfoid heading (Year N, then Chapter M, then a rule).
      Chapter 1 is the Year line and a rule with no Chapter line. The word
      Flirt is not required. Chapters are placed in a Year arc by chapter
      number, not by created_at. The id stored is the latest edit id. A quote
      of the previous chapter is kept and is not attached as a continuation.
      Patreon "Chapter N of Flirt is up" posts, Delinquent Harry, other
      #Malfoid posts, and scheduling or apology posts are skipped. A bare
      #Malfoid hashtag is not a chapter. The full note_tweet is stored in
      flirt/letters.json. The page drops the heading at body_offset and strips
      hashtags and author notes. The entry page includes a hidden embed of
      the source post. The contents page does not.
      Anything else new is listed in that series' "skipped".
  python3 scripts/update.py --move ID --after OTHER_ID [--arc ARC]
      Put the entry with post ID right after OTHER_ID (use --after START to put it first in ARC).
  python3 scripts/update.py --set ID [--title T] [--summary S] [--arc ARC] [--reviewed]
  python3 scripts/update.py --attach ID --to CHAPTER_ID
      Add a thread continuation post to an existing entry.
  python3 scripts/update.py --exclude ID
      Remove an entry and add it to that series' excluded.
  python3 scripts/update.py --include ID --after OTHER_ID [--arc ARC] --title T --summary S
      Add a post (e.g. one in excluded/skipped) back; caption comes from posts_cache.
Every mutating command also rebuilds index.html and each series page.
"""
import argparse, hashlib, html, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'chapters.json')
INDEX = os.path.join(ROOT, 'index.html')
DEFAULT_PAGES = 'https://rguillimanxiii.github.io/malfoid-reader/'
DEFAULT_REPO = 'https://github.com/RGuillimanXIII/malfoid-reader'

ARTICLE_TITLE_RE = re.compile(r'Love\s+at\s+Second\s+Sight\s+Chapter\s+(\d+)\s*$', re.I)
ARTICLE_URL_RE = re.compile(r'https?://(?:www\.)?(?:x|twitter)\.com/i/article/(\d+)', re.I)
# CatholicComedy's novel. The official titles have a comma and no colon.
# Chapters 9 and 13 were published as "Santuarium". Both spellings are one arc.
# A display title may add ": subtitle"; that colon must not split the arc.
# Chapter 15's article title is "Malfoid, Book One (Sanctuarium): Chapter
# Fifteen: …". That is the same arc. The chapter token may be a digit or a word.
SANCTUARIUM_ARC_TITLE = 'Sanctuarium: the Novel'
SANCTUARIUM_CHAPTER_RE = re.compile(
    r'(?:sanctuarium|santuarium),\s*chapter\s+(\d+)\b', re.I)
BOOK_ONE_CHAPTER_RE = re.compile(
    r'book\s+one\s*\(\s*(?:sanctuarium|santuarium)\s*\)\s*:\s*chapter\s+'
    r'(\d+|[a-z]+)\b(?:\s*:\s*(.+))?$',
    re.I)
CHAPTER_WORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
    'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
    'nineteen': 19, 'twenty': 20,
}
# "Name, Chapter N" or "Name, Chapter N: subtitle" — the story is Name.
STORY_CHAPTER_RE = re.compile(r'^(.*?),\s*chapter\s+\d+\b', re.I)
# BoringBattlecry titles name the story, then a part. "Part 1.5" and "Part V"
# both count. A double dash separates a subtitle ("Unfinished Story -- …").
PREFIX_PART_NUM = r'(?:\d+(?:\.\d+)?|[ivxlcdm]+)'
PREFIX_PART_OF_RE = re.compile(
    r'(?i)^part\s+' + PREFIX_PART_NUM + r'\s+of\s+(.+?)\s*$')
PREFIX_COMMA_PART_RE = re.compile(
    r'(?i)^(.+?),\s*part\s+' + PREFIX_PART_NUM + r'\b.*$')
PREFIX_DASH_PART_RE = re.compile(
    r'(?i)^(.+?)\s+-\s+(?:part\s+' + PREFIX_PART_NUM + r'|epilogue)\b.*$')
# The epilogue was titled "An Ordinary Sunday" for the Average Sunday story.
PREFIX_STORY_ALIASES = {
    'an average sunday': 'An Average Sunday',
    'an ordinary sunday': 'An Average Sunday',
    'average sunday': 'An Average Sunday',
    'ordinary sunday': 'An Average Sunday',
}
INDEX_DATE_RE = re.compile(
    r'\s*\((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{1,2}\)\s*$',
    re.I)
# Heading only. The series title is required, so a bare "Part N" is not a part.
# The match itself is the caption; the rest of the post is the letter and is not stored.
PART_RE = re.compile(
    r"^\s*letters\s+to\s+my\s+cousin\b\s*[-–—:]*\s*part\s+(\d+(?:\.\d+)?)\b",
    re.I)
# Flirt, and any later Year/Chapter #Malfoid serial. The word "Flirt" is not
# in the public heading. Optional author notes and a rule may sit above Year.
# Chapter 1 is a Year line and a rule, with no Chapter line. A missing blank
# line before the closing rule still matches. The body after that rule is not
# part of the match. An extracted year series stores it in the sidecar.
YEAR_HEADING_RE = re.compile(
    r"(?im)^\s*#Malfoid\b[\s\S]*?(?:^---\s*\n+)?"
    r"^\s*Year\s+(\d+)\s*$"
    r"(?:\n+\s*Chapter\s+(\d+(?:\.\d+)?)\s*$)?"
    r"\n+---\s*$"
)
PATREON_CHAPTER_RE = re.compile(
    r"(?i)\bchapter\s+\d+(?:\.\d+)?\s+of\s+flirt\b"
)
DELINQUENT_RE = re.compile(r"(?i)\bdelinquent\s+harry\b")
SCHEDULING_RE = re.compile(
    r"(?i)\b(?:sorry|apolog(?:y|ise|ize)|no chapter(?:\s+today)?|scheduling)\b"
)
CAPTION_LIMIT = 400
# A standard post is at most 280 characters. Longer than that is a long post.
LONG_FORM_MIN = 280
# A chronology list links out to many posts. A story does not.
LIST_LINK_MIN = 3
LIST_TCO_MIN = 5
FIC_TITLE_LIMIT = 60
STATUS_URL_RE = re.compile(
    r'https?://(?:www\.)?(?:x|twitter)\.com/(?:i/article/\d+|[A-Za-z0-9_]+/status/\d+)',
    re.I)
ANNOUNCEMENT_RE = re.compile(
    r'\b(hiatus|announcement|announcing|new chapter|chapter is up|now up|read it here)\b',
    re.I)


def load():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)


# These series stay cards. A post body must never land on them, even if a
# future edit flips their kind or adds a sidecar.
PROTECTED_SERIES = (
    'love-at-second-sight',
)
# The only series that copy a post body. The body lives in the sidecar.
# The chapter row stays a caption.
EXTRACTED_BODY_SERIES = (
    'silver-and-mud',
    'flirt',
)
# Comic panels are vendored JPEGs. Long edge stays in the readable range.
# Quality stays high enough that dialogue in the panels does not fall apart.
COMIC_LONG_EDGE = 1800
COMIC_JPEG_QUALITY = 84
COMIC_YEAR_RE = re.compile(
    r'(?i)^\s*year\s+(\d+)\s*(?:,\s*part\s+(\d+(?:\.\d+)?)\s*)?:?\s*$'
)

# Karla's Malfoid Shorts was removed from the reader. Matching a saved X
# response, or putting the series back into chapters.json, must not ingest
# it or rebuild its pages.
REMOVED_SERIES_IDS = frozenset((
    'karlas-malfoid-shorts',
    'malfoid-shorts',
))
REMOVED_AUTHOR_IDS = frozenset((
    '2009643135618756609',
))
REMOVED_USERNAMES = frozenset((
    'karlaboban97',
))
# This sentence matches assets/og-image.png. The home page inlines it.
# A series page uses og/<id>.png and its own alt, so this string stays put
# until the home image itself changes.
FROZEN_SERIES_IMAGE_ALT = (
    'Malfoid story reader. Stories by @Veydrick, @jardiniernormie, '
    '@Aurondarklord, @catholic_comedy, @DodgerWing, and @BoringBattlecry.'
)
# sha256 of assets/og-image.png. The home page keeps this file.
SITE_OG_SHA256 = '015c61f2efaad9c52402a1259e1a5e36b73ba5cd43f72ecc56794f175ccc8551'


def removed_series_reason(series):
    sid = series.get('id') or ''
    if sid in REMOVED_SERIES_IDS:
        return 'series id %s' % sid
    for old in series.get('former_paths') or []:
        if old in REMOVED_SERIES_IDS:
            return 'former path %s' % old
    author = series.get('author') or {}
    aid = str(author.get('id') or '')
    if aid in REMOVED_AUTHOR_IDS:
        return 'author id %s' % aid
    username = author.get('username') or ''
    if username.lower() in REMOVED_USERNAMES:
        return 'author @%s' % username
    return None


def assert_no_removed_series(d):
    for series in d.get('series') or []:
        why = removed_series_reason(series)
        if why:
            sys.exit("refusing removed series (%s). Karla's Malfoid Shorts is not ingested or rebuilt." % why)


def post_is_removed(p):
    """True for @KarlaBoban97. A saved response must not recreate her series."""
    aid = str(p.get('author_id') or '')
    if aid in REMOVED_AUTHOR_IDS:
        return True
    for key in ('username', 'author_username'):
        user = p.get(key)
        if isinstance(user, str) and user.lower() in REMOVED_USERNAMES:
            return True
    return False


def removed_author_ids(obj):
    """Author ids to drop, including a username match in includes.users."""
    skip = set(REMOVED_AUTHOR_IDS)
    includes = obj.get('includes') or {}
    users = includes.get('users') if isinstance(includes, dict) else None
    for u in users or []:
        if not isinstance(u, dict):
            continue
        username = u.get('username') or ''
        uid = str(u.get('id') or '')
        if uid and (uid in REMOVED_AUTHOR_IDS or username.lower() in REMOVED_USERNAMES):
            skip.add(uid)
    return skip


def save(d):
    assert_series_bodies(d)
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def assert_series_bodies(d):
    assert_no_removed_series(d)
    ids = [s.get('id') for s in d.get('series', [])]
    for sid in PROTECTED_SERIES:
        if sid not in ids:
            sys.exit('missing protected series %s' % sid)
    for series in d.get('series', []):
        assert_no_body(series)
        if series.get('id') in PROTECTED_SERIES:
            if series.get('kind') == 'extracted':
                sys.exit('refusing to extract letter bodies for %s' % series['id'])
            path = os.path.join(ROOT, series_dir(series), 'letters.json')
            if os.path.exists(path):
                sys.exit('refusing a letter sidecar for %s' % series['id'])


def assert_no_body(series):
    """Refuse a copied post body.

    Silver and Mud and Flirt (kind "extracted") may keep the post in
    the sidecar only. The chapter row stays a caption. Every other series is
    caption-sized, and an embed series cannot carry a text field at all.
    """
    sid = series.get('id')
    kind = series.get('kind')
    if kind == 'extracted':
        if sid not in EXTRACTED_BODY_SERIES:
            sys.exit('refusing to extract a post body for %s' % sid)
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a letter body on a chapter row of %s; it belongs in the sidecar' % sid)
        limit_captions(series, ('summary', 'title', 'caption'))
        return
    if kind == 'comic':
        # Panels and a short caption only. The story stays in the pictures.
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        for c in (series.get('posts_cache') or {}).values():
            if c.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        limit_captions(series, ('summary', 'title', 'caption'))
        side_path = sidecar_path(series)
        if os.path.exists(side_path):
            for rec in load_sidecar(series).values():
                if rec.get('text'):
                    sys.exit('refusing to store a post body in the comic sidecar of %s' % sid)
        return
    if ingest_mode(series) in ('fic', 'story', 'prefix') or kind == 'mixed':
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
            if ch.get('kind') == 'embed' and len(ch.get('title') or '') > FIC_TITLE_LIMIT:
                sys.exit('refusing to store a long embed title on %s' % sid)
        for c in (series.get('posts_cache') or {}).values():
            if c.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        limit_captions(series, ('text', 'summary', 'title', 'caption', 'article_title'))
        return
    if kind == 'embed':
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        for c in (series.get('posts_cache') or {}).values():
            if c.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
    limit_captions(series, ('text', 'summary', 'title', 'caption'))


def limit_captions(series, keys):
    checked = list(series.get('chapters', []))
    for c in (series.get('posts_cache') or {}).values():
        checked.append(c)
    for obj in checked:
        for key in keys:
            val = obj.get(key) or ''
            if not isinstance(val, str):
                continue
            if len(val) > CAPTION_LIMIT:
                sys.exit('refusing to store a post body in %s (%d chars) on %s' % (
                    key, len(val), series.get('id')))


def parse_resp(path):
    s = open(path, encoding='utf-8').read()
    i = s.find('{')
    dec = json.JSONDecoder()
    out = []
    while i != -1 and i < len(s):
        try:
            obj, end = dec.raw_decode(s[i:])
        except ValueError:
            i = s.find('{', i + 1)
            continue
        if isinstance(obj, dict):
            out.append(obj)
        i = s.find('{', i + end)
    return out


def full_text(p):
    return (p.get('note_tweet') or p.get('note_post') or {}).get('text') or p.get('text', '')


def clean(t):
    t = re.sub(r'\s*https://t\.co/\w+\s*$', '', t.strip())
    t = re.sub(r'\s*https://t\.co/\w+\s*$', '', t)
    return t.strip()


def article_title(p):
    art = p.get('article') or {}
    if isinstance(art, dict) and art.get('title'):
        return art['title']
    at = p.get('article_title')
    if isinstance(at, dict) and at.get('title'):
        return at['title']
    if isinstance(at, str):
        return at
    return ''


def article_id_of(p):
    art = p.get('article') or {}
    if isinstance(art, dict):
        for key in ('rest_id', 'id'):
            v = art.get(key)
            if v and str(v).isdigit():
                return str(v)
    ents = (p.get('entities') or {}).get('urls') or []
    for u in ents:
        m = ARTICLE_URL_RE.search(u.get('expanded_url') or u.get('unwound_url') or u.get('url') or '')
        if m:
            return m.group(1)
    m = ARTICLE_URL_RE.search(full_text(p) or '')
    return m.group(1) if m else None


def media_by_key(obj):
    inc = (obj or {}).get('includes') or {}
    out = {}
    for m in inc.get('media') or []:
        k = m.get('media_key')
        if k:
            out[k] = m
    return out


def cover_url_of(p, media_map=None):
    art = p.get('article') or {}
    if not isinstance(art, dict):
        return None
    cover = art.get('cover_media')
    if isinstance(cover, dict):
        info = cover.get('media_info') or {}
        u = info.get('original_img_url') or cover.get('url')
        if u:
            return u
    if isinstance(cover, str) and media_map and cover in media_map:
        return media_map[cover].get('url')
    return None


def chapter_number(p):
    m = ARTICLE_TITLE_RE.search(article_title(p).strip())
    if m:
        return int(m.group(1))
    return None


def ingest_mode(series):
    if series.get('ingest'):
        return series['ingest']
    if series.get('kind') == 'embed':
        return 'letter'
    return 'article'


def default_arc(series, n):
    # Fic articles are placed by story name in place_fic_chapter. They do not
    # use the not-yet-placed arc. Shorts still do.
    if ingest_mode(series) == 'short':
        return 'new'
    if ingest_mode(series) in ('fic', 'story', 'prefix'):
        arcs = [a for a in (series.get('arcs') or []) if a.get('id') and a['id'] != 'new']
        if ingest_mode(series) == 'story':
            for a in arcs:
                if norm_title(a.get('title') or '') == norm_title(SANCTUARIUM_ARC_TITLE):
                    return a['id']
        return arcs[0]['id'] if arcs else 'story'
    if ingest_mode(series) == 'letter':
        arcs = series.get('arcs') or []
        return arcs[0]['id'] if arcs else 'parts'
    if ingest_mode(series) == 'year':
        arcs = [a for a in (series.get('arcs') or []) if year_number_from_arc(a.get('id')) is not None]
        if arcs:
            return arcs[-1]['id']
        return 'year-4'
    if ingest_mode(series) == 'comic':
        arcs = [a for a in (series.get('arcs') or []) if year_number_from_arc(a.get('id')) is not None]
        if arcs:
            return arcs[-1]['id']
        return 'year-1'
    if n is None:
        return 'new'
    if n <= 7:
        return 'book1'
    return 'book2'


def ref_map(p):
    return {r['type']: r['id'] for r in (p.get('referenced_tweets') or p.get('referenced_posts') or [])}


def edit_ids_of(p):
    ids = []
    for key in ('edit_history_tweet_ids', 'edit_history_post_ids'):
        v = p.get(key) or []
        if isinstance(v, list):
            ids.extend(str(x) for x in v if str(x).isdigit())
    hist = p.get('edit_history') or {}
    if isinstance(hist, dict):
        for key in ('tweet_ids', 'post_ids'):
            v = hist.get(key) or []
            if isinstance(v, list):
                ids.extend(str(x) for x in v if str(x).isdigit())
    if p.get('id') and str(p['id']).isdigit():
        ids.append(str(p['id']))
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out or [str(p['id'])]


def latest_edit_id(p):
    return max(edit_ids_of(p), key=lambda s: int(s))


def letter_heading(p):
    """Return (part, caption) when the post starts with a Letters heading.
    caption is the heading only, never the letter body."""
    m = PART_RE.match(full_text(p).strip())
    if not m:
        return None, None
    caption = re.sub(r'\s+', ' ', m.group(0)).strip()
    return m.group(1), caption


def stored_chapter(raw):
    """Missing Chapter line is chapter 1. Whole numbers stay ints so 4.5 can be a string."""
    if raw is None or str(raw).strip() == '':
        return 1
    text = str(raw).strip()
    if re.fullmatch(r'\d+', text):
        return int(text)
    return text


def year_heading(p):
    """Return (year, chapter, caption) for a Year/Chapter #Malfoid heading.

    caption is "Year N, Chapter M" only. Author notes above the rule are not
    the title, and the story after the closing rule is not returned. A Letters
    heading does not match. The truncated text field is not enough when the
    heading sits in note_tweet.
    """
    text = (full_text(p) or '').replace('\r\n', '\n').replace('\r', '\n')
    m = YEAR_HEADING_RE.search(text)
    if not m:
        return None, None, None
    year = int(m.group(1))
    chapter = stored_chapter(m.group(2))
    caption = 'Year %d, Chapter %s' % (year, chapter)
    return year, chapter, caption


def year_number_from_arc(arc_id):
    m = re.fullmatch(r'year-(\d+)', arc_id or '')
    return int(m.group(1)) if m else None


def comic_caption(text):
    """The author's short label for a page. Hashtags and t.co links are not the label.

    This is the caption, not the story. Comic story text lives in the panels.
    """
    text = (text or '').replace('\r\n', '\n').replace('\r', '\n')
    kept = []
    for line in text.split('\n'):
        line = re.sub(r'(?:^|\s)#[A-Za-z0-9_]+\b', '', line)
        line = re.sub(r'https://t\.co/\w+', '', line).strip()
        if line:
            kept.append(line)
    return re.sub(r'\s+', ' ', ' '.join(kept)).strip()


def comic_year_part(caption):
    """(year, part) when the caption is only "Year N" or "Year N, part M"."""
    m = COMIC_YEAR_RE.match(caption or '')
    if not m:
        return None, None
    return int(m.group(1)), (m.group(2) or '1')


def comic_part_title(year, part, caption):
    """Display title for a Pensieve page. A bare "Year N" stays "Year N"."""
    if part in (None, '', '1') and not re.search(r'(?i)\bpart\b', caption or ''):
        return 'Year %d' % int(year)
    return 'Year %d, part %s' % (int(year), part)


def comic_title_from_caption(caption):
    """A short chapter title from a caption that is not a Year/part label."""
    caption = (caption or '').strip().strip('"').strip()
    if not caption:
        return ''
    sentence = re.split(r'(?<=[.!?])\s+', caption, maxsplit=1)[0].strip().strip('"')
    if len(sentence) > 80:
        sentence = sentence[:77].rstrip() + '...'
    return sentence


def comic_place_key(ch):
    year = year_number_from_arc(ch.get('arc'))
    if year is None:
        year = 10 ** 9
    if ch.get('part') is not None:
        return (year, 0, sort_key(ch))
    if ch.get('chapter') is not None:
        return (year, 1, sort_key(ch))
    return (year, 2, (10 ** 9,))


def insert_comic_entry(series, entry):
    """Insert a comic page in year order. Never a holding arc."""
    entry.pop('needs_review', None)
    entry.pop('text', None)
    if entry.get('arc') == 'new':
        sys.exit('refusing to place a comic page in the holding arc')
    key = comic_place_key(entry)
    for i, ch in enumerate(series['chapters']):
        if comic_place_key(ch) > key:
            series['chapters'].insert(i, entry)
            return
    series['chapters'].append(entry)


def next_comic_chapter(series, arc_id):
    nums = []
    for ch in series.get('chapters') or []:
        if ch.get('arc') != arc_id or ch.get('chapter') is None:
            continue
        head = str(ch['chapter']).split('.', 1)[0]
        if head.isdigit():
            nums.append(int(head))
    return (max(nums) + 1) if nums else 1


def comic_media_from_post(series, p, media_map, post_id):
    """Photo attachments, in attachment order. Filenames are <post id>-<n>.jpg."""
    keys = ((p.get('attachments') or {}).get('media_keys')) or []
    items = []
    n = 0
    for key in keys:
        src = media_map.get(key) or {}
        if (src.get('type') or 'photo') in ('video', 'animated_gif'):
            continue
        url = src.get('url') or ''
        if not url and not src:
            continue
        n += 1
        download = photo_download_url(url) if url else ''
        item = {
            'n': n,
            'type': 'photo',
            'media_key': key,
            'alt_text': src.get('alt_text') or '',
            'width': src.get('width'),
            'height': src.get('height'),
            'source_url': download or url,
            'downloaded_from': download or url,
            'file': 'media/%s-%d.jpg' % (post_id, n),
        }
        item['repo_path'] = series_dir(series) + '/' + item['file']
        items.append(item)
    return items


def comic_record(series, p, media_map, year=None, part=None, chapter=None):
    """Sidecar record: caption and panels. No post body."""
    latest = latest_edit_id(p)
    caption = comic_caption(full_text(p))
    rec = {
        'caption': caption[:CAPTION_LIMIT],
        'edit_history_post_ids': edit_ids_of(p),
        'media': comic_media_from_post(series, p, media_map, latest),
    }
    if year is not None:
        rec['year'] = int(year)
    if part is not None:
        rec['part'] = str(part)
    if chapter is not None:
        rec['chapter'] = chapter
    return rec


def ingest_comics(series, rows):
    """HarryDraconia: comic pages only. Captions and panels, never a post body.

    A "Year N" or "Year N, part M" caption joins that year. Any other original
    post with panels is the next chapter of the latest year. Replies, reposts,
    quotes, and posts with no panels are skipped. A post older than the first
    listed page is not a page: the earlier scattershot posts were gathered into
    the Pensieve and are not separate entries. Nothing is marked needs_review
    and nothing is placed in a not-yet-placed arc.
    """
    seen = known_post_ids(series)
    side = load_sidecar(series)
    side_before = json.dumps(side, sort_keys=True)
    added, skipped = [], []
    listed = [int(pid) for ch in series.get('chapters') or []
              for pid in ch.get('post_ids') or [] if str(pid).isdigit()]
    floor = min(listed) if listed else 0
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for ch in series['chapters']:
                if not (set(ch.get('post_ids') or []) & set(edits)):
                    continue
                old = str(ch['post_ids'][0])
                if latest not in seen and old.isdigit() and int(latest) > int(old):
                    ch['post_ids'][0] = latest
                    ch.pop('needs_review', None)
                    ch.pop('text', None)
                    series.setdefault('skipped', {})[old] = 'earlier edit'
                    seen.add(latest)
                    prev = side.pop(old, None)
                    rec = comic_record(
                        series, p, media,
                        year_number_from_arc(ch.get('arc')),
                        ch.get('part'), ch.get('chapter'))
                    if prev:
                        carry_media_hashes(series, prev, rec)
                    side[latest] = rec
                    added.append((latest, 'latest edit', ch.get('title') or ''))
                break
            for eid in edits:
                if eid == latest:
                    continue
                if eid not in seen and eid not in series.get('excluded', {}):
                    remember_skipped(series, seen, eid, 'earlier edit')
            continue
        if floor and latest.isdigit() and int(latest) < floor:
            remember_skipped(series, seen, latest, 'not part of the listed comics')
            skipped.append((latest, 'not part of the listed comics'))
            continue
        refs = ref_map(p)
        if 'retweeted' in refs:
            remember_skipped(series, seen, latest, 'repost')
            skipped.append((latest, 'repost'))
            continue
        if 'replied_to' in refs:
            remember_skipped(series, seen, latest, 'reply')
            skipped.append((latest, 'reply'))
            continue
        if 'quoted' in refs:
            remember_skipped(series, seen, latest, 'quote post')
            skipped.append((latest, 'quote post'))
            continue
        caption = comic_caption(full_text(p))
        year, part = comic_year_part(caption)
        items = comic_media_from_post(series, p, media, latest)
        if not items:
            remember_skipped(series, seen, latest, 'not a comic page')
            skipped.append((latest, 'not a comic page'))
            continue
        date = (p.get('created_at') or '')[:10]
        entry = {'post_ids': [latest]}
        if date:
            entry['date'] = date
        if year is not None:
            entry['arc'] = ensure_year_arc(series, year)
            entry['part'] = str(part)
            entry['title'] = comic_part_title(year, part, caption)
            entry['summary'] = ('Posted %s.' % date) if date else entry['title']
            # A caption longer than the year label is the author's note for the page.
            if caption and len(caption) > len(entry['title']) + 2:
                entry['summary'] = caption[:CAPTION_LIMIT]
            rec = comic_record(series, p, media, year, part, None)
        else:
            arc_id = default_arc(series, None)
            if year_number_from_arc(arc_id) is None:
                arc_id = ensure_year_arc(series, 1)
            entry['arc'] = arc_id
            entry['chapter'] = next_comic_chapter(series, arc_id)
            entry['title'] = comic_title_from_caption(caption) or ('Chapter %s' % entry['chapter'])
            entry['summary'] = caption[:CAPTION_LIMIT] if caption else (
                ('Posted %s.' % date) if date else '')
            rec = comic_record(series, p, media, year_number_from_arc(arc_id), None, entry['chapter'])
        entry.pop('text', None)
        entry.pop('needs_review', None)
        cache_post(series, latest, p, {})
        insert_comic_entry(series, entry)
        side[latest] = rec
        seen.add(latest)
        added.append((latest, entry['arc'], entry['title']))
    if json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new page(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def year_skip_reason(p):
    """Why a post is not a Year/Chapter. A bare #Malfoid is not enough."""
    refs = ref_map(p)
    if 'retweeted' in refs:
        return 'repost'
    text = full_text(p) or ''
    if PATREON_CHAPTER_RE.search(text):
        return 'Patreon announcement, not a chapter'
    if DELINQUENT_RE.search(text):
        return 'not a Flirt chapter'
    if SCHEDULING_RE.search(text):
        return 'scheduling or apology post, not a chapter'
    if 'replied_to' in refs:
        return 'reply'
    if 'quoted' in refs:
        return 'quote post (not a Year/Chapter)'
    return 'not a Year/Chapter'


STATUS_RE = re.compile(r'/(?:status|statuses)/\d+')
TCO_TAIL_RE = re.compile(r'\s*(https://t\.co/\w+)\s*$')
LETTER_CSS_MARK = '/* extracted letters */\n'


def entities_of(p):
    ents = (p.get('entities') or {}).get('urls') or []
    return [u for u in ents if isinstance(u, dict)]


def collected_entities(p):
    """Union of post and note_tweet URLs. The note carries links the truncated text omits."""
    found = []
    seen = set()
    sources = []
    ent = p.get('entities')
    if isinstance(ent, dict):
        sources.append(ent)
    note = p.get('note_tweet') or p.get('note_post') or {}
    if isinstance(note, dict) and isinstance(note.get('entities'), dict):
        sources.append(note['entities'])
    for src in sources:
        for u in src.get('urls') or []:
            if not isinstance(u, dict):
                continue
            key = u.get('url') or u.get('expanded_url') or u.get('unwound_url')
            if not key or key in seen:
                continue
            seen.add(key)
            found.append(u)
    return found


def strip_trailing_pointer(text, p):
    """Drop a trailing t.co that points at this post's media or a quoted status.

    Used only when the body came from the plain text field. note_tweet text is
    kept verbatim. Nothing earlier in the letter is removed.
    """
    ents = entities_of(p)
    stripped = []
    while text:
        m = TCO_TAIL_RE.search(text)
        if not m:
            break
        url = m.group(1)
        ent = None
        for u in ents:
            if u.get('url') == url:
                ent = u
                break
        if not ent:
            break
        expanded = ent.get('expanded_url') or ent.get('unwound_url') or ''
        if ent.get('media_key') or STATUS_RE.search(expanded):
            text = text[:m.start()].rstrip()
            stripped.append({
                'url': url,
                'expanded_url': expanded,
                'why': 'media link' if ent.get('media_key') else 'quote-of-previous-part link'})
            continue
        break
    return text, stripped


def letter_source_text(p):
    note = (p.get('note_tweet') or p.get('note_post') or {}).get('text')
    if note:
        return note, 'note_tweet', []
    text, stripped = strip_trailing_pointer(p.get('text') or '', p)
    return text, 'text', stripped


def part_from_text(text):
    raw = text or ''
    m = PART_RE.match(raw)
    if not m:
        # letter_heading strips first. NBSP is stripped there and is not \\s.
        stripped = raw.strip()
        m = PART_RE.match(stripped)
        if not m:
            return None, None, None
        start = raw.find(stripped)
        if start < 0:
            start = 0
        caption = re.sub(r'\s+', ' ', m.group(0)).strip()
        return m.group(1), caption, start + m.end()
    caption = re.sub(r'\s+', ' ', m.group(0)).strip()
    return m.group(1), caption, m.end()


def photo_download_url(url):
    if not url:
        return ''
    base = re.sub(r'\.(?:jpg|jpeg|png|webp)(?:\?.*)?$', '', url, flags=re.I)
    return base + '?format=jpg&name=orig'


def best_video_url(media):
    variants = media.get('variants') or []
    mp4s = [v for v in variants if v.get('content_type') == 'video/mp4' and v.get('url')]
    if not mp4s:
        return media.get('url') or ''
    best = max(mp4s, key=lambda v: v.get('bit_rate') or 0)
    return best['url']


def media_filename(part, n, kind, post_id=None):
    label = str(part).replace('.', '-') if part else ('post-%s' % post_id)
    if kind == 'video':
        return 'media/part-%s-%d.mp4' % (label, n)
    if kind == 'poster':
        return 'media/part-%s-%d-poster.jpg' % (label, n)
    return 'media/part-%s-%d.jpg' % (label, n)


def media_items_from_post(series, p, media_map, part, post_id):
    keys = ((p.get('attachments') or {}).get('media_keys')) or []
    handle = series['author']['username']
    items = []
    n = 0
    for key in keys:
        src = media_map.get(key) or {}
        n += 1
        is_video = (src.get('type') or 'photo') in ('video', 'animated_gif')
        kind = 'video' if is_video else 'photo'
        item = {
            'n': n,
            'type': kind,
            'media_key': key,
            'alt_text': src.get('alt_text') or '',
            'width': src.get('width'),
            'height': src.get('height')}
        if is_video:
            variants = []
            for v in src.get('variants') or []:
                if not isinstance(v, dict) or not v.get('url'):
                    continue
                one = {'content_type': v.get('content_type'), 'url': v.get('url')}
                if v.get('bit_rate') is not None:
                    one['bit_rate'] = v.get('bit_rate')
                variants.append(one)
            url = best_video_url(src)
            item['source_url'] = url
            item['downloaded_from'] = url
            item['file'] = media_filename(part, n, 'video', post_id)
            item['repo_path'] = series_dir(series) + '/' + item['file']
            if src.get('duration_ms') is not None:
                item['duration_ms'] = src.get('duration_ms')
            if variants:
                item['variants'] = variants
            poster_url = src.get('preview_image_url') or ''
            if poster_url:
                poster_file = media_filename(part, n, 'poster', post_id)
                item['poster'] = {
                    'source_url': poster_url,
                    'width': src.get('width'),
                    'height': src.get('height'),
                    'file': poster_file,
                    'repo_path': series_dir(series) + '/' + poster_file}
            item['x_media_permalink'] = 'https://x.com/%s/status/%s/video/%d' % (handle, post_id, n)
        else:
            url = src.get('url') or ''
            item['source_url'] = url
            item['downloaded_from'] = photo_download_url(url)
            item['file'] = media_filename(part, n, 'photo', post_id)
            item['repo_path'] = series_dir(series) + '/' + item['file']
            item['x_media_permalink'] = 'https://x.com/%s/status/%s/photo/%d' % (handle, post_id, n)
        items.append(item)
    return items


def order_letter_record(rec):
    keys = ('year', 'chapter', 'part', 'text_source', 'heading', 'body_offset', 'text',
            'quoted_post_id', 'edit_history_post_ids', 'entities_urls',
            'stripped_trailing_links', 'media')
    out = {}
    for key in keys:
        if key not in rec:
            continue
        if rec[key] is None and key != 'quoted_post_id':
            continue
        out[key] = rec[key]
    for key, val in rec.items():
        if key not in out:
            out[key] = val
    return out


def build_letter_record(series, p, media_map, part=None):
    text, source, stripped = letter_source_text(p)
    found, _caption, offset = part_from_text(text)
    if part is None:
        part = found
    latest = latest_edit_id(p)
    rec = {
        'text_source': source,
        'heading': _caption,
        'body_offset': offset if offset is not None else 0,
        'text': text,
        'quoted_post_id': ref_map(p).get('quoted'),
        'edit_history_post_ids': edit_ids_of(p),
        'entities_urls': entities_of(p),
        'media': media_items_from_post(series, p, media_map, part, latest)}
    if part:
        rec['part'] = str(part)
    if stripped:
        rec['stripped_trailing_links'] = stripped
    return order_letter_record(rec)


def build_year_record(series, p, media_map, year, chapter):
    """Full note_tweet for one Year chapter. The heading stays in the text.

    body_offset is the end of the Year/Chapter heading, the same cut Letters
    uses. Hashtags and the author note above that rule sit inside the heading.
    Media filenames include the year so a later Year 5 Chapter 1 does not
    collide with Year 4 Chapter 1.
    """
    text, source, _stripped = letter_source_text(p)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    m = YEAR_HEADING_RE.search(text)
    latest = latest_edit_id(p)
    label = '%s-%s' % (year, chapter)
    rec = {
        'year': int(year),
        'chapter': chapter,
        'text_source': source,
        'heading': 'Year %d, Chapter %s' % (int(year), chapter),
        'body_offset': m.end() if m else 0,
        'text': text,
        'quoted_post_id': ref_map(p).get('quoted'),
        'edit_history_post_ids': edit_ids_of(p),
        'entities_urls': collected_entities(p),
        'media': media_items_from_post(series, p, media_map, label, latest)}
    return order_letter_record(rec)


def sidecar_path(series):
    return os.path.join(ROOT, series_dir(series), 'letters.json')


def sidecar_sort_key(item):
    pid, rec = item
    rec = rec or {}
    if rec.get('year') is not None and rec.get('chapter') is not None:
        return (0, (int(rec['year']),) + sort_key({'chapter': rec['chapter']}), pid)
    part = rec.get('part')
    if part:
        return (0, tuple(int(x) for x in str(part).split('.')), pid)
    return (1, (10 ** 9,), pid)


def load_sidecar(series):
    path = sidecar_path(series)
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, dict):
        sys.exit('letter sidecar is not an object: %s' % path)
    return data


def save_sidecar(series, side):
    path = sidecar_path(series)
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    ordered = dict(sorted(side.items(), key=sidecar_sort_key))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(ordered, f, ensure_ascii=False, indent=1)
        f.write('\n')


def safe_media_path(series, rel):
    rel = (rel or '').replace('\\', '/').lstrip('/')
    parts = rel.split('/')
    if not rel or any(part in ('', '..') for part in parts):
        sys.exit('unsafe media path: %s' % rel)
    root = os.path.realpath(os.path.join(ROOT, series_dir(series)))
    dest = os.path.realpath(os.path.join(root, rel))
    if dest != root and not dest.startswith(root + os.sep):
        sys.exit('unsafe media path: %s' % rel)
    return dest


def hash_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def remove_media_file(series, rel):
    if not rel:
        return
    dest = safe_media_path(series, rel)
    if os.path.isfile(dest):
        os.remove(dest)


def remove_media_files(series, item):
    remove_media_file(series, item.get('file'))
    poster = item.get('poster') or {}
    remove_media_file(series, poster.get('file'))


def carry_media_hashes(series, old, new):
    """Keep bytes and sha256 when the same media file is still the one on disk.
    A replaced picture is deleted so --fetch-media downloads the new one."""
    if not old:
        return new
    old_items = old.get('media') or []
    by_key = {m.get('media_key'): m for m in old_items}
    for item in new.get('media') or []:
        prev = by_key.get(item.get('media_key'))
        if prev and prev.get('sha256') and prev.get('file') == item.get('file'):
            item['sha256'] = prev['sha256']
            if prev.get('bytes') is not None:
                item['bytes'] = prev['bytes']
            prev_poster = prev.get('poster') or {}
            poster = item.get('poster') or {}
            if poster and prev_poster.get('sha256') and prev_poster.get('file') == poster.get('file'):
                poster['sha256'] = prev_poster['sha256']
                if prev_poster.get('bytes') is not None:
                    poster['bytes'] = prev_poster['bytes']
        else:
            remove_media_files(series, item)
    new_keys = {m.get('media_key') for m in (new.get('media') or [])}
    for item in old_items:
        if item.get('media_key') not in new_keys:
            remove_media_files(series, item)
    return new


def part_post_ids(series, side):
    ids = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    for rec in (side or {}).values():
        if rec.get('part'):
            for eid in rec.get('edit_history_post_ids') or []:
                ids.add(str(eid))
    return ids


def lookup_letter(side, pid):
    if pid in side:
        return side[pid]
    for rec in side.values():
        hist = [str(x) for x in (rec.get('edit_history_post_ids') or [])]
        if pid in hist:
            return rec
    return None


def posted_summary(date, media):
    if not date:
        return ''
    if any((m.get('type') == 'video') for m in media or []):
        return 'Posted %s. Includes a video.' % date
    return 'Posted %s.' % date


def normalize_letter_breaks(text):
    return (text or '').replace('\u2028', '\n').replace('\u2029', '\n')


def letter_body(text, body_offset):
    """Drop the heading line. Keep every later line, including NBSP-only lines."""
    text = normalize_letter_breaks(text)
    body = text[int(body_offset or 0):]
    nl = body.find('\n')
    if nl != -1 and body[:nl].strip(' \t') == '':
        body = body[nl + 1:]
    return body.lstrip('\n')


HASHTAG_LINE_RE = re.compile(r'^(?:\s*#[A-Za-z0-9_]+)+\s*$')
TRAILING_TCO_RE = re.compile(r'[ \t]*https://t\.co/[A-Za-z0-9]+[ \t]*$')
# "A/N", "AN:", "A.N.", or "Author's note". A sentence that starts with "An" is prose.
AUTHOR_NOTE_RE = re.compile(
    r"(?i)^\s*(?:a/n\b|an:\s|a\.n\.(?:\s|$)|author'?s note\b)"
)
PATREON_WORD_RE = re.compile(r'(?i)\bpatreon\b')
# Short end notes only. The broader scheduling skip (which matches "sorry")
# is for whole posts that are not chapters, and must not run on story prose.
SCHED_NOTE_RE = re.compile(
    r'(?i)\b(?:twice a week|no chapter today|updates may be|updates will be|'
    r'i hope you enjoy it|more is on my patreon|check it out on my patreon)\b'
)


def _tco_is_end_note(url, urls):
    """A trailing t.co is an end note when it points at Patreon, a status, or media.

    With no entity list, a trailing t.co is treated as that note. A link whose
    expansion is something else stays in the prose.
    """
    if not urls:
        return True
    ent = None
    for u in urls:
        if u.get('url') == url:
            ent = u
            break
    if ent is None:
        return True
    expanded = (ent.get('expanded_url') or ent.get('unwound_url') or '')
    if 'patreon.com' in expanded.lower():
        return True
    if STATUS_RE.search(expanded):
        return True
    if ent.get('media_key'):
        return True
    return False


def _strip_trailing_note_links(para, urls):
    text = para.rstrip()
    while True:
        m = TRAILING_TCO_RE.search(text)
        if not m:
            break
        found = re.search(r'https://t\.co/[A-Za-z0-9]+', m.group(0))
        if not found or not _tco_is_end_note(found.group(0), urls):
            break
        text = text[:m.start()].rstrip()
    return text


def _paragraph_bounds(lines, at_end):
    if at_end:
        end = len(lines)
        while end > 0 and not lines[end - 1].strip():
            end -= 1
        start = end
        while start > 0 and lines[start - 1].strip():
            start -= 1
        return start, end
    start = 0
    while start < len(lines) and not lines[start].strip():
        start += 1
    end = start
    while end < len(lines) and lines[end].strip():
        end += 1
    return start, end


def _is_author_note(para, allow_rule):
    s = para.strip()
    if not s:
        return True
    if allow_rule and s == '---':
        return True
    if HASHTAG_LINE_RE.match(s):
        return True
    if PATREON_WORD_RE.search(s):
        return True
    if AUTHOR_NOTE_RE.match(s):
        return True
    if len(s) <= 400 and SCHED_NOTE_RE.search(s):
        return True
    return False


def clean_flirt_extract(text, urls=None):
    """Strip hashtags and author notes from a Year chapter body.

    The heading, including the opening hashtags and any note above Year, is
    already removed by body_offset. What remains to remove is a leading note
    of the same kind, a trailing A/N, a Patreon plug, a short scheduling note,
    trailing t.co links that point at a status or a Patreon post, a hashtag-only
    line, and a leftover trailing rule that only separated that note. A scene
    break that still has prose after it stays. The chapter prose stays intact.
    """
    urls = urls or []
    text = normalize_letter_breaks(text or '').strip('\n')
    if not text:
        return ''
    lines = text.split('\n')
    while lines:
        start, end = _paragraph_bounds(lines, at_end=False)
        if start >= len(lines):
            lines = []
            break
        para = '\n'.join(lines[start:end])
        if not _is_author_note(para, allow_rule=False):
            if start:
                del lines[:start]
            break
        del lines[:end]
    while lines:
        start, end = _paragraph_bounds(lines, at_end=True)
        if start >= end:
            break
        para = '\n'.join(lines[start:end])
        trimmed = _strip_trailing_note_links(para, urls)
        if trimmed != para.rstrip():
            if not trimmed.strip() or _is_author_note(trimmed, allow_rule=True):
                del lines[start:end]
                continue
            lines[start:end] = trimmed.split('\n')
            continue
        if _is_author_note(para, allow_rule=True):
            del lines[start:end]
            continue
        break
    return '\n'.join(lines).strip('\n')


def letter_plain(ch, side):
    chunks = []
    media = []
    ids = [str(x) for x in (ch.get('post_ids') or [])]
    if not ids:
        sys.exit('letter part %s has no post id' % ch.get('part'))
    for i, pid in enumerate(ids):
        rec = lookup_letter(side, pid)
        if rec is None:
            sys.exit('no extracted letter for %s (part %s)' % (pid, ch.get('part')))
        if i == 0:
            chunks.append(letter_body(rec.get('text'), rec.get('body_offset') or 0))
        else:
            extra = normalize_letter_breaks(rec.get('text')).strip('\n')
            if extra:
                chunks.append(extra)
        media.extend(rec.get('media') or [])
    return '\n\n'.join(chunks), media


def sort_key(entry):
    raw = entry.get('part', entry.get('chapter'))
    if raw is None:
        return (10 ** 9,)
    return tuple(int(x) for x in str(raw).split('.'))


def label_of(entry):
    raw = entry.get('part', entry.get('chapter'))
    if isinstance(raw, float) and raw == int(raw):
        return str(int(raw))
    return str(raw)


def known_post_ids(series):
    ids = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    ids |= set(series.get('excluded', {}))
    ids |= set(series.get('skipped', {}))
    return ids


def remember_skipped(series, seen, pid, why):
    if pid in seen:
        return
    series.setdefault('skipped', {})[pid] = why
    seen.add(pid)


def looks_like_short(p, known_ids):
    """A Malfoid short is an original post (not a reply, not a quote) that
    mentions Malfoid and has an image. A long reply to a known short is kept
    as a possible thread continuation. It is not marked needs_review."""
    refs = ref_map(p)
    if 'retweeted' in refs:
        return False, 'repost'
    if 'quoted' in refs:
        return False, "quote post (commentary on someone else's work)"
    if 'replied_to' in refs:
        if refs['replied_to'] in known_ids and len(clean(full_text(p))) > 200:
            return True, 'possible thread continuation of %s (consider --attach)' % refs['replied_to']
        return False, 'reply'
    if 'malfoid' not in full_text(p).lower():
        return False, 'no Malfoid mention'
    if not (p.get('attachments') or {}).get('media_keys'):
        return False, 'no image'
    return True, ''


def looks_like_chapter(p, known_ids):
    """A Love at Second Sight chapter is an original post whose X Article is titled
    'Love at Second Sight Chapter N'."""
    refs = ref_map(p)
    if 'retweeted' in refs:
        return False, 'repost', None
    if 'quoted' in refs:
        return False, 'quote post (not a chapter post)', None
    if 'replied_to' in refs:
        if refs['replied_to'] in known_ids and len(clean(full_text(p))) > 200:
            return True, 'possible thread continuation of %s (consider --attach)' % refs['replied_to'], None
        return False, 'reply', None
    n = chapter_number(p)
    if n is not None:
        return True, '', n
    title = article_title(p)
    if title:
        return False, 'other article: ' + title[:80], None
    return False, 'not a Love at Second Sight chapter article', None


def norm_title(title):
    """Full-title key. A shorter title is not a match."""
    t = title or ''
    t = t.replace('\u201c', '"').replace('\u201d', '"').replace('\u2018', "'").replace('\u2019', "'")
    return re.sub(r'\s+', ' ', t).strip().casefold()


def fic_first_line(p):
    raw = clean(full_text(p)).split('\n')[0].strip()
    return raw[:FIC_TITLE_LIMIT]


def attached_article(p):
    """True when the post itself is an X Article, not merely a link in prose."""
    art = p.get('article')
    if isinstance(art, dict) and any(art.get(k) for k in ('rest_id', 'id', 'title')):
        return True
    if isinstance(art, str) and art.strip().isdigit():
        return True
    at = p.get('article_title')
    if isinstance(at, dict) and at.get('title'):
        return True
    if isinstance(at, str) and at.strip():
        return True
    return False


def fic_article_id(p):
    """Article id for a fic ingest. A long story that only mentions an article URL stays a story."""
    if attached_article(p):
        aid = article_id_of(p)
        if aid:
            return aid
        art = p.get('article')
        if isinstance(art, str) and art.strip().isdigit():
            return art.strip()
        return None
    if is_long_form(p):
        return None
    return article_id_of(p)


def story_plain(p):
    note = (p.get('note_tweet') or p.get('note_post') or {}).get('text') or ''
    raw = note or p.get('text') or ''
    body = re.sub(r'https?://\S+', ' ', raw)
    body = re.sub(r'\s+', ' ', body).strip()
    return body


def is_long_form(p):
    return len(story_plain(p)) > LONG_FORM_MIN


def status_link_count(p):
    found = set(STATUS_URL_RE.findall(full_text(p) or ''))
    for u in ((p.get('entities') or {}).get('urls') or []):
        for key in ('expanded_url', 'unwound_url', 'url'):
            found.update(STATUS_URL_RE.findall(u.get(key) or ''))
    return len(found)


def is_list_post(p):
    if attached_article(p):
        return False
    if status_link_count(p) >= LIST_LINK_MIN:
        return True
    return len(re.findall(r'https://t\.co/\w+', full_text(p) or '')) >= LIST_TCO_MIN


def non_fic_titles(series):
    return {norm_title(t) for t in (series.get('non_fic_article_titles') or []) if norm_title(t)}


def fic_article_block(series, aid, title):
    """Why this article must not become a chapter, or None when it should.

    The title has to equal a known meta title. A shorter title is kept.
    """
    if title and norm_title(title) in non_fic_titles(series):
        return 'meta or non-fic article: ' + title[:80]
    if not aid:
        return None
    for ch in series.get('chapters') or []:
        if str(ch.get('article_id') or '') == str(aid):
            return 'article already on the list'
    for bucket in ('excluded', 'skipped'):
        why = (series.get(bucket) or {}).get(str(aid))
        if why:
            return why
    return None


def classify_fic(p, series):
    """Return ('article'|'skip', reason or title).

    Articles win. This series lists X Articles only. A long-form post,
    including a long story that quotes another post, is skipped as not an
    X Article and is not embedded. Nothing is placed into an arc here; the
    caller puts the article in the arc for its story name, with no
    needs_review flag and no not-yet-placed arc. Story text is not returned,
    and article plain_text is never read.
    """
    refs = ref_map(p)
    if 'retweeted' in refs:
        return 'skip', 'repost'
    if is_list_post(p):
        return 'skip', 'list post'
    aid = fic_article_id(p)
    title = article_title(p).strip()
    if attached_article(p) or aid:
        blocked = fic_article_block(series, aid, title)
        if blocked:
            return 'skip', blocked
        return 'article', title or 'Untitled article'
    if 'quoted' in refs and not is_long_form(p):
        return 'skip', 'quote-only chronology label'
    if 'replied_to' in refs and not is_long_form(p):
        return 'skip', 'reply'
    if is_long_form(p):
        # Would have been an embed. Long-form posts, including a long story
        # that quotes another post, stay off this series.
        return 'skip', 'not an X Article'
    own = clean(full_text(p))
    if ANNOUNCEMENT_RE.search(own):
        return 'skip', 'announcement-only post'
    return 'skip', 'not a long-form story'


def series_by_author(d):
    return {s['author']['id']: s for s in d['series']}


def guess_series(d, p):
    """When a payload has no author id, match it by the same rules as ingest."""
    if chapter_number(p) is not None:
        for s in d['series']:
            if ingest_mode(s) == 'article':
                return s
    if letter_heading(p)[0]:
        for s in d['series']:
            if ingest_mode(s) == 'letter':
                return s
    if year_heading(p)[0] is not None:
        for s in d['series']:
            if ingest_mode(s) == 'year':
                return s
    ok, _why = looks_like_short(p, set())
    if ok:
        for s in d['series']:
            if ingest_mode(s) == 'short':
                return s
    return None


def cache_post(series, pid, p, extra):
    """Cache a short record. Embed series store a heading or a 140-character caption, never the post body."""
    rec = {'created_at': p.get('created_at')}
    mode = ingest_mode(series)
    if mode == 'letter':
        part, caption = letter_heading(p)
        if part:
            rec['part'] = part
        if caption:
            rec['caption'] = caption[:CAPTION_LIMIT]
    elif mode == 'short':
        caption = clean(full_text(p)).replace('\n', ' ')
        if caption:
            rec['caption'] = caption[:140]
    elif mode == 'story':
        # Display title or article id only. Never the announcement or the article body.
        redact_article_body(p)
        title = article_title(p).strip()
        display = sanctuarium_display_title(series, title) or title
        aid = fic_article_id(p) if attached_article(p) else None
        if display or aid:
            if display:
                rec['article_title'] = display[:CAPTION_LIMIT]
            if aid:
                rec['article_id'] = aid
            cover = (extra or {}).get('cover_url')
            if cover:
                rec['cover_url'] = cover
    elif mode == 'prefix':
        # Official title or article id only. Never the announcement or the article body.
        redact_article_body(p)
        title = article_title(p).strip()
        aid = fic_article_id(p) if attached_article(p) else None
        if title or aid:
            if title:
                rec['article_title'] = title[:CAPTION_LIMIT]
            if aid:
                rec['article_id'] = aid
            cover = (extra or {}).get('cover_url')
            if cover:
                rec['cover_url'] = cover
    elif mode == 'fic':
        # Title or article id only. Never the announcement, the story, or article plain_text.
        title = article_title(p).strip()
        aid = fic_article_id(p)
        if title or aid:
            if title:
                rec['article_title'] = title[:CAPTION_LIMIT]
            if aid:
                rec['article_id'] = aid
            cover = (extra or {}).get('cover_url')
            if cover:
                rec['cover_url'] = cover
        else:
            first = fic_first_line(p)
            if first:
                rec['title'] = first
    elif mode == 'year':
        # Heading caption only. The note body lives in the sidecar, never in the cache.
        redact_article_body(p)
        year, chapter, caption = year_heading(p)
        if year is not None:
            rec['year'] = year
            rec['chapter'] = chapter
            if caption:
                rec['caption'] = caption[:CAPTION_LIMIT]
    elif mode == 'comic':
        # Caption only. The panels live in the sidecar. The post body is not cached.
        caption = comic_caption(full_text(p))
        if caption:
            rec['caption'] = caption[:CAPTION_LIMIT]
        year, part = comic_year_part(caption)
        if year is not None:
            rec['year'] = year
            rec['part'] = part
            rec['title'] = comic_part_title(year, part, caption)
    else:
        rec['text'] = clean(full_text(p))
        rec['article_title'] = article_title(p) or None
        rec['article_id'] = article_id_of(p)
        rec.update(extra or {})
    series.setdefault('posts_cache', {})[pid] = rec


def ingest(d, files):
    assert_no_removed_series(d)
    grouped = {s['author']['id']: [] for s in d['series']}
    ignored = 0
    removed = 0
    for f in files:
        for obj in parse_resp(f):
            media = media_by_key(obj)
            skip_ids = removed_author_ids(obj)
            data = obj.get('data')
            if not isinstance(data, list):
                continue
            for p in data:
                if not p.get('id'):
                    continue
                redact_article_body(p)
                aid = p.get('author_id')
                aid_s = str(aid or '')
                if post_is_removed(p) or (aid_s and aid_s in skip_ids):
                    removed += 1
                    continue
                series = series_by_author(d).get(aid) if aid else guess_series(d, p)
                if series is None:
                    ignored += 1
                    continue
                if removed_series_reason(series):
                    removed += 1
                    continue
                grouped[series['author']['id']].append((p, media))
    for series in d['series']:
        rows = grouped.get(series['author']['id']) or []
        rows.sort(key=lambda row: int(latest_edit_id(row[0])))
        mode = ingest_mode(series)
        if mode == 'letter':
            ingest_letters(series, rows)
        elif mode == 'short':
            ingest_shorts(series, rows)
        elif mode == 'fic':
            ingest_fics(series, rows)
        elif mode == 'story':
            ingest_stories(series, rows)
        elif mode == 'prefix':
            ingest_prefix(series, rows)
        elif mode == 'year':
            ingest_years(series, rows)
        elif mode == 'comic':
            ingest_comics(series, rows)
        else:
            ingest_articles(series, rows)
    if removed:
        print("Ignored %d post(s) from removed authors. Karla's Malfoid Shorts is not ingested or recreated." % removed)
    if ignored:
        print('Ignored %d post(s) from other authors or with no series match.' % ignored)


def touch_newest(series, *ids):
    newest = int(series.get('newest_post_id') or 0)
    for i in ids:
        if i and str(i).isdigit():
            newest = max(newest, int(i))
    series['newest_post_id'] = str(newest)


def ingest_articles(series, rows):
    known = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        pid = str(p['id'])
        touch_newest(series, pid, latest_edit_id(p))
        if pid in seen:
            continue
        seen.add(pid)
        cache_post(series, pid, p, {})
        ok, why, n = looks_like_chapter(p, known)
        if ok and n is not None:
            t = clean(full_text(p))
            aid = article_id_of(p)
            cover = cover_url_of(p, media)
            entry = {
                'arc': default_arc(series, n), 'chapter': n, 'post_ids': [pid],
                'date': (p.get('created_at') or '')[:10],
                'title': 'Chapter %d' % n,
                'summary': t.replace('\n', ' ')[:140],
                'text': t, 'article_title': article_title(p)}
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
            if cover:
                entry['cover_url'] = cover
            insert_entry(series, entry)
            known.add(pid)
            added.append((pid, 'Chapter %d' % n, t[:90].replace('\n', ' ')))
        elif ok:
            t = clean(full_text(p))
            series['chapters'].append({
                'arc': 'new', 'post_ids': [pid],
                'date': (p.get('created_at') or '')[:10],
                'title': t.split('\n')[0][:60], 'summary': t.replace('\n', ' ')[:140],
                'text': t})
            added.append((pid, why, t[:90].replace('\n', ' ')))
        else:
            series.setdefault('skipped', {})[pid] = why
            skipped.append((pid, why, clean(full_text(p))[:90].replace('\n', ' ')))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def ingest_shorts(series, rows):
    """An original Malfoid post with an image lands in the new arc.

    The post body is not stored. @KarlaBoban97 never reaches this function:
    those posts are ignored, and her series is refused before ingest.
    """
    known = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, _media in rows:
        pid = str(p['id'])
        touch_newest(series, pid)
        if pid in seen:
            continue
        seen.add(pid)
        cache_post(series, pid, p, {})
        ok, why = looks_like_short(p, known)
        raw = clean(full_text(p))
        preview = raw.replace('\n', ' ')
        if ok:
            series['chapters'].append({
                'arc': 'new', 'post_ids': [pid],
                'date': (p.get('created_at') or '')[:10],
                'title': (raw.split('\n')[0][:60] if raw else 'Untitled'),
                'summary': preview[:140]})
            known.add(pid)
            added.append((pid, why or 'short', preview[:90]))
        else:
            series.setdefault('skipped', {})[pid] = why
            skipped.append((pid, why, preview[:90]))
    print('[%s] Added %d new short(s) to arc "new":' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def story_prefix(title):
    """Story name: the title text before the first colon, or the whole title."""
    title = re.sub(r'\s+', ' ', (title or '')).strip()
    if ':' in title:
        return title.split(':', 1)[0].strip()
    return title


def arc_matching_story(series, prefix):
    """Arc that already holds articles with this story name, ignoring arc "new"."""
    key = norm_title(prefix)
    if not key:
        return None
    found = None
    for ch in series.get('chapters') or []:
        arc = ch.get('arc')
        if not arc or arc == 'new':
            continue
        ch_title = ch.get('article_title') or ch.get('title') or ''
        if norm_title(story_prefix(ch_title)) == key:
            found = arc
    return found


def add_story_arc(series, name):
    """Append an arc titled with the story name. Reuse an id only when it already is that title."""
    name = re.sub(r'\s+', ' ', (name or '')).strip() or 'Untitled'
    base = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'story'
    arcs = series.setdefault('arcs', [])
    ids = {a.get('id') for a in arcs}
    if base in ids:
        for a in arcs:
            if a.get('id') == base and norm_title(a.get('title') or '') == norm_title(name) and base != 'new':
                return base
        n = 2
        arc_id = '%s-%d' % (base, n)
        while arc_id in ids or arc_id == 'new':
            n += 1
            arc_id = '%s-%d' % (base, n)
    else:
        arc_id = 'story' if base == 'new' else base
        if arc_id in ids:
            n = 2
            arc_id = '%s-%d' % (base, n)
            while arc_id in ids or arc_id == 'new':
                n += 1
                arc_id = '%s-%d' % (base, n)
    arcs.append({'id': arc_id, 'title': name})
    return arc_id


def insert_at_arc_end(series, entry, arc_id):
    """Insert entry after the last chapter of arc_id, or where that arc sits in arcs."""
    entry['arc'] = arc_id
    chapters = series.setdefault('chapters', [])
    last = None
    for i, ch in enumerate(chapters):
        if ch.get('arc') == arc_id:
            last = i
    if last is not None:
        chapters.insert(last + 1, entry)
        return
    order = [a.get('id') for a in series.get('arcs') or []]
    if arc_id in order:
        later = set(order[order.index(arc_id) + 1:])
        for i, ch in enumerate(chapters):
            if ch.get('arc') in later:
                chapters.insert(i, entry)
                return
    chapters.append(entry)


def place_fic_chapter(series, entry):
    """Place an Auron article by story name. Never uses the not-yet-placed arc.

    The story name is the title text before the first colon. The chapter goes
    at the end of the arc whose articles already share that name. Otherwise a
    new arc titled with the story name is created. needs_review is not set.
    """
    title = entry.get('article_title') or entry.get('title') or ''
    prefix = story_prefix(title)
    arc_id = arc_matching_story(series, prefix)
    if not arc_id:
        arc_id = add_story_arc(series, prefix or title or 'Untitled')
    entry.pop('needs_review', None)
    insert_at_arc_end(series, entry, arc_id)
    return arc_id


def redact_article_body(p):
    """Drop article body fields before any chapter or cache record is built."""
    if not isinstance(p, dict):
        return
    art = p.get('article')
    if isinstance(art, dict):
        art.pop('plain_text', None)
        art.pop('preview_text', None)
    p.pop('plain_text', None)
    p.pop('preview_text', None)


def chapter_token_number(token):
    token = (token or '').strip().lower()
    if token.isdigit():
        return int(token)
    return CHAPTER_WORDS.get(token)


def sanctuarium_chapter_number(title):
    """Chapter number for a Sanctuarium title, including the Book One form.

    "Sanctuarium, Chapter 14" and "Santuarium, Chapter 9" use a digit.
    "Malfoid, Book One (Sanctuarium): Chapter Fifteen: Lord Malfoy" uses a
    word. Both belong to the one Sanctuarium arc.
    """
    title = (title or '').strip()
    m = SANCTUARIUM_CHAPTER_RE.search(title)
    if m:
        return int(m.group(1))
    m = BOOK_ONE_CHAPTER_RE.search(title)
    if m:
        return chapter_token_number(m.group(1))
    return None


def sanctuarium_title_subtitle(official):
    """Subtitle already published on the article, without a trailing date."""
    found = re.search(
        r'(?:sanctuarium|santuarium),\s*chapter\s+\d+\s*:\s*(.+)$',
        official or '', re.I)
    if found:
        return INDEX_DATE_RE.sub('', found.group(1)).strip()
    book = BOOK_ONE_CHAPTER_RE.search((official or '').strip())
    if book and book.group(2):
        return INDEX_DATE_RE.sub('', book.group(2)).strip()
    return ''


def index_subtitle(series, n):
    """Subtitle from the series map, without a trailing '(Mon D)' date."""
    subs = series.get('index_subtitles') or {}
    raw = subs.get(str(n))
    if raw is None:
        raw = subs.get(n)
    if not raw:
        return ''
    text = str(raw).strip()
    text = INDEX_DATE_RE.sub('', text).strip()
    text = re.sub(r'^chapter\s+\d+\s*:\s*', '', text, flags=re.I).strip()
    return text


def sanctuarium_display_title(series, official):
    """Correct Santuarium → Sanctuarium and append the index subtitle.

    Returns None when the title is not a Sanctuarium chapter.
    """
    n = sanctuarium_chapter_number(official)
    if n is None:
        return None
    base = 'Sanctuarium, Chapter %d' % n
    sub = index_subtitle(series, n)
    if not sub:
        # Keep a subtitle already published on the article, and still fix Santuarium.
        sub = sanctuarium_title_subtitle(official)
    if sub:
        return '%s: %s' % (base, sub)
    return base


def story_section_name(title):
    """Section for one CatholicComedy story article.

    Sanctuarium and Santuarium chapters share one arc. A colon in
    "Sanctuarium, Chapter N: subtitle" does not split that arc, and this
    series does not use the Aurondarklord colon-prefix rule. Another
    "Name, Chapter N" title shares the section Name. Any other title is
    its own section.
    """
    title = re.sub(r'\s+', ' ', (title or '')).strip()
    if sanctuarium_chapter_number(title) is not None:
        return SANCTUARIUM_ARC_TITLE
    m = STORY_CHAPTER_RE.match(title)
    if m and m.group(1).strip():
        name = m.group(1).strip()
        if norm_title(name) in ('sanctuarium', 'santuarium'):
            return SANCTUARIUM_ARC_TITLE
        return name
    return title or 'Untitled'


def arc_by_title(series, name):
    key = norm_title(name)
    if not key:
        return None
    for a in series.get('arcs') or []:
        if a.get('id') == 'new':
            continue
        if norm_title(a.get('title') or '') == key:
            return a.get('id')
    return None


def insert_sanctuarium_chapter(series, entry, arc_id):
    """Insert in chapter-number order inside the Sanctuarium arc."""
    entry['arc'] = arc_id
    n = entry.get('chapter')
    if n is None:
        n = sanctuarium_chapter_number(entry.get('article_title') or entry.get('title'))
    chapters = series.setdefault('chapters', [])
    if n is None:
        insert_at_arc_end(series, entry, arc_id)
        return
    for i, ch in enumerate(chapters):
        if ch.get('arc') != arc_id:
            continue
        other = ch.get('chapter')
        if other is None:
            other = sanctuarium_chapter_number(ch.get('article_title') or ch.get('title'))
        if other is not None and int(other) > int(n):
            chapters.insert(i, entry)
            return
    insert_at_arc_end(series, entry, arc_id)


def place_story_chapter(series, entry, official_title=None):
    """Place a CatholicComedy article in its story section. Never a holding arc.

    Sanctuarium grouping uses the chapter regex, not the text before a colon.
    needs_review is not set.
    """
    official = official_title or entry.get('article_title') or entry.get('title') or ''
    display = sanctuarium_display_title(series, official)
    if display:
        entry['title'] = display
        entry['article_title'] = display
        n = sanctuarium_chapter_number(official)
        if n is not None:
            entry['chapter'] = n
    name = story_section_name(official)
    arc_id = arc_by_title(series, name)
    if not arc_id or arc_id == 'new':
        arc_id = add_story_arc(series, name)
    entry.pop('needs_review', None)
    if sanctuarium_chapter_number(official) is not None or entry.get('chapter'):
        # A non-Sanctuarium ", Chapter N" title also has no sanctuarium number.
        # Only the Sanctuarium arc is ordered by chapter number.
        if norm_title(name) == norm_title(SANCTUARIUM_ARC_TITLE):
            insert_sanctuarium_chapter(series, entry, arc_id)
        else:
            insert_at_arc_end(series, entry, arc_id)
    else:
        insert_at_arc_end(series, entry, arc_id)
    if entry.get('arc') == 'new':
        sys.exit('refusing to place a story article in the holding arc')
    return arc_id


def classify_story(p, series):
    """Story X Articles only. Comics, threads, videos, and the index are skipped.

    Article plain_text is not read. A title equal to non_fic_article_titles
    (the Mega-Thread index) is not a chapter.
    """
    refs = ref_map(p)
    if 'retweeted' in refs:
        return 'skip', 'repost'
    title = article_title(p).strip()
    if attached_article(p):
        aid = fic_article_id(p)
        blocked = fic_article_block(series, aid, title)
        if blocked:
            return 'skip', blocked
        return 'article', title or 'Untitled article'
    return 'skip', 'not an X Article'


def ingest_fics(series, rows):
    """Aurondarklord: X Articles only. New articles join their story arc.

    An X Article that is not a known meta/non-fic title becomes an article card.
    The story name is the title text before the first colon. The card is placed
    at the end of the arc that already has that story, or in a new arc named for
    the story. It is not marked needs_review and it is not put in a not-yet-placed
    arc. A long-form post, including a long story that quotes another post, is
    skipped as not an X Article and is not embedded. The announcement text and
    the story body are not stored. Cover URLs come only from cover media, the
    same way as Love at Second Sight. Retweets, list posts, quote-only labels,
    short replies, announcement posts, index replies, and master lists are
    skipped. --move still relocates an article inside the chronology.
    """
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            replaced = False
            for ch in series['chapters']:
                if not (set(ch.get('post_ids') or []) & set(edits)):
                    continue
                old = str(ch['post_ids'][0])
                if latest not in seen and old.isdigit() and int(latest) > int(old):
                    ch['post_ids'][0] = latest
                    series.setdefault('skipped', {})[old] = 'earlier edit'
                    seen.add(latest)
                    added.append((latest, 'latest edit', ch.get('title') or ''))
                    replaced = True
                break
            for eid in edits:
                if replaced and eid == latest:
                    continue
                if eid in seen:
                    still_listed = any(eid in (c.get('post_ids') or []) for c in series['chapters'])
                    if not still_listed and eid not in series.get('excluded', {}):
                        series.setdefault('skipped', {})[eid] = 'earlier edit'
                    continue
                remember_skipped(series, seen, eid, 'earlier edit')
            continue
        for eid in edits:
            if eid != latest and eid not in seen:
                remember_skipped(series, seen, eid, 'earlier edit')
        seen.add(latest)
        cover = cover_url_of(p, media)
        cache_post(series, latest, p, {'cover_url': cover} if cover else {})
        kind, info = classify_fic(p, series)
        label = fic_first_line(p)
        if kind == 'article':
            aid = fic_article_id(p)
            entry = {
                'kind': 'article', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': info,
                'article_title': info}
            if not entry['date']:
                entry.pop('date')
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
                if aid not in seen:
                    seen.add(aid)
            if cover:
                entry['cover_url'] = cover
            arc_id = place_fic_chapter(series, entry)
            added.append((latest, arc_id, info[:60]))
        elif kind == 'embed':
            # This series is article cards only. A non-article is not listed.
            why = 'not an X Article'
            series.setdefault('skipped', {})[latest] = why
            skipped.append((latest, why, label))
        else:
            why = info or 'not a chapter'
            series.setdefault('skipped', {})[latest] = why
            aid = fic_article_id(p)
            if aid and aid not in seen and aid != latest:
                series.setdefault('skipped', {})[aid] = why
                seen.add(aid)
            skipped.append((latest, why, label))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def prefix_story_name(title):
    """Story name for a BoringBattlecry article.

    The prefix is the title before a part or epilogue marker. "Part N of
    Story" uses the quoted or trailing name. "An Ordinary Sunday" is the
    An Average Sunday story. A sequel whose title does not share that
    prefix stays a different story.
    """
    title = re.sub(r'\s+', ' ', (title or '')).strip()
    title = title.replace('\u2014', ' -- ').replace('\u2013', ' -- ')
    title = re.sub(r'\s+', ' ', title).strip()
    name = title
    of_part = PREFIX_PART_OF_RE.match(title)
    comma_part = PREFIX_COMMA_PART_RE.match(title)
    if of_part:
        name = of_part.group(1).strip().strip('"\u201c\u201d').strip()
    elif comma_part and comma_part.group(1).strip():
        name = comma_part.group(1).strip()
    elif ' -- ' in title:
        name = title.split(' -- ', 1)[0].strip() or title
    else:
        dash_part = PREFIX_DASH_PART_RE.match(title)
        if dash_part and dash_part.group(1).strip():
            name = dash_part.group(1).strip()
    mapped = PREFIX_STORY_ALIASES.get(norm_title(name))
    return mapped or name or 'Untitled'


def arc_matching_prefix(series, name):
    """Arc whose articles already use this story prefix. Arc "new" is ignored."""
    key = norm_title(name)
    if not key:
        return None
    found = None
    for ch in series.get('chapters') or []:
        arc = ch.get('arc')
        if not arc or arc == 'new':
            continue
        ch_title = ch.get('article_title') or ch.get('title') or ''
        if norm_title(prefix_story_name(ch_title)) == key:
            found = arc
    return found


def place_prefix_chapter(series, entry):
    """Place a BoringBattlecry article by story prefix. Never a holding arc.

    The card goes at the end of the arc whose articles share that prefix.
    Otherwise a new arc titled with the story name is created. needs_review
    is not set. The official title is left as the display title.
    """
    title = entry.get('article_title') or entry.get('title') or ''
    name = prefix_story_name(title)
    arc_id = arc_matching_prefix(series, name)
    if not arc_id:
        arc_id = arc_by_title(series, name)
    if not arc_id or arc_id == 'new':
        arc_id = add_story_arc(series, name)
    entry.pop('needs_review', None)
    insert_at_arc_end(series, entry, arc_id)
    if entry.get('arc') == 'new':
        sys.exit('refusing to place a story article in the holding arc')
    return arc_id


def prefix_row_key(row):
    p = row[0]
    created = p.get('created_at') or ''
    pid = latest_edit_id(p)
    return (created, int(pid) if str(pid).isdigit() else 0)


def ingest_prefix(series, rows):
    """BoringBattlecry: story X Articles only, placed by story prefix.

    Sections follow the first chapter's date. A later part is inserted at
    the end of the arc whose articles share its prefix, so "Part 1.5 of
    Properly" stays under Properly and "An Ordinary Sunday - Epilogue"
    stays under An Average Sunday. A title that shares no prefix starts a
    section named for that story. Sequels with a new title stay separate.
    Nothing is marked needs_review or put in a holding arc. Non-articles
    are skipped. The announcement and article plain_text / preview_text
    are not stored. The display title is the official article title.
    """
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in sorted(rows, key=prefix_row_key):
        redact_article_body(p)
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for eid in edits:
                if eid in seen:
                    continue
                remember_skipped(series, seen, eid, 'earlier edit')
            continue
        for eid in edits:
            if eid != latest and eid not in seen:
                remember_skipped(series, seen, eid, 'earlier edit')
        seen.add(latest)
        cover = cover_url_of(p, media)
        kind, info = classify_story(p, series)
        if kind == 'article':
            aid = fic_article_id(p)
            official = info
            entry = {
                'kind': 'article', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': official,
                'article_title': official}
            if not entry['date']:
                entry.pop('date')
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
                if aid not in seen:
                    seen.add(aid)
            if cover:
                entry['cover_url'] = cover
            arc_id = place_prefix_chapter(series, entry)
            cache_post(series, latest, p, {'cover_url': cover} if cover else {})
            added.append((latest, arc_id, entry.get('title') or official))
        else:
            why = info or 'not an X Article'
            series.setdefault('skipped', {})[latest] = why
            aid = fic_article_id(p) if attached_article(p) else None
            if aid and aid not in seen and aid != latest:
                series.setdefault('skipped', {})[aid] = why
                seen.add(aid)
            skipped.append((latest, why))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % (s[0], s[1]))
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def story_row_key(row):
    p = row[0]
    created = p.get('created_at') or ''
    n = sanctuarium_chapter_number(article_title(p)) or 10 ** 9
    pid = latest_edit_id(p)
    return (created, n, int(pid) if str(pid).isdigit() else 0)


def ingest_stories(series, rows):
    """CatholicComedy: story X Articles only, each in its own story section.

    Sanctuarium and Santuarium chapters go in the Sanctuarium arc, in chapter
    order. The colon-prefix rule is not used for those titles. A display title
    prefers the index subtitle and corrects Santuarium to Sanctuarium. The
    index article, matched in full via non_fic_article_titles, is skipped.
    Another new story article joins the section for its story name, or starts
    that section. It is not marked needs_review and it is not put in a holding
    arc. Non-articles are skipped and are not embedded. Announcement text and
    article plain_text / preview_text are not stored.
    """
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in sorted(rows, key=story_row_key):
        redact_article_body(p)
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for eid in edits:
                if eid in seen:
                    continue
                remember_skipped(series, seen, eid, 'earlier edit')
            continue
        for eid in edits:
            if eid != latest and eid not in seen:
                remember_skipped(series, seen, eid, 'earlier edit')
        seen.add(latest)
        cover = cover_url_of(p, media)
        kind, info = classify_story(p, series)
        if kind == 'article':
            aid = fic_article_id(p)
            official = info
            entry = {
                'kind': 'article', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': official,
                'article_title': official}
            if not entry['date']:
                entry.pop('date')
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
                if aid not in seen:
                    seen.add(aid)
            if cover:
                entry['cover_url'] = cover
            arc_id = place_story_chapter(series, entry, official)
            cache_post(series, latest, p, {'cover_url': cover} if cover else {})
            added.append((latest, arc_id, entry.get('title') or official))
        else:
            why = info or 'not an X Article'
            series.setdefault('skipped', {})[latest] = why
            aid = fic_article_id(p) if attached_article(p) else None
            if aid and aid not in seen and aid != latest:
                series.setdefault('skipped', {})[aid] = why
                seen.add(aid)
            skipped.append((latest, why, ''))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % (s[0], s[1]))
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def ensure_year_arc(series, year):
    """Return the arc id for Year N, creating it in year order when it is new."""
    year = int(year)
    arc_id = 'year-%d' % year
    arcs = series.setdefault('arcs', [])
    for a in arcs:
        if a.get('id') == arc_id:
            return arc_id
    arc = {'id': arc_id, 'title': 'Year %d' % year, 'blurb': 'In chapter order.'}
    for i, a in enumerate(list(arcs)):
        n = year_number_from_arc(a.get('id'))
        if n is not None and n > year:
            arcs.insert(i, arc)
            return arc_id
    arcs.append(arc)
    return arc_id


def year_place_key(ch):
    y = year_number_from_arc(ch.get('arc'))
    if y is None:
        y = 10 ** 9
    return (y, sort_key(ch))


def find_year_chapter(series, year, chapter):
    arc = 'year-%d' % int(year)
    want = sort_key({'chapter': chapter})
    for ch in series.get('chapters') or []:
        if ch.get('arc') != arc:
            continue
        if sort_key(ch) == want:
            return ch
    return None


def insert_year_chapter(series, entry):
    """Place by year, then chapter number. created_at is not the order."""
    target = year_place_key(entry)
    for i, ch in enumerate(series['chapters']):
        if year_place_key(ch) > target:
            series['chapters'].insert(i, entry)
            return
    series['chapters'].append(entry)


def upsert_year_extract(series, side, p, media, year, chapter):
    """Store the latest edit's note. Superseded edits leave the sidecar."""
    if side is None or year is None:
        return
    latest = latest_edit_id(p)
    rec = build_year_record(series, p, media, year, chapter)
    previous = side.get(latest)
    for eid in edit_ids_of(p):
        if eid == latest:
            continue
        if previous is None and eid in side:
            previous = side.get(eid)
        side.pop(eid, None)
    side[latest] = carry_media_hashes(series, previous, rec)


def ingest_years(series, rows):
    """Ingest Year/Chapter #Malfoid posts of the latest edit.

    The quote of the previous chapter is not a reason to drop the post, and
    the quoted text is not attached. The chapter row stores the heading
    caption. An extracted series also stores the full note in the sidecar,
    including when the chapter is already known, so a later ingest refreshes
    the extract.
    """
    extracted = series.get('kind') == 'extracted'
    side = load_sidecar(series) if extracted else None
    side_before = json.dumps(side, sort_keys=True) if extracted else None
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        redact_article_body(p)
        pid = str(p['id'])
        latest = latest_edit_id(p)
        touch_newest(series, pid, latest)
        refs = ref_map(p)
        year = chapter = caption = None
        if 'retweeted' not in refs:
            year, chapter, caption = year_heading(p)
        if latest in seen:
            if extracted and year is not None and pid == latest:
                upsert_year_extract(series, side, p, media, year, chapter)
            if pid not in seen:
                why = ('earlier edit of year %s chapter %s' % (year, chapter)
                       if year is not None else 'earlier edit')
                remember_skipped(series, seen, pid, why)
                skipped.append((pid, why))
            for eid in edit_ids_of(p):
                if eid != latest and eid not in seen:
                    why = ('earlier edit of year %s chapter %s' % (year, chapter)
                           if year is not None else 'earlier edit')
                    remember_skipped(series, seen, eid, why)
            continue
        for eid in edit_ids_of(p):
            if eid != latest and eid not in seen:
                why = ('earlier edit of year %s chapter %s' % (year, chapter)
                       if year is not None else 'earlier edit')
                remember_skipped(series, seen, eid, why)
        seen.add(latest)
        cache_post(series, latest, p, {})
        if year is None:
            why = year_skip_reason(p)
            series.setdefault('skipped', {})[latest] = why
            skipped.append((latest, why))
            continue
        existing = find_year_chapter(series, year, chapter)
        date = (p.get('created_at') or '')[:10]
        if existing:
            old = str(existing['post_ids'][0])
            if int(latest) > int(old):
                existing['post_ids'] = [latest]
                existing['title'] = caption
                if date:
                    existing['date'] = date
                    existing['summary'] = posted_summary(date, None)
                series.setdefault('skipped', {})[old] = (
                    'superseded edit of year %s chapter %s' % (year, chapter))
                seen.add(old)
                if extracted:
                    upsert_year_extract(series, side, p, media, year, chapter)
                    existing['summary'] = posted_summary(date, (side.get(latest) or {}).get('media'))
                added.append((latest, caption, 'latest edit, replaces %s' % old))
            else:
                why = 'earlier edit of year %s chapter %s' % (year, chapter)
                series.setdefault('skipped', {})[latest] = why
                skipped.append((latest, why))
            continue
        entry = {
            'arc': ensure_year_arc(series, year),
            'chapter': chapter,
            'post_ids': [latest],
            'date': date,
            'title': caption,
            'summary': posted_summary(date, None),
        }
        if extracted:
            upsert_year_extract(series, side, p, media, year, chapter)
            entry['summary'] = posted_summary(date, (side.get(latest) or {}).get('media'))
        insert_year_chapter(series, entry)
        added.append((latest, caption, ''))
    if extracted and json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def find_part(series, part):
    want = tuple(int(x) for x in str(part).split('.'))
    for ch in series['chapters']:
        raw = ch.get('part', ch.get('chapter'))
        if raw is None:
            continue
        if tuple(int(x) for x in str(raw).split('.')) == want:
            return ch
    return None


def ingest_letters(series, rows):
    extracted = series.get('kind') == 'extracted'
    side = load_sidecar(series) if extracted else None
    side_before = json.dumps(side, sort_keys=True) if extracted else None
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        touch_newest(series, pid, latest)
        part, caption = letter_heading(p)
        if latest in seen:
            if pid not in seen:
                why = 'earlier edit of part %s' % part if part else 'earlier edit'
                remember_skipped(series, seen, pid, why)
                skipped.append((pid, why, caption or ''))
            for eid in edit_ids_of(p):
                if eid != latest and eid not in seen:
                    why = 'earlier edit of part %s' % part if part else 'earlier edit'
                    remember_skipped(series, seen, eid, why)
            continue
        for eid in edit_ids_of(p):
            if eid != latest and eid not in seen:
                why = 'earlier edit of part %s' % part if part else 'earlier edit'
                remember_skipped(series, seen, eid, why)
        seen.add(latest)
        cache_post(series, latest, p, {})
        if not part:
            refs = ref_map(p)
            if extracted and refs.get('replied_to') in part_post_ids(series, side):
                # A self-reply is not letter text unless someone attaches it.
                # Keep it in the sidecar so --attach can append it later.
                side[latest] = build_letter_record(series, p, media, part=None)
            if 'retweeted' in refs:
                why = 'repost'
            elif 'replied_to' in refs:
                why = 'reply'
            elif 'quoted' in refs:
                why = 'quote post (not a Letters part)'
            else:
                why = 'not a Letters to My Cousin part'
            series.setdefault('skipped', {})[latest] = why
            skipped.append((latest, why, ''))
            continue
        existing = find_part(series, part)
        date = (p.get('created_at') or '')[:10]
        if existing:
            old = existing['post_ids'][0]
            if int(latest) > int(old):
                existing['post_ids'][0] = latest
                if date:
                    existing['date'] = date
                series.setdefault('skipped', {})[old] = 'superseded edit of part %s' % part
                seen.add(old)
                if extracted:
                    rec = build_letter_record(series, p, media, part=part)
                    side[latest] = carry_media_hashes(series, side.get(old), rec)
                    if old != latest:
                        side.pop(old, None)
                added.append((latest, 'Part %s (latest edit, replaces %s)' % (part, old), caption))
            else:
                series.setdefault('skipped', {})[latest] = 'earlier edit of part %s' % part
                skipped.append((latest, 'earlier edit of part %s' % part, caption))
            continue
        entry = {
            'arc': default_arc(series, part),
            'part': part,
            'post_ids': [latest],
            'date': date,
            'title': 'Part %s' % part}
        if extracted:
            rec = build_letter_record(series, p, media, part=part)
            side[latest] = rec
            entry['summary'] = posted_summary(date, rec.get('media')) or (caption or '')[:140]
        else:
            entry['summary'] = (caption or '')[:140]
        insert_entry(series, entry)
        added.append((latest, 'Part %s' % part, caption))
    if extracted and json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new part(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def insert_entry(series, entry):
    n = sort_key(entry)
    if entry.get('part') is None and entry.get('chapter') is None:
        series['chapters'].append(entry)
        return
    for i, ch in enumerate(series['chapters']):
        if sort_key(ch) > n:
            series['chapters'].insert(i, entry)
            return
    series['chapters'].append(entry)


def find(d, pid):
    for series in d['series']:
        for i, ch in enumerate(series['chapters']):
            if pid in ch['post_ids']:
                return series, i
    sys.exit('post %s is not on the site' % pid)


def move(d, pid, after, arc=None):
    series, idx = find(d, pid)
    ch = series['chapters'].pop(idx)
    if arc:
        ch['arc'] = arc
    if after == 'START':
        arc = arc or ch['arc']
        i = next((i for i, x in enumerate(series['chapters']) if x['arc'] == arc), len(series['chapters']))
    else:
        other, j = find(d, after)
        if other is not series:
            sys.exit('cannot move a post from %s into %s' % (series['id'], other['id']))
        i = j + 1
        if not arc:
            ch['arc'] = series['chapters'][j]['arc']
    series['chapters'].insert(i, ch)


def esc(t):
    return html.escape(t or '', quote=True)


def anchor_id(series_id, label):
    safe = re.sub(r'[^a-z0-9]+', '-', str(label).lower()).strip('-')
    return '%s-c-%s' % (series_id, safe)


def chapter_anchor_label(series, ch, label):
    """Year chapters include the year so a later Year 5 Chapter 1 stays distinct.

    Comic pages do the same, and mark a part apart from a chapter so Year 4
    part 1 and a later chapter 1 do not share an anchor.
    """
    yn = year_number_from_arc(ch.get('arc'))
    if series.get('kind') == 'comic':
        if yn is None:
            return label
        kind = 'p' if ch.get('part') is not None else 'c'
        return '%s-%s-%s' % (yn, kind, label)
    if ingest_mode(series) != 'year':
        return label
    if yn is None:
        return label
    return '%s-%s' % (yn, label)


def arc_dom_id(series_id, arc_id):
    return '%s-%s' % (series_id, arc_id)


def site_root(site):
    pages = (site or {}).get('pages_url') or DEFAULT_PAGES
    if not pages.endswith('/'):
        pages += '/'
    return pages


def series_dir(series):
    sid = series['id']
    if not re.match(r'^[a-z0-9-]+$', sid):
        sys.exit('series id is not a safe page path: %s' % sid)
    return sid


def chapter_kind(series, ch):
    """Per-chapter kind for a mixed series. Older series keep one kind."""
    k = ch.get('kind')
    if k in ('article', 'embed'):
        return k
    if series.get('kind') == 'embed':
        return 'embed'
    return 'article'


def series_uses_embed(series):
    if series.get('kind') == 'embed':
        return True
    if series.get('kind') != 'mixed' and ingest_mode(series) not in ('fic', 'story', 'prefix'):
        return False
    return any(chapter_kind(series, ch) == 'embed' for ch in series.get('chapters') or [])


def count_label(series):
    n = len(series.get('chapters') or [])
    if ingest_mode(series) == 'fic':
        articles = sum(1 for ch in series.get('chapters') or [] if chapter_kind(series, ch) == 'article')
        posts = n - articles
        if posts:
            return '%d stories (%d articles, %d posts)' % (n, articles, posts)
        return '%d articles' % articles
    if ingest_mode(series) == 'story':
        return '%d chapters' % n
    if ingest_mode(series) == 'prefix':
        return '%d articles' % n
    if ingest_mode(series) == 'short':
        return '%d shorts' % n
    labels = [label_of(ch) for ch in series.get('chapters') or []]
    if ingest_mode(series) == 'letter':
        if len(labels) > 1:
            dotted = [x for x in labels if '.' in x]
            extra = (', including %s' % ', '.join(dotted)) if dotted else ''
            return '%d parts (%s–%s%s)' % (n, labels[0], labels[-1], extra)
        return '%d parts' % n
    if ingest_mode(series) == 'comic':
        years = []
        for arc in series.get('arcs') or []:
            yn = year_number_from_arc(arc.get('id'))
            if yn is None:
                continue
            if any(ch.get('arc') == arc.get('id') for ch in series.get('chapters') or []):
                years.append(yn)
        if years:
            return '%d pages (Years %d–%d)' % (n, years[0], years[-1])
        return '%d pages' % n
    return '%d chapters' % n


def story_positions(series):
    """1-based place in in-universe order, across arcs. Used for the shorts."""
    pos = {}
    n = 0
    for a in series_arcs(series):
        for ch in series['chapters']:
            if ch['arc'] == a['id']:
                n += 1
                pos[id(ch)] = n
    return pos


def entry_label(series, ch, pos):
    if ingest_mode(series) == 'story' and ch.get('chapter') is not None:
        return label_of(ch)
    if ingest_mode(series) in ('short', 'fic', 'story', 'prefix'):
        return str(pos[id(ch)])
    return label_of(ch)


def format_note(series):
    """Story description for cards, series pages, and link previews.

    Premise, characters, and tone only. The series blurb is that sentence.
    A series with no blurb gets a plain fallback, so a new series or a later
    update does not grow a note about format, ingest, or where the text was found.
    """
    text = (series.get('blurb') or '').strip()
    if text:
        return text
    return 'A Malfoid story.'


def series_arcs(series):
    arcs = list(series.get('arcs') or [])
    arc_ids = [a['id'] for a in arcs]
    if any(ch['arc'] == 'new' for ch in series['chapters']) and 'new' not in arc_ids:
        arcs.append({'id': 'new', 'title': 'Newest (not yet placed)',
                     'blurb': 'Recently posted entries that have not been placed yet.'})
    return arcs


def slug_piece(text):
    return re.sub(r'[^a-z0-9]+', '-', str(text).lower()).strip('-')


def entry_slug(series, ch, label):
    """Stable path under the series directory. Dots in 4.5 become hyphens."""
    piece = slug_piece(label)
    if not piece:
        sys.exit('entry has no page slug')
    mode = ingest_mode(series)
    if mode == 'comic':
        yn = year_number_from_arc(ch.get('arc'))
        if yn is None:
            return 'page-%s' % piece
        if ch.get('part') is not None:
            return 'year-%d/part-%s' % (yn, piece)
        if ch.get('chapter') is not None:
            return 'year-%d/chapter-%s' % (yn, piece)
        return 'year-%d' % yn
    if mode == 'year':
        yn = year_number_from_arc(ch.get('arc'))
        if yn is None:
            return 'chapter-%s' % piece
        return 'year-%d/chapter-%s' % (yn, piece)
    if mode == 'letter' or ch.get('part') is not None:
        return 'part-%s' % piece
    return 'entry-%s' % piece


def assert_entry_slug(slug):
    parts = (slug or '').split('/')
    if not parts or any(not re.match(r'^[a-z0-9-]+$', part) for part in parts):
        sys.exit('unsafe entry slug: %s' % slug)


def entry_depth(slug):
    assert_entry_slug(slug)
    return slug.count('/') + 1


def entry_neighbor_name(series, other):
    lab = label_of(other)
    if series.get('kind') == 'comic':
        return other.get('title') or lab
    if ingest_mode(series) == 'year':
        return 'Chapter %s' % lab
    return 'Part %s' % lab


def ordered_entries(series):
    """Chapters in story order, with the label and the entry-page slug."""
    pos = story_positions(series)
    ordered = []
    for arc in series_arcs(series):
        for ch in series['chapters']:
            if ch['arc'] != arc['id']:
                continue
            label = entry_label(series, ch, pos)
            ordered.append((ch, label, entry_slug(series, ch, label)))
    return ordered


def entry_redirect_script(series):
    """Send an old in-page chapter hash on the series page to that entry page.

    Arc hashes stay on the contents page. The map keys are the existing
    anchor ids, such as silver-and-mud-c-4-5 and flirt-c-4-32.
    """
    mapping = {}
    for ch, label, slug in ordered_entries(series):
        aid = anchor_id(series['id'], chapter_anchor_label(series, ch, label))
        mapping[aid] = slug + '/'
    if not mapping:
        return ''
    return (
        '<script>\n(function () {\n  var map = %s;\n'
        '  var h = (location.hash || "").replace(/^#/, "");\n'
        '  if (Object.prototype.hasOwnProperty.call(map, h)) location.replace(map[h]);\n'
        '}());\n</script>\n'
        % json.dumps(mapping, sort_keys=True, ensure_ascii=True))


def media_src(path, prefix):
    if not path or '://' in path or path.startswith('/'):
        return path or ''
    return (prefix or '') + path


def letter_media_html(item, prefix='', figure_class='letter-media'):
    alt = item.get('alt_text') or ''
    width = item.get('width')
    height = item.get('height')
    if item.get('type') == 'video':
        poster = (item.get('poster') or {}).get('file') or ''
        tag = '<video controls preload="none" playsinline'
        if poster:
            tag += ' poster="%s"' % esc(media_src(poster, prefix))
        if width:
            tag += ' width="%s"' % esc(str(width))
        if height:
            tag += ' height="%s"' % esc(str(height))
        tag += '><source src="%s" type="video/mp4"></video>' % esc(media_src(item.get('file') or '', prefix))
        return '<figure class="%s">%s</figure>' % (figure_class, tag)
    img = '<img src="%s" alt="%s"' % (esc(media_src(item.get('file') or '', prefix)), esc(alt))
    if width:
        img += ' width="%s"' % esc(str(width))
    if height:
        img += ' height="%s"' % esc(str(height))
    img += ' loading="lazy" decoding="async">'
    link = item.get('x_media_permalink')
    if link:
        inner = '<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(link), img)
    else:
        inner = img
    return '<figure class="%s">%s</figure>' % (figure_class, inner)


def comic_alt(series, ch, item):
    """Credit the panel to the author when X did not supply alt text."""
    alt = item.get('alt_text') or ''
    if alt:
        return alt
    name = (series.get('author') or {}).get('name') or series['author']['username']
    handle = series['author']['username']
    title = ch.get('title') or 'Comic'
    n = item.get('n') or ''
    return '%s, panel %s. Art by %s (@%s).' % (title, n, name, handle)


def comic_entry_lines(series, ch, slug, prev, nxt, side):
    """One comic page: the author's panels in order, then the original post."""
    ids = [str(x) for x in (ch.get('post_ids') or [])]
    if not ids:
        sys.exit('comic page %s has no post id' % ch.get('title'))
    media = []
    for pid in ids:
        rec = lookup_letter(side, pid)
        if rec is None:
            sys.exit('no comic panels for %s' % pid)
        if rec.get('text'):
            sys.exit('comic sidecar for %s stores a post body' % pid)
        media.extend(rec.get('media') or [])
    if not media:
        sys.exit('comic page %s has no panels' % ids[0])
    prefix = '../' * entry_depth(slug)
    lines = ['<div class="comic">']
    for item in media:
        shown = dict(item)
        shown['alt_text'] = comic_alt(series, ch, item)
        figure = 'comic-panel letter-media'
        width = item.get('width') or 0
        height = item.get('height') or 0
        if height and width and height > width:
            figure += ' portrait'
        lines.append(letter_media_html(shown, prefix, figure))
    lines.append('</div>')
    handle = series['author']['username']
    links = ['<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Original post on X</a>'
             % (esc(handle), esc(pid)) for pid in ids]
    if prev is not None:
        _ch, _label, prev_slug = prev
        links.append('<a href="%s">← %s</a>' % (
            esc(prefix + prev_slug + '/'), esc(entry_neighbor_name(series, _ch))))
    if nxt is not None:
        _ch, _label, nxt_slug = nxt
        links.append('<a href="%s">%s →</a>' % (
            esc(prefix + nxt_slug + '/'), esc(entry_neighbor_name(series, _ch))))
    links.append('<a href="%s">%s</a>' % (esc(prefix), esc(series['title'])))
    lines.append('<p class="orig">%s</p>' % ' · '.join(links))
    return '\n'.join(lines)


def extracted_entry_lines(series, ch, slug, prev, nxt, side):
    """One entry page: the extract, its pictures, the original post, and neighbors."""
    body, media = letter_plain(ch, side)
    if ingest_mode(series) == 'year':
        rec = lookup_letter(side, str(ch['post_ids'][0])) if ch.get('post_ids') else None
        body = clean_flirt_extract(body, (rec or {}).get('entities_urls') or [])
    prefix = '../' * entry_depth(slug)
    lines = ['<div class="letter">%s</div>' % esc(body)]
    for item in media:
        lines.append(letter_media_html(item, prefix))
    handle = series['author']['username']
    links = ['<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Original post on X</a>'
             % (esc(handle), esc(str(ch['post_ids'][0])))]
    if prev is not None:
        _ch, _label, prev_slug = prev
        links.append('<a href="%s">← %s</a>' % (
            esc(prefix + prev_slug + '/'), esc(entry_neighbor_name(series, _ch))))
    if nxt is not None:
        _ch, _label, nxt_slug = nxt
        links.append('<a href="%s">%s →</a>' % (
            esc(prefix + nxt_slug + '/'), esc(entry_neighbor_name(series, _ch))))
    links.append('<a href="%s">%s</a>' % (esc(prefix), esc(series['title'])))
    lines.append('<p class="orig">%s</p>' % ' · '.join(links))
    return '\n'.join(lines)


def reader_footer(series, prof, handle, takedown, depth):
    """depth 0 is the series page. An entry page is nested that many directories deeper."""
    all_href = '../' * (depth + 1)
    if series.get('permission_url'):
        return ('This is an unofficial fan reading list of %s by '
                '<a href="%s" target="_blank" rel="noopener">@%s</a>. '
                'The letters are <a href="%s" target="_blank" rel="noopener">shown with the author\'s permission</a>. '
                'The words and images belong to the author. Please read, like, and repost them on X. '
                '<a href="%s">All series</a>. %s'
                % (esc(series['title']), esc(prof), esc(handle),
                   esc(series['permission_url']), esc(all_href), takedown))
    return ('This is an unofficial fan reading list of %s by '
            '<a href="%s" target="_blank" rel="noopener">@%s</a>. '
            'The words and images belong to the author. Please read, like, and repost them on X. '
            '<a href="%s">All series</a>. %s'
            % (esc(series['title']), esc(prof), esc(handle), esc(all_href), takedown))


ENTRY_DIR_RE = re.compile(r'^(?:part|year|chapter|entry)-[a-z0-9-]+$')


def prune_entry_pages(series, slugs):
    """Remove generated entry directories that this build did not write.

    letters.json and media/ stay. Only part-, year-, chapter-, and entry-
    directories are eligible.
    """
    root = os.path.join(ROOT, series_dir(series))
    if not os.path.isdir(root):
        return
    wanted = set(slugs)
    parents = set()
    for slug in slugs:
        assert_entry_slug(slug)
        if '/' in slug:
            parents.add(slug.split('/')[0])
    for name in os.listdir(root):
        path = os.path.join(root, name)
        if not os.path.isdir(path) or name == 'media' or not ENTRY_DIR_RE.match(name):
            continue
        if name in parents:
            for child in os.listdir(path):
                rel = name + '/' + child
                cpath = os.path.join(path, child)
                if os.path.isdir(cpath) and ENTRY_DIR_RE.match(child) and rel not in wanted:
                    shutil.rmtree(cpath)
                    print('Removed %s/%s/' % (series_dir(series), rel))
            if not os.listdir(path):
                os.rmdir(path)
                print('Removed %s/%s/' % (series_dir(series), name))
            continue
        if name not in wanted:
            shutil.rmtree(path)
            print('Removed %s/%s/' % (series_dir(series), name))


def listing_html(series):
    """The chapter or part list for one series. Anchor ids stay stable."""
    handle = series['author']['username']
    sid = series['id']
    arcs = series_arcs(series)
    pos = story_positions(series)
    shorts = ingest_mode(series) == 'short'
    paged = series.get('kind') in ('extracted', 'comic')
    inner = []
    blocks = []
    shown = 0
    for a in arcs:
        items = [ch for ch in series['chapters'] if ch['arc'] == a['id']]
        if not items:
            continue
        shown += len(items)
        dom = arc_dom_id(sid, a['id'])
        block = ['<section class="arc" id="%s">' % esc(dom)]
        # The old Karla page used the bare arc id (#prologue, #summer, ...).
        if shorts:
            block.append('<span id="%s"></span>' % esc(a['id']))
        block.append('<h3 class="arc-title">%s</h3>' % esc(a['title']))
        if a.get('blurb'):
            block.append('<p class="sub">%s</p>' % esc(a['blurb']))
        first_label = entry_label(series, items[0], pos)
        last_label = entry_label(series, items[-1], pos)
        inner.append('<a class="btn" href="#%s">%s <span class="c">%s–%s</span></a>' % (
            esc(dom), esc(a['title']), esc(first_label), esc(last_label)))
        for ch in items:
            label = entry_label(series, ch, pos)
            aid = anchor_id(sid, chapter_anchor_label(series, ch, label))
            # #s1 … on the old Karla page, in this same in-universe order.
            if shorts:
                block.append('<span id="s%s"></span>' % esc(label))
            block.append('<article class="short" id="%s">' % esc(aid))
            if paged:
                slug = entry_slug(series, ch, label)
                block.append('<h4><a href="%s"><span class="n">%s</span> %s</a></h4>' % (
                    esc(slug + '/'), esc(label), esc(ch['title'])))
            else:
                block.append('<h4><span class="n">%s</span> %s</h4>' % (esc(label), esc(ch['title'])))
            if ch.get('summary'):
                block.append('<p class="sum">%s</p>' % esc(ch['summary']))
            if paged:
                pass
            elif chapter_kind(series, ch) == 'embed':
                for pid in ch['post_ids']:
                    block.append(embed_html(series, ch, pid))
                links = [
                    '<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Open on X</a>'
                    % (esc(handle), ch['post_ids'][0]),
                    '<a href="#%s">#%s</a>' % (esc(aid), esc(label)),
                    '<a href="#top">top</a>']
                if shorts:
                    links.insert(-1, '<a href="#s%s">#s%s</a>' % (esc(label), esc(label)))
                block.append('<p class="orig">%s</p>' % ' · '.join(links))
            else:
                read_id = progress_key(series, ch)
                block.append(article_card_html(ch, label, read_id))
                links = []
                article_url = ch.get('article_url') or (
                    ('https://x.com/i/article/%s' % ch['article_id']) if ch.get('article_id') else None)
                read_attr = (' data-read="%s"' % esc(read_id)) if article_url else ''
                if article_url:
                    links.append('<a href="%s" target="_blank" rel="noopener"%s>Open article on X</a>'
                                 % (esc(article_url), read_attr))
                links.append('<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Announcement post</a>'
                             % (esc(handle), ch['post_ids'][0]))
                links.append('<a href="#%s">#%s</a>' % (esc(aid), esc(label)))
                links.append('<a href="#top">top</a>')
                block.append('<p class="orig">%s</p>' % ' · '.join(links))
            block.append('</article>')
        block.append('</section>')
        blocks.append('\n'.join(block))
    nav = ''
    if len(inner) > 1:
        nav = '<nav class="jump" aria-label="%s">\n  %s\n  </nav>' % (esc(series['title']), '\n  '.join(inner))
    return nav, '\n'.join(blocks), shown


def write_html(path, text):
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def alias_redirect(series, old_id, root):
    """A tiny page at a previous path. It keeps the hash and rewrites the old id prefix."""
    if not re.match(r'^[a-z0-9-]+$', old_id):
        sys.exit('former path is not a safe page path: %s' % old_id)
    new_id = series_dir(series)
    target = '../%s/' % new_id
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<link rel="canonical" href="%s%s/">
<meta http-equiv="refresh" content="0; url=%s">
<script>
(function () {
  var h = location.hash || '';
  var oldId = %s;
  var newId = %s;
  if (h === '#' + oldId) h = '#' + newId;
  else if (h.indexOf('#' + oldId + '-') === 0) h = '#' + newId + '-' + h.substring(oldId.length + 2);
  location.replace('%s' + h);
}());
</script>
</head>
<body>
<p><a href="%s">%s</a></p>
</body>
</html>
''' % (esc(series['title']), esc(root), esc(new_id), esc(target),
       json.dumps(old_id), json.dumps(new_id), target, esc(target), esc(series['title']))


def alias_entry_redirect(series, old_id, slug, root):
    """A tiny page at a previous entry path. The hash is kept and the part moves with the series."""
    if not re.match(r'^[a-z0-9-]+$', old_id):
        sys.exit('former path is not a safe page path: %s' % old_id)
    assert_entry_slug(slug)
    new_id = series_dir(series)
    target = ('../' * (entry_depth(slug) + 1)) + '%s/%s/' % (new_id, slug)
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<link rel="canonical" href="%s%s/%s/">
<meta http-equiv="refresh" content="0; url=%s">
<script>
(function () {
  location.replace(%s + (location.hash || ''));
}());
</script>
</head>
<body>
<p><a href="%s">%s</a></p>
</body>
</html>
''' % (esc(series['title']), esc(root), esc(new_id), esc(slug), esc(target),
       json.dumps(target), esc(target), esc(series['title']))


def render_page(css, title, desc, canonical, image, image_alt, kicker, heading, intro, nav, body, footer, script, meta):
    return TEMPLATE.format(
        title=esc(title), desc=esc(desc), canonical=esc(canonical), image=esc(image),
        image_alt=esc(image_alt), css=css, kicker=kicker, heading=esc(heading),
        intro=intro, nav=nav, body=body, footer=footer, script=script, meta=meta)


def preview_alt(site_title, series_list):
    names = ['@' + s['author']['username'] for s in series_list if s.get('include_in_preview_alt', True)]
    if len(names) > 2:
        who = '%s, and %s' % (', '.join(names[:-1]), names[-1])
    elif len(names) == 2:
        who = '%s and %s' % (names[0], names[1])
    else:
        who = names[0] if names else ''
    return site_title + '. Stories by ' + who + '.'


def prune_removed_pages():
    """Delete generated Karla paths so Pages stops serving them."""
    for sid in sorted(REMOVED_SERIES_IDS):
        if not re.match(r'^[a-z0-9-]+$', sid):
            sys.exit('removed series id is not a safe page path: %s' % sid)
        path = os.path.join(ROOT, sid)
        if os.path.isdir(path):
            shutil.rmtree(path)
            print('Removed %s/' % sid)
        elif os.path.lexists(path):
            os.remove(path)
            print('Removed %s' % sid)


def load_og():
    """scripts/og.py, loaded by path so --build can draw a missing card."""
    name = 'malfoid_series_og'
    if name in sys.modules:
        return sys.modules[name]
    import importlib.util
    path = os.path.join(ROOT, 'scripts', 'og.py')
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def ensure_series_og(d, force=False):
    return load_og().ensure(d, force=force)


def series_preview(site, series):
    """Absolute lowercase og:image URL and the per-series alt."""
    og = load_og()
    url = (site_root(site) + og.rel_path(series)).lower()
    alt = og.alt_text(series, (site or {}).get('title') or 'Malfoid story reader')
    return url, alt


COOKIE_NAME = 'malfoid-read'
COOKIE_MAX_AGE = 63072000  # two years


def pages_path(site):
    """Cookie path for the Pages site, with a trailing slash."""
    root = site_root(site)
    rest = root.split('://', 1)[-1]
    slash = rest.find('/')
    path = '/' if slash < 0 else rest[slash:]
    if not path.endswith('/'):
        path += '/'
    if not path.startswith('/') or '//' in path or '\\' in path:
        sys.exit('unsafe cookie path: %s' % path)
    return path


def progress_where(series, ch):
    """How this chapter is read. page, anchor, and external use different cues."""
    if series.get('kind') in ('extracted', 'comic'):
        return 'page'
    if chapter_kind(series, ch) == 'embed':
        return 'anchor'
    return 'external'


def progress_key(series, ch):
    """Stable within the series. Inserting a chapter does not renumber older ones."""
    if ch.get('article_id'):
        key = 'a' + str(ch['article_id'])
    else:
        mode = ingest_mode(series)
        year = year_number_from_arc(ch.get('arc'))
        if mode == 'comic':
            y = year if year is not None else 0
            if ch.get('chapter') is not None:
                key = 'y%dc%s' % (y, ch['chapter'])
            elif ch.get('part') is not None:
                key = 'y%dp%s' % (y, ch['part'])
            else:
                key = ''
        elif mode == 'year' and ch.get('chapter') is not None:
            y = year if year is not None else 0
            key = 'y%dc%s' % (y, ch['chapter'])
        elif ch.get('part') is not None:
            key = 'p' + str(ch['part'])
        elif ch.get('chapter') is not None:
            key = 'c' + str(ch['chapter'])
        else:
            pids = ch.get('post_ids') or []
            key = ('t' + str(pids[0])) if pids else ''
    if not re.match(r'^[A-Za-z0-9._~-]+$', key or ''):
        sys.exit('unsafe progress id %r on %s' % (key, series.get('id')))
    return key


def progress_item(series, ch, label, root_path):
    where = progress_where(series, ch)
    anchor = anchor_id(series['id'], chapter_anchor_label(series, ch, label))
    title = ch.get('title') or ('Chapter %s' % label)
    if where == 'page':
        slug = entry_slug(series, ch, label)
        url = root_path + series_dir(series) + '/' + slug + '/'
    elif where == 'anchor':
        url = root_path + series_dir(series) + '/#' + anchor
    else:
        url = ch.get('article_url') or ''
        if not url and ch.get('article_id'):
            url = 'https://x.com/i/article/%s' % ch['article_id']
        if not url:
            pid = (ch.get('post_ids') or [''])[0]
            handle = (series.get('author') or {}).get('username') or ''
            url = ('https://x.com/%s/status/%s' % (handle, pid)) if pid else ('#' + anchor)
    return {
        'id': progress_key(series, ch),
        'title': title,
        'url': url,
        'where': where,
        'anchor': anchor,
    }


def progress_chapters(series, root_path):
    """Story order. The same order the pages list, including a part such as 4.5."""
    pos = story_positions(series)
    items = []
    seen = set()
    for arc in series_arcs(series):
        for ch in series['chapters']:
            if ch['arc'] != arc['id']:
                continue
            item = progress_item(series, ch, entry_label(series, ch, pos), root_path)
            if item['id'] in seen:
                sys.exit('duplicate progress id %s in %s' % (item['id'], series.get('id')))
            seen.add(item['id'])
            items.append(item)
    return items


def progress_state(page, series_id, chapters, root_path, current=None):
    state = {
        'page': page,
        'cookie': COOKIE_NAME,
        'path': root_path,
        'maxAge': COOKIE_MAX_AGE,
        'series': series_id,
        'chapters': chapters,
    }
    if page == 'chapter':
        if not current:
            sys.exit('chapter page has no progress id')
        state['current'] = current
    return state


def progress_js_version():
    path = os.path.join(ROOT, 'assets', 'progress.js')
    if not os.path.isfile(path):
        sys.exit('missing assets/progress.js')
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()[:10]


def progress_tags(payload, depth):
    raw = json.dumps(payload, ensure_ascii=True, separators=(',', ':'))
    raw = raw.replace('<', '\\u003c')
    src = ('../' * depth) + 'assets/progress.js?v=' + progress_js_version()
    return (
        '<script type="application/json" id="malfoid-progress">%s</script>\n'
        '<script src="%s"></script>\n' % (raw, esc(src)))


def attach_progress(html, payload, depth):
    tags = progress_tags(payload, depth)
    if '</body>' not in html:
        sys.exit('page has no body for reading progress')
    return html.replace('</body>', tags + '</body>', 1)


def build(d):
    assert_no_removed_series(d)
    ensure_series_og(d, force=False)
    site = d.get('site') or {}
    root = site_root(site)
    root_path = pages_path(site)
    progress_blocks = []
    site_title = site.get('title', 'Malfoid story reader')
    image = root + 'assets/og-image.png'
    # The home page keeps assets/og-image.png and the frozen alt.
    # Each series page, and each extracted entry page, uses og/<id>.png.
    home_image_alt = preview_alt(site_title, d['series'])
    css_all = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    # Letter rules are appended after this marker. Other pages keep the CSS
    # that was already inlined, so a rebuild does not touch them.
    cut = css_all.find(LETTER_CSS_MARK)
    css_base = css_all if cut == -1 else css_all[:cut]
    updated = d.get('updated', '')
    takedown = ('If you wrote one of these and want this page changed or taken down, ask '
                '<a href="https://x.com/RGuillimanXIII" target="_blank" rel="noopener">@RGuillimanXIII</a> '
                'and it will be done.')
    cards = []
    article_total = 0
    embed_total = 0
    extracted_total = 0
    for series in d['series']:
        handle = series['author']['username']
        name = series['author'].get('name') or handle
        prof = 'https://x.com/' + handle
        href = series_dir(series) + '/'
        catalog = progress_chapters(series, root_path)
        progress_blocks.append({'id': series['id'], 'chapters': catalog})
        label = count_label(series)
        nav, listing, shown = listing_html(series)
        uses_embed = series_uses_embed(series)
        extracted = series.get('kind') == 'extracted'
        comic = series.get('kind') == 'comic'
        paged = extracted or comic
        blurb_count = format_note(series)
        if paged:
            if extracted:
                extracted_total += shown
            verify_vendored_media(series, load_sidecar(series))
        elif ingest_mode(series) in ('fic', 'story', 'prefix'):
            for ch in series['chapters']:
                if chapter_kind(series, ch) == 'embed':
                    embed_total += 1
                else:
                    article_total += 1
        elif uses_embed:
            embed_total += shown
        else:
            article_total += shown
        cards.append(
            '<li><h2><a href="%s">%s</a></h2>'
            '<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>'
            '<p class="sum">%s</p>'
            '<p class="read-continue" data-for="%s" hidden></p>'
            '<p class="orig"><a class="btn go" href="%s">Open the series</a></p></li>'
            % (esc(href), esc(series['title']), esc(prof), esc(name), esc(handle),
               esc(blurb_count), esc(series['id']), esc(href)))
        bits = []
        # The on-page line is the story blurb, the same sentence as the cards
        # and the link preview. page_credit is only a fallback.
        credit = (series.get('blurb') or '').strip() or series.get('page_credit')
        if credit:
            bits.append('<p class="credit">%s</p>' % esc(credit))
        if series.get('master_list_url'):
            bits.append('<p class="sub"><a href="%s" target="_blank" rel="noopener">Master chapter list on X</a></p>'
                        % esc(series['master_list_url']))
        page_desc = '%s by @%s. %s' % (series['title'], handle, blurb_count)
        page_footer = reader_footer(series, prof, handle, takedown, 0)
        series_image, series_alt = series_preview(site, series)
        # The contents page has no extract, so it keeps the CSS the article
        # pages already inline. Entry pages get the letter rules.
        page = render_page(
            css=css_base,
            title='%s by @%s' % (series['title'], handle), desc=page_desc,
            canonical=root + href, image=series_image, image_alt=series_alt,
            kicker='<a href="../">%s</a>' % esc(site_title), heading=series['title'],
            intro='<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>%s'
                  '<p class="read-continue" data-for="%s" hidden></p>%s'
                  % (esc(prof), esc(name), esc(handle), ''.join(bits), esc(series['id']), nav),
            nav='', body=listing, footer=page_footer,
            script=EMBED_SCRIPT if uses_embed else '',
            meta=('In in-universe order, not posting order. Last checked %s.'
                  if ingest_mode(series) in ('short', 'fic') else
                  'In story order. Last checked %s.') % esc(series.get('updated') or updated))
        # The series id stays on the header so the old in-page hash still lands on the title.
        page = page.replace('<header class="hero">', '<header class="hero" id="%s">' % esc(series['id']), 1)
        if paged:
            page = page.replace('</head>', entry_redirect_script(series) + '</head>', 1)
        page = attach_progress(page, progress_state('series', series['id'], catalog, root_path), 1)
        if paged and ('platform.twitter.com/widgets.js' in page or '<blockquote' in page or 'tw-pending' in page
                      or '<div class="letter">' in page or '<div class="comic">' in page):
            sys.exit('series page must not embed an X post or carry the page body')
        if ingest_mode(series) in ('story', 'prefix') and (
                'platform.twitter.com/widgets.js' in page or '<blockquote' in page or 'tw-pending' in page):
            sys.exit('story series page must not embed an X post')
        write_html(os.path.join(ROOT, series_dir(series), 'index.html'), page)
        print('Built %s/index.html: %s' % (series_dir(series), label))
        if paged:
            ordered = ordered_entries(series)
            side = load_sidecar(series)
            written = []
            for i, (ch, entry_label_text, slug) in enumerate(ordered):
                prev = ordered[i - 1] if i else None
                nxt = ordered[i + 1] if i + 1 < len(ordered) else None
                depth = entry_depth(slug)
                up = '../' * depth
                if comic:
                    entry_body = comic_entry_lines(series, ch, slug, prev, nxt, side)
                else:
                    entry_body = extracted_entry_lines(series, ch, slug, prev, nxt, side)
                entry_footer = reader_footer(series, prof, handle, takedown, depth)
                entry_title = '%s · %s by @%s' % (series['title'], ch['title'], handle)
                entry_desc = '%s. %s' % (entry_title, blurb_count)
                intro = ('<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>'
                         % (esc(prof), esc(name), esc(handle)))
                if ch.get('summary'):
                    intro += '<p class="sum">%s</p>' % esc(ch['summary'])
                # Every post id whose text or panels this page shows. A later
                # part, chapter, or comic page picked up by ingest goes through
                # here, so the embed is not a one-time edit of the HTML.
                credit = credit_embed_html(series, ch.get('post_ids') or [])
                entry = render_page(
                    css=css_all,
                    title=entry_title, desc=entry_desc,
                    canonical=root + href + slug + '/', image=series_image, image_alt=series_alt,
                    kicker='<a href="%s">%s</a>' % (esc(up), esc(series['title'])),
                    heading=ch['title'], intro=intro, nav='', body=entry_body,
                    footer=entry_footer, script=credit,
                    meta='Last checked %s.' % esc(series.get('updated') or updated))
                assert_credit_embed(
                    entry, series, ch.get('post_ids') or [],
                    '%s/%s' % (series_dir(series), slug))
                if comic:
                    if '<div class="letter">' in entry:
                        sys.exit('comic page must not copy a post body')
                    if '<div class="comic">' not in entry or 'Original post on X' not in entry:
                        sys.exit('comic page is missing its panels or the original post')
                elif '<div class="letter">' not in entry:
                    sys.exit('extracted entry page has no text')
                entry = attach_progress(
                    entry,
                    progress_state('chapter', series['id'], catalog, root_path, progress_key(series, ch)),
                    depth + 1)
                dest = os.path.join(ROOT, series_dir(series), slug, 'index.html')
                series_root = os.path.realpath(os.path.join(ROOT, series_dir(series)))
                if not os.path.realpath(os.path.dirname(dest)).startswith(series_root + os.sep):
                    sys.exit('unsafe entry path: %s' % slug)
                write_html(dest, entry)
                written.append(slug)
            prune_entry_pages(series, written)
            print('Built %d entry page(s) under %s/' % (len(written), series_dir(series)))
        current_dirs = set(series_dir(s) for s in d['series'])
        for old_id in series.get('former_paths') or []:
            if old_id in REMOVED_SERIES_IDS:
                sys.exit('refusing to rebuild removed path %s' % old_id)
            if old_id in current_dirs:
                sys.exit('former path collides with a series page: %s' % old_id)
            write_html(os.path.join(ROOT, old_id, 'index.html'), alias_redirect(series, old_id, root))
            print('Built %s/index.html redirect to %s/' % (old_id, series_dir(series)))
            if paged:
                old_root = os.path.realpath(os.path.join(ROOT, old_id))
                n_alias = 0
                for _ch, _label, slug in ordered_entries(series):
                    dest = os.path.join(ROOT, old_id, slug, 'index.html')
                    if not os.path.realpath(os.path.dirname(dest)).startswith(old_root + os.sep):
                        sys.exit('unsafe former entry path: %s/%s' % (old_id, slug))
                    write_html(dest, alias_entry_redirect(series, old_id, slug, root))
                    n_alias += 1
                print('Built %d entry redirect(s) under %s/' % (n_alias, old_id))
    home_desc = 'Unofficial Malfoid story reader.'
    home_footer = ('This is an unofficial fan reading list. '
                   'The words and images belong to their authors. Please read, like, and repost them on X. ' + takedown)
    section_names = {'stories': 'Stories', 'comics': 'Comics'}
    grouped = []
    buckets = {}
    for series, card in zip(d['series'], cards):
        key = series.get('section') or 'stories'
        if key not in buckets:
            grouped.append(key)
            buckets[key] = []
        buckets[key].append(card)
    home_sections = []
    for key in grouped:
        title = section_names.get(key) or key[:1].upper() + key[1:]
        home_sections.append(
            '<section class="home-group" id="%s">\n<h2 class="home-section">%s</h2>\n<ul class="series-index">\n%s\n</ul>\n</section>'
            % (esc(key), esc(title), '\n'.join(buckets[key])))
    home = render_page(
        css=css_base, title=site_title, desc=home_desc, canonical=root, image=image, image_alt=home_image_alt,
        kicker='Unofficial reader', heading=site_title, intro='',
        nav='', body='\n'.join(home_sections),
        footer=home_footer, script='',
        meta='Each series is in story order. Last checked %s.' % esc(updated))
    home = home.replace('</head>', home_hash_script(d['series']) + '\n</head>', 1)
    home = attach_progress(home, {
        'page': 'home',
        'cookie': COOKIE_NAME,
        'path': root_path,
        'maxAge': COOKIE_MAX_AGE,
        'series': progress_blocks,
    }, 0)
    write_html(INDEX, home)
    prune_removed_pages()
    version = hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:10]
    print('Built index.html: %d series, %d article chapters, %d embedded parts, %d extracted parts, v=%s' % (
        len(d['series']), article_total, embed_total, extracted_total, version))


def article_card_html(ch, label, read_id=None):
    aid = ch.get('article_id')
    article_url = ch.get('article_url') or (('https://x.com/i/article/%s' % aid) if aid else None)
    if not article_url:
        return '<p class="sum">No article id stored for this chapter yet.</p>'
    cover = ch.get('cover_url')
    atitle = ch.get('article_title') or ('Love at Second Sight Chapter %s' % label)
    read_attr = (' data-read="%s"' % esc(read_id)) if read_id else ''
    card = ['<a class="article-card" href="%s" target="_blank" rel="noopener"%s>' % (esc(article_url), read_attr)]
    if cover:
        card.append('<img src="%s" alt="" width="1672" height="669">' % esc(cover))
    card.append('<span class="atitle">%s</span>' % esc(atitle))
    card.append('<span class="read">Read the article on X</span></a>')
    return ''.join(card)


CREDIT_WIDGET_SCRIPT = (
    '<script async src="https://platform.twitter.com/widgets.js" charset="utf-8"></script>'
)
CREDIT_TWEET_RE = re.compile(
    r'<blockquote class="twitter-tweet" data-dnt="true">'
    r'<a href="https://twitter.com/([^"/]+)/status/(\d+)"></a></blockquote>')
CREDIT_BLOCK_RE = re.compile(
    r'<div class="x-credit" aria-hidden="true">\n(.*?)\n</div>\n' + re.escape(CREDIT_WIDGET_SCRIPT),
    re.S)


def credit_embed_html(series, post_ids):
    """Invisible official embeds for every post this page reproduces.

    One blockquote per id, in that order, and widgets.js once. The box is
    off-screen. It is not display:none, visibility:hidden, or loading=lazy,
    because widgets.js skips those. A contents page does not call this.
    """
    handle = (series.get('author') or {}).get('username') or ''
    if not re.match(r'^[A-Za-z0-9_]{1,15}$', handle):
        sys.exit('credit embed handle is not a username: %s' % handle)
    ids = []
    for pid in post_ids or []:
        pid = str(pid)
        if not pid.isdigit():
            sys.exit('credit embed post id is not numeric: %s' % pid)
        ids.append(pid)
    if not ids:
        sys.exit('credit embed has no post id')
    quotes = []
    for pid in ids:
        url = 'https://twitter.com/%s/status/%s' % (handle, pid)
        quotes.append(
            '<blockquote class="twitter-tweet" data-dnt="true"><a href="%s"></a></blockquote>'
            % esc(url))
    return (
        '<div class="x-credit" aria-hidden="true">\n%s\n</div>\n%s\n'
        % ('\n'.join(quotes), CREDIT_WIDGET_SCRIPT))


def assert_credit_embed(page, series, post_ids, where):
    """The page credits exactly these status ids, hidden, with widgets.js once."""
    handle = series['author']['username']
    want = [str(pid) for pid in (post_ids or [])]
    block = CREDIT_BLOCK_RE.search(page or '')
    if not block:
        sys.exit('%s is missing the hidden credit embed; run --build' % where)
    if page.count(CREDIT_WIDGET_SCRIPT) != 1 or page.count('platform.twitter.com/widgets.js') != 1:
        sys.exit('%s must load widgets.js once' % where)
    inner = block.group(1)
    if 'display:none' in inner or 'visibility:hidden' in inner or 'loading=' in inner or 'tw-pending' in inner:
        sys.exit('%s credit embed would be skipped by widgets.js' % where)
    found = CREDIT_TWEET_RE.findall(inner)
    got = [(h, pid) for h, pid in found]
    if [pid for _h, pid in got] != want or any(h != handle for h, _pid in got):
        sys.exit('%s credit embed is %s, expected %s from @%s' % (where, got, want, handle))
    if page.count('class="twitter-tweet"') != len(want):
        sys.exit('%s has the wrong number of tweet embeds' % where)
    rule = re.search(r'\.x-credit\{([^}]*)\}', page)
    if not rule:
        sys.exit('%s is missing the credit embed style' % where)
    css = rule.group(1).replace(' ', '')
    for bit in (
            'position:absolute', 'left:-10000px', 'top:0', 'width:550px', 'height:1px',
            'overflow:hidden', 'opacity:0', 'pointer-events:none'):
        if bit not in css:
            sys.exit('%s credit style is missing %s' % (where, bit))
    if 'display:none' in css or 'visibility:hidden' in css:
        sys.exit('%s credit style hides the widget' % where)


def embed_html(series, ch, pid=None):
    """Official post embed. The blockquote holds the title and a status link, not the post body."""
    handle = series['author']['username']
    name = series['author'].get('name') or handle
    pid = pid or ch['post_ids'][0]
    url = 'https://twitter.com/%s/status/%s' % (handle, pid)
    label = label_of(ch)
    fallback = ch.get('title') or ('Part %s' % label)
    when = ch.get('date') or ''
    return ('<div class="embed"><blockquote class="tw-pending" data-theme="dark" data-conversation="none">'
            '<p lang="en" dir="ltr">%s</p>&mdash; %s (@%s)<br><a href="%s">%s</a></blockquote></div>'
            % (esc(fallback), esc(name), esc(handle), esc(url), esc(when if when else 'View on X')))


TEMPLATE = u'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Malfoid story reader">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{image_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{image_alt}">
<meta name="twitter:widgets:theme" content="dark">
<style>
{css}
</style>
</head>
<body id="top">
<header class="hero">
  <p class="kicker">{kicker}</p>
  <h1>{heading}</h1>
  {intro}
  {nav}
  <p class="meta">{meta}</p>
</header>
<main>
{body}
</main>
<footer class="foot">
  {footer}
</footer>
{script}
</body>
</html>
'''

# On the home page, old in-page hashes move to the series page that still has those anchors.
# Runs from the head, and stays ES5 for iOS Safari.
# Love at Second Sight stays in this string because #book1, #book2, and #cN
# are rewritten before the series id. A renamed series, including Silver and
# Mud (former path letters-to-my-cousin), is appended from former_paths.
HOME_SCRIPT = r'''<script>
(function () {
  var h = location.hash;
  if (!h) return;
  var m = /^#c(\d+)$/.exec(h);
  if (h === '#book1' || h === '#book2' || m || h === '#love-at-second-sight' || h.indexOf('#love-at-second-sight-') === 0) {
    if (h === '#book1') h = '#love-at-second-sight-book1';
    else if (h === '#book2') h = '#love-at-second-sight-book2';
    else if (m) h = '#love-at-second-sight-c-' + m[1];
    location.replace('love-at-second-sight/' + h);
  }
}());
</script>
'''

# Hash routes already written into HOME_SCRIPT. A new series, and a former path
# that is not one of these, are appended so a rename does not need a hand edit.
# Karla's ids are not routed. Those URLs are deleted and must not be targets.
HOME_HASH_HANDLED = {
    'love-at-second-sight',
}


def home_hash_script(series_list):
    """Home-page hash router. The Love at Second Sight branch stays byte-for-byte."""
    extra = []
    for s in series_list:
        new_id = series_dir(s)
        for old_id in s.get('former_paths') or []:
            if old_id in REMOVED_SERIES_IDS:
                continue
            if old_id in HOME_HASH_HANDLED or old_id == new_id:
                continue
            extra.append(
                "  } else if (h === '#%s' || h.indexOf('#%s-') === 0) {\n"
                "    if (h === '#%s') h = '#%s';\n"
                "    else if (h.indexOf('#%s-') === 0) h = '#%s-' + h.substring(%d);\n"
                "    location.replace('%s/' + h);"
                % (old_id, old_id, old_id, new_id, old_id, new_id, len(old_id) + 2, new_id))
        if new_id in REMOVED_SERIES_IDS:
            continue
        if new_id not in HOME_HASH_HANDLED:
            extra.append(
                "  } else if (h === '#%s' || h.indexOf('#%s-') === 0) {\n"
                "    location.replace('%s/' + h);"
                % (new_id, new_id, new_id))
    if not extra:
        return HOME_SCRIPT
    needle = "    location.replace('love-at-second-sight/' + h);\n  }\n}());"
    if needle not in HOME_SCRIPT:
        sys.exit('home hash script anchor missing')
    insert = "    location.replace('love-at-second-sight/' + h);\n" + '\n'.join(extra) + "\n  }\n}());"
    return HOME_SCRIPT.replace(needle, insert, 1)


# ES5 only, so iOS Safari and the X in-app browser can run it.
# Blockquotes start as tw-pending and become twitter-tweet near the viewport,
# so a phone does not load every long post at once. widgets.js then replaces
# each blockquote with the official post. The letter text is not in the page.
EMBED_SCRIPT = r'''<script>
(function () {
  var pending = [];
  function all() { return document.querySelectorAll('blockquote.tw-pending'); }
  function activate(bq) {
    if (!bq || bq.className.indexOf('tw-pending') === -1) return;
    bq.className = 'twitter-tweet';
    if (window.twttr && window.twttr.widgets && window.twttr.widgets.load) {
      window.twttr.widgets.load(bq.parentNode);
    } else {
      pending.push(bq);
    }
  }
  function flush() {
    if (!(window.twttr && window.twttr.widgets && window.twttr.widgets.load)) return;
    for (var i = 0; i < pending.length; i++) window.twttr.widgets.load(pending[i].parentNode);
    pending = [];
  }
  window.twttr = (function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0], t = window.twttr || {};
    if (d.getElementById(id)) return t;
    js = d.createElement(s); js.id = id; js.async = true; js.charset = 'utf-8';
    js.src = 'https://platform.twitter.com/widgets.js';
    fjs.parentNode.insertBefore(js, fjs);
    t._e = []; t.ready = function (f) { t._e.push(f); };
    return t;
  }(document, 'script', 'twitter-wjs'));
  if (window.twttr.ready) window.twttr.ready(function () { flush(); });
  var list = all();
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      for (var i = 0; i < entries.length; i++) {
        if (entries[i].isIntersecting) { io.unobserve(entries[i].target); activate(entries[i].target); }
      }
    }, { rootMargin: '600px 0px' });
    for (var i = 0; i < list.length; i++) io.observe(list[i]);
  } else {
    for (var j = 0; j < list.length; j++) activate(list[j]);
  }
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    var rest = all();
    for (var k = 0; k < rest.length; k++) activate(rest[k]);
    flush();
  });
}());
</script>
'''


def record_download(dest, record):
    record['bytes'] = os.path.getsize(dest)
    record['sha256'] = hash_file(dest)


def download_if_missing(dest, url, record):
    """Return True when the sidecar record gained bytes or a sha256."""
    if os.path.isfile(dest) and record.get('sha256'):
        return False
    if os.path.isfile(dest):
        record_download(dest, record)
        return True
    if not url:
        print('No source URL for %s' % dest)
        return False
    if not url.startswith('https://'):
        sys.exit('refusing non-https media URL: %s' % url)
    import urllib.request
    print('Fetching %s' % url)
    req = urllib.request.Request(url, headers={'User-Agent': 'malfoid-reader fetch-media'})
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    with open(dest, 'wb') as f:
        f.write(data)
    record['bytes'] = len(data)
    record['sha256'] = hashlib.sha256(data).hexdigest()
    return True


def ensure_media_record(series, record, file_key='file'):
    rel = record.get(file_key)
    if not rel:
        return False
    url = record.get('downloaded_from') or record.get('source_url')
    return download_if_missing(safe_media_path(series, rel), url, record)


def optimize_comic_jpeg(data):
    """Shrink a panel for the web without throwing away dialogue.

    Images already at or under the long-edge cap keep their pixels. A
    recompress that grows the file is discarded in favor of the original JPEG.
    """
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    im.load()
    im = im.convert('RGB')
    w, h = im.size
    resized = max(w, h) > COMIC_LONG_EDGE
    if resized:
        scale = COMIC_LONG_EDGE / float(max(w, h))
        im = im.resize(
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=COMIC_JPEG_QUALITY, optimize=True, progressive=True, subsampling=2)
    out = buf.getvalue()
    if not resized and len(out) >= len(data) and data[:2] == b'\xff\xd8':
        return data, (w, h)
    return out, im.size


def ensure_comic_media(series, record):
    """Download one comic panel if it is missing, then record bytes and sha256."""
    rel = record.get('file')
    if not rel:
        return False
    dest = safe_media_path(series, rel)
    if os.path.isfile(dest) and record.get('sha256'):
        return False
    if os.path.isfile(dest):
        record_download(dest, record)
        return True
    url = record.get('downloaded_from') or record.get('source_url')
    if not url:
        print('No source URL for %s' % dest)
        return False
    if not url.startswith('https://'):
        sys.exit('refusing non-https media URL: %s' % url)
    import urllib.request
    print('Fetching %s' % url)
    req = urllib.request.Request(url, headers={'User-Agent': 'malfoid-reader fetch-media'})
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = resp.read()
    data, (width, height) = optimize_comic_jpeg(raw)
    with open(dest, 'wb') as f:
        f.write(data)
    record['bytes'] = len(data)
    record['sha256'] = hashlib.sha256(data).hexdigest()
    record['width'] = width
    record['height'] = height
    return True


def fetch_media(d):
    """Download extracted and comic media that is not on disk yet. --build never calls this."""
    got = 0
    for series in d['series']:
        kind = series.get('kind')
        if kind not in ('extracted', 'comic'):
            continue
        side = load_sidecar(series)
        changed = False
        for rec in side.values():
            for item in rec.get('media') or []:
                if kind == 'comic':
                    hit = ensure_comic_media(series, item)
                else:
                    hit = ensure_media_record(series, item)
                if hit:
                    changed = True
                    got += 1
                poster = item.get('poster')
                if poster and kind != 'comic' and ensure_media_record(series, poster):
                    changed = True
                    got += 1
        if changed:
            save_sidecar(series, side)
    print('Fetched %d media file(s).' % got)


def verify_vendored_media(series, side):
    for pid, rec in (side or {}).items():
        for item in rec.get('media') or []:
            check_vendored(series, item.get('file'), item.get('sha256'), pid)
            poster = item.get('poster') or {}
            if poster:
                check_vendored(series, poster.get('file'), poster.get('sha256'), pid)


def check_vendored(series, rel, expect, pid):
    if not rel or not expect:
        if rel and not expect:
            print('warning: %s has no sha256 yet (part post %s)' % (rel, pid))
        return
    dest = safe_media_path(series, rel)
    if not os.path.isfile(dest):
        print('warning: missing %s' % rel)
        return
    got = hash_file(dest)
    if got != expect:
        sys.exit('sha256 mismatch for %s (part post %s)' % (rel, pid))


def png_size(path):
    with open(path, 'rb') as f:
        sig = f.read(8)
        if sig != b'\x89PNG\r\n\x1a\n':
            sys.exit('self-test: %s is not a png' % path)
        length = int.from_bytes(f.read(4), 'big')
        if f.read(4) != b'IHDR':
            sys.exit('self-test: %s has no IHDR' % path)
        data = f.read(length)
    return int.from_bytes(data[0:4], 'big'), int.from_bytes(data[4:8], 'big')


def check_series_previews(d):
    """Each series page has its own og:image, and that file exists."""
    site = d.get('site') or {}
    root_url = site_root(site)
    home_url = root_url + 'assets/og-image.png'
    home_path = os.path.join(ROOT, 'assets', 'og-image.png')
    digest = hashlib.sha256(open(home_path, 'rb').read()).hexdigest()
    if digest != SITE_OG_SHA256:
        sys.exit('self-test: site og-image changed (%s)' % digest)
    home_html = open(INDEX, encoding='utf-8').read()
    if 'property="og:image" content="%s"' % home_url not in home_html:
        sys.exit('self-test: home page og:image is not the site image')
    if 'name="twitter:image" content="%s"' % home_url not in home_html:
        sys.exit('self-test: home page twitter:image is not the site image')
    if FROZEN_SERIES_IMAGE_ALT not in home_html:
        sys.exit('self-test: home preview alt changed')
    og = load_og()
    try:
        og.rel_path({'id': 'karlas-malfoid-shorts', 'author': {'username': 'KarlaBoban97'}})
    except SystemExit:
        pass
    else:
        sys.exit('self-test: an og path was allowed for Karla')
    sample = {'id': 'example-series', 'title': 'Example Series', 'author': {'username': 'Someone'}}
    if og.rel_path(sample) != 'og/example-series.png':
        sys.exit('self-test: a new series would not get og/<id>.png')
    sample_alt = 'Example Series by @Someone — Malfoid story reader'
    if og.alt_text(sample, 'Malfoid story reader') != sample_alt:
        sys.exit('self-test: series alt is not "<title> by @<author> — Malfoid story reader"')
    seen = {}
    hashes = {}
    alts = {}
    for series in d['series']:
        sid = series['id']
        url, alt = series_preview(site, series)
        if url == home_url or url in seen:
            sys.exit('self-test: %s og:image is not distinct' % sid)
        if not url.startswith('https://') or url != url.lower():
            sys.exit('self-test: %s og:image is not an absolute lowercase URL' % sid)
        if alt in alts:
            sys.exit('self-test: %s og:image:alt matches %s' % (sid, alts[alt]))
        seen[url] = sid
        alts[alt] = sid
        rel = url[len(root_url):] if url.startswith(root_url) else ''
        path = os.path.join(ROOT, rel) if rel else ''
        if not rel or not os.path.isfile(path):
            sys.exit('self-test: missing og image for %s; run --build' % sid)
        width, height = png_size(path)
        if (width, height) != (1200, 630):
            sys.exit('self-test: %s og image is %dx%d, not 1200x630' % (sid, width, height))
        file_hash = hashlib.sha256(open(path, 'rb').read()).hexdigest()
        if file_hash in hashes:
            sys.exit('self-test: %s og image bytes match %s' % (sid, hashes[file_hash]))
        hashes[file_hash] = sid
        page_path = os.path.join(ROOT, sid, 'index.html')
        if not os.path.isfile(page_path):
            sys.exit('self-test: missing series page %s; run --build' % sid)
        page = open(page_path, encoding='utf-8').read()
        expect_alt = esc(alt)
        needles = (
            ('property="og:image" content="%s"' % url, 'og:image'),
            ('property="og:image:width" content="1200"', 'og:image:width'),
            ('property="og:image:height" content="630"', 'og:image:height'),
            ('property="og:image:alt" content="%s"' % expect_alt, 'og:image:alt'),
            ('name="twitter:card" content="summary_large_image"', 'twitter:card'),
            ('name="twitter:image" content="%s"' % url, 'twitter:image'),
        )
        for needle, label in needles:
            if needle not in page:
                sys.exit('self-test: %s page is missing %s' % (sid, label))
        if home_url in page:
            sys.exit('self-test: %s page still references the site og-image' % sid)
        if series.get('kind') in ('extracted', 'comic'):
            for _ch, _label, slug in ordered_entries(series):
                entry_path = os.path.join(ROOT, sid, slug, 'index.html')
                if not os.path.isfile(entry_path):
                    sys.exit('self-test: missing entry page %s/%s; run --build' % (sid, slug))
                text = open(entry_path, encoding='utf-8').read()
                if 'property="og:image" content="%s"' % url not in text:
                    sys.exit('self-test: %s/%s does not use the series og:image' % (sid, slug))
                if 'name="twitter:image" content="%s"' % url not in text:
                    sys.exit('self-test: %s/%s twitter:image is not the series image' % (sid, slug))
                if 'name="twitter:card" content="summary_large_image"' not in text:
                    sys.exit('self-test: %s/%s twitter:card is missing' % (sid, slug))
                if home_url in text:
                    sys.exit('self-test: %s/%s still uses the site og-image' % (sid, slug))
    if len(seen) != len(d['series']):
        sys.exit('self-test: series og:image urls are not all distinct')


def embedded_progress(path):
    text = open(path, encoding='utf-8').read()
    m = re.search(r'<script type="application/json" id="malfoid-progress">(.*?)</script>', text)
    if not m:
        sys.exit('self-test: %s has no reading progress catalog' % path)
    return text, json.loads(m.group(1))


def check_reading_progress(d):
    """The built pages carry the ordered catalog, and anchor chapters stay anchors."""
    js_path = os.path.join(ROOT, 'assets', 'progress.js')
    js = open(js_path, encoding='utf-8').read()
    for banned in ('widgets.js', 'twitter-tweet', 'blockquote', 'tw-pending', 'display:none', 'visibility:hidden'):
        if banned in js:
            sys.exit('self-test: progress script contains %s' % banned)
    if re.search(r'=>|\bconst\b|\blet\b|`', js):
        sys.exit('self-test: progress script is not ES5')
    ver = progress_js_version()
    root_path = pages_path(d.get('site') or {})
    if root_path != '/malfoid-reader/':
        sys.exit('self-test: cookie path is %s' % root_path)
    fake = {
        'id': 'example-embed',
        'kind': 'embed',
        'ingest': 'short',
        'author': {'username': 'Ada'},
        'arcs': [{'id': 'a', 'title': 'A'}],
        'chapters': [
            {'arc': 'a', 'title': 'One', 'post_ids': ['1'], 'chapter': 1},
            {'arc': 'a', 'title': 'Two', 'post_ids': ['2'], 'chapter': 2},
        ],
    }
    anchors = progress_chapters(fake, root_path)
    if [c['where'] for c in anchors] != ['anchor', 'anchor']:
        sys.exit('self-test: an embed series is not tracked by anchor')
    if anchors[0]['id'] != 'c1' or anchors[0]['anchor'] != 'example-embed-c-1':
        sys.exit('self-test: anchor progress id drifted (%s)' % anchors[0])
    if anchors[0]['url'] != '/malfoid-reader/example-embed/#example-embed-c-1':
        sys.exit('self-test: anchor url is %s' % anchors[0]['url'])
    home_text, home = embedded_progress(INDEX)
    if home.get('page') != 'home' or home.get('cookie') != COOKIE_NAME:
        sys.exit('self-test: home progress catalog is wrong')
    if home.get('path') != '/malfoid-reader/' or home.get('maxAge') != COOKIE_MAX_AGE:
        sys.exit('self-test: home cookie settings are wrong')
    if 'assets/progress.js?v=%s' % ver not in home_text or '../assets/progress.js' in home_text:
        sys.exit('self-test: home progress script is not cache-busted')
    blocks = {b['id']: b['chapters'] for b in home.get('series') or []}
    if set(blocks) != set(s['id'] for s in d['series']):
        sys.exit('self-test: home progress catalog is missing a series')
    for series in d['series']:
        fresh = progress_chapters(series, root_path)
        if blocks[series['id']] != fresh:
            sys.exit('self-test: %s progress catalog does not match chapters.json' % series['id'])
        if 'data-for="%s"' % series['id'] not in home_text:
            sys.exit('self-test: home has no continue slot for %s' % series['id'])
    love = next(s for s in d['series'] if s['id'] == 'love-at-second-sight')
    love_text, love_state = embedded_progress(os.path.join(ROOT, 'love-at-second-sight', 'index.html'))
    if love_state.get('page') != 'series' or love_state.get('current'):
        sys.exit('self-test: Love at Second Sight progress page kind is wrong')
    if any(c['where'] != 'external' or not c['url'].startswith('https://x.com/i/article/') for c in love_state['chapters']):
        sys.exit('self-test: Love at Second Sight chapters are not external articles')
    if love_state['chapters'][0]['id'] != 'a' + str(love['chapters'][0]['article_id']):
        sys.exit('self-test: article progress id is not the article id')
    if love_text.count('data-read=') != 2 * len(love['chapters']):
        sys.exit('self-test: each Love at Second Sight chapter needs the card and the article link')
    if re.search(r'data-read="[^"]*"[^>]*>Announcement post', love_text):
        sys.exit('self-test: an announcement post is tracked as reading')
    if 'data-for="love-at-second-sight"' not in love_text:
        sys.exit('self-test: Love at Second Sight has no continue slot')
    silver_text, silver = embedded_progress(os.path.join(ROOT, 'silver-and-mud', 'part-4-5', 'index.html'))
    if silver.get('page') != 'chapter' or silver.get('current') != 'p4.5' or silver.get('series') != 'silver-and-mud':
        sys.exit('self-test: Part 4.5 is not the displayed chapter')
    ids = [c['id'] for c in silver['chapters']]
    i = ids.index('p4')
    if ids[i:i + 3] != ['p4', 'p4.5', 'p5']:
        sys.exit('self-test: Part 4.5 is not between Part 4 and Part 5 in the catalog')
    if silver['chapters'][i]['url'] != '/malfoid-reader/silver-and-mud/part-4/' or silver['chapters'][i]['where'] != 'page':
        sys.exit('self-test: Silver and Mud progress urls are wrong')
    if '../../assets/progress.js?v=%s' % ver not in silver_text:
        sys.exit('self-test: a part page does not load the cache-busted progress script')
    if 'data-read=' in open(os.path.join(ROOT, 'silver-and-mud', 'index.html'), encoding='utf-8').read():
        sys.exit('self-test: a contents link is tracked before the part page')
    flirt_text, flirt = embedded_progress(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-1', 'index.html'))
    if flirt.get('current') != 'y4c1' or flirt['chapters'][-1]['id'] != 'y4c32':
        sys.exit('self-test: Flirt progress ids are wrong')
    if '../../../assets/progress.js?v=%s' % ver not in flirt_text:
        sys.exit('self-test: a nested chapter page has the wrong script path')
    _comic_text, comic = embedded_progress(os.path.join(
        ROOT, 'harrydraconias-malfoid-comics', 'year-1', 'part-1', 'index.html'))
    if comic.get('current') != 'y1p1' or comic['chapters'][-1]['id'] != 'y7c6':
        sys.exit('self-test: comic progress ids are wrong')
    if any(c['where'] != 'page' for c in comic['chapters']):
        sys.exit('self-test: a comic page is not a chapter page')
    for old in ('letters-to-my-cousin/index.html', 'letters-to-my-cousin/part-1/index.html',
                'catholiccomedys-malfoid-stories/index.html'):
        redir = open(os.path.join(ROOT, old), encoding='utf-8').read()
        if 'malfoid-progress' in redir or 'progress.js' in redir:
            sys.exit('self-test: redirect %s carries reading progress' % old)
    for sid in ('aurondarklords-malfoid-fics', 'sanctuarium', 'boringbattlecrys-malfoid-stories'):
        text, state = embedded_progress(os.path.join(ROOT, sid, 'index.html'))
        if state.get('page') != 'series' or not state.get('chapters'):
            sys.exit('self-test: %s has no series progress catalog' % sid)
        if any(c['where'] != 'external' for c in state['chapters']):
            sys.exit('self-test: %s is not tracked from its article links' % sid)
        if 'platform.twitter.com/widgets.js' in text:
            sys.exit('self-test: %s progress page loaded widgets.js' % sid)


def self_test(d):
    import copy
    assert_series_bodies(d)
    letters = next(s for s in d['series'] if s['id'] == 'silver-and-mud')
    if letters.get('kind') != 'extracted':
        sys.exit('self-test: Silver and Mud is not extracted')
    if letters.get('title') != 'Silver and Mud':
        sys.exit('self-test: Silver and Mud display title is wrong')
    if letters.get('former_paths') != ['letters-to-my-cousin']:
        sys.exit('self-test: old Silver and Mud path is missing from former_paths')
    love = next(s for s in d['series'] if s['id'] == 'love-at-second-sight')
    love_chapters = json.dumps(love.get('chapters'), sort_keys=True)
    letters_chapters = json.dumps(letters.get('chapters'), sort_keys=True)
    auron_saved = next(s for s in d['series'] if s['id'] == 'aurondarklords-malfoid-fics')
    auron_chapters = json.dumps(auron_saved.get('chapters'), sort_keys=True)
    comedy_saved = next(s for s in d['series'] if s['id'] == 'sanctuarium')
    comedy_chapters_snap = json.dumps(comedy_saved.get('chapters'), sort_keys=True)
    flirt_saved = next((s for s in d['series'] if s['id'] == 'flirt'), None)
    if flirt_saved is None:
        sys.exit('self-test: Flirt series is missing')
    flirt_chapters_snap = json.dumps(flirt_saved.get('chapters'), sort_keys=True)
    battle_saved = next((s for s in d['series'] if s['id'] == 'boringbattlecrys-malfoid-stories'), None)
    if battle_saved is None:
        sys.exit('self-test: BoringBattlecry series is missing')
    battle_chapters_snap = json.dumps(battle_saved.get('chapters'), sort_keys=True)
    if any(s.get('id') in REMOVED_SERIES_IDS for s in d['series']):
        sys.exit('self-test: Karla series is still registered')
    if love.get('kind') == 'extracted':
        sys.exit('self-test: a protected series is extracted')

    def expect_refuse(series, mutate, label):
        trial = copy.deepcopy(series)
        mutate(trial)
        try:
            assert_no_body(trial)
        except SystemExit:
            return
        sys.exit('self-test: accepted a body on %s (%s)' % (series['id'], label))

    expect_refuse(love, lambda s: s['chapters'][0].__setitem__('text', 'x' * 500), 'long text')
    embed = {
        'id': 'example-embed', 'kind': 'embed', 'ingest': 'short',
        'chapters': [{'title': 't', 'summary': 's', 'post_ids': ['1']}],
        'posts_cache': {},
    }
    expect_refuse(embed, lambda s: s['chapters'][0].__setitem__('text', 'a short body'), 'embed text')
    expect_refuse(embed, lambda s: s['chapters'][0].__setitem__('summary', 'y' * 500), 'long summary')
    expect_refuse(letters, lambda s: s['chapters'][0].__setitem__('text', 'Dear Dudley'), 'chapter row text')
    flipped = copy.deepcopy(love)
    flipped['kind'] = 'extracted'
    try:
        assert_no_body(flipped)
    except SystemExit:
        pass
    else:
        sys.exit('self-test: Love at Second Sight was allowed to become extracted')
    # The real letter series passes, sidecar text included.
    assert_no_body(letters)
    side = load_sidecar(letters)
    if not any(len(rec.get('text') or '') > CAPTION_LIMIT for rec in side.values()):
        sys.exit('self-test: sidecar has no letter body')
    _nav, letters_html, shown = listing_html(letters)
    if shown != len(letters['chapters']):
        sys.exit('self-test: rendered part count mismatch')
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', '<div class="letter">', 'Dear Mr Dursley'):
        if banned in letters_html:
            sys.exit('self-test: Letters contents page contains %s' % banned)
    if 'href="part-4-5/"' not in letters_html or 'href="part-14/"' not in letters_html or 'href="part-16/"' not in letters_html or 'href="part-18/"' not in letters_html or 'href="part-19/"' not in letters_html or 'href="part-20/"' not in letters_html or 'href="part-21/"' not in letters_html:
        sys.exit('self-test: Letters contents links are missing')
    if 'silver-and-mud-c-4-5' not in letters_html or 'silver-and-mud-c-14' not in letters_html:
        sys.exit('self-test: missing part anchors')
    if 'letters-to-my-cousin' in letters_html:
        sys.exit('self-test: Silver and Mud listing still uses the old series id')
    letters_script = entry_redirect_script(letters)
    if '"silver-and-mud-c-4-5": "part-4-5/"' not in letters_script:
        sys.exit('self-test: part 4.5 anchor does not redirect')
    if '"silver-and-mud-c-14": "part-14/"' not in letters_script:
        sys.exit('self-test: part 14 anchor does not redirect')
    letters_ordered = ordered_entries(letters)
    if len(letters_ordered) != shown or letters_ordered[0][2] != 'part-1' or letters_ordered[-1][2] != 'part-21':
        sys.exit('self-test: Letters entry slugs are not part-1 through part-21')
    if 'part-4-5' not in [slug for _ch, _label, slug in letters_ordered]:
        sys.exit('self-test: Part 4.5 slug is missing')
    letters_page_path = os.path.join(ROOT, 'silver-and-mud', 'index.html')
    if not os.path.isfile(letters_page_path):
        sys.exit('self-test: letters index is missing; run --build')
    letters_page = open(letters_page_path, encoding='utf-8').read()
    if letters_html not in letters_page or letters_script not in letters_page:
        sys.exit('self-test: letters index is stale; run --build')
    if '<h1>Silver and Mud</h1>' not in letters_page:
        sys.exit('self-test: Silver and Mud page heading is missing')
    if 'og/silver-and-mud.png' not in letters_page:
        sys.exit('self-test: Silver and Mud page does not use its og image')
    if 'letters-to-my-cousin' in letters_page:
        sys.exit('self-test: Silver and Mud page still uses the old series id')
    dear = 0
    for _ch, _label, slug in letters_ordered:
        part_path = os.path.join(ROOT, 'silver-and-mud', slug, 'index.html')
        if not os.path.isfile(part_path):
            sys.exit('self-test: missing Letters entry page %s' % slug)
        part_page = open(part_path, encoding='utf-8').read()
        if part_page.count('<div class="letter">') != 1 or part_page.count('Original post on X') != 1:
            sys.exit('self-test: Letters entry %s is not one extract with one original-post link' % slug)
        assert_credit_embed(part_page, letters, _ch.get('post_ids') or [], 'silver-and-mud/%s' % slug)
        if 'tw-pending' in part_page:
            sys.exit('self-test: Letters entry %s lazy-loads the credit embed' % slug)
        if '\u2028' in part_page or '\u2029' in part_page:
            sys.exit('self-test: a line separator was not turned into a newline')
        if '<div class="letter">Letters to my cousin' in part_page:
            sys.exit('self-test: the heading line was left in a letter body')
        if 'href="../">Silver and Mud</a>' not in part_page:
            sys.exit('self-test: Letters entry %s does not link back to the series' % slug)
        if 'Silver and Mud · Part ' not in part_page:
            sys.exit('self-test: Letters entry %s title does not use the series name' % slug)
        if 'og/silver-and-mud.png' not in part_page:
            sys.exit('self-test: Letters entry %s does not use the series og image' % slug)
        if 'Dear Mr Dursley' in part_page:
            dear += 1
        if slug == 'part-5':
            if '../media/part-5-1.mp4' not in part_page or 'src="media/part-5-1.mp4"' in part_page:
                sys.exit('self-test: Part 5 video path is not relative to the entry page')
        if slug == 'part-4' and 'href="../part-4-5/"' not in part_page:
            sys.exit('self-test: Part 4 does not link to Part 4.5')
        if slug == 'part-4-5' and ('href="../part-4/"' not in part_page or 'href="../part-5/"' not in part_page):
            sys.exit('self-test: Part 4.5 neighbors are wrong')
    if dear != 1:
        sys.exit('self-test: letter text was not on exactly one entry page')
    if 'Dear Mr Dursley' in letters_page:
        sys.exit('self-test: letter text leaked onto the contents page')
    pages_root = site_root(d.get('site') or {})
    home_script = home_hash_script(d['series'])
    if "h === '#letters-to-my-cousin'" not in home_script:
        sys.exit('self-test: home hash script dropped the old Silver and Mud path')
    if "h = '#silver-and-mud-' + h.substring(22);" not in home_script:
        sys.exit('self-test: home hash script does not map old part anchors')
    if "location.replace('silver-and-mud/' + h);" not in home_script:
        sys.exit('self-test: home hash script lost Silver and Mud')
    series_redirect = alias_redirect(letters, 'letters-to-my-cousin', pages_root)
    for needle in (
        'rel="canonical" href="https://rguillimanxiii.github.io/malfoid-reader/silver-and-mud/"',
        'http-equiv="refresh" content="0; url=../silver-and-mud/"',
        'var oldId = "letters-to-my-cousin";',
        'var newId = "silver-and-mud";',
        "h = '#' + newId + '-' + h.substring(oldId.length + 2);",
        "location.replace('../silver-and-mud/' + h);",
        '<title>Silver and Mud</title>',
    ):
        if needle not in series_redirect:
            sys.exit('self-test: Silver and Mud redirect generator is missing %s' % needle)
    old_index = os.path.join(ROOT, 'letters-to-my-cousin', 'index.html')
    if not os.path.isfile(old_index):
        sys.exit('self-test: old Silver and Mud path has no redirect; run --build')
    if open(old_index, encoding='utf-8').read() != series_redirect:
        sys.exit('self-test: old Silver and Mud path redirect is stale; run --build')
    for slug in ('part-1', 'part-4-5', 'part-21'):
        entry_redirect = alias_entry_redirect(letters, 'letters-to-my-cousin', slug, pages_root)
        entry_old = os.path.join(ROOT, 'letters-to-my-cousin', slug, 'index.html')
        if not os.path.isfile(entry_old):
            sys.exit('self-test: old part page %s has no redirect; run --build' % slug)
        if open(entry_old, encoding='utf-8').read() != entry_redirect:
            sys.exit('self-test: old part page %s redirect is stale; run --build' % slug)
        for needle in (
            'rel="canonical" href="https://rguillimanxiii.github.io/malfoid-reader/silver-and-mud/%s/"' % slug,
            'location.replace("../../silver-and-mud/%s/" + (location.hash || \'\'));' % slug,
            '<title>Silver and Mud</title>',
        ):
            if needle not in entry_redirect:
                sys.exit('self-test: part redirect %s is missing %s' % (slug, needle))
        if '<div class="letter">' in entry_redirect or 'widgets.js' in entry_redirect or 'twitter-tweet' in entry_redirect:
            sys.exit('self-test: old part page %s still carries the extract' % slug)
    home_html = open(INDEX, encoding='utf-8').read()
    if 'Letters to My Cousin' in home_html:
        sys.exit('self-test: home page still uses the old display title')
    if 'href="silver-and-mud/"' not in home_html:
        sys.exit('self-test: home page does not link to Silver and Mud')
    auron = next(s for s in d['series'] if s['id'] == 'aurondarklords-malfoid-fics')
    exact = 'Unforgivable Curses: What it means to "mean it".'
    if exact not in (auron.get('non_fic_article_titles') or []):
        sys.exit('self-test: non_fic_article_titles lost the exact Unforgivable Curses title')
    if any(ch.get('kind') == 'embed' for ch in auron.get('chapters') or []):
        sys.exit('self-test: Auron still lists an embed')
    if series_uses_embed(auron):
        sys.exit('self-test: Auron still embeds')
    long_form = {'id': '1', 'text': 'x' * (LONG_FORM_MIN + 1)}
    quoted = {
        'id': '2', 'text': 'y' * (LONG_FORM_MIN + 1),
        'referenced_tweets': [{'type': 'quoted', 'id': '9'}]}
    long_reply = {
        'id': '3', 'text': 'z' * (LONG_FORM_MIN + 1),
        'referenced_tweets': [{'type': 'replied_to', 'id': '8'}]}
    for post in (long_form, quoted, long_reply):
        kind, why = classify_fic(post, auron)
        if (kind, why) != ('skip', 'not an X Article'):
            sys.exit('self-test: long-form Auron post was not skipped (%s)' % kind)
    article = {'id': '4', 'text': 'posted', 'article': {'rest_id': '42', 'title': 'A Real Story'}}
    kind, info = classify_fic(article, auron)
    if kind != 'article' or info != 'A Real Story':
        sys.exit('self-test: an Auron X Article was not kept')
    meta = {'id': '5', 'text': 'meta', 'article': {'rest_id': '43', 'title': exact}}
    if classify_fic(meta, auron)[0] != 'skip':
        sys.exit('self-test: a non-fic article title was not skipped')
    announcement = {'id': '6', 'text': 'Hiatus announcement: the new chapter is up.'}
    if classify_fic(announcement, auron)[0] == 'embed':
        sys.exit('self-test: an announcement post was embedded')
    index_reply = {'id': '7', 'text': 'part 9', 'referenced_tweets': [{'type': 'replied_to', 'id': '1'}]}
    if classify_fic(index_reply, auron)[0] == 'embed':
        sys.exit('self-test: an index reply was embedded')
    master = {'id': '8', 'text': ' '.join('https://x.com/Aurondarklord/status/%d' % i for i in range(1, 4))}
    if classify_fic(master, auron)[0] == 'embed':
        sys.exit('self-test: a master list was embedded')
    script = home_hash_script(d['series'])
    for banned in ('karlas-malfoid-shorts', 'malfoid-shorts', 'Karla'):
        if banned in script:
            sys.exit('self-test: home hash script still points at Karla (%s)' % banned)
    if "location.replace('aurondarklords-malfoid-fics/' + h);" not in script:
        sys.exit('self-test: home hash script lost Aurondarklord')
    if 'karla' in FROZEN_SERIES_IMAGE_ALT.lower():
        sys.exit('self-test: preview alt still names Karla')
    expect_alt = (
        'Malfoid story reader. Stories by @Veydrick, @jardiniernormie, '
        '@Aurondarklord, @catholic_comedy, @DodgerWing, and @BoringBattlecry.'
    )
    if FROZEN_SERIES_IMAGE_ALT != expect_alt:
        sys.exit('self-test: frozen preview alt does not name the listed authors')
    if '@catholic_comedy' not in FROZEN_SERIES_IMAGE_ALT or '@DodgerWing' not in FROZEN_SERIES_IMAGE_ALT or '@BoringBattlecry' not in FROZEN_SERIES_IMAGE_ALT:
        sys.exit('self-test: preview alt omits a listed author')
    if preview_alt('Malfoid story reader', d['series']) != FROZEN_SERIES_IMAGE_ALT:
        sys.exit('self-test: home preview alt does not match the frozen series alt')

    def expect_removed(series_obj, label):
        trial = copy.deepcopy(d)
        trial['series'].append(series_obj)
        try:
            assert_no_removed_series(trial)
        except SystemExit:
            return
        sys.exit('self-test: accepted a removed series (%s)' % label)

    expect_removed({
        'id': 'karlas-malfoid-shorts',
        'former_paths': ['malfoid-shorts'],
        'kind': 'embed', 'ingest': 'short',
        'author': {'username': 'KarlaBoban97', 'id': '2009643135618756609', 'name': 'Karla'},
        'chapters': [],
    }, 'series id')
    expect_removed({
        'id': 'other-shorts',
        'kind': 'embed', 'ingest': 'short',
        'author': {'username': 'KarlaBoban97', 'id': '999'},
        'chapters': [],
    }, 'username')
    expect_removed({
        'id': 'redirect-only',
        'former_paths': ['malfoid-shorts'],
        'kind': 'article',
        'author': {'username': 'Veydrick', 'id': '1'},
        'chapters': [],
    }, 'former path')

    sample = {
        'data': [
            {
                'id': '2107406574935322845',
                'author_id': '2009643135618756609',
                'text': 'Poland, 1987\nMalfoid',
                'attachments': {'media_keys': ['m1']},
                'created_at': '2026-10-06T00:00:00.000Z',
            },
            {
                'id': '2107406574935322846',
                'author_id': '555',
                'username': 'KarlaBoban97',
                'text': 'Malfoid again',
                'attachments': {'media_keys': ['m2']},
                'created_at': '2026-10-06T00:00:01.000Z',
            },
            {
                'id': '2107406574935322847',
                'author_id': '777',
                'text': 'Malfoid via includes',
                'attachments': {'media_keys': ['m3']},
                'created_at': '2026-10-06T00:00:02.000Z',
            },
        ],
        'includes': {'users': [{'id': '777', 'username': 'KarlaBoban97'}]},
    }
    trial = copy.deepcopy(d)
    trial['series'].append({
        'id': 'other-shorts',
        'kind': 'embed', 'ingest': 'short',
        'author': {'username': 'SomeoneElse', 'id': '42', 'name': 'Someone'},
        'chapters': [],
        'arcs': [{'id': 'new', 'title': 'New'}],
    })
    before = {s['id']: len(s.get('chapters') or []) for s in trial['series']}
    import io, tempfile
    from contextlib import redirect_stdout
    fd, path = tempfile.mkstemp(prefix='resp_karla_', suffix='.json')
    buf = io.StringIO()
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(sample, f)
        with redirect_stdout(buf):
            ingest(trial, [path])
    finally:
        os.remove(path)
    if 'not ingested or recreated' not in buf.getvalue():
        sys.exit('self-test: Karla posts were not reported as ignored')
    after = {s['id']: len(s.get('chapters') or []) for s in trial['series']}
    if after != before:
        sys.exit('self-test: a Karla response changed a series')
    stored = {pid for s in trial['series'] for ch in s.get('chapters') or [] for pid in ch.get('post_ids') or []}
    leaked = stored & {'2107406574935322845', '2107406574935322846', '2107406574935322847'}
    if leaked:
        sys.exit('self-test: a Karla post was stored')
    if any(s.get('id') in REMOVED_SERIES_IDS for s in trial['series']):
        sys.exit('self-test: a Karla response recreated the series')

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')

    placed = copy.deepcopy(auron)
    boh_before = [ch['title'] for ch in placed['chapters'] if ch.get('arc') == 'battle-of-hogwarts']
    late_before = [ch['title'] for ch in placed['chapters'] if ch.get('arc') == 'late-7']
    arc_ids_before = {a['id'] for a in placed.get('arcs') or []}
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'

    def fic_row(pid, aid, title):
        return ({
            'id': pid,
            'author_id': '1349059326346932224',
            'created_at': '2026-12-03T00:00:00.000Z',
            'text': 'New chapter is up.',
            'article': {
                'rest_id': aid,
                'title': title,
                'plain_text': secret_body,
                'preview_text': secret_preview,
                'cover_media': {'url': 'https://pbs.twimg.com/media/example.jpg'},
            },
        }, {})

    meta_title = 'Unforgivable Curses: What it means to "mean it".'
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_fics(placed, [
            fic_row('9001', '9101', meta_title),
            fic_row('9002', '9102', 'The Battle of Hogwarts: Placed By Prefix'),
            fic_row('9003', '9103', "The Serpents' Rebellion: Part 5"),
            fic_row('9004', '9104', 'A Brand New Story: The Opening'),
            fic_row('9005', '9105', 'A Standalone Tale'),
            fic_row('9006', '9106', 'The Battle of Hogwarts: Hellfire and Warpflame, Part 3'),
            fic_row('9007', '9107', 'THE BATTLE OF HOGWARTS: Shouted'),
        ])
    if 'needs_review' in buf.getvalue() or 'arc "new"' in buf.getvalue():
        sys.exit('self-test: fic placement still reports a not-yet-placed review arc')

    def chapter_by_post(series, pid):
        for ch in series['chapters']:
            if pid in (ch.get('post_ids') or []):
                return ch
        return None

    if chapter_by_post(placed, '9001') is not None:
        sys.exit('self-test: a non-fic article title was placed')
    if any(norm_title(a.get('title') or '') == norm_title('Unforgivable Curses') for a in placed.get('arcs') or []):
        sys.exit('self-test: a non-fic title started an arc')

    boh = [ch for ch in placed['chapters'] if ch.get('arc') == 'battle-of-hogwarts']
    if [ch['title'] for ch in boh[:len(boh_before)]] != boh_before:
        sys.exit('self-test: existing Battle of Hogwarts order changed')
    if [ch['post_ids'][0] for ch in boh[-3:]] != ['9002', '9006', '9007']:
        sys.exit('self-test: a Battle of Hogwarts article was not placed at the end of that arc')
    part1 = next(i for i, ch in enumerate(boh) if ch['title'].endswith('Hellfire and Warpflame, Part 1'))
    part2 = next(i for i, ch in enumerate(boh) if ch['title'].endswith('Hellfire and Warpflame, Part 2'))
    part3 = next(i for i, ch in enumerate(boh) if ch['post_ids'] == ['9006'])
    if not (part1 < part2 < part3 and part3 == len(boh) - 2):
        sys.exit('self-test: a numbered part was inserted by part number instead of at the end of the arc')

    late = [ch for ch in placed['chapters'] if ch.get('arc') == 'late-7']
    if [ch['title'] for ch in late[:-1]] != late_before or late[-1]['post_ids'] != ['9003']:
        sys.exit('self-test: a Serpents\' Rebellion article was not placed at the end of its arc')
    serpents_i = placed['chapters'].index(late[-1])
    if 'Calm Before the Storm' not in placed['chapters'][serpents_i + 1]['title']:
        sys.exit('self-test: the new part was not kept inside Late 7th year')

    opened = chapter_by_post(placed, '9004')
    standalone = chapter_by_post(placed, '9005')
    if not opened or opened.get('arc') != 'a-brand-new-story':
        sys.exit('self-test: an unmatched story did not start an arc named for the prefix')
    if not standalone or standalone.get('arc') != 'a-standalone-tale':
        sys.exit('self-test: a title with no colon did not start an arc named for the whole title')
    opened_arc = next(a for a in placed['arcs'] if a['id'] == 'a-brand-new-story')
    solo_arc = next(a for a in placed['arcs'] if a['id'] == 'a-standalone-tale')
    if opened_arc.get('title') != 'A Brand New Story' or solo_arc.get('title') != 'A Standalone Tale':
        sys.exit('self-test: a new story arc has the wrong title')
    if placed['arcs'][-2]['id'] != 'a-brand-new-story' or placed['arcs'][-1]['id'] != 'a-standalone-tale':
        sys.exit('self-test: new story arcs were not added at the end')
    if 'a-brand-new-story' in arc_ids_before or 'a-standalone-tale' in arc_ids_before:
        sys.exit('self-test: story arc ids were already present')

    for pid in ('9002', '9003', '9004', '9005', '9006', '9007'):
        ch = chapter_by_post(placed, pid)
        if ch.get('arc') == 'new' or ch.get('needs_review'):
            sys.exit('self-test: a new Auron article was segregated for review')
        blob = json.dumps(ch)
        cache = json.dumps((placed.get('posts_cache') or {}).get(pid) or {})
        if secret_body in blob or secret_preview in blob or secret_body in cache or secret_preview in cache:
            sys.exit('self-test: an article body was stored')
        if ch.get('text') or 'plain_text' in ch or 'preview_text' in ch:
            sys.exit('self-test: an article body field was stored')
        if ch.get('cover_url') != 'https://pbs.twimg.com/media/example.jpg':
            sys.exit('self-test: cover_url was not stored from cover media')
        if not str(ch.get('article_id') or '').startswith('91'):
            sys.exit('self-test: article_id was not stored')

    king = next((ch for ch in auron['chapters'] if str(ch.get('article_id') or '') == '2127986984643670016'), None)
    if not king:
        sys.exit('self-test: article 28 is missing')
    if king.get('arc') != 'battle-of-hogwarts' or king.get('needs_review'):
        sys.exit('self-test: article 28 is not in The Battle of Hogwarts without needs_review')
    king_i = auron['chapters'].index(king)
    prev_title = auron['chapters'][king_i - 1].get('title') or ''
    if king_i == 0 or 'The Boy Who Lived, Come To Die' not in prev_title:
        sys.exit('self-test: article 28 is not after The Boy Who Lived, Come To Die')
    nxt = auron['chapters'][king_i + 1] if king_i + 1 < len(auron['chapters']) else None
    if (not nxt or nxt.get('arc') != 'battle-of-hogwarts'
            or nxt.get('title') != 'The Battle of Hogwarts: Defense Against the Dark Arts'
            or nxt.get('needs_review')):
        sys.exit('self-test: Defense Against the Dark Arts is not the Battle of Hogwarts article after article 28')
    last = auron['chapters'][-1]
    if (king_i + 3 != len(auron['chapters'])
            or last.get('arc') != 'battle-of-hogwarts'
            or last.get('title') != 'The Battle of Hogwarts: Offense Against the Dark Arts'
            or last.get('needs_review')):
        sys.exit('self-test: Offense Against the Dark Arts is not the last Aurondarklord chapter')
    if any(ch.get('arc') == 'new' for ch in auron['chapters']):
        sys.exit('self-test: an Auron chapter is still not yet placed')
    rendered_arcs = series_arcs(auron)
    if any(a.get('id') == 'new' or 'not yet placed' in (a.get('title') or '').lower() for a in rendered_arcs):
        sys.exit('self-test: the not-yet-placed arc is still listed')
    _nav, auron_html, _auron_shown = listing_html(auron)
    if 'not yet placed' in auron_html.lower() or 'aurondarklords-malfoid-fics-new' in auron_html:
        sys.exit('self-test: the not-yet-placed section is still rendered')
    boy_at = auron_html.find('The Boy Who Lived, Come To Die')
    king_at = auron_html.find('The King, the Maiden, and the Monster')
    if boy_at < 0 or king_at < boy_at:
        sys.exit('self-test: the page does not list The King after The Boy Who Lived')

    comedy = next((s for s in d['series'] if s['id'] == 'sanctuarium'), None)
    if not comedy:
        sys.exit('self-test: Sanctuarium series is missing')
    if comedy.get('title') != 'Sanctuarium':
        sys.exit('self-test: Sanctuarium display title is wrong')
    if comedy.get('former_paths') != ['catholiccomedys-malfoid-stories']:
        sys.exit('self-test: old Sanctuarium path is missing from former_paths')
    if comedy.get('ingest') != 'story':
        sys.exit('self-test: CatholicComedy series is not ingest story')
    if str((comedy.get('author') or {}).get('id')) != '1392155728375259143':
        sys.exit('self-test: CatholicComedy author id mismatch')
    index_title = 'The Malfoid Story Index: every story, in one place'
    if index_title not in (comedy.get('non_fic_article_titles') or []):
        sys.exit('self-test: the Malfoid Story Index title is not excluded')
    comedy_chapters = comedy.get('chapters') or []
    if len(comedy_chapters) != 17:
        sys.exit('self-test: expected 17 Sanctuarium chapters, got %d' % len(comedy_chapters))
    if [a.get('id') for a in comedy.get('arcs') or []] != ['sanctuarium']:
        sys.exit('self-test: CatholicComedy has a section other than Sanctuarium')
    if any(ch.get('arc') != 'sanctuarium' for ch in comedy_chapters):
        sys.exit('self-test: a Sanctuarium chapter is outside the one arc')
    if any(ch.get('needs_review') or ch.get('arc') == 'new' for ch in comedy_chapters):
        sys.exit('self-test: a Sanctuarium chapter was left for review')
    if [ch.get('chapter') for ch in comedy_chapters] != list(range(1, 18)):
        sys.exit('self-test: Sanctuarium chapters are not in chapter order')
    for ch in comedy_chapters:
        blob = json.dumps(ch)
        if 'Santuarium' in blob or 'plain_text' in blob or 'preview_text' in blob or ch.get('text'):
            sys.exit('self-test: a Sanctuarium chapter kept a typo or an article body')
        if not ch.get('article_id') or not ch.get('cover_url') or not ch.get('article_url'):
            sys.exit('self-test: a Sanctuarium chapter is missing its article card fields')
        if 'blockquote' in blob or ch.get('kind') == 'embed':
            sys.exit('self-test: a Sanctuarium chapter embeds the announcement')
    if comedy_chapters[0].get('title') != 'Sanctuarium, Chapter 1: Unless Someone Else':
        sys.exit('self-test: chapter 1 display title dropped the index subtitle')
    if comedy_chapters[8].get('title') != "Sanctuarium, Chapter 9: The Girl I'm Seeing":
        sys.exit('self-test: chapter 9 typo was not corrected with its subtitle')
    if comedy_chapters[12].get('title') != 'Sanctuarium, Chapter 13: The Ruin':
        sys.exit('self-test: chapter 13 typo was not corrected with its subtitle')
    ch15 = next(ch for ch in comedy_chapters if ch.get('chapter') == 15)
    if ch15.get('title') != 'Sanctuarium, Chapter 15: Lord Malfoy' or ch15.get('article_title') != ch15.get('title'):
        sys.exit('self-test: chapter 15 display title was not normalized')
    if ch15.get('arc') != 'sanctuarium' or ch15.get('post_ids') != ['2128508874801967245']:
        sys.exit('self-test: chapter 15 is not the Lord Malfoy announcement in Sanctuarium')
    if ch15.get('article_id') != '2128173200517259264' or not ch15.get('cover_url'):
        sys.exit('self-test: chapter 15 is missing its article card')
    cache15 = (comedy.get('posts_cache') or {}).get('2128508874801967245') or {}
    if cache15.get('article_title') != 'Sanctuarium, Chapter 15: Lord Malfoy' or cache15.get('text'):
        sys.exit('self-test: chapter 15 cache kept the raw title or an announcement')
    ch16 = next(ch for ch in comedy_chapters if ch.get('chapter') == 16)
    if ch16.get('title') != 'Sanctuarium, Chapter 16: Hush-Hush' or ch16.get('article_title') != ch16.get('title'):
        sys.exit('self-test: chapter 16 display title was not normalized')
    if ch16.get('arc') != 'sanctuarium' or ch16.get('post_ids') != ['2128862867638157333'] or ch16.get('needs_review'):
        sys.exit('self-test: chapter 16 is not the Hush-Hush announcement in Sanctuarium')
    if ch16.get('article_id') != '2128490481973706752' or ch16.get('cover_url') != 'https://pbs.twimg.com/media/HYnqg8UXwAA6SGW.jpg':
        sys.exit('self-test: chapter 16 is missing its article card')
    cache16 = (comedy.get('posts_cache') or {}).get('2128862867638157333') or {}
    if (cache16.get('article_title') != 'Sanctuarium, Chapter 16: Hush-Hush'
            or cache16.get('text') or cache16.get('plain_text') or cache16.get('preview_text')):
        sys.exit('self-test: chapter 16 cache kept the raw title or an announcement')
    ch17 = next(ch for ch in comedy_chapters if ch.get('chapter') == 17)
    if ch17.get('title') != 'Sanctuarium, Chapter 17: Round Two' or ch17.get('article_title') != ch17.get('title'):
        sys.exit('self-test: chapter 17 display title was not normalized')
    if ch17.get('arc') != 'sanctuarium' or ch17.get('post_ids') != ['2129246852453163433'] or ch17.get('needs_review'):
        sys.exit('self-test: chapter 17 is not the Round Two announcement in Sanctuarium')
    if ch17.get('article_id') != '2128960499781865472' or ch17.get('cover_url') != 'https://pbs.twimg.com/media/HYuWGgzWAAABb18.jpg':
        sys.exit('self-test: chapter 17 is missing its article card')
    cache17 = (comedy.get('posts_cache') or {}).get('2129246852453163433') or {}
    if (cache17.get('article_title') != 'Sanctuarium, Chapter 17: Round Two'
            or cache17.get('text') or cache17.get('plain_text') or cache17.get('preview_text')):
        sys.exit('self-test: chapter 17 cache kept the raw title or an announcement')
    rendered_comedy = series_arcs(comedy)
    if any(a.get('id') == 'new' or 'not yet placed' in (a.get('title') or '').lower() for a in rendered_comedy):
        sys.exit('self-test: CatholicComedy still has a holding arc')
    _nav, comedy_html, comedy_shown = listing_html(comedy)
    if comedy_shown != 17:
        sys.exit('self-test: CatholicComedy page did not render 17 chapters')
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', 'Santuarium', 'not yet placed'):
        if banned.lower() in comedy_html.lower() and banned != 'Santuarium':
            sys.exit('self-test: CatholicComedy page contains %s' % banned)
        if banned == 'Santuarium' and banned in comedy_html:
            sys.exit('self-test: CatholicComedy page still shows the Santuarium typo')
    if comedy_html.count('Read the article on X') != 17 or comedy_html.count('Announcement post') != 17:
        sys.exit('self-test: CatholicComedy cards are missing article or announcement links')
    if 'Sanctuarium, Chapter 15: Lord Malfoy' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 15')
    if 'sanctuarium-c-15' not in comedy_html:
        sys.exit('self-test: chapter 15 anchor is missing')
    if 'Sanctuarium, Chapter 16: Hush-Hush' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 16')
    if 'sanctuarium-c-16' not in comedy_html:
        sys.exit('self-test: chapter 16 anchor is missing')
    if 'Sanctuarium, Chapter 17: Round Two' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 17')
    if 'sanctuarium-c-17' not in comedy_html:
        sys.exit('self-test: chapter 17 anchor is missing')
    if 'catholiccomedys-malfoid-stories' in comedy_html:
        sys.exit('self-test: Sanctuarium listing still uses the old series id')
    if 'Chapter Fifteen' in comedy_html or 'Book One (Sanctuarium)' in comedy_html:
        sys.exit('self-test: the Book One title was not normalized on the page')
    home_script = home_hash_script(d['series'])
    if "location.replace('sanctuarium/' + h);" not in home_script:
        sys.exit('self-test: home hash script lost Sanctuarium')
    if "h === '#catholiccomedys-malfoid-stories'" not in home_script:
        sys.exit('self-test: home hash script dropped the old Sanctuarium path')
    if "h = '#sanctuarium-' + h.substring(33);" not in home_script:
        sys.exit('self-test: home hash script does not map old chapter anchors')
    redirect = alias_redirect(comedy, 'catholiccomedys-malfoid-stories', site_root(d.get('site') or {}))
    for needle in (
        'rel="canonical" href="https://rguillimanxiii.github.io/malfoid-reader/sanctuarium/"',
        'http-equiv="refresh" content="0; url=../sanctuarium/"',
        'var oldId = "catholiccomedys-malfoid-stories";',
        'var newId = "sanctuarium";',
        "h = '#' + newId + '-' + h.substring(oldId.length + 2);",
        "location.replace('../sanctuarium/' + h);",
        '<title>Sanctuarium</title>',
    ):
        if needle not in redirect:
            sys.exit('self-test: Sanctuarium redirect generator is missing %s' % needle)
    redirect_path = os.path.join(ROOT, 'catholiccomedys-malfoid-stories', 'index.html')
    if not os.path.isfile(redirect_path):
        sys.exit('self-test: old Sanctuarium path has no redirect; run --build')
    if open(redirect_path, encoding='utf-8').read() != redirect:
        sys.exit('self-test: old Sanctuarium path redirect is stale; run --build')
    series_page_path = os.path.join(ROOT, 'sanctuarium', 'index.html')
    if not os.path.isfile(series_page_path):
        sys.exit('self-test: Sanctuarium page is missing; run --build')
    series_html = open(series_page_path, encoding='utf-8').read()
    for needle in (
        '<title>Sanctuarium by @catholic_comedy</title>',
        '<h1>Sanctuarium</h1>',
        'property="og:title" content="Sanctuarium by @catholic_comedy"',
        'name="twitter:title" content="Sanctuarium by @catholic_comedy"',
        'og/sanctuarium.png',
        'Sanctuarium by @catholic_comedy — Malfoid story reader',
        'id="sanctuarium"',
        'id="sanctuarium-c-15"',
        'id="sanctuarium-c-16"',
        'id="sanctuarium-c-17"',
        'id="sanctuarium-sanctuarium"',
    ):
        if needle not in series_html:
            sys.exit('self-test: Sanctuarium page is missing %s' % needle)
    if "CatholicComedy's Malfoid Stories" in series_html or 'CatholicComedy&#x27;s Malfoid Stories' in series_html:
        sys.exit('self-test: Sanctuarium page still uses the old display title')
    home_html = open(INDEX, encoding='utf-8').read()
    if "CatholicComedy's Malfoid Stories" in home_html or 'CatholicComedy&#x27;s Malfoid Stories' in home_html:
        sys.exit('self-test: home page still uses the old display title')
    if 'href="sanctuarium/"' not in home_html:
        sys.exit('self-test: home page does not link to Sanctuarium')

    fresh = {
        'id': 'sanctuarium',
        'title': 'Sanctuarium',
        'kind': 'article',
        'ingest': 'story',
        'author': {'username': 'catholic_comedy', 'id': '1392155728375259143', 'name': 'CatholicComedy'},
        'non_fic_article_titles': [index_title],
        'index_subtitles': {
            '1': 'Unless Someone Else (Nov 19)',
            '9': "The Girl I'm Seeing",
            '13': 'The Ruin (Dec 1)',
        },
        'arcs': [{'id': 'sanctuarium', 'title': SANCTUARIUM_ARC_TITLE}],
        'chapters': [],
        'skipped': {},
    }
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'

    def story_row(pid, aid, title, created, article=True):
        post = {
            'id': pid,
            'author_id': '1392155728375259143',
            'created_at': created,
            'text': 'Announcement caption that must not be stored. ' + secret_body,
        }
        if article:
            post['article'] = {
                'title': title,
                'plain_text': secret_body,
                'preview_text': secret_preview,
                'cover_media': {'url': 'https://pbs.twimg.com/media/%s.jpg' % pid},
            }
            post['entities'] = {'urls': [{
                'expanded_url': 'https://x.com/i/article/%s' % aid}]}
        return (post, {})

    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_stories(fresh, [
            story_row('2128218628822552600', '2128218080056688640', index_title,
                      '2026-12-02T20:03:56.000Z'),
            story_row('9013', '8013', 'Santuarium, Chapter 13', '2026-12-01T14:43:31.000Z'),
            story_row('9009', '8009', 'Santuarium, Chapter 9', '2026-11-27T15:28:01.000Z'),
            story_row('9001', '8001', 'Sanctuarium, Chapter 1', '2026-11-19T18:27:45.000Z'),
            story_row('9004', '8004', 'Sanctuarium, Chapter 4: You Owe Me, Malfoy',
                      '2026-11-22T16:22:14.000Z'),
            story_row('8901', '8801', '', '2026-11-01T00:00:00.000Z', article=False),
            story_row('9101', '8101', 'Another Novel, Chapter 1', '2026-12-03T00:00:00.000Z'),
            story_row('9102', '8102', 'A Colon Tale: Opening', '2026-12-04T00:00:00.000Z'),
            story_row('9015', '8015',
                      'Malfoid, Book One (Sanctuarium): Chapter Fifteen: Lord Malfoy',
                      '2026-12-03T15:17:16.000Z'),
            story_row('9016', '8016',
                      'Malfoid, Book One (Santuarium): Chapter 16: After Easter (Dec 4)',
                      '2026-12-04T15:17:16.000Z'),
        ])
    if chapter_by_post(fresh, '2128218628822552600') is not None:
        sys.exit('self-test: the index article was ingested')
    if any(norm_title(a.get('title') or '') == norm_title(index_title) for a in fresh.get('arcs') or []):
        sys.exit('self-test: the index article started an arc')
    if fresh.get('skipped', {}).get('2128218628822552600', '')[:4] == '' and '2128218628822552600' not in fresh.get('skipped', {}):
        sys.exit('self-test: the index article was not skipped')
    got = [(ch.get('chapter'), ch.get('title'), ch.get('arc')) for ch in fresh['chapters']
           if ch.get('arc') == 'sanctuarium']
    if [row[0] for row in got] != [1, 4, 9, 13, 15, 16]:
        sys.exit('self-test: typo titles were not grouped in chapter order (%s)' % (got,))
    titles = {row[0]: row[1] for row in got}
    if titles[1] != 'Sanctuarium, Chapter 1: Unless Someone Else':
        sys.exit('self-test: index subtitle kept its date or was dropped (%s)' % titles[1])
    if titles[9] != "Sanctuarium, Chapter 9: The Girl I'm Seeing":
        sys.exit('self-test: Santuarium Chapter 9 was not corrected (%s)' % titles[9])
    if titles[13] != 'Sanctuarium, Chapter 13: The Ruin':
        sys.exit('self-test: Santuarium Chapter 13 was not corrected (%s)' % titles[13])
    if titles[4] != 'Sanctuarium, Chapter 4: You Owe Me, Malfoy':
        sys.exit('self-test: a subtitled Sanctuarium title was split on the colon (%s)' % titles[4])
    if titles[15] != 'Sanctuarium, Chapter 15: Lord Malfoy':
        sys.exit('self-test: Book One Chapter Fifteen was not normalized (%s)' % titles.get(15))
    if titles[16] != 'Sanctuarium, Chapter 16: After Easter':
        sys.exit('self-test: Book One Chapter 16 kept a date or the Santuarium typo (%s)' % titles.get(16))
    official15 = 'Malfoid, Book One (Sanctuarium): Chapter Fifteen: Lord Malfoy'
    if any(norm_title(a.get('title') or '') == norm_title(official15) for a in fresh.get('arcs') or []):
        sys.exit('self-test: the Book One title started its own section')
    book = chapter_by_post(fresh, '9015')
    if not book or book.get('arc') != 'sanctuarium' or book.get('needs_review'):
        sys.exit('self-test: Book One chapter 15 was not placed in Sanctuarium')
    if any(ch.get('arc') == 'new' or ch.get('needs_review') for ch in fresh['chapters']):
        sys.exit('self-test: a new story article was segregated for review')
    other = chapter_by_post(fresh, '9101')
    colon = chapter_by_post(fresh, '9102')
    if not other or other.get('arc') in ('sanctuarium', 'new'):
        sys.exit('self-test: another novel did not start its own section')
    other_arc = next(a for a in fresh['arcs'] if a['id'] == other['arc'])
    if other_arc.get('title') != 'Another Novel':
        sys.exit('self-test: Name, Chapter N did not join a section named Name')
    if not colon or colon.get('arc') in ('sanctuarium', 'new', other.get('arc')):
        sys.exit('self-test: a different story did not start its own section')
    if story_prefix(colon.get('title') or '').lower() == 'a colon tale' and colon.get('arc') == 'a-colon-tale':
        sys.exit('self-test: story placement used the colon-prefix arc')
    if chapter_by_post(fresh, '8901') is not None:
        sys.exit('self-test: a non-article was ingested')
    if fresh.get('skipped', {}).get('8901') != 'not an X Article':
        sys.exit('self-test: a non-article was not skipped as not an X Article')
    fresh_blob = json.dumps(fresh)
    if secret_body in fresh_blob or secret_preview in fresh_blob or 'plain_text' in fresh_blob or 'preview_text' in fresh_blob:
        sys.exit('self-test: an article body was stored for CatholicComedy')
    if any(ch.get('text') for ch in fresh['chapters']):
        sys.exit('self-test: an announcement was stored for CatholicComedy')
    _nav, fresh_html, _shown = listing_html(fresh)
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending'):
        if banned in fresh_html:
            sys.exit('self-test: story listing embeds a post (%s)' % banned)

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')
    if json.dumps(comedy_saved.get('chapters'), sort_keys=True) != comedy_chapters_snap:
        sys.exit('self-test: CatholicComedy chapters changed')
    if json.dumps(flirt_saved.get('chapters'), sort_keys=True) != flirt_chapters_snap:
        sys.exit('self-test: Flirt chapters changed')
    if json.dumps(battle_saved.get('chapters'), sort_keys=True) != battle_chapters_snap:
        sys.exit('self-test: BoringBattlecry chapters changed')

    if flirt_saved.get('kind') != 'extracted' or flirt_saved.get('ingest') != 'year':
        sys.exit('self-test: Flirt is not an extracted year series')
    if str((flirt_saved.get('author') or {}).get('id')) != '1531338334852681729':
        sys.exit('self-test: Flirt author id mismatch')
    if flirt_saved.get('source_query') != 'from:DodgerWing -is:retweet':
        sys.exit('self-test: Flirt source_query mismatch')
    if flirt_saved.get('include_in_preview_alt') is False:
        sys.exit('self-test: Flirt is missing from the preview alt')
    assert_no_body(flirt_saved)
    expect_refuse(flirt_saved, lambda s: s['chapters'][0].__setitem__('text', 'x' * 80), 'chapter row text')
    stranger = {
        'id': 'not-copied', 'kind': 'extracted', 'ingest': 'year',
        'chapters': [{'title': 't', 'summary': 's', 'post_ids': ['1']}],
        'posts_cache': {},
    }
    try:
        assert_no_body(stranger)
    except SystemExit:
        pass
    else:
        sys.exit('self-test: a series other than Letters and Flirt was extracted')
    flirt_rows = flirt_saved.get('chapters') or []
    if len(flirt_rows) != 32:
        sys.exit('self-test: expected 32 Flirt chapters, got %d' % len(flirt_rows))
    if [ch.get('chapter') for ch in flirt_rows] != list(range(1, 33)):
        sys.exit('self-test: Flirt chapters are not in chapter order')
    if any(ch.get('arc') != 'year-4' for ch in flirt_rows):
        sys.exit('self-test: a Flirt chapter is outside Year 4')
    if flirt_rows[0].get('title') != 'Year 4, Chapter 1' or flirt_rows[0].get('post_ids') != ['2108657501407433152']:
        sys.exit('self-test: Flirt chapter 1 is not the Year-only post')
    if flirt_rows[-1].get('post_ids') != ['2128181703760044522']:
        sys.exit('self-test: Flirt chapter 32 is not the latest post')
    latest_edits = {
        3: '2109237408558657817',
        4: '2109680916922769738',
        5: '2110063078620659985',
        7: '2110826348084363507',
        16: '2117320610997305538',
        22: '2120599246596620721',
        30: '2126027424450425101',
    }
    by_num = {ch.get('chapter'): ch for ch in flirt_rows}
    for num, pid in latest_edits.items():
        if by_num[num].get('post_ids') != [pid]:
            sys.exit('self-test: Flirt chapter %s is not the latest edit' % num)
    superseded = {
        '2109235223598899490', '2109676338215084387', '2110056334829973573',
        '2110824776197615792', '2110825401417359660', '2117311142544781363',
        '2120592406492192864', '2126026497295053001',
    }
    stored_ids = {pid for ch in flirt_rows for pid in ch.get('post_ids') or []}
    if stored_ids & superseded:
        sys.exit('self-test: a superseded Flirt edit is listed as the chapter')
    if not superseded <= set((flirt_saved.get('skipped') or {})):
        sys.exit('self-test: a superseded Flirt edit was not skipped')
    flirt_blob = json.dumps(flirt_saved)
    if 'plain_text' in flirt_blob or 'preview_text' in flirt_blob:
        sys.exit('self-test: Flirt stored an article body field')
    for ch in flirt_rows:
        if ch.get('text') or len(json.dumps(ch)) > 500:
            sys.exit('self-test: Flirt stored more than a heading caption')
        if len(ch.get('post_ids') or []) != 1:
            sys.exit('self-test: a Flirt quote was attached as a continuation')
    for rec in (flirt_saved.get('posts_cache') or {}).values():
        if rec.get('text') or len(json.dumps(rec)) > 500:
            sys.exit('self-test: Flirt cache stored a post body')
    if series_uses_embed(flirt_saved):
        sys.exit('self-test: Flirt still uses official embeds')
    flirt_side = load_sidecar(flirt_saved)
    if len(flirt_side) != 32:
        sys.exit('self-test: expected 32 Flirt extracts, got %d' % len(flirt_side))
    _nav, flirt_html, flirt_shown = listing_html(flirt_saved)
    if flirt_shown != 32 or '<div class="letter">' in flirt_html:
        sys.exit('self-test: Flirt contents page is not a chapter list')
    if flirt_html.count('href="year-4/chapter-') != 32:
        sys.exit('self-test: Flirt contents page does not link every chapter')
    for banned in ('<blockquote', 'tw-pending', 'widgets.js', 'twitter-tweet', 'Read the article on X', 'Original post on X'):
        if banned in flirt_html:
            sys.exit('self-test: Flirt listing still embeds (%s)' % banned)
    if 'flirt-c-4-1' not in flirt_html or 'flirt-c-4-32' not in flirt_html:
        sys.exit('self-test: Flirt year anchors are missing')
    if 'href="year-4/chapter-1/"' not in flirt_html or 'href="year-4/chapter-32/"' not in flirt_html:
        sys.exit('self-test: Flirt chapter slugs are missing')
    if 'id="flirt-year-4"' not in flirt_html:
        sys.exit('self-test: Flirt Year section is missing')
    flirt_script = entry_redirect_script(flirt_saved)
    if '"flirt-c-4-1": "year-4/chapter-1/"' not in flirt_script or '"flirt-c-4-32": "year-4/chapter-32/"' not in flirt_script:
        sys.exit('self-test: Flirt chapter anchors do not redirect')
    flirt_page_path = os.path.join(ROOT, 'flirt', 'index.html')
    if not os.path.isfile(flirt_page_path):
        sys.exit('self-test: flirt/index.html is missing; run --build')
    flirt_page = open(flirt_page_path, encoding='utf-8').read()
    if flirt_html not in flirt_page or flirt_script not in flirt_page:
        sys.exit('self-test: flirt/index.html is stale; run --build')
    for banned in ('platform.twitter.com/widgets.js', '<blockquote', 'tw-pending', '<div class="letter">'):
        if banned in flirt_page:
            sys.exit('self-test: Flirt contents page still carries an extract (%s)' % banned)
    flirt_ordered = ordered_entries(flirt_saved)
    if [slug for _ch, _label, slug in flirt_ordered] != ['year-4/chapter-%d' % n for n in range(1, 33)]:
        sys.exit('self-test: Flirt entry slugs are not year-4/chapter-1 through chapter-32')
    flirt_rendered = []
    for ch, _label, slug in flirt_ordered:
        entry_path = os.path.join(ROOT, 'flirt', slug, 'index.html')
        if not os.path.isfile(entry_path):
            sys.exit('self-test: missing Flirt entry page %s' % slug)
        entry_page = open(entry_path, encoding='utf-8').read()
        if entry_page.count('<div class="letter">') != 1 or entry_page.count('Original post on X') != 1:
            sys.exit('self-test: Flirt entry %s is not one extract with one original-post link' % slug)
        assert_credit_embed(entry_page, flirt_saved, ch.get('post_ids') or [], 'flirt/%s' % slug)
        if 'tw-pending' in entry_page:
            sys.exit('self-test: Flirt entry %s lazy-loads the credit embed' % slug)
        if 'white-space:pre-wrap' not in entry_page:
            sys.exit('self-test: Flirt extract is not pre-wrap')
        if 'href="../../">Flirt</a>' not in entry_page:
            sys.exit('self-test: Flirt entry %s does not link back to the series' % slug)
        divs = re.findall(r'<div class="letter">(.*?)</div>', entry_page, re.S)
        flirt_rendered.append(html.unescape(divs[0]))
    ch1_page = open(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-1', 'index.html'), encoding='utf-8').read()
    ch32_page = open(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-32', 'index.html'), encoding='utf-8').read()
    if 'href="../../year-4/chapter-2/"' not in ch1_page or '← Chapter' in ch1_page:
        sys.exit('self-test: Flirt chapter 1 neighbors are wrong')
    if 'href="../../year-4/chapter-31/"' not in ch32_page or 'Chapter 33' in ch32_page:
        sys.exit('self-test: Flirt chapter 32 neighbors are wrong')
    note_mark = re.compile(
        r"(?im)\bpatreon\b|https://t\.co/|^\s*(?:a/n\b|an:\s|a\.n\.(?:\s|$)|author'?s note\b)|(?:^|\s)#[A-Za-z0-9_]+"
    )
    flirt_lengths = []
    for i, ch in enumerate(flirt_rows):
        pid = ch['post_ids'][0]
        rec = flirt_side.get(pid)
        num = ch.get('chapter')
        if rec is None or rec.get('text_source') != 'note_tweet':
            sys.exit('self-test: Flirt chapter %s has no note_tweet extract' % num)
        note = rec.get('text') or ''
        offset = int(rec.get('body_offset') or 0)
        if YEAR_HEADING_RE.search(note[:offset]) is None or '#Malfoid' not in note[:offset]:
            sys.exit('self-test: Flirt chapter %s heading was not dropped by body_offset' % num)
        raw = letter_body(note, offset)
        cleaned = clean_flirt_extract(raw, rec.get('entities_urls') or [])
        if not raw.startswith(cleaned):
            sys.exit('self-test: Flirt chapter %s extract is not the de-headed note' % num)
        if clean_flirt_extract(raw[len(cleaned):], rec.get('entities_urls') or []).strip():
            sys.exit('self-test: Flirt chapter %s dropped prose' % num)
        if flirt_rendered[i] != cleaned:
            sys.exit('self-test: Flirt chapter %s page text does not match the extract (%d vs %d)'
                     % (num, len(flirt_rendered[i]), len(cleaned)))
        if note_mark.search(cleaned):
            sys.exit('self-test: Flirt chapter %s still has a hashtag or author note' % num)
        flirt_lengths.append(len(cleaned))
    if flirt_lengths[0] != len(letter_body(
            flirt_side[flirt_rows[0]['post_ids'][0]].get('text'),
            flirt_side[flirt_rows[0]['post_ids'][0]].get('body_offset') or 0)):
        sys.exit('self-test: Flirt chapter 1 was truncated')
    ch32_rec = flirt_side[flirt_rows[-1]['post_ids'][0]]
    ch32_raw = letter_body(ch32_rec.get('text'), ch32_rec.get('body_offset') or 0)
    if flirt_lengths[-1] >= len(ch32_raw) or not ch32_raw.startswith(flirt_rendered[-1]):
        sys.exit('self-test: Flirt chapter 32 trailing note was not removed, or the prose was cut')
    ch32_expanded = ' '.join((u.get('expanded_url') or '') for u in (ch32_rec.get('entities_urls') or []))
    if 'patreon.com' not in ch32_expanded or '/status/' not in ch32_expanded:
        sys.exit('self-test: Flirt chapter 32 did not keep both trailing link entities')
    if "location.replace('flirt/' + h);" not in home_hash_script(d['series']):
        sys.exit('self-test: home hash script lost Flirt')

    sentinel = 'SENTINEL_BODY_MUST_NOT_BE_STORED'
    quote_body = 'QUOTED_BODY_MUST_NOT_BE_ATTACHED'
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'

    def year_post(pid, created, note, text=None, refs=None, edits=None, article=False):
        post = {
            'id': str(pid),
            'author_id': '1531338334852681729',
            'created_at': created,
            'text': text if text is not None else note[:120],
            'note_tweet': {'text': note},
            'edit_history_post_ids': [str(x) for x in (edits or [pid])],
        }
        if refs:
            post['referenced_tweets'] = refs
        if article:
            post['article'] = {
                'title': 'Not an article chapter',
                'plain_text': secret_body,
                'preview_text': secret_preview,
            }
        return (post, {})

    ch1 = ("#Malfoid #HarryPotter #Fanfiction\n\nYear 4\n\n---\n\n" + sentinel)
    note_only = (
        "#Malfoid\n\n" + ("author note " * 30) + "\n---\n\nYear 4\n\nChapter 19\n\n---\n\n" + sentinel
    )
    if YEAR_HEADING_RE.search(note_only[:280]) is not None:
        sys.exit('self-test: truncated text was enough for a long author note')
    if year_heading({'text': note_only[:280], 'note_tweet': {'text': note_only}}) != (4, 19, 'Year 4, Chapter 19'):
        sys.exit('self-test: note_tweet Year/Chapter heading was not read')
    if letter_heading({'text': ch1})[0]:
        sys.exit('self-test: a Flirt heading matched Letters')
    routed = guess_series(d, {'text': ch1, 'note_tweet': {'text': ch1}})
    if not routed or routed.get('id') != 'flirt':
        sys.exit('self-test: a Year heading was not routed to Flirt')
    if year_heading({'text': 'Letters to my cousin - Part 3\n\nDear cousin'})[0] is not None:
        sys.exit('self-test: a Letters heading matched Flirt')
    implied = year_heading({'note_tweet': {'text': ch1}})
    if implied != (4, 1, 'Year 4, Chapter 1'):
        sys.exit('self-test: Year with no Chapter line was not chapter 1 (%s)' % (implied,))
    tight = year_heading({'text': '#Malfoid\n\nYear 4\nChapter 14\n---\n' + sentinel})
    if tight != (4, 14, 'Year 4, Chapter 14'):
        sys.exit('self-test: a missing blank line before the rule did not match (%s)' % (tight,))
    noted = year_heading({'text': "#Malfoid\n\nHappy Halloween! Please enjoy.\n---\n\nYear 4\n\nChapter 15\n\n---\n" + sentinel})
    if noted != (4, 15, 'Year 4, Chapter 15'):
        sys.exit('self-test: an author note was used as the Flirt title (%s)' % (noted,))
    if year_heading({'text': '#Malfoid\n\nJust a one-shot.'})[0] is not None:
        sys.exit('self-test: a bare #Malfoid post matched a chapter')

    fresh_year = {
        'id': 'flirt-trial',
        'title': 'Flirt',
        'kind': 'embed',
        'ingest': 'year',
        'author': {'username': 'DodgerWing', 'id': '1531338334852681729', 'name': 'DodgerWing'},
        'arcs': [],
        'chapters': [],
        'skipped': {},
    }
    # created_at and id order disagree with chapter order. Year 5 is the earliest.
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_years(fresh_year, [
            year_post('50', '2025-01-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 5\n\nChapter 1\n\n---\n\n' + sentinel),
            year_post('300', '2026-01-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 10\n\n---\n\n' + sentinel),
            year_post('100', '2026-06-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 2\n\n---\n\n' + sentinel,
                      refs=[{'type': 'quoted', 'id': '500'}]),
            year_post('500', '2026-12-01T00:00:00.000Z', ch1),
            year_post('900', '2026-12-02T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\nChapter 4.5\n---\n' + sentinel),
            year_post('77', '2026-11-05T00:00:00.000Z', note_only, text=note_only[:280]),
            year_post('14', '2026-10-29T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\nChapter 14\n---\n' + sentinel),
            year_post('15', '2026-10-31T00:00:00.000Z',
                      '#Malfoid\n\nHappy Halloween! Please enjoy.\n---\n\nYear 4\n\nChapter 15\n\n---\n' + sentinel),
            year_post('23', '2026-11-12T00:00:00.000Z',
                      '#Malfoid\n\nMore is on my Patreon.\n---\n\nYear 4\n\nChapter 23\n\n---\n' + sentinel,
                      article=True),
            year_post('701', '2026-08-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 7\n\n---\n' + sentinel,
                      edits=['701', '702', '703']),
            year_post('40', '2026-07-01T00:00:00.000Z',
                      '#Malfoid\n\nChapter 40 of Flirt is up on Patreon.'),
            year_post('41', '2026-07-02T00:00:00.000Z',
                      '#Malfoid\n\nDelinquent Harry kept walking.'),
            year_post('42', '2026-07-03T00:00:00.000Z',
                      '#Malfoid\n\nKissing Booth, a one-shot.'),
            year_post('43', '2026-07-04T00:00:00.000Z',
                      '#Malfoid\n\nSorry, no chapter today.'),
            year_post('44', '2026-07-05T00:00:00.000Z', '#Malfoid'),
            year_post('45', '2026-07-06T00:00:00.000Z',
                      '#Malfoid\n\nA thought.\n\n' + quote_body,
                      refs=[{'type': 'quoted', 'id': '500'}]),
        ])
    got_year = [(ch.get('arc'), ch.get('chapter'), ch.get('post_ids')) for ch in fresh_year['chapters']]
    expect_year = [
        ('year-4', 1, ['500']),
        ('year-4', 2, ['100']),
        ('year-4', 4.5, ['900']),
        ('year-4', 7, ['703']),
        ('year-4', 10, ['300']),
        ('year-4', 14, ['14']),
        ('year-4', 15, ['15']),
        ('year-4', 19, ['77']),
        ('year-4', 23, ['23']),
        ('year-5', 1, ['50']),
    ]
    # 4.5 is stored as the string from stored_chapter when it contains a dot.
    expect_year[2] = ('year-4', '4.5', ['900'])
    if got_year != expect_year:
        sys.exit('self-test: Year chapters were not placed by chapter number (%s)' % (got_year,))
    if [a['id'] for a in fresh_year['arcs']] != ['year-4', 'year-5']:
        sys.exit('self-test: Year arcs were not ordered by year')
    ch15 = chapter_by_post(fresh_year, '15')
    if not ch15 or ch15.get('title') != 'Year 4, Chapter 15':
        sys.exit('self-test: an author note became the chapter title')
    if ch15.get('text') or sentinel in json.dumps(fresh_year) or quote_body in json.dumps(fresh_year):
        sys.exit('self-test: a Flirt body or quote was stored')
    if secret_body in json.dumps(fresh_year) or secret_preview in json.dumps(fresh_year):
        sys.exit('self-test: an article body was stored on a Year chapter')
    ch2 = chapter_by_post(fresh_year, '100')
    if not ch2 or ch2.get('post_ids') != ['100']:
        sys.exit('self-test: quoting the previous chapter dropped the post or attached the quote')
    if chapter_by_post(fresh_year, '40') or chapter_by_post(fresh_year, '41') or chapter_by_post(fresh_year, '42'):
        sys.exit('self-test: a non-chapter #Malfoid post was ingested')
    if chapter_by_post(fresh_year, '43') or chapter_by_post(fresh_year, '44') or chapter_by_post(fresh_year, '45'):
        sys.exit('self-test: a scheduling post, bare tag, or quote-only post was ingested')
    skipped_why = fresh_year.get('skipped') or {}
    if skipped_why.get('40') != 'Patreon announcement, not a chapter':
        sys.exit('self-test: a Patreon Flirt announcement was not skipped')
    if skipped_why.get('41') != 'not a Flirt chapter':
        sys.exit('self-test: Delinquent Harry was not skipped')
    if skipped_why.get('42') != 'not a Year/Chapter' or skipped_why.get('44') != 'not a Year/Chapter':
        sys.exit('self-test: a non-chapter #Malfoid post was not skipped')
    if skipped_why.get('43') != 'scheduling or apology post, not a chapter':
        sys.exit('self-test: a scheduling post was not skipped')
    if skipped_why.get('45') != 'quote post (not a Year/Chapter)':
        sys.exit('self-test: a quote that is not a chapter was treated as a chapter')
    if '701' not in skipped_why or '702' not in skipped_why:
        sys.exit('self-test: earlier edits were not skipped')
    if chapter_by_post(fresh_year, '703') is None:
        sys.exit('self-test: the latest edit id was not stored')
    _nav, trial_html, _shown = listing_html(fresh_year)
    if sentinel in trial_html or quote_body in trial_html or '<blockquote' not in trial_html:
        sys.exit('self-test: the Year listing copied a body or skipped the embed')
    if 'needs_review' in json.dumps(fresh_year['chapters']):
        sys.exit('self-test: a first Year placement was held for review')
    if os.path.exists(os.path.join(ROOT, 'flirt-trial', 'letters.json')):
        sys.exit('self-test: the embed placement trial wrote a sidecar')
    plug = (
        '#Malfoid #HarryPotter\n\n'
        'Happy Halloween! Please enjoy.\n---\n\n'
        'Year 4\n\nChapter 2\n\n---\n\n'
        + sentinel + '\n\n'
        '---\n\n'
        'https://t.co/AAAAAAAAAA\n'
        'Check it out on my Patreon and join if you want more of this! Thank you!'
    )
    plug_post = {
        'id': '2',
        'text': plug[:120],
        'note_tweet': {
            'text': plug,
            'entities': {'urls': [{
                'url': 'https://t.co/AAAAAAAAAA',
                'expanded_url': 'https://www.patreon.com/AndrewJTalon/posts/example',
            }]},
        },
        'edit_history_post_ids': ['2'],
    }
    plug_rec = build_year_record(fresh_year, plug_post, {}, 4, 2)
    plug_body = clean_flirt_extract(
        letter_body(plug_rec['text'], plug_rec['body_offset']), plug_rec['entities_urls'])
    if plug_body != sentinel or '#Malfoid' in plug_body or 'Halloween' in plug_body:
        sys.exit('self-test: Flirt extract kept a heading, hashtag, or author note')
    if 'patreon' in plug_body.lower() or 't.co' in plug_body or '---' in plug_body:
        sys.exit('self-test: Flirt extract cleaning left an end note')
    glued = clean_flirt_extract(
        'The last sentence stays.\n\nhttps://t.co/BBBBBBBBBB https://t.co/CCCCCCCCCC',
        [
            {'url': 'https://t.co/BBBBBBBBBB', 'expanded_url': 'https://x.com/DodgerWing/status/1'},
            {'url': 'https://t.co/CCCCCCCCCC', 'expanded_url': 'https://www.patreon.com/x'},
        ])
    if glued != 'The last sentence stays.':
        sys.exit('self-test: a trailing link glued to the last sentence was not removed')
    kept = 'One scene.\n\n---\n\nThe next scene.'
    if clean_flirt_extract(kept, []) != kept:
        sys.exit('self-test: an internal scene break was removed')
    whole = 'The whole chapter stays.\n\nThe last line stays.'
    if clean_flirt_extract(whole, []) != whole:
        sys.exit('self-test: a chapter with no end note was truncated')
    if sentinel in json.dumps(plug_rec.get('heading')):
        sys.exit('self-test: the Flirt heading caption included the chapter')

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')
    if json.dumps(comedy_saved.get('chapters'), sort_keys=True) != comedy_chapters_snap:
        sys.exit('self-test: CatholicComedy chapters changed')
    if json.dumps(battle_saved.get('chapters'), sort_keys=True) != battle_chapters_snap:
        sys.exit('self-test: BoringBattlecry chapters changed')

    battle = battle_saved
    if battle.get('ingest') != 'prefix' or battle.get('kind') != 'article':
        sys.exit('self-test: BoringBattlecry series is not an article prefix series')
    if str((battle.get('author') or {}).get('id')) != '1565617877180375042':
        sys.exit('self-test: BoringBattlecry author id mismatch')
    if (battle.get('author') or {}).get('username') != 'BoringBattlecry':
        sys.exit('self-test: BoringBattlecry username mismatch')
    if battle.get('source_query') != 'from:BoringBattlecry -is:retweet':
        sys.exit('self-test: BoringBattlecry source_query mismatch')
    if battle.get('include_in_preview_alt') is False:
        sys.exit('self-test: BoringBattlecry is missing from the preview alt')
    if battle.get('non_fic_article_titles') not in ([], None):
        sys.exit('self-test: BoringBattlecry non_fic_article_titles is not empty')
    if battle.get('newest_post_id') != '2128321373676154992':
        sys.exit('self-test: BoringBattlecry newest_post_id is not the latest article')
    battle_rows = battle.get('chapters') or []
    if len(battle_rows) != 20:
        sys.exit('self-test: expected 20 BoringBattlecry articles, got %d' % len(battle_rows))
    battle_expect = [
        ('Missed Opportunity', '2115502100440617297', '2115492698559741952', 'Missed Opportunity'),
        ('Properly', '2116213114936971646', '2116211264095461376', 'Properly'),
        ('Part 1.5 of "Properly"', '2119857310864494647', '2119856821686947840', 'Properly'),
        ('I will be home by six', '2117473350230376565', '2117465677837582336', 'I will be home by six'),
        ('Yearning is a two way street', '2119147300907819163', '2119146624408776704', 'Yearning is a two way street'),
        ('Unfinished Story -- Before you go', '2121908440469504186', '2121907442120265728', 'Unfinished Story'),
        ('Stay a while, part 1', '2122675249569247718', '2122672680893558784', 'Stay a while'),
        ('Stay a while, part 2', '2122675490070671545', '2122673064181657600', 'Stay a while'),
        ('The long way home', '2123151509945045032', '2123148194372546560', 'The long way home'),
        ('Settling in, part 1', '2124385906031222895', '2124383382507331584', 'Settling in'),
        ('Settling in, part 2', '2124386015397707789', '2124383624988426240', 'Settling in'),
        ('Settling in, part 3', '2124386095810965624', '2124383827061514240', 'Settling in'),
        ('An Average Sunday -- Part 1: Breakfast and the Burrow', '2126576964949483944', '2126574416553291776', 'An Average Sunday'),
        ('An Average Sunday -- Part 2: The Great Conspiracy', '2126672315224097058', '2126671880237002752', 'An Average Sunday'),
        ('An Average Sunday - Part 3: Lily and Her Three Gentlemen', '2126772572503093704', '2126772237017444353', 'An Average Sunday'),
        ('An Average Sunday - Part 4: Seven Gowns and a Few Secrets', '2126963559171035466', '2126962705097441280', 'An Average Sunday'),
        ('An Average Sunday - Part V: Recalculating', '2127069085049467032', '2127068370046492672', 'An Average Sunday'),
        ('An Average Sunday - Part VI: Home at last', '2127333144386802099', '2127332678626107392', 'An Average Sunday'),
        ('An Ordinary Sunday - Epilogue', '2127341490556780637', '2127340797745909760', 'An Average Sunday'),
        ("In Merlin's Name", '2128321373676154992', '2128320085815144448', "In Merlin's Name"),
    ]
    arc_title = {a.get('id'): a.get('title') for a in battle.get('arcs') or []}
    got_battle = [
        (ch.get('title'), (ch.get('post_ids') or [None])[0], ch.get('article_id'),
         arc_title.get(ch.get('arc')))
        for ch in battle_rows]
    if got_battle != battle_expect:
        sys.exit('self-test: BoringBattlecry reading order or sections are wrong')
    section_counts = []
    for arc in battle.get('arcs') or []:
        n = sum(1 for ch in battle_rows if ch.get('arc') == arc.get('id'))
        if n:
            section_counts.append((arc.get('title'), n))
    expect_sections = [
        ('Missed Opportunity', 1), ('Properly', 2), ('I will be home by six', 1),
        ('Yearning is a two way street', 1), ('Unfinished Story', 1), ('Stay a while', 2),
        ('The long way home', 1), ('Settling in', 3), ('An Average Sunday', 7),
        ("In Merlin's Name", 1),
    ]
    if section_counts != expect_sections:
        sys.exit('self-test: BoringBattlecry sections are %s' % (section_counts,))
    if any(ch.get('needs_review') or ch.get('arc') == 'new' or ch.get('text') for ch in battle_rows):
        sys.exit('self-test: a BoringBattlecry article was held for review or stored a body')
    battle_blob = json.dumps(battle)
    if 'plain_text' in battle_blob or 'preview_text' in battle_blob:
        sys.exit('self-test: BoringBattlecry stored an article body field')
    for ch in battle_rows:
        if ch.get('kind') == 'embed' or not ch.get('article_url') or not ch.get('cover_url'):
            sys.exit('self-test: a BoringBattlecry card is missing its article link or cover')
        if ch.get('article_title') != ch.get('title'):
            sys.exit('self-test: a BoringBattlecry display title is not the official title')
    for rec in (battle.get('posts_cache') or {}).values():
        if rec.get('text') or 'plain_text' in rec or 'preview_text' in rec:
            sys.exit('self-test: BoringBattlecry cache stored a post body')
    rendered_battle = series_arcs(battle)
    if any(a.get('id') == 'new' or 'not yet placed' in (a.get('title') or '').lower() for a in rendered_battle):
        sys.exit('self-test: BoringBattlecry still has a holding arc')
    _nav, battle_html, battle_shown = listing_html(battle)
    if battle_shown != 20:
        sys.exit('self-test: BoringBattlecry page did not render 20 articles')
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', 'not yet placed'):
        if banned.lower() in battle_html.lower():
            sys.exit('self-test: BoringBattlecry page contains %s' % banned)
    if battle_html.count('Read the article on X') != 20 or battle_html.count('Announcement post') != 20:
        sys.exit('self-test: BoringBattlecry cards are missing article or announcement links')
    sunday_at = battle_html.find('An Average Sunday - Part VI: Home at last')
    epilogue_at = battle_html.find('An Ordinary Sunday - Epilogue')
    merlin_at = battle_html.find('In Merlin')
    if sunday_at < 0 or epilogue_at < sunday_at or merlin_at < epilogue_at:
        sys.exit('self-test: the epilogue is not in An Average Sunday before In Merlin\'s Name')
    if 'id="boringbattlecrys-malfoid-stories-stay-a-while"' not in battle_html:
        sys.exit('self-test: Stay a while is not its own section')
    if 'id="boringbattlecrys-malfoid-stories-settling-in"' not in battle_html:
        sys.exit('self-test: Settling in is not its own section')
    if 'id="boringbattlecrys-malfoid-stories-unfinished-story"' not in battle_html:
        sys.exit('self-test: Unfinished Story is not its own section')
    if 'boringbattlecrys-malfoid-stories/' not in home_hash_script(d['series']):
        sys.exit('self-test: home hash script lost BoringBattlecry')
    for title, name in (
        ('Missed Opportunity', 'Missed Opportunity'),
        ('Part 1.5 of "Properly"', 'Properly'),
        ('Unfinished Story -- Before you go', 'Unfinished Story'),
        ('Stay a while, part 2', 'Stay a while'),
        ('An Average Sunday - Part V: Recalculating', 'An Average Sunday'),
        ('An Ordinary Sunday - Epilogue', 'An Average Sunday'),
        ('An Ordinary Sunday — Part VII: Later', 'An Average Sunday'),
        ('Part 2 of "Properly"', 'Properly'),
        ("In Merlin's Name", "In Merlin's Name"),
        ('A Brand New Tale', 'A Brand New Tale'),
    ):
        if prefix_story_name(title) != name:
            sys.exit('self-test: story prefix of %r was %r' % (title, prefix_story_name(title)))

    fresh_prefix = {
        'id': 'boringbattlecry-trial',
        'title': "BoringBattlecry's Malfoid Stories",
        'kind': 'article',
        'ingest': 'prefix',
        'author': {'username': 'BoringBattlecry', 'id': '1565617877180375042', 'name': 'Boring Battlecry'},
        'non_fic_article_titles': [],
        'arcs': [],
        'chapters': [],
        'skipped': {},
    }
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'
    announce = 'ANNOUNCEMENT_CAPTION_MUST_NOT_BE_STORED'

    def prefix_row(pid, aid, title, created, article=True, repost=False):
        post = {
            'id': pid,
            'author_id': '1565617877180375042',
            'created_at': created,
            'text': announce + ' ' + secret_body,
        }
        if repost:
            post['referenced_tweets'] = [{'type': 'retweeted', 'id': '1'}]
        if article and not repost:
            post['article'] = {
                'title': title,
                'plain_text': secret_body,
                'preview_text': secret_preview,
                'cover_media': {'url': 'https://pbs.twimg.com/media/%s.jpg' % pid},
            }
            post['entities'] = {'urls': [{
                'expanded_url': 'https://x.com/i/article/%s' % aid}]}
        elif not article:
            post['note_tweet'] = {'text': secret_body}
        return (post, {})

    scrambled = [
        prefix_row('2128321373676154992', '2128320085815144448', "In Merlin's Name", '2026-12-03T02:52:12.000Z'),
        prefix_row('2119857310864494647', '2119856821686947840', 'Part 1.5 of "Properly"', '2026-11-09T18:19:02.000Z'),
        prefix_row('2127341490556780637', '2127340797745909760', 'An Ordinary Sunday - Epilogue', '2026-11-30T09:58:30.000Z'),
        prefix_row('2115502100440617297', '2115492698559741952', 'Missed Opportunity', '2026-10-28T17:52:59.000Z'),
        prefix_row('2122675490070671545', '2122673064181657600', 'Stay a while, part 2', '2026-11-17T12:57:28.000Z'),
        prefix_row('2121908440469504186', '2121907442120265728', 'Unfinished Story -- Before you go', '2026-11-15T10:09:30.000Z'),
        prefix_row('2116213114936971646', '2116211264095461376', 'Properly', '2026-10-30T16:58:18.000Z'),
        prefix_row('2124386095810965624', '2124383827061514240', 'Settling in, part 3', '2026-11-22T06:14:49.000Z'),
        prefix_row('2126576964949483944', '2126574416553291776', 'An Average Sunday -- Part 1: Breakfast and the Burrow', '2026-11-28T07:20:32.000Z'),
        prefix_row('2127333144386802099', '2127332678626107392', 'An Average Sunday - Part VI: Home at last', '2026-11-30T09:25:20.000Z'),
        prefix_row('2117473350230376565', '2117465677837582336', 'I will be home by six', '2026-11-03T04:26:02.000Z'),
        prefix_row('2124385906031222895', '2124383382507331584', 'Settling in, part 1', '2026-11-22T06:14:03.000Z'),
        prefix_row('2123151509945045032', '2123148194372546560', 'The long way home', '2026-11-18T20:29:00.000Z'),
        prefix_row('2127069085049467032', '2127068370046492672', 'An Average Sunday - Part V: Recalculating', '2026-11-29T15:56:03.000Z'),
        prefix_row('2119147300907819163', '2119146624408776704', 'Yearning is a two way street', '2026-11-07T19:17:43.000Z'),
        prefix_row('2122675249569247718', '2122672680893558784', 'Stay a while, part 1', '2026-11-17T12:56:31.000Z'),
        prefix_row('2126772572503093704', '2126772237017444353', 'An Average Sunday - Part 3: Lily and Her Three Gentlemen', '2026-11-28T20:17:49.000Z'),
        prefix_row('2124386015397707789', '2124383624988426240', 'Settling in, part 2', '2026-11-22T06:14:29.000Z'),
        prefix_row('2126963559171035466', '2126962705097441280', 'An Average Sunday - Part 4: Seven Gowns and a Few Secrets', '2026-11-29T08:56:44.000Z'),
        prefix_row('2126672315224097058', '2126671880237002752', 'An Average Sunday -- Part 2: The Great Conspiracy', '2026-11-28T13:39:26.000Z'),
        prefix_row('2115105982346915903', '0', 'Yearning is a two way street', '2026-10-27T15:38:57.000Z', article=False),
        prefix_row('2123303028216234264', '0', '', '2026-11-19T06:31:05.000Z', article=False, repost=True),
    ]
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_prefix(fresh_prefix, scrambled)
    fresh_arc_title = {a.get('id'): a.get('title') for a in fresh_prefix.get('arcs') or []}
    fresh_got = [
        (ch.get('title'), (ch.get('post_ids') or [None])[0], ch.get('article_id'),
         fresh_arc_title.get(ch.get('arc')))
        for ch in fresh_prefix['chapters']]
    if fresh_got != battle_expect:
        sys.exit('self-test: a scrambled BoringBattlecry ingest did not rebuild the ten sections')
    if chapter_by_post(fresh_prefix, '2115105982346915903') or chapter_by_post(fresh_prefix, '2123303028216234264'):
        sys.exit('self-test: a non-article was ingested for BoringBattlecry')
    if fresh_prefix.get('skipped', {}).get('2115105982346915903') != 'not an X Article':
        sys.exit('self-test: a note_tweet was not skipped as not an X Article')
    if fresh_prefix.get('skipped', {}).get('2123303028216234264') != 'repost':
        sys.exit('self-test: a repost was not skipped')
    fresh_blob = json.dumps(fresh_prefix)
    if secret_body in fresh_blob or secret_preview in fresh_blob or announce in fresh_blob or 'plain_text' in fresh_blob:
        sys.exit('self-test: an article body or announcement was stored for BoringBattlecry')
    if any(ch.get('arc') == 'new' or ch.get('needs_review') for ch in fresh_prefix['chapters']):
        sys.exit('self-test: a new BoringBattlecry article was segregated for review')
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_prefix(fresh_prefix, [
            prefix_row('3001', '4001', 'Stay a while, part 3', '2026-12-04T00:00:00.000Z'),
            prefix_row('3002', '4002', 'An Ordinary Sunday - Part VII: Later', '2026-12-04T01:00:00.000Z'),
            prefix_row('3003', '4003', 'Part 2 of "Properly"', '2026-12-04T02:00:00.000Z'),
            prefix_row('3004', '4004', 'Unfinished Story -- The next day', '2026-12-04T03:00:00.000Z'),
            prefix_row('3005', '4005', 'Settling in, part 4', '2026-12-04T04:00:00.000Z'),
            prefix_row('3006', '4006', 'A Brand New Tale', '2026-12-04T05:00:00.000Z'),
            prefix_row('3007', '4007', '', '2026-12-04T06:00:00.000Z', article=False),
        ])
    def prefix_arc(pid):
        ch = chapter_by_post(fresh_prefix, pid)
        if not ch:
            return None
        return fresh_arc_title_of(ch.get('arc'))
    def fresh_arc_title_of(arc_id):
        for a in fresh_prefix.get('arcs') or []:
            if a.get('id') == arc_id:
                return a.get('title')
        return None
    if prefix_arc('3001') != 'Stay a while' or prefix_arc('3005') != 'Settling in':
        sys.exit('self-test: a sequel part did not stay in its own section')
    if prefix_arc('3002') != 'An Average Sunday':
        sys.exit('self-test: a later Ordinary Sunday part left An Average Sunday')
    if prefix_arc('3003') != 'Properly':
        sys.exit('self-test: Part N of "Properly" did not join Properly')
    if prefix_arc('3004') != 'Unfinished Story':
        sys.exit('self-test: an Unfinished Story sequel was merged into Stay a while')
    if prefix_arc('3006') != 'A Brand New Tale':
        sys.exit('self-test: an unmatched title did not start its own section')
    if fresh_prefix['arcs'][-1].get('title') != 'A Brand New Tale':
        sys.exit('self-test: a new story section was not added at the end')
    if chapter_by_post(fresh_prefix, '3007') is not None:
        sys.exit('self-test: a later non-article was ingested')
    if any(ch.get('arc') == 'new' or ch.get('needs_review') for ch in fresh_prefix['chapters']):
        sys.exit('self-test: a future BoringBattlecry article was segregated for review')
    stay = [ch.get('title') for ch in fresh_prefix['chapters'] if fresh_arc_title_of(ch.get('arc')) == 'Stay a while']
    if stay != ['Stay a while, part 1', 'Stay a while, part 2', 'Stay a while, part 3']:
        sys.exit('self-test: Stay a while did not keep its own parts in order')
    sunday = [ch.get('title') for ch in fresh_prefix['chapters'] if fresh_arc_title_of(ch.get('arc')) == 'An Average Sunday']
    if sunday[-1] != 'An Ordinary Sunday - Part VII: Later' or 'An Ordinary Sunday - Epilogue' not in sunday:
        sys.exit('self-test: the epilogue was not kept with An Average Sunday')
    if 'needs_review' in buf.getvalue() or 'arc "new"' in buf.getvalue():
        sys.exit('self-test: prefix placement still reports a holding arc')
    _nav, prefix_html, _shown = listing_html(fresh_prefix)
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', secret_body):
        if banned in prefix_html:
            sys.exit('self-test: prefix listing embeds a post or copies a body')

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')
    if json.dumps(comedy_saved.get('chapters'), sort_keys=True) != comedy_chapters_snap:
        sys.exit('self-test: CatholicComedy chapters changed')
    if json.dumps(flirt_saved.get('chapters'), sort_keys=True) != flirt_chapters_snap:
        sys.exit('self-test: Flirt chapters changed')
    if json.dumps(battle_saved.get('chapters'), sort_keys=True) != battle_chapters_snap:
        sys.exit('self-test: BoringBattlecry chapters changed')

    love_fresh = {
        'id': 'love-review-trial',
        'kind': 'article',
        'ingest': 'article',
        'arcs': [{'id': 'book1', 'title': 'Book 1'}, {'id': 'book2', 'title': 'Book 2'}],
        'chapters': [{
            'arc': 'book1', 'chapter': 1, 'post_ids': ['1'],
            'title': 'Chapter 1', 'summary': 'old', 'text': 'old',
        }],
        'skipped': {},
    }
    long_reply = 'This reply continues the chapter. ' * 12
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_articles(love_fresh, [
            ({
                'id': '8001',
                'created_at': '2026-12-04T00:00:00.000Z',
                'text': 'Chapter 16 is up.',
                'article': {'rest_id': '8101', 'title': 'Love at Second Sight Chapter 16'},
            }, {}),
            ({
                'id': '8002',
                'created_at': '2026-12-04T01:00:00.000Z',
                'text': long_reply,
                'referenced_tweets': [{'type': 'replied_to', 'id': '1'}],
            }, {}),
        ])
    if any(ch.get('needs_review') for ch in love_fresh['chapters']) or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new Love at Second Sight chapter was marked needs_review')
    if chapter_by_post(love_fresh, '8001') is None or chapter_by_post(love_fresh, '8002') is None:
        sys.exit('self-test: a new Love at Second Sight chapter was not inserted')

    short_fresh = {
        'id': 'short-review-trial',
        'kind': 'embed',
        'ingest': 'short',
        'arcs': [{'id': 'new', 'title': 'New'}],
        'chapters': [],
        'skipped': {},
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_shorts(short_fresh, [({
            'id': '8003',
            'created_at': '2026-12-04T00:00:00.000Z',
            'text': 'A Malfoid short.',
            'attachments': {'media_keys': ['m']},
        }, {})])
    if not short_fresh['chapters'] or short_fresh['chapters'][0].get('needs_review') or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new short was marked needs_review')

    letter_fresh = {
        'id': 'letter-review-trial',
        'kind': 'embed',
        'ingest': 'letter',
        'arcs': [{'id': 'parts', 'title': 'Parts'}],
        'chapters': [{
            'arc': 'parts', 'part': '1', 'post_ids': ['7001'],
            'date': '2026-12-01', 'title': 'Part 1', 'summary': 'Posted 2026-12-01.',
        }],
        'skipped': {},
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_letters(letter_fresh, [
            ({
                'id': '8004',
                'created_at': '2026-12-04T00:00:00.000Z',
                'text': 'Letters to my cousin - Part 2\n\nDear cousin',
                'edit_history_post_ids': ['8004'],
            }, {}),
            ({
                'id': '8005',
                'created_at': '2026-12-04T01:00:00.000Z',
                'text': 'Letters to my cousin - Part 1\n\nDear cousin, edited',
                'edit_history_post_ids': ['7001', '8005'],
            }, {}),
        ])
    if any(ch.get('needs_review') for ch in letter_fresh['chapters']) or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new or edited Letters part was marked needs_review')
    if chapter_by_post(letter_fresh, '8004') is None or chapter_by_post(letter_fresh, '8005') is None:
        sys.exit('self-test: a new Letters part was not inserted, or a later edit did not replace the post id')

    year_fresh = {
        'id': 'year-review-trial',
        'kind': 'embed',
        'ingest': 'year',
        'arcs': [{'id': 'year-4', 'title': 'Year 4'}],
        'chapters': [{
            'arc': 'year-4', 'chapter': 1, 'post_ids': ['7101'],
            'date': '2026-12-01', 'title': 'Year 4, Chapter 1', 'summary': 'Posted 2026-12-01.',
        }],
        'skipped': {},
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_years(year_fresh, [
            year_post('7102', '2026-12-04T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 1\n\n---\n\n' + sentinel,
                      edits=['7101', '7102']),
            year_post('7103', '2026-12-04T01:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 3\n\n---\n\n' + sentinel),
        ])
    if any(ch.get('needs_review') for ch in year_fresh['chapters']) or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new or edited Year chapter was marked needs_review')
    if chapter_by_post(year_fresh, '7102') is None or chapter_by_post(year_fresh, '7103') is None:
        sys.exit('self-test: a Year chapter edit or insert was dropped')

    fic_edit = {
        'id': 'fic-review-trial',
        'kind': 'mixed',
        'ingest': 'fic',
        'arcs': [{'id': 'tale', 'title': 'A Tale'}],
        'chapters': [{
            'arc': 'tale', 'kind': 'article', 'post_ids': ['7201'],
            'title': 'A Tale: Part 1', 'article_title': 'A Tale: Part 1',
        }],
        'skipped': {},
        'non_fic_article_titles': [],
    }
    fic_post, fic_media = fic_row('7202', '7302', 'A Tale: Part 1')
    fic_post['edit_history_post_ids'] = ['7201', '7202']
    fic_edit['chapters'] = [{
        'arc': 'tale', 'kind': 'article', 'post_ids': ['7201'],
        'title': 'A Tale: Part 1', 'article_title': 'A Tale: Part 1',
    }]
    fic_edit['skipped'] = {}
    with redirect_stdout(io.StringIO()):
        ingest_fics(fic_edit, [(fic_post, fic_media)])
    edited = chapter_by_post(fic_edit, '7202')
    if edited is None or edited.get('needs_review') or edited.get('post_ids') != ['7202']:
        sys.exit('self-test: a later fic edit was marked needs_review or did not replace the post id')

    comic = next((s for s in d['series'] if s['id'] == 'harrydraconias-malfoid-comics'), None)
    if comic is None:
        sys.exit('self-test: HarryDraconia comics series is missing')
    if comic.get('kind') != 'comic' or comic.get('ingest') != 'comic' or comic.get('section') != 'comics':
        sys.exit('self-test: comics series kind, ingest, or section is wrong')
    if (comic.get('author') or {}).get('id') != '2114290059490844672':
        sys.exit('self-test: comics author id is wrong')
    if (comic.get('author') or {}).get('username') != 'HarryDraconia':
        sys.exit('self-test: comics author handle is wrong')
    if comic.get('newest_post_id') != '2129065269783908490':
        sys.exit('self-test: comics newest_post_id is wrong')
    if comic.get('source_query') != 'from:HarryDraconia -is:retweet':
        sys.exit('self-test: comics source_query is wrong')
    if comic.get('include_in_preview_alt') is not False:
        sys.exit('self-test: comics series would change the frozen home preview alt')
    if any(ch.get('text') or ch.get('needs_review') or ch.get('arc') == 'new' for ch in comic['chapters']):
        sys.exit('self-test: a comic page stores a body, needs review, or sits in the holding arc')
    if len(comic['chapters']) != 23:
        sys.exit('self-test: comics page count is %d' % len(comic['chapters']))
    comic_side = load_sidecar(comic)
    comic_images = []
    for rec in comic_side.values():
        if rec.get('text'):
            sys.exit('self-test: comic sidecar stores a post body')
        comic_images.extend(rec.get('media') or [])
    if len(comic_images) != 298:
        sys.exit('self-test: comic panel count is %d' % len(comic_images))
    comic_ordered = ordered_entries(comic)
    comic_slugs = [slug for _ch, _label, slug in comic_ordered]
    if comic_slugs[0] != 'year-1/part-1' or 'year-4/part-2' not in comic_slugs or comic_slugs[-1] != 'year-7/chapter-6':
        sys.exit('self-test: comic page paths are %s' % (comic_slugs,))
    home_html = open(INDEX, encoding='utf-8').read()
    if 'id="comics"' not in home_html or '>Comics</h2>' not in home_html:
        sys.exit('self-test: home page has no Comics section')
    if 'href="harrydraconias-malfoid-comics/"' not in home_html or 'HarryDraconia' not in home_html:
        sys.exit('self-test: home page does not list the comics series')
    if 'id="stories"' not in home_html or 'href="silver-and-mud/"' not in home_html:
        sys.exit('self-test: home page lost the stories section')
    comic_index = os.path.join(ROOT, 'harrydraconias-malfoid-comics', 'index.html')
    if not os.path.isfile(comic_index):
        sys.exit('self-test: comics series page is missing; run --build')
    _nav, comic_listing, _comic_shown = listing_html(comic)
    comic_toc = open(comic_index, encoding='utf-8').read()
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', '<div class="letter">', '<div class="comic">'):
        if banned in comic_listing:
            sys.exit('self-test: comics contents listing contains %s' % banned)
    if comic_listing not in comic_toc:
        sys.exit('self-test: comics contents page is stale; run --build')
    if 'platform.twitter.com/widgets.js' in comic_toc or '<blockquote' in comic_toc or '<div class="letter">' in comic_toc:
        sys.exit('self-test: comics contents page embeds a post or carries prose')
    if 'href="year-1/part-1/"' not in comic_toc or 'href="year-7/chapter-6/"' not in comic_toc:
        sys.exit('self-test: comics contents links are missing')
    def comic_page(slug):
        path = os.path.join(ROOT, 'harrydraconias-malfoid-comics', slug, 'index.html')
        if not os.path.isfile(path):
            sys.exit('self-test: missing comic page %s' % slug)
        return open(path, encoding='utf-8').read()
    year1 = comic_page('year-1/part-1')
    if year1.count('<img ') != 4:
        sys.exit('self-test: Year 1 does not show 4 panels')
    if 'https://x.com/HarryDraconia/status/2125758455105372604' not in year1:
        sys.exit('self-test: Year 1 does not link to the original post')
    if 'Art by Draconia Malfoid (@HarryDraconia)' not in year1:
        sys.exit('self-test: Year 1 panels are not credited')
    if '<div class="letter">' in year1:
        sys.exit('self-test: Year 1 copies prose')
    for ch, _label, slug in comic_ordered:
        page = comic_page(slug)
        assert_credit_embed(page, comic, ch.get('post_ids') or [], 'harrydraconias-malfoid-comics/%s' % slug)
        if 'tw-pending' in page:
            sys.exit('self-test: comic page %s lazy-loads the credit embed' % slug)
    year4 = comic_page('year-4/part-1')
    if year4.count('<img ') != 20:
        sys.exit('self-test: Year 4 part 1 does not show 20 panels')
    prior = comic_page('year-7/chapter-5')
    if prior.count('<img ') != 6 or '2128702275472306529' not in prior or 'Professor Slughorn' not in prior:
        sys.exit('self-test: Year 7 chapter 5 page is wrong')
    latest = comic_page('year-7/chapter-6')
    if latest.count('<img ') != 3 or '2129065269783908490' not in latest:
        sys.exit('self-test: the newest Year 7 page is wrong')
    if 'I was curious as to why Lily' not in latest:
        sys.exit('self-test: the newest chapter title is missing')
    if 'needs_review' in latest or 'not yet placed' in latest.lower():
        sys.exit('self-test: the newest comic page is marked for review or held aside')
    trial = {
        'id': 'comic-review-trial',
        'kind': 'comic',
        'ingest': 'comic',
        'author': {'username': 'Example', 'id': '1', 'name': 'Example'},
        'arcs': [{'id': 'year-7', 'title': 'Year 7'}],
        'chapters': [{
            'arc': 'year-7', 'chapter': 1, 'post_ids': ['100'],
            'date': '2026-12-01', 'title': 'Already listed', 'summary': 'Posted 2026-12-01.',
        }],
        'skipped': {},
        'newest_post_id': '100',
    }
    photo = {'type': 'photo', 'url': 'https://pbs.twimg.com/media/abc.jpg', 'width': 800, 'height': 600}
    media_map = {'m1': photo}

    def comic_post(pid, text, refs=None):
        post = {
            'id': pid,
            'created_at': '2026-12-06T00:00:00.000Z',
            'author_id': '1',
            'text': text,
            'attachments': {'media_keys': ['m1']},
        }
        if refs:
            post['referenced_tweets'] = refs
        return post
    try:
        with redirect_stdout(io.StringIO()):
            ingest_comics(trial, [
                (comic_post('50', 'an older scattershot page'), {}),
                (comic_post('400', 'thanks', [{'type': 'replied_to', 'id': '9'}]), media_map),
                (comic_post('350', 'Professor Sprout assigned the essay.\n#Malfoid'), media_map),
                (comic_post('300', 'Year 8, part 1:\n#Malfoid'), media_map),
                ({'id': '360', 'created_at': '2026-12-06T01:00:00.000Z', 'text': 'see the pin',
                  'author_id': '1'}, media_map),
            ])
    finally:
        trial_dir = os.path.join(ROOT, 'comic-review-trial')
        if os.path.isdir(trial_dir):
            shutil.rmtree(trial_dir)
    if any(ch.get('needs_review') or ch.get('text') or ch.get('arc') == 'new' for ch in trial['chapters']):
        sys.exit('self-test: a new comic page was marked needs_review, stored a body, or held aside')
    if any(ch['post_ids'] == ['50'] for ch in trial['chapters']):
        sys.exit('self-test: an older scattershot post became a comic page')
    if any(ch['post_ids'] == ['400'] for ch in trial['chapters']):
        sys.exit('self-test: a reply became a comic page')
    if any(ch['post_ids'] == ['360'] for ch in trial['chapters']):
        sys.exit('self-test: a post with no panels became a comic page')
    year8 = [ch for ch in trial['chapters'] if ch.get('arc') == 'year-8']
    if len(year8) != 1 or year8[0].get('title') != 'Year 8, part 1' or year8[0].get('part') != '1':
        sys.exit('self-test: Year 8, part 1 was not placed')
    added_chapter = [ch for ch in trial['chapters'] if ch.get('post_ids') == ['350']]
    if len(added_chapter) != 1 or added_chapter[0].get('arc') != 'year-7' or added_chapter[0].get('chapter') != 2:
        sys.exit('self-test: a new captioned comic was not the next chapter of the latest year')
    expect_refuse(comic, lambda s: s['chapters'][0].__setitem__('text', 'Once upon a time'), 'comic body')
    multi_series = {'author': {'username': 'Ada'}}
    multi_html = (
        '<style>.x-credit{position:absolute;left:-10000px;top:0;width:550px;height:1px;'
        'overflow:hidden;opacity:0;pointer-events:none}</style>\n'
        + credit_embed_html(multi_series, ['111', '222']))
    assert_credit_embed(multi_html, multi_series, ['111', '222'], 'two source posts')
    if multi_html.count('<script') != 1:
        sys.exit('self-test: a page with two posts loaded widgets.js twice')
    if 'display:none' in multi_html or 'visibility:hidden' in multi_html or 'loading=' in multi_html:
        sys.exit('self-test: the credit embed is hidden in a way widgets.js skips')

    check_series_previews(d)
    check_reading_progress(d)

    print('self-test ok (%d parts, %d flirt chapters; chapter 1 %d chars, chapter 32 %d chars; %d part pages, %d chapter pages)'
          % (shown, len(flirt_rows), flirt_lengths[0], flirt_lengths[-1], len(letters_ordered), len(flirt_ordered)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--og', action='store_true', help='redraw every series link-preview image')
    ap.add_argument('--fetch-media', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--move'); ap.add_argument('--after'); ap.add_argument('--arc')
    ap.add_argument('--set'); ap.add_argument('--title'); ap.add_argument('--summary')
    ap.add_argument('--reviewed', action='store_true')
    ap.add_argument('--attach'); ap.add_argument('--to')
    ap.add_argument('--exclude'); ap.add_argument('--include')
    ap.add_argument('--updated')
    a = ap.parse_args()
    d = load()
    if 'series' not in d:
        sys.exit('chapters.json has no series list; it should be the multi-series reader file')
    if a.self_test:
        self_test(d)
        return
    if a.files:
        ingest(d, a.files)
    if a.move:
        move(d, a.move, a.after or 'START', a.arc)
    if a.set:
        series, idx = find(d, a.set)
        ch = series['chapters'][idx]
        if a.title: ch['title'] = a.title
        if a.summary: ch['summary'] = a.summary
        if a.arc: ch['arc'] = a.arc
        if a.reviewed: ch.pop('needs_review', None)
    if a.attach:
        series, idx = find(d, a.to)
        ch = series['chapters'][idx]
        if a.attach not in ch['post_ids']:
            ch['post_ids'].append(a.attach)
        series.get('skipped', {}).pop(a.attach, None)
        series.get('excluded', {}).pop(a.attach, None)
        if series.get('kind') == 'extracted':
            side = load_sidecar(series)
            if lookup_letter(side, a.attach) is None:
                sys.exit('no extracted text for %s; ingest a response containing it first' % a.attach)
            ch['needs_review'] = True
        for x in list(series['chapters']):
            if x is not ch and x['post_ids'] == [a.attach]:
                series['chapters'].remove(x)
    if a.exclude:
        series, idx = find(d, a.exclude)
        ch = series['chapters'].pop(idx)
        series.setdefault('excluded', {})[a.exclude] = 'removed by hand: ' + ch.get('title', '')
    if a.include:
        found = None
        for series in d['series']:
            c = series.get('posts_cache', {}).get(a.include)
            if c:
                found = (series, c)
                break
        if not found:
            sys.exit('no cached caption for %s; ingest a response containing it first' % a.include)
        series, c = found
        series.get('excluded', {}).pop(a.include, None)
        series.get('skipped', {}).pop(a.include, None)
        caption = c.get('text') or c.get('caption') or ''
        entry = {'arc': a.arc or default_arc(series, None), 'post_ids': [a.include],
                 'date': (c.get('created_at') or '')[:10],
                 'title': a.title or (caption[:60] if caption else 'Untitled'),
                 'summary': a.summary or (caption[:140] if caption else '')}
        if ingest_mode(series) == 'short':
            if len(entry.get('summary') or '') > 140 and not a.summary:
                entry['summary'] = (entry.get('summary') or '')[:140]
        elif ingest_mode(series) == 'fic':
            if not a.summary:
                entry.pop('summary', None)
            if not entry.get('date'):
                entry.pop('date', None)
            if c.get('article_id') or c.get('article_title'):
                entry['kind'] = 'article'
                entry['title'] = a.title or c.get('article_title') or entry['title']
                entry['article_title'] = c.get('article_title') or entry['title']
                if c.get('article_id'):
                    entry['article_id'] = c['article_id']
                    entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
                if c.get('cover_url'):
                    entry['cover_url'] = c['cover_url']
            else:
                entry['kind'] = 'embed'
                entry['title'] = (a.title or c.get('title') or entry['title'])[:FIC_TITLE_LIMIT]
        elif ingest_mode(series) == 'story':
            if not a.summary:
                entry.pop('summary', None)
            if not entry.get('date'):
                entry.pop('date', None)
            entry['kind'] = 'article'
            official = c.get('article_title') or entry['title']
            entry['title'] = a.title or official
            entry['article_title'] = a.title or official
            if c.get('article_id'):
                entry['article_id'] = c['article_id']
                entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
            if c.get('cover_url'):
                entry['cover_url'] = c['cover_url']
        elif ingest_mode(series) == 'prefix':
            if not a.summary:
                entry.pop('summary', None)
            if not entry.get('date'):
                entry.pop('date', None)
            entry['kind'] = 'article'
            official = c.get('article_title') or entry['title']
            entry['title'] = a.title or official
            entry['article_title'] = a.title or official
            if c.get('article_id'):
                entry['article_id'] = c['article_id']
                entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
            if c.get('cover_url'):
                entry['cover_url'] = c['cover_url']
        elif ingest_mode(series) == 'year':
            entry.pop('text', None)
            caption = c.get('caption') or ''
            if c.get('chapter') is not None:
                entry['chapter'] = c['chapter']
            if c.get('year'):
                entry['arc'] = ensure_year_arc(series, c['year'])
            entry['title'] = a.title or caption or entry['title']
            if a.summary:
                entry['summary'] = a.summary
            elif caption:
                entry['summary'] = caption[:140]
        elif ingest_mode(series) == 'comic':
            entry.pop('text', None)
            caption = c.get('caption') or ''
            if c.get('part'):
                entry['part'] = c['part']
            if c.get('chapter') is not None:
                entry['chapter'] = c['chapter']
            if c.get('year'):
                entry['arc'] = ensure_year_arc(series, c['year'])
            entry['title'] = a.title or c.get('title') or (caption[:80] if caption else entry['title'])
            if a.summary:
                entry['summary'] = a.summary
            elif caption:
                entry['summary'] = caption[:CAPTION_LIMIT]
        elif series.get('kind') in ('embed', 'extracted'):
            entry['part'] = c.get('part') or a.title or a.include
            if caption:
                entry['summary'] = a.summary or caption[:140]
        else:
            entry['text'] = caption
            if c.get('article_id'):
                entry['article_id'] = c['article_id']
                entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
            if c.get('article_title'):
                entry['article_title'] = c['article_title']
            if c.get('cover_url'):
                entry['cover_url'] = c['cover_url']
        if ingest_mode(series) == 'fic' and not a.arc and not a.after:
            place_fic_chapter(series, entry)
        elif ingest_mode(series) == 'story' and not a.arc and not a.after:
            place_story_chapter(series, entry, entry.get('article_title') or entry.get('title'))
        elif ingest_mode(series) == 'prefix' and not a.arc and not a.after:
            place_prefix_chapter(series, entry)
        elif ingest_mode(series) == 'year' and not a.after:
            if not entry.get('arc'):
                entry['arc'] = a.arc or default_arc(series, None)
            insert_year_chapter(series, entry)
        elif ingest_mode(series) == 'comic' and not a.after:
            if not entry.get('arc'):
                entry['arc'] = a.arc or default_arc(series, None)
            insert_comic_entry(series, entry)
        else:
            if 'arc' not in entry:
                entry['arc'] = a.arc or default_arc(series, None)
            series['chapters'].append(entry)
            if a.after:
                move(d, a.include, a.after, a.arc)
    if a.updated:
        d['updated'] = a.updated
    if a.fetch_media:
        fetch_media(d)
    if a.og:
        ensure_series_og(d, force=True)
    save(d)
    build(d)


if __name__ == '__main__':
    main()
