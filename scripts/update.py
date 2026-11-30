#!/usr/bin/env python3
"""Love at Second Sight reader: maintain chapters.json and regenerate index.html.

Usage:
  python3 scripts/update.py --build
      Regenerate index.html from chapters.json (no network).
  python3 scripts/update.py RESP.json [RESP2.json ...]
      Ingest raw X API v2 responses (search results; the MCP wrapper text
      around the JSON is fine). New @Veydrick posts that look like Love at
      Second Sight chapters are added in chapter order with needs_review=true.
      Everything else that is new is listed in "skipped" so it won't be shown again.
  python3 scripts/update.py --move ID --after OTHER_ID [--arc ARC]
      Put chapter ID right after OTHER_ID (use --after START to put it first in ARC).
  python3 scripts/update.py --set ID [--title T] [--summary S] [--arc ARC] [--reviewed]
  python3 scripts/update.py --attach ID --to CHAPTER_ID
      Add a thread continuation post to an existing chapter.
  python3 scripts/update.py --exclude ID       Remove a chapter and add it to excluded.
  python3 scripts/update.py --include ID --after OTHER_ID [--arc ARC] --title T --summary S
      Add a post (e.g. one in excluded/skipped) as a chapter; text is taken from posts_cache.
Every mutating command also rebuilds index.html.
"""
import argparse, hashlib, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'chapters.json')
INDEX = os.path.join(ROOT, 'index.html')

ARTICLE_TITLE_RE = re.compile(r'Love\s+at\s+Second\s+Sight\s+Chapter\s+(\d+)\s*$', re.I)
CHAPTER_NUM_RE = re.compile(r'\bChapter\s+(\d+)\b', re.I)
ARTICLE_URL_RE = re.compile(r'https?://(?:www\.)?(?:x|twitter)\.com/i/article/(\d+)', re.I)


def load():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)


def save(d):
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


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


def default_arc(n):
    if n is None:
        return 'new'
    if n <= 7:
        return 'book1'
    return 'book2'


def looks_like_chapter(p, author_id, known_ids):
    """A chapter is an original @Veydrick post whose X Article is titled
    'Love at Second Sight Chapter N'."""
    if p.get('author_id') and p['author_id'] != author_id:
        return False, 'other author', None
    refs = {r['type']: r['id'] for r in (p.get('referenced_tweets') or p.get('referenced_posts') or [])}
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


def ingest(d, files):
    author_id = d['author']['id']
    known = {pid for s in d['chapters'] for pid in s['post_ids']}
    seen = known | set(d.get('excluded', {})) | set(d.get('skipped', {}))
    added, skipped = [], []
    newest = int(d.get('newest_post_id') or 0)
    media_maps = {}
    for f in files:
        for obj in parse_resp(f):
            media_maps[id(obj)] = media_by_key(obj)
            for p in obj.get('data', []) if isinstance(obj.get('data'), list) else []:
                pid = p['id']
                if p.get('author_id') and p['author_id'] != author_id:
                    continue
                newest = max(newest, int(pid))
                if pid in seen:
                    continue
                seen.add(pid)
                d.setdefault('posts_cache', {})[pid] = {
                    'created_at': p.get('created_at'), 'text': clean(full_text(p)),
                    'article_title': article_title(p) or None,
                    'article_id': article_id_of(p)}
                ok, why, n = looks_like_chapter(p, author_id, known)
                if ok and n is not None:
                    t = clean(full_text(p))
                    aid = article_id_of(p)
                    cover = cover_url_of(p, media_maps.get(id(obj)))
                    entry = {
                        'arc': default_arc(n), 'chapter': n, 'post_ids': [pid],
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
                    insert_chapter(d, entry)
                    known.add(pid)
                    added.append((pid, 'Chapter %d' % n, t[:90].replace('\n', ' ')))
                elif ok:
                    t = clean(full_text(p))
                    d['chapters'].append({
                        'arc': 'new', 'post_ids': [pid],
                        'date': (p.get('created_at') or '')[:10],
                        'title': t.split('\n')[0][:60], 'summary': t.replace('\n', ' ')[:140],
                        'text': t, 'needs_review': True})
                    added.append((pid, why, t[:90].replace('\n', ' ')))
                else:
                    d.setdefault('skipped', {})[pid] = why
                    skipped.append((pid, why, clean(full_text(p))[:90].replace('\n', ' ')))
    d['newest_post_id'] = str(newest)
    print('Added %d new chapter(s) (needs_review):' % len(added))
    for a in added:
        print('  + %s %s | %s' % a)
    print('Skipped %d post(s):' % len(skipped))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('newest_post_id =', d['newest_post_id'])


def insert_chapter(d, entry):
    n = entry.get('chapter')
    if n is None:
        d['chapters'].append(entry)
        return
    for i, s in enumerate(d['chapters']):
        if s.get('chapter') is not None and s['chapter'] > n:
            d['chapters'].insert(i, entry)
            return
    d['chapters'].append(entry)


def find(d, pid):
    for i, s in enumerate(d['chapters']):
        if pid in s['post_ids']:
            return i
    sys.exit('post %s is not on the site' % pid)


def move(d, pid, after, arc=None):
    s = d['chapters'].pop(find(d, pid))
    if arc:
        s['arc'] = arc
    if after == 'START':
        arc = arc or s['arc']
        idx = next((i for i, x in enumerate(d['chapters']) if x['arc'] == arc), len(d['chapters']))
    else:
        idx = find(d, after) + 1
        if not arc:
            s['arc'] = d['chapters'][idx - 1]['arc']
    d['chapters'].insert(idx, s)


def esc(t):
    return html.escape(t, quote=True)


def build(d):
    arcs = [a for a in d['arcs']]
    arc_ids = [a['id'] for a in arcs]
    if any(s['arc'] == 'new' for s in d['chapters']) and 'new' not in arc_ids:
        arcs.append({'id': 'new', 'title': 'Newest (not yet placed)',
                     'blurb': 'Recently posted chapters that haven\'t been placed yet.'})
    handle = d['author']['username']
    prof = 'https://x.com/' + handle
    site = d.get('site') or {}
    pages = site.get('pages_url', 'https://rguillimanxiii.github.io/love-at-second-sight-reader/')
    name = d['author'].get('name') or handle
    series = site.get('series_title', 'Love at Second Sight')
    n = 0
    body = []
    toc = []
    for a in arcs:
        items = [s for s in d['chapters'] if s['arc'] == a['id']]
        if not items:
            continue
        first = n + 1
        sec = ['<section class="arc" id="%s">' % esc(a['id']),
               '<h2>%s</h2>' % esc(a['title']), '<p class="sub">%s</p>' % esc(a.get('blurb', ''))]
        for s in items:
            n += 1
            num = s.get('chapter') or n
            sec.append('<article class="short" id="c%d">' % num)
            sec.append('<h3><span class="n">%s</span> %s</h3>' % (esc(str(num)), esc(s['title'])))
            sec.append('<p class="sum">%s</p>' % esc(s['summary']))
            aid = s.get('article_id')
            article_url = s.get('article_url') or (('https://x.com/i/article/%s' % aid) if aid else None)
            cover = s.get('cover_url')
            atitle = s.get('article_title') or ('Love at Second Sight Chapter %s' % num)
            if article_url:
                card = ['<a class="article-card" href="%s" target="_blank" rel="noopener">' % esc(article_url)]
                if cover:
                    card.append('<img src="%s" alt="" width="1672" height="669">' % esc(cover))
                card.append('<span class="atitle">%s</span>' % esc(atitle))
                card.append('<span class="read">Read the article on X</span></a>')
                sec.append(''.join(card))
            else:
                sec.append('<p class="sum">No article id stored for this chapter yet.</p>')
            links = []
            if article_url:
                links.append('<a href="%s" target="_blank" rel="noopener">Open article on X</a>' % esc(article_url))
            links.append('<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Announcement post</a>' % (esc(handle), s['post_ids'][0]))
            links.append('<a href="#c%d">#%s</a>' % (num, num))
            links.append('<a href="#top">top</a>')
            sec.append('<p class="orig">%s</p>' % ' · '.join(links))
            sec.append('</article>')
        sec.append('</section>')
        body.append('\n'.join(sec))
        last = items[-1].get('chapter') or n
        first_n = items[0].get('chapter') or first
        toc.append('<a class="btn" href="#%s">%s <span class="c">%s–%s</span></a>' % (
            esc(a['id']), esc(a['title']), first_n, last))
    version = hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:10]
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    out = TEMPLATE.format(
        handle=esc(handle), name=esc(name), prof=prof, count=n, toc='\n  '.join(toc), body='\n'.join(body),
        updated=esc(d.get('updated', '')), v=version, css=css, pages=esc(pages), series=esc(series),
        master=esc(site.get('master_list_url', 'https://x.com/Veydrick/status/2120556483221897255')))
    with open(INDEX, 'w', encoding='utf-8') as f:
        f.write(out)
    print('Built index.html: %d chapters, v=%s' % (n, version))


TEMPLATE = u'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{series} by @{handle}</title>
<meta name="description" content="An unofficial reading list of @{handle}'s {series} chapters on X, in story order. Each chapter opens the official X Article.">
<link rel="canonical" href="{pages}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{series} reader">
<meta property="og:url" content="{pages}">
<meta property="og:title" content="{series} by @{handle}">
<meta property="og:description" content="{count} chapters of {series} by @{handle}, in story order. Each chapter opens the official X Article.">
<meta property="og:image" content="{pages}assets/og-image.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{series} by @{handle}, in story order">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:creator" content="@{handle}">
<meta name="twitter:title" content="{series} by @{handle}">
<meta name="twitter:description" content="{count} chapters of {series} by @{handle}, in story order. Each chapter opens the official X Article.">
<meta name="twitter:image" content="{pages}assets/og-image.png">
<meta name="twitter:image:alt" content="{series} by @{handle}, in story order">
<style>
{css}
</style>
</head>
<body id="top">
<header class="hero">
  <p class="kicker">Stories by <a href="{prof}" target="_blank" rel="noopener">@{handle}</a> on X</p>
  <h1>{series}</h1>
  <p class="credit">All {count} chapters were written and posted by <a href="{prof}" target="_blank" rel="noopener"><b>{name} (@{handle})</b></a> as X Articles. X does not offer an official Article embed and does not allow the article pages to be framed, so each chapter here opens the official article on X. <a href="{prof}" target="_blank" rel="noopener">Follow @{handle} on X</a>. There is also a <a href="{master}" target="_blank" rel="noopener">master chapter list</a> on that account.</p>
  <nav class="jump">
  {toc}
  </nav>
  <p class="meta">In story order. Covers load from X; the stories themselves are read on X. Last checked {updated}.</p>
</header>
<main>
{body}
</main>
<footer class="foot">
  This is an unofficial fan reading list. Every story and image belongs to <a href="{prof}" target="_blank" rel="noopener">@{handle}</a>. The chapter text is not copied here. Please read, like and repost the articles on X.
  If you're the author and want this page changed or taken down, ask <a href="https://x.com/RGuillimanXIII" target="_blank" rel="noopener">@RGuillimanXIII</a> and it will be done.
</footer>
</body>
</html>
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
    if a.files:
        ingest(d, a.files)
    if a.move:
        move(d, a.move, a.after or 'START', a.arc)
    if a.set:
        s = d['chapters'][find(d, a.set)]
        if a.title: s['title'] = a.title
        if a.summary: s['summary'] = a.summary
        if a.arc: s['arc'] = a.arc
        if a.reviewed: s.pop('needs_review', None)
    if a.attach:
        s = d['chapters'][find(d, a.to)]
        if a.attach not in s['post_ids']:
            s['post_ids'].append(a.attach)
        d.get('skipped', {}).pop(a.attach, None)
        for i, x in enumerate(list(d['chapters'])):
            if x['post_ids'] == [a.attach] and x is not s:
                d['chapters'].remove(x)
    if a.exclude:
        s = d['chapters'].pop(find(d, a.exclude))
        d.setdefault('excluded', {})[a.exclude] = 'removed by hand: ' + s['title']
    if a.include:
        c = d.get('posts_cache', {}).get(a.include)
        if not c:
            sys.exit('no cached text for %s; ingest a response containing it first' % a.include)
        d.get('excluded', {}).pop(a.include, None); d.get('skipped', {}).pop(a.include, None)
        entry={'arc': a.arc or 'new', 'post_ids': [a.include], 'date': (c.get('created_at') or '')[:10],
                            'title': a.title or c['text'][:60], 'summary': a.summary or c['text'][:140], 'text': c['text']}
        if c.get('article_id'):
            entry['article_id']=c['article_id']
            entry['article_url']=c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
        if c.get('article_title'):
            entry['article_title']=c['article_title']
        if c.get('cover_url'):
            entry['cover_url']=c['cover_url']
        d['chapters'].append(entry)
        if a.after:
            move(d, a.include, a.after, a.arc)
    if a.updated:
        d['updated'] = a.updated
    save(d)
    build(d)


if __name__ == '__main__':
    main()
