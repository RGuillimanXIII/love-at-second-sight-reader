#!/usr/bin/env python3
"""Malfoid story reader: maintain chapters.json and regenerate index.html.

chapters.json holds one entry per series. Love at Second Sight chapters are
X Article cards. Letters to My Cousin parts are official X post embeds.
Article and letter bodies are never stored.

Usage:
  python3 scripts/update.py --build
      Regenerate index.html from chapters.json (no network).
  python3 scripts/update.py RESP.json [RESP2.json ...]
      Ingest raw X API v2 responses (search results; the MCP wrapper text
      around the JSON is fine). Posts are routed by author id.
      @Veydrick posts whose X Article title is "Love at Second Sight Chapter N"
      are added in chapter order with needs_review=true.
      @jardiniernormie posts whose text starts with "Letters to my cousin - Part N"
      (any case, hyphen or en/em dash or colon, flexible spacing, decimals
      such as 4.5) are added in part order with needs_review=true, using the
      latest edit id. A bare "Part N" is not a part. Quote posts are kept.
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
Every mutating command also rebuilds index.html.
"""
import argparse, hashlib, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'chapters.json')
INDEX = os.path.join(ROOT, 'index.html')

ARTICLE_TITLE_RE = re.compile(r'Love\s+at\s+Second\s+Sight\s+Chapter\s+(\d+)\s*$', re.I)
ARTICLE_URL_RE = re.compile(r'https?://(?:www\.)?(?:x|twitter)\.com/i/article/(\d+)', re.I)
# Heading only. The series title is required, so a bare "Part N" is not a part.
# The match itself is the caption; the rest of the post is the letter and is not stored.
PART_RE = re.compile(
    r"^\s*letters\s+to\s+my\s+cousin\b\s*[-–—:]*\s*part\s+(\d+(?:\.\d+)?)\b",
    re.I)
CAPTION_LIMIT = 400


def load():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)


def save(d):
    for series in d.get('series', []):
        assert_no_body(series)
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def assert_no_body(series):
    """Letters are read on X. Refuse to write a letter body into the JSON."""
    if series.get('kind') != 'embed':
        return
    checked = []
    for ch in series.get('chapters', []):
        checked.append(ch)
    for c in (series.get('posts_cache') or {}).values():
        checked.append(c)
    for obj in checked:
        for key in ('text', 'summary', 'title', 'caption'):
            val = obj.get(key) or ''
            if len(val) > CAPTION_LIMIT:
                sys.exit('refusing to store a letter body in %s (%d chars)' % (key, len(val)))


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


def default_arc(series, n):
    if series.get('kind') == 'embed':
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


def series_by_author(d):
    return {s['author']['id']: s for s in d['series']}


def guess_series(d, p):
    """When a payload has no author id, match it by the same rules as ingest."""
    if chapter_number(p) is not None:
        for s in d['series']:
            if s.get('kind') == 'article':
                return s
    if letter_heading(p)[0]:
        for s in d['series']:
            if s.get('kind') == 'embed':
                return s
    return None


def cache_post(series, pid, p, extra):
    """Cache a short record. Embed series store a heading caption, never the post body."""
    rec = {'created_at': p.get('created_at')}
    if series.get('kind') == 'embed':
        part, caption = letter_heading(p)
        if part:
            rec['part'] = part
        if caption:
            rec['caption'] = caption[:CAPTION_LIMIT]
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
        if series.get('kind') == 'embed':
            ingest_letters(series, rows)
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


def build(d):
    site = d.get('site') or {}
    pages = site.get('pages_url', 'https://rguillimanxiii.github.io/love-at-second-sight-reader/')
    site_title = site.get('title', 'Malfoid story reader')
    article_total = 0
    embed_total = 0
    body = []
    toc = []
    credit_bits = []
    for series in d['series']:
        handle = series['author']['username']
        name = series['author'].get('name') or handle
        prof = 'https://x.com/' + handle
        credit_bits.append(
            '<a href="#%s">%s</a> by <a href="%s" target="_blank" rel="noopener">@%s</a>'
            % (esc(series['id']), esc(series['title']), esc(prof), esc(handle)))
        arcs = list(series.get('arcs') or [])
        arc_ids = [a['id'] for a in arcs]
        if any(ch['arc'] == 'new' for ch in series['chapters']) and 'new' not in arc_ids:
            arcs.append({'id': 'new', 'title': 'Newest (not yet placed)',
                         'blurb': 'Recently posted entries that have not been placed yet.'})
        sid = series['id']
        sec = ['<section class="series" id="%s">' % esc(sid),
               '<h2>%s</h2>' % esc(series['title']),
               '<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>'
               % (esc(prof), esc(name), esc(handle))]
        if series.get('blurb'):
            sec.append('<p class="sub">%s</p>' % esc(series['blurb']))
        if series.get('master_list_url'):
            sec.append('<p class="sub"><a href="%s" target="_blank" rel="noopener">Master chapter list on X</a></p>'
                       % esc(series['master_list_url']))
        inner = []
        arc_html = []
        shown = 0
        for a in arcs:
            items = [ch for ch in series['chapters'] if ch['arc'] == a['id']]
            if not items:
                continue
            shown += len(items)
            dom = arc_dom_id(sid, a['id'])
            block = ['<section class="arc" id="%s">' % esc(dom),
                     '<h3 class="arc-title">%s</h3>' % esc(a['title'])]
            if a.get('blurb'):
                block.append('<p class="sub">%s</p>' % esc(a['blurb']))
            first_label = label_of(items[0])
            last_label = label_of(items[-1])
            inner.append('<a class="btn" href="#%s">%s <span class="c">%s–%s</span></a>' % (
                esc(dom), esc(a['title']), esc(first_label), esc(last_label)))
            for ch in items:
                label = label_of(ch)
                aid = anchor_id(sid, label)
                block.append('<article class="short" id="%s">' % esc(aid))
                block.append('<h4><span class="n">%s</span> %s</h4>' % (esc(label), esc(ch['title'])))
                if ch.get('summary'):
                    block.append('<p class="sum">%s</p>' % esc(ch['summary']))
                if series.get('kind') == 'embed':
                    block.append(embed_html(series, ch))
                    links = [
                        '<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Open on X</a>'
                        % (esc(handle), ch['post_ids'][0]),
                        '<a href="#%s">#%s</a>' % (esc(aid), esc(label)),
                        '<a href="#top">top</a>']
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
            arc_html.append('\n'.join(block))
        if len([a for a in arcs if any(ch['arc'] == a['id'] for ch in series['chapters'])]) > 1:
            sec.append('<nav class="jump" aria-label="%s">' % esc(series['title']))
            sec.append('  ' + '\n  '.join(inner))
            sec.append('</nav>')
        sec.extend(arc_html)
        sec.append('</section>')
        body.append('\n'.join(sec))
        if series.get('kind') == 'embed':
            embed_total += shown
            labels = [label_of(ch) for ch in series['chapters']]
            count_label = ('parts %s–%s' % (labels[0], labels[-1])) if len(labels) > 1 else ('%d parts' % shown)
        else:
            article_total += shown
            count_label = '%d chapters' % shown
        toc.append('<a class="btn" href="#%s">%s <span class="c">@%s · %s</span></a>' % (
            esc(sid), esc(series['title']), esc(handle), count_label))
    version = hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:10]
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    bits = []
    for series in d['series']:
        handle = series['author']['username']
        labels = [label_of(ch) for ch in series['chapters']]
        if series.get('kind') == 'embed' and labels:
            span = labels[0] if len(labels) == 1 else '%s–%s' % (labels[0], labels[-1])
            bits.append('%s by @%s (parts %s, embedded from X)' % (series['title'], handle, span))
        else:
            bits.append('%s by @%s (%d chapters, each opening the official X Article)' % (
                series['title'], handle, len(series['chapters'])))
    meta_desc = 'Unofficial Malfoid story reader. ' + ' and '.join(bits) + '.'
    footer = ('This is an unofficial fan reading list: %s. '
              'The words and images belong to their authors. Please read, like, and repost them on X. '
              'If you wrote one of these and want this page changed or taken down, ask '
              '<a href="https://x.com/RGuillimanXIII" target="_blank" rel="noopener">@RGuillimanXIII</a> '
              'and it will be done.' % ('; '.join(credit_bits)))
    script = EMBED_SCRIPT if embed_total else ''
    out = TEMPLATE.format(
        title=esc(site_title), pages=esc(pages), desc=esc(meta_desc),
        og_desc=esc(meta_desc), image_alt=esc(site_title + '. Stories by @Veydrick and @jardiniernormie.'),
        css=css, toc='\n  '.join(toc), body='\n'.join(body),
        updated=esc(d.get('updated', '')), footer=footer, script=script,
        intro=esc(site.get('intro') or 'A reading list of Malfoid stories on X, in story order, with each author credited on their series. The stories are read on X. This page does not copy them.'))
    # intro was escaped, but it is plain text. Good.
    with open(INDEX, 'w', encoding='utf-8') as f:
        f.write(out)
    print('Built index.html: %d article chapters, %d embedded parts, v=%s' % (article_total, embed_total, version))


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


def embed_html(series, ch):
    """Official post embed. The blockquote holds the part title and a status link, not the letter."""
    handle = series['author']['username']
    name = series['author'].get('name') or handle
    pid = ch['post_ids'][0]
    url = 'https://twitter.com/%s/status/%s' % (handle, pid)
    label = label_of(ch)
    fallback = ch.get('title') or ('Part %s' % label)
    return ('<div class="embed"><blockquote class="tw-pending" data-theme="dark" data-conversation="none">'
            '<p lang="en" dir="ltr">%s</p>&mdash; %s (@%s)<br><a href="%s">%s</a></blockquote></div>'
            % (esc(fallback), esc(name), esc(handle), esc(url), esc(ch.get('date', ''))))


TEMPLATE = u'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{pages}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{title}">
<meta property="og:url" content="{pages}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{og_desc}">
<meta property="og:image" content="{pages}assets/og-image.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{image_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{og_desc}">
<meta name="twitter:image" content="{pages}assets/og-image.png">
<meta name="twitter:image:alt" content="{image_alt}">
<meta name="twitter:widgets:theme" content="dark">
<style>
{css}
</style>
</head>
<body id="top">
<header class="hero">
  <p class="kicker">Unofficial reader</p>
  <h1>{title}</h1>
  <p class="credit">{intro}</p>
  <nav class="jump" aria-label="Series">
  {toc}
  </nav>
  <p class="meta">In story order. Last checked {updated}.</p>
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
        if series.get('kind') == 'embed':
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
