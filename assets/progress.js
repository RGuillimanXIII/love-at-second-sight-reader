/* Reading progress. One cookie, malfoid-read, keyed by series id.
   Chapter order is the inline catalog from chapters.json.
   page: the open chapter page is the displayed chapter.
   external: a click on that chapter's article link is the displayed chapter.
     Backtracking or skipping prompts on this page before navigation.
   anchor: the hash opened, an anchor click, or the chapter settled in view
     after the reader scrolls. The catalog is not applied on first paint.
   No tracked chapter, or the next chapter, advances silently.
   ES5, so the X in-app browser can run it. It never touches tweet embeds. */
(function (factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document === 'undefined') return;
  api.install();
})(function () {
  var dismissed = {};

  function indexOf(chapters, id) {
    if (!id || !chapters) return -1;
    for (var i = 0; i < chapters.length; i++) {
      if (chapters[i].id === id) return i;
    }
    return -1;
  }

  function decide(chapters, trackedId, displayedId) {
    var shown = indexOf(chapters, displayedId);
    if (shown < 0) return { action: 'noop', shown: -1, tracked: -1 };
    var tracked = indexOf(chapters, trackedId);
    if (tracked < 0 || shown === tracked + 1) return { action: 'advance', shown: shown, tracked: tracked };
    if (shown === tracked) return { action: 'noop', shown: shown, tracked: tracked };
    return { action: 'prompt', shown: shown, tracked: tracked };
  }

  function decodeStore(raw) {
    if (!raw) return {};
    try {
      var obj = JSON.parse(decodeURIComponent(raw));
      if (!obj || Object.prototype.toString.call(obj) !== '[object Object]') return {};
      var out = {};
      for (var k in obj) {
        if (Object.prototype.hasOwnProperty.call(obj, k) && typeof obj[k] === 'string' && obj[k]) {
          out[k] = obj[k];
        }
      }
      return out;
    } catch (e) {
      return {};
    }
  }

  function encodeStore(store) {
    return encodeURIComponent(JSON.stringify(store));
  }

  function cookieHeader(name, store, path, maxAge) {
    return name + '=' + encodeStore(store) + '; Path=' + path + '; Max-Age=' + maxAge + '; SameSite=Lax';
  }

  function readConfig() {
    var el = document.getElementById('malfoid-progress');
    if (!el) return null;
    try {
      return JSON.parse(el.textContent || el.innerText || '');
    } catch (e) {
      return null;
    }
  }

  function readStore(cfg) {
    var prefix = cfg.cookie + '=';
    var all = (document.cookie || '').split(';');
    for (var i = 0; i < all.length; i++) {
      var part = all[i].replace(/^\s+/, '');
      if (part.indexOf(prefix) === 0) return decodeStore(part.substring(prefix.length));
    }
    return {};
  }

  function writeStore(cfg, store) {
    var header = cookieHeader(cfg.cookie, store, cfg.path, cfg.maxAge);
    if (header.length > 4096) return;
    document.cookie = header;
  }

  function findChapter(chapters, id) {
    var i = indexOf(chapters, id);
    return i < 0 ? null : chapters[i];
  }

  function listsOf(cfg) {
    if (cfg.page === 'home') return cfg.series || [];
    return [{ id: cfg.series, chapters: cfg.chapters || [] }];
  }

  function slotFor(seriesId) {
    var nodes = document.querySelectorAll('.read-continue');
    for (var i = 0; i < nodes.length; i++) {
      if (nodes[i].getAttribute('data-for') === seriesId) return nodes[i];
    }
    return null;
  }

  function clearNode(el) {
    while (el.firstChild) el.removeChild(el.firstChild);
  }

  function refreshContinue(cfg) {
    var store = readStore(cfg);
    var lists = listsOf(cfg);
    for (var i = 0; i < lists.length; i++) {
      var block = lists[i];
      var el = slotFor(block.id);
      if (!el) continue;
      var ch = findChapter(block.chapters || [], store[block.id]);
      clearNode(el);
      if (!ch) {
        el.setAttribute('hidden', '');
        continue;
      }
      el.appendChild(document.createTextNode('Continue: '));
      var a = document.createElement('a');
      a.href = ch.url;
      if (ch.where === 'external') {
        a.target = '_blank';
        a.rel = 'noopener';
      }
      a.appendChild(document.createTextNode(ch.title));
      el.appendChild(a);
      el.removeAttribute('hidden');
    }
  }

  function removeBanner() {
    var box = document.getElementById('read-banner');
    if (box && box.parentNode) box.parentNode.removeChild(box);
  }

  function followLink(link) {
    if (!link || !link.href) return;
    if (link.blank) {
      var opened = window.open(link.href, '_blank', 'noopener');
      if (!opened) window.location.href = link.href;
      return;
    }
    window.location.href = link.href;
  }

  function showBanner(cfg, chapters, trackedIndex, shownIndex, follow) {
    var tracked = chapters[trackedIndex];
    var shown = chapters[shownIndex];
    if (!tracked || !shown) return;
    var header = document.querySelector('header.hero') || document.body;
    var box = document.getElementById('read-banner');
    if (!box) {
      box = document.createElement('div');
      box.id = 'read-banner';
      box.className = 'read-banner';
      box.setAttribute('role', 'region');
      box.setAttribute('aria-label', 'Reading place');
      header.insertBefore(box, header.firstChild);
    }
    clearNode(box);

    var close = document.createElement('button');
    close.type = 'button';
    close.className = 'read-x';
    close.setAttribute('aria-label', 'Dismiss');
    close.appendChild(document.createTextNode('\u00d7'));
    close.onclick = function () {
      dismissed[shown.id] = true;
      removeBanner();
    };

    var actions = document.createElement('p');
    actions.className = 'read-actions';

    var go = document.createElement('a');
    go.className = 'btn';
    go.href = tracked.url;
    if (tracked.where === 'external') {
      go.target = '_blank';
      go.rel = 'noopener';
    }
    go.appendChild(document.createTextNode('Go to ' + tracked.title));
    if (tracked.where === 'anchor') {
      go.onclick = function () {
        dismissed[shown.id] = true;
        removeBanner();
      };
    }

    var set = document.createElement('button');
    set.type = 'button';
    set.className = 'btn';
    set.appendChild(document.createTextNode('Set ' + shown.title + ' as my current chapter'));
    set.onclick = function () {
      var store = readStore(cfg);
      store[cfg.series] = shown.id;
      writeStore(cfg, store);
      dismissed[shown.id] = true;
      removeBanner();
      refreshContinue(cfg);
      if (follow) followLink(follow);
    };

    actions.appendChild(go);
    actions.appendChild(set);
    box.appendChild(close);
    box.appendChild(actions);
  }

  function applyDisplayed(cfg, displayedId, follow) {
    var chapters = cfg.chapters || [];
    var store = readStore(cfg);
    var decision = decide(chapters, store[cfg.series], displayedId);
    if (decision.action === 'advance') {
      store[cfg.series] = displayedId;
      writeStore(cfg, store);
      removeBanner();
      refreshContinue(cfg);
      return;
    }
    if (decision.action === 'prompt') {
      if (dismissed[displayedId]) return;
      showBanner(cfg, chapters, decision.tracked, decision.shown, follow || null);
      return;
    }
    if (store[cfg.series] && store[cfg.series] === displayedId) removeBanner();
  }

  function anchorNodes(chapters) {
    var nodes = [];
    for (var i = 0; i < chapters.length; i++) {
      if (chapters[i].where !== 'anchor' || !chapters[i].anchor) continue;
      var el = document.getElementById(chapters[i].anchor);
      if (el) nodes.push({ el: el, ch: chapters[i] });
    }
    return nodes;
  }

  function chapterFromHash(chapters) {
    var h = (window.location.hash || '').replace(/^#/, '');
    if (!h) return null;
    for (var i = 0; i < chapters.length; i++) {
      if (chapters[i].where === 'anchor' && chapters[i].anchor === h) return chapters[i];
    }
    return null;
  }

  function pickVisible(nodes) {
    var viewH = window.innerHeight || document.documentElement.clientHeight || 0;
    var line = viewH * 0.28;
    var chosen = null;
    var i;
    for (i = 0; i < nodes.length; i++) {
      var r = nodes[i].el.getBoundingClientRect();
      if (r.bottom <= 0 || r.top >= viewH) continue;
      if (r.top <= line) chosen = nodes[i].ch;
    }
    if (chosen) return chosen;
    for (i = 0; i < nodes.length; i++) {
      var rect = nodes[i].el.getBoundingClientRect();
      if (rect.bottom > 0 && rect.top < viewH) return nodes[i].ch;
    }
    return null;
  }

  function linkFromEvent(e) {
    var node = e.target;
    while (node && node !== document && node.tagName !== 'A') node = node.parentNode;
    if (!node || node === document || !node.getAttribute) return null;
    return node;
  }

  function bindExternal(cfg) {
    var chapters = cfg.chapters || [];
    var external = false;
    for (var i = 0; i < chapters.length; i++) {
      if (chapters[i].where === 'external') external = true;
    }
    if (!external) return;
    document.addEventListener('click', function (e) {
      var node = linkFromEvent(e);
      if (!node) return;
      var id = node.getAttribute('data-read');
      if (!id) return;
      var ch = findChapter(chapters, id);
      if (!ch || ch.where !== 'external') return;
      var store = readStore(cfg);
      var decision = decide(chapters, store[cfg.series], id);
      if (decision.action === 'advance') {
        store[cfg.series] = id;
        writeStore(cfg, store);
        refreshContinue(cfg);
        return;
      }
      if (decision.action !== 'prompt') return;
      e.preventDefault();
      showBanner(cfg, chapters, decision.tracked, decision.shown, {
        href: node.href,
        blank: node.getAttribute('target') === '_blank' || e.metaKey || e.ctrlKey || e.shiftKey
      });
    });
  }

  function bindAnchors(cfg) {
    var chapters = cfg.chapters || [];
    var nodes = anchorNodes(chapters);
    if (!nodes.length) return;
    // Ignore the scroll that restores a page. A later scroll, including a
    // scrollbar drag, settles on the chapter in view.
    var readyAt = Date.now() + 600;
    var timer = null;
    function settle() {
      var ch = pickVisible(nodes);
      if (ch) applyDisplayed(cfg, ch.id);
    }
    window.addEventListener('scroll', function () {
      if (Date.now() < readyAt) return;
      if (timer) clearTimeout(timer);
      timer = setTimeout(settle, 400);
    }, false);
    window.addEventListener('hashchange', function () {
      var ch = chapterFromHash(chapters);
      if (ch) applyDisplayed(cfg, ch.id);
    }, false);
    document.addEventListener('click', function (e) {
      var node = linkFromEvent(e);
      if (!node) return;
      var href = node.getAttribute('href') || '';
      if (href.charAt(0) !== '#') return;
      var id = href.substring(1);
      for (var i = 0; i < chapters.length; i++) {
        if (chapters[i].where === 'anchor' && chapters[i].anchor === id) {
          applyDisplayed(cfg, chapters[i].id);
          return;
        }
      }
    });
    var opened = chapterFromHash(chapters);
    if (opened) applyDisplayed(cfg, opened.id);
  }

  function sync(cfg) {
    dismissed = {};
    removeBanner();
    refreshContinue(cfg);
    if (cfg.page === 'chapter' && cfg.current) applyDisplayed(cfg, cfg.current);
    if (cfg.page === 'series') {
      var opened = chapterFromHash(cfg.chapters || []);
      if (opened) applyDisplayed(cfg, opened.id);
    }
  }

  function install() {
    var cfg;
    try {
      cfg = readConfig();
      if (!cfg || !cfg.cookie || !cfg.path) return;
      if (cfg.page === 'series') {
        bindExternal(cfg);
        bindAnchors(cfg);
      }
      sync(cfg);
      window.addEventListener('pageshow', function (e) {
        if (e.persisted) sync(cfg);
      });
    } catch (err) {
      return;
    }
  }

  return {
    decide: decide,
    indexOf: indexOf,
    decodeStore: decodeStore,
    encodeStore: encodeStore,
    cookieHeader: cookieHeader,
    install: install
  };
});
