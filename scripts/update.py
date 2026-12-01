#!/usr/bin/env python3
"""Malfoid story reader: maintain chapters.json and regenerate index.html.

chapters.json holds one entry per series. Love at Second Sight chapters are
X Article cards. Letters to My Cousin parts and Karla's Malfoid Shorts are
official X post embeds. Aurondarklord's Malfoid Fics is one chronology of
article cards and post embeds. Article bodies, letter bodies, short post
bodies, and Auron story text are never stored.

Usage:
  python3 scripts/update.py --build
      Regenerate index.html and each series page from chapters.json (no network).
  python3 scripts/update.py RESP.json [RESP2.json ...]
      Ingest raw X API v2 responses (search results; the MCP wrapper text
      around the JSON is fine). Posts are routed by author id.
      @Veydrick posts whose X Article title is "Love at Second Sight Chapter N"
      are added in chapter order with needs_review=true.
      @jardiniernormie posts whose text starts with "Letters to my cousin - Part N"
      (any case, hyphen or en/em dash or colon, flexible spacing, decimals
      such as 4.5) are added in part order with needs_review=true, using the
      latest edit id. A bare "Part N" is not a part. Quote posts are kept.
      @KarlaBoban97 original posts that mention Malfoid and have an image are
      added to the "new" arc with needs_review=true. Quote posts and other
      replies are skipped. The stored caption is a short title and summary.
      @Aurondarklord posts are not placed in the chronology. An original post
      with an X Article whose title is not in non_fic_article_titles is
      appended to the "new" arc as an article card with needs_review=true.
      A long-form story post is appended there as an embed with
      needs_review=true. The embed title is the first line, at most 60
      characters. Retweets, list posts, quote-only chronology labels, short
      replies, and announcement-only posts are skipped. Place a reviewed
      entry with --move.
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
import argparse, hashlib, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'chapters.json')
INDEX = os.path.join(ROOT, 'index.html')
DEFAULT_PAGES = 'https://rguillimanxiii.github.io/malfoid-reader/'
DEFAULT_REPO = 'https://github.com/RGuillimanXIII/malfoid-reader'

ARTICLE_TITLE_RE = re.compile(r'Love\s+at\s+Second\s+Sight\s+Chapter\s+(\d+)\s*$', re.I)
ARTICLE_URL_RE = re.compile(r'https?://(?:www\.)?(?:x|twitter)\.com/i/article/(\d+)', re.I)
# Heading only. The series title is required, so a bare "Part N" is not a part.
# The match itself is the caption; the rest of the post is the letter and is not stored.
PART_RE = re.compile(
    r"^\s*letters\s+to\s+my\s+cousin\b\s*[-–—:]*\s*part\s+(\d+(?:\.\d+)?)\b",
    re.I)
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


def save(d):
    for series in d.get('series', []):
        assert_no_body(series)
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def stores_no_body(series):
    """Embed series, and the mixed Auron chronology, never keep story text."""
    return series.get('kind') == 'embed' or ingest_mode(series) == 'fic'


def assert_no_body(series):
    """Embeds are read on X. Refuse to write a post body into the JSON."""
    if not stores_no_body(series):
        return
    fic = ingest_mode(series) == 'fic'
    for ch in series.get('chapters', []):
        if ch.get('text'):
            sys.exit('refusing to store a post body on %s' % series.get('id'))
        if fic and ch.get('kind') == 'embed' and len(ch.get('title') or '') > FIC_TITLE_LIMIT:
            sys.exit('refusing to store a long embed title on %s' % series.get('id'))
    checked = list(series.get('chapters', []))
    for c in (series.get('posts_cache') or {}).values():
        if fic and c.get('text'):
            sys.exit('refusing to store a post body on %s' % series.get('id'))
        checked.append(c)
    for obj in checked:
        for key in ('text', 'summary', 'title', 'caption', 'article_title'):
            val = obj.get(key) or ''
            if len(val) > CAPTION_LIMIT:
                sys.exit('refusing to store a post body in %s (%d chars)' % (key, len(val)))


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
    if ingest_mode(series) in ('short', 'fic'):
        return 'new'
    if ingest_mode(series) == 'letter':
        arcs = series.get('arcs') or []
        return arcs[0]['id'] if arcs else 'parts'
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
    mentions Malfoid and has an image. A long reply to a known short is flagged
    as a possible thread continuation and still added for review."""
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
    return re.sub(r'\s+', ' ', (title or '')).strip().casefold()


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
    """Why this article must not become a chapter, or None when it should."""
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
    """Return ('article'|'embed'|'skip', reason or title).

    Articles win over embeds. Nothing is placed into an arc here; the caller
    appends needs_review entries to the new arc. Story text is not returned.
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
        return 'embed', ''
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
    elif mode == 'fic':
        # A title or an article id only. Never the announcement or the story.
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
    else:
        rec['text'] = clean(full_text(p))
        rec['article_title'] = article_title(p) or None
        rec['article_id'] = article_id_of(p)
        rec.update(extra or {})
    series.setdefault('posts_cache', {})[pid] = rec


def ingest(d, files):
    grouped = {s['author']['id']: [] for s in d['series']}
    ignored = 0
    for f in files:
        for obj in parse_resp(f):
            media = media_by_key(obj)
            data = obj.get('data')
            if not isinstance(data, list):
                continue
            for p in data:
                if not p.get('id'):
                    continue
                aid = p.get('author_id')
                series = series_by_author(d).get(aid) if aid else guess_series(d, p)
                if series is None:
                    ignored += 1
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
        else:
            ingest_articles(series, rows)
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
                'text': t, 'article_title': article_title(p),
                'needs_review': True}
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
                'text': t, 'needs_review': True})
            added.append((pid, why, t[:90].replace('\n', ' ')))
        else:
            series.setdefault('skipped', {})[pid] = why
            skipped.append((pid, why, clean(full_text(p))[:90].replace('\n', ' ')))
    print('[%s] Added %d new chapter(s) (needs_review):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def ingest_shorts(series, rows):
    """Same rules as the Karla reader: an original Malfoid post with an image
    lands in the new arc. The post body is not stored."""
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
                'summary': preview[:140],
                'needs_review': True})
            known.add(pid)
            added.append((pid, why or 'short', preview[:90]))
        else:
            series.setdefault('skipped', {})[pid] = why
            skipped.append((pid, why, preview[:90]))
    print('[%s] Added %d new short(s) to arc "new" (needs_review):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def ingest_fics(series, rows):
    """Aurondarklord: one chronology, two kinds. New entries land in the new arc.

    An X Article that is not a known meta/non-fic title becomes an article card.
    A long-form story post becomes an embed. The announcement text and the story
    body are not stored. Retweets, list posts, quote-only labels, short replies,
    and announcement-only posts are skipped. Placement is --move, after review.
    """
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            # A newer edit of a chapter already on the list replaces that id.
            # Any other id in the edit history is recorded and not added again.
            replaced = False
            for ch in series['chapters']:
                if not (set(ch.get('post_ids') or []) & set(edits)):
                    continue
                old = str(ch['post_ids'][0])
                if latest not in seen and old.isdigit() and int(latest) > int(old):
                    ch['post_ids'][0] = latest
                    ch['needs_review'] = True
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
                'arc': 'new', 'kind': 'article', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': info,
                'article_title': info,
                'needs_review': True}
            if not entry['date']:
                entry.pop('date')
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
                if aid not in seen:
                    seen.add(aid)
            if cover:
                entry['cover_url'] = cover
            series['chapters'].append(entry)
            added.append((latest, 'article', info[:60]))
        elif kind == 'embed':
            title = label or 'Untitled'
            entry = {
                'arc': 'new', 'kind': 'embed', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': title,
                'needs_review': True}
            if not entry['date']:
                entry.pop('date')
            series['chapters'].append(entry)
            added.append((latest, 'embed', title))
        else:
            why = info or 'not a chapter'
            series.setdefault('skipped', {})[latest] = why
            aid = fic_article_id(p)
            if aid and aid not in seen and aid != latest:
                series.setdefault('skipped', {})[aid] = why
                seen.add(aid)
            skipped.append((latest, why, label))
    print('[%s] Added %d new chapter(s) to arc "new" (needs_review):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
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
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, _media in rows:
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
                existing['needs_review'] = True
                series.setdefault('skipped', {})[old] = 'superseded edit of part %s' % part
                seen.add(old)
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
            'title': 'Part %s' % part,
            'summary': caption[:140],
            'needs_review': True}
        insert_entry(series, entry)
        added.append((latest, 'Part %s' % part, caption))
    print('[%s] Added %d new part(s) (needs_review):' % (series['id'], len(added)))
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
    return any(chapter_kind(series, ch) == 'embed' for ch in series.get('chapters') or [])


def count_label(series):
    n = len(series.get('chapters') or [])
    if ingest_mode(series) == 'fic':
        articles = sum(1 for ch in series.get('chapters') or [] if chapter_kind(series, ch) == 'article')
        return '%d stories (%d articles, %d posts)' % (n, articles, n - articles)
    if ingest_mode(series) == 'short':
        return '%d shorts' % n
    labels = [label_of(ch) for ch in series.get('chapters') or []]
    if ingest_mode(series) == 'letter':
        if len(labels) > 1:
            dotted = [x for x in labels if '.' in x]
            extra = (', including %s' % ', '.join(dotted)) if dotted else ''
            return '%d parts (%s–%s%s)' % (n, labels[0], labels[-1], extra)
        return '%d parts' % n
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
    if ingest_mode(series) in ('short', 'fic'):
        return str(pos[id(ch)])
    return label_of(ch)


def format_note(series):
    if ingest_mode(series) == 'short':
        return 'Short stories on X, in in-universe order, read in the official post embeds.'
    if ingest_mode(series) == 'fic':
        return 'X Articles and long-form posts, in in-universe order. Articles open on X. Posts are read in the official embeds.'
    if series.get('kind') == 'embed':
        return 'Long-form posts on X, read in the official post embeds.'
    return 'X Articles. Each chapter opens the official article on X.'


def series_arcs(series):
    arcs = list(series.get('arcs') or [])
    arc_ids = [a['id'] for a in arcs]
    if any(ch['arc'] == 'new' for ch in series['chapters']) and 'new' not in arc_ids:
        arcs.append({'id': 'new', 'title': 'Newest (not yet placed)',
                     'blurb': 'Recently posted entries that have not been placed yet.'})
    return arcs


def listing_html(series):
    """The chapter or part list for one series. Anchor ids stay stable."""
    handle = series['author']['username']
    sid = series['id']
    arcs = series_arcs(series)
    pos = story_positions(series)
    shorts = ingest_mode(series) == 'short'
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
            aid = anchor_id(sid, label)
            # #s1 … on the old Karla page, in this same in-universe order.
            if shorts:
                block.append('<span id="s%s"></span>' % esc(label))
            block.append('<article class="short" id="%s">' % esc(aid))
            block.append('<h4><span class="n">%s</span> %s</h4>' % (esc(label), esc(ch['title'])))
            if ch.get('summary'):
                block.append('<p class="sum">%s</p>' % esc(ch['summary']))
            if chapter_kind(series, ch) == 'embed':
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
                block.append(article_card_html(ch, label))
                links = []
                article_url = ch.get('article_url') or (
                    ('https://x.com/i/article/%s' % ch['article_id']) if ch.get('article_id') else None)
                if article_url:
                    links.append('<a href="%s" target="_blank" rel="noopener">Open article on X</a>' % esc(article_url))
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


def render_page(css, title, desc, canonical, image, image_alt, kicker, heading, intro, nav, body, footer, script, meta):
    return TEMPLATE.format(
        title=esc(title), desc=esc(desc), canonical=esc(canonical), image=esc(image),
        image_alt=esc(image_alt), css=css, kicker=kicker, heading=esc(heading),
        intro=intro, nav=nav, body=body, footer=footer, script=script, meta=meta)


def build(d):
    site = d.get('site') or {}
    root = site_root(site)
    site_title = site.get('title', 'Malfoid story reader')
    image = root + 'assets/og-image.png'
    # The preview image still names the original series. Its alt is inlined on
    # every page, so a series that is not on that image sets
    # include_in_preview_alt to false and does not change the other pages.
    names = ['@' + s['author']['username'] for s in d['series'] if s.get('include_in_preview_alt', True)]
    if len(names) > 2:
        who = '%s, and %s' % (', '.join(names[:-1]), names[-1])
    elif len(names) == 2:
        who = '%s and %s' % (names[0], names[1])
    else:
        who = names[0] if names else ''
    image_alt = site_title + '. Stories by ' + who + '.'
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    updated = d.get('updated', '')
    takedown = ('If you wrote one of these and want this page changed or taken down, ask '
                '<a href="https://x.com/RGuillimanXIII" target="_blank" rel="noopener">@RGuillimanXIII</a> '
                'and it will be done.')
    cards = []
    article_total = 0
    embed_total = 0
    for series in d['series']:
        handle = series['author']['username']
        name = series['author'].get('name') or handle
        prof = 'https://x.com/' + handle
        href = series_dir(series) + '/'
        label = count_label(series)
        nav, listing, shown = listing_html(series)
        uses_embed = series_uses_embed(series)
        blurb_count = format_note(series)
        if ingest_mode(series) == 'fic':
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
            '<p class="sum">%s. %s</p>'
            '<p class="orig"><a class="btn go" href="%s">Open the series</a></p></li>'
            % (esc(href), esc(series['title']), esc(prof), esc(name), esc(handle),
               esc(label), esc(blurb_count), esc(href)))
        bits = []
        if series.get('blurb'):
            bits.append('<p class="credit">%s</p>' % esc(series['blurb']))
        if series.get('master_list_url'):
            bits.append('<p class="sub"><a href="%s" target="_blank" rel="noopener">Master chapter list on X</a></p>'
                        % esc(series['master_list_url']))
        page_desc = '%s by @%s. %s. %s' % (series['title'], handle, label, blurb_count)
        page_footer = ('This is an unofficial fan reading list of %s by '
                       '<a href="%s" target="_blank" rel="noopener">@%s</a>. '
                       'The words and images belong to the author. Please read, like, and repost them on X. '
                       '<a href="../">All series</a>. %s'
                       % (esc(series['title']), esc(prof), esc(handle), takedown))
        page = render_page(
            css=css, title='%s by @%s' % (series['title'], handle), desc=page_desc,
            canonical=root + href, image=image, image_alt=image_alt,
            kicker='<a href="../">%s</a>' % esc(site_title), heading=series['title'],
            intro='<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>%s%s'
                  % (esc(prof), esc(name), esc(handle), ''.join(bits), nav),
            nav='', body=listing, footer=page_footer,
            script=EMBED_SCRIPT if uses_embed else '',
            meta=('In in-universe order, not posting order. Last checked %s.'
                  if ingest_mode(series) in ('short', 'fic') else
                  'In story order. Last checked %s.') % esc(series.get('updated') or updated))
        # The series id stays on the header so the old in-page hash still lands on the title.
        page = page.replace('<header class="hero">', '<header class="hero" id="%s">' % esc(series['id']), 1)
        write_html(os.path.join(ROOT, series_dir(series), 'index.html'), page)
        print('Built %s/index.html: %s' % (series_dir(series), label))
        current_dirs = set(series_dir(s) for s in d['series'])
        for old_id in series.get('former_paths') or []:
            if old_id in current_dirs:
                sys.exit('former path collides with a series page: %s' % old_id)
            write_html(os.path.join(ROOT, old_id, 'index.html'), alias_redirect(series, old_id, root))
            print('Built %s/index.html redirect to %s/' % (old_id, series_dir(series)))
    home_desc = 'Unofficial Malfoid story reader. ' + ' '.join(
        '%s by @%s, %s.' % (s['title'], s['author']['username'], count_label(s)) for s in d['series'])
    home_footer = ('This is an unofficial fan reading list. ' + ' '.join(
        '<a href="%s/">%s</a> by <a href="https://x.com/%s" target="_blank" rel="noopener">@%s</a>.'
        % (esc(series_dir(s)), esc(s['title']), esc(s['author']['username']), esc(s['author']['username']))
        for s in d['series']) + ' The words and images belong to their authors. Please read, like, and repost them on X. ' + takedown)
    intro = site.get('intro') or (
        'An unofficial reading list of Malfoid stories on X. Each series has its own page, and each author is credited there. '
        'The stories are read on X. This page does not copy them.')
    home = render_page(
        css=css, title=site_title, desc=home_desc, canonical=root, image=image, image_alt=image_alt,
        kicker='Unofficial reader', heading=site_title, intro='<p class="credit">%s</p>' % esc(intro),
        nav='', body='<ul class="series-index">\n%s\n</ul>' % '\n'.join(cards),
        footer=home_footer, script='',
        meta='Each series is in story order. Last checked %s.' % esc(updated))
    home = home.replace('</head>', home_hash_script(d['series']) + '\n</head>', 1)
    write_html(INDEX, home)
    version = hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:10]
    print('Built index.html: %d series, %d article chapters, %d embedded posts, v=%s' % (
        len(d['series']), article_total, embed_total, version))


def article_card_html(ch, label):
    aid = ch.get('article_id')
    article_url = ch.get('article_url') or (('https://x.com/i/article/%s' % aid) if aid else None)
    if not article_url:
        return '<p class="sum">No article id stored for this chapter yet.</p>'
    cover = ch.get('cover_url')
    atitle = ch.get('article_title') or ('Love at Second Sight Chapter %s' % label)
    card = ['<a class="article-card" href="%s" target="_blank" rel="noopener">' % esc(article_url)]
    if cover:
        card.append('<img src="%s" alt="" width="1672" height="669">' % esc(cover))
    card.append('<span class="atitle">%s</span>' % esc(atitle))
    card.append('<span class="read">Read the article on X</span></a>')
    return ''.join(card)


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
  } else if (h === '#letters-to-my-cousin' || h.indexOf('#letters-to-my-cousin-') === 0) {
    location.replace('letters-to-my-cousin/' + h);
  } else if (h === '#karlas-malfoid-shorts' || h.indexOf('#karlas-malfoid-shorts-') === 0 ||
             h === '#malfoid-shorts' || h.indexOf('#malfoid-shorts-') === 0 || /^#s\d+$/.test(h) ||
             h === '#prologue' || h === '#term' || h === '#poland' || h === '#together' ||
             h === '#summer' || h === '#war' || h === '#new') {
    if (h === '#malfoid-shorts') h = '#karlas-malfoid-shorts';
    else if (h.indexOf('#malfoid-shorts-') === 0) h = '#karlas-malfoid-shorts-' + h.substring(16);
    location.replace('karlas-malfoid-shorts/' + h);
  }
}());
</script>
'''

# Hash routes already written into HOME_SCRIPT. New series, and a former path
# that is not one of these, are appended so a rename does not need a hand edit.
HOME_HASH_HANDLED = {
    'love-at-second-sight',
    'letters-to-my-cousin',
    'karlas-malfoid-shorts',
    'malfoid-shorts',
}


def home_hash_script(series_list):
    """Home-page hash router. The legacy branches stay byte-for-byte."""
    extra = []
    for s in series_list:
        new_id = series_dir(s)
        for old_id in s.get('former_paths') or []:
            if old_id in HOME_HASH_HANDLED or old_id == new_id:
                continue
            extra.append(
                "  } else if (h === '#%s' || h.indexOf('#%s-') === 0) {\n"
                "    if (h === '#%s') h = '#%s';\n"
                "    else if (h.indexOf('#%s-') === 0) h = '#%s-' + h.substring(%d);\n"
                "    location.replace('%s/' + h);"
                % (old_id, old_id, old_id, new_id, old_id, new_id, len(old_id) + 2, new_id))
        if new_id not in HOME_HASH_HANDLED:
            extra.append(
                "  } else if (h === '#%s' || h.indexOf('#%s-') === 0) {\n"
                "    location.replace('%s/' + h);"
                % (new_id, new_id, new_id))
    if not extra:
        return HOME_SCRIPT
    needle = "    location.replace('karlas-malfoid-shorts/' + h);\n  }\n}());"
    if needle not in HOME_SCRIPT:
        sys.exit('home hash script anchor missing')
    insert = "    location.replace('karlas-malfoid-shorts/' + h);\n" + '\n'.join(extra) + "\n  }\n}());"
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--build', action='store_true')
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
        elif series.get('kind') == 'embed':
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
        series['chapters'].append(entry)
        if a.after:
            move(d, a.include, a.after, a.arc)
    if a.updated:
        d['updated'] = a.updated
    save(d)
    build(d)


if __name__ == '__main__':
    main()
