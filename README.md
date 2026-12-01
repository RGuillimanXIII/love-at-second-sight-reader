# Malfoid story reader

Unofficial reading list of Malfoid stories on X, in story order. Each series stays with its author. The stories are read on X. This page does not copy them.

* **[Love at Second Sight](https://x.com/Veydrick)** by [Veydrick (@Veydrick)](https://x.com/Veydrick). X Articles, Book 1 then Book 2. X does not offer an official Article embed (`publish.x.com/oembed` returns 404 for `x.com/i/article/…` URLs; `widgets.js` has no article embed type; `platform.twitter.com/embed/article.html` returns 403). Article pages also cannot be framed (`X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self' https://x.com https://twitter.com`). Each chapter is a card with the official title and cover (the cover loads from X's `pbs.twimg.com` CDN) and a **Read the article on X** link to `https://x.com/i/article/<article id>`. The announcement post is a second link. The article body is not copied.
* **[Letters to My Cousin](https://x.com/jardiniernormie)** by [jardiniernormie (@jardiniernormie)](https://x.com/jardiniernormie), numeric id `1267576165025398785`. These are long-form posts (`note_tweet`), not X Articles. Each part quotes the previous part and carries photos or video. Each part is an official X post embed (`blockquote.twitter-tweet` plus `platform.twitter.com/widgets.js`), so the letter is read on X and views can count. The letter body is not copied into the page. Part 4.5 sits between Part 4 and Part 5. Only the latest edit id of each part is listed.
* **[Karla's Malfoid Shorts](https://x.com/KarlaBoban97)** by [Karla (@KarlaBoban97)](https://x.com/KarlaBoban97), numeric id `2009643135618756609`. Short stories in in-universe order, not posting order. Arcs, in order: prologue, term, poland, together, summer, war. A temporary `new` arc is shown last when a short has not been placed yet. Each short is an official X post embed, same lazy loading as the letters, with `data-conversation="none"`. A thread is one short with more than one id in `post_ids`, and each id is embedded. The page stores the title and a short summary only. The post body is not copied.
* **[Aurondarklord's Malfoid Fics](https://x.com/Aurondarklord)** by [Aurondarklord (@Aurondarklord)](https://x.com/Aurondarklord), numeric id `1349059326346932224`. The author has no formal series title, so this display title is a stand-in and can be renamed. The id and path are `aurondarklords-malfoid-fics`. A rename works the same way as Karla's page: put the old id in `former_paths` and rebuild. The home page sends hashes for the old id to the new path, and the old path becomes a redirect. One chronology, in the author's order, with those arc headings. An entry is either an X Article card (official title, cover when one was resolved, link to `https://x.com/i/article/<article id>`; the announcement post is linked and not embedded) or an official post embed (`data-conversation="none"`, lazy, like the other embeds). The embed's listing title is the short first-line identifier. No article body and no post body is stored. New ingestions wait in a `new` arc with `needs_review` until `--move` places them.

Live site: https://rguillimanxiii.github.io/malfoid-reader/

Repository: `https://github.com/RGuillimanXIII/malfoid-reader`. GitHub Pages serves `master` from the repo root. The Pages path is lowercase `malfoid-reader`.

Veydrick also keeps a [master chapter list](https://x.com/Veydrick/status/2120556483221897255) on X.

## Files

* `chapters.json`: the source of truth. One site, a `series` list.
  * `site`: reader title, GitHub Pages URL, and repo URL.
  * `updated`: the day the list was last checked.
  * `series[]`: one object per series.
    * `id`, `title`, `kind` (`article`, `embed`, or `mixed`), `ingest` (`article`, `letter`, `short`, or `fic`; letters and shorts are embeds, and `fic` is one chronology of both), `blurb`, `author` (`username`, numeric `id`, `name`)
    * `include_in_preview_alt`: optional, default true. The shared preview image still names the original three series, and that alt text is inlined on every page. Aurondarklord's series sets this to false so adding it does not rewrite the other pages. Set it to true after rebuilding `assets/og-image.png`.
    * `non_fic_article_titles`: article titles that are meta, lore, or not Malfoid. A later post of one of these is skipped instead of added.
    * `former_paths`: older page ids. A rebuild writes a redirect and teaches the home page to rewrite hashes. Karla's page used this for `malfoid-shorts`.
    * `source_query`: the X search used on update day
    * `newest_post_id`: the newest post id seen for **that author**. Use it as `since_id`. Tracked per author, on the series.
    * `updated`: optional day that series was last checked. The page uses it when it is set, and otherwise the site `updated`.
    * `arcs[]`: sections inside the series. Love at Second Sight has Book 1 (chapters 1–7) and Book 2 (chapter 8 on). Letters has a single Parts arc. The shorts run prologue, term, poland, together, summer, war. Aurondarklord's fics use the author's chronology labels, from "Between 1st and 2nd year" through "The Battle of Hogwarts", then post-series and not-canon.
    * `chapters[]`: **in story order**.
      * Love at Second Sight: `arc`, `chapter`, `post_ids` (the announcement post), `article_id`, `article_url` (`https://x.com/i/article/<id>`), `cover_url`, `date`, `title`, `summary`, `text` (the announcement caption only, never the article body), `article_title`. New ingestions may also have `needs_review`.
      * Letters to My Cousin: `arc`, `part` (`"4.5"` sorts between `"4"` and `"5"`), `post_ids` (the latest edit id only), `date`, `title`, `summary` (a short caption, never the letter). No letter body.
      * Karla's Malfoid Shorts: `arc`, `post_ids` (more than one when it is a thread), `date`, `title`, `summary`, and optionally `needs_review`. No post body. Order inside the file is in-universe order.
      * Aurondarklord's Malfoid Fics: `arc`, `kind` (`article` or `embed`), `post_ids` (the announcement post for an article, or the story post for an embed), `title`. Articles also have `article_title`, `article_id`, `article_url`, and `cover_url` when a cover was resolved. Embed titles are the first line, at most 60 characters. No announcement text, article body, or post body. Order inside the file is in-universe order. The displayed number follows that order, including a `new` arc at the end.
    * `excluded` / `skipped`: posts deliberately left out, so updates don't suggest them again. Superseded letter edits live in `skipped`.
    * `posts_cache`: short records from ingest. Letter entries store the heading caption only.
* `index.html` is **generated**, so don't edit it. It is the home page: the site title, a short intro, and one entry per series (author, count, and a link). It does not list chapters, parts, or shorts.
* `love-at-second-sight/index.html`, `letters-to-my-cousin/index.html`, `karlas-malfoid-shorts/index.html`, and `aurondarklords-malfoid-fics/index.html` are **generated** too. They hold the listings. Love at Second Sight has no post embed. Letters, shorts, and the Auron story posts are embeds activated by a small ES5 script (safe on iOS Safari) that loads `widgets.js` as each post nears the screen. Auron article chapters are cards, on the same page as those embeds. Chapter and part anchors are unchanged (`#love-at-second-sight-c-1`, `#letters-to-my-cousin-c-4-5`, and the book anchors). Karla's Malfoid Shorts uses `#karlas-malfoid-shorts-c-1` and `#karlas-malfoid-shorts-prologue` (and the other arcs), and also the older `#s1` numbering plus `#prologue`, `#term`, `#poland`, `#together`, `#summer`, and `#war`. A hash on the home page for one of those ids, or for the earlier `#malfoid-shorts-c-1` form, is sent to `/karlas-malfoid-shorts/`. `malfoid-shorts/index.html` is a generated redirect to that page. Aurondarklord's page uses `#aurondarklords-malfoid-fics-c-1` and `#aurondarklords-malfoid-fics-<arc>`. A home-page hash for that id is sent to `/aurondarklords-malfoid-fics/`.
* `assets/style.css` is inlined into each generated page at build time.
* `assets/og-image.png` is the link preview. Rebuild it with `python3 tools/build_og_image.py` after changing the title lockup.
* `scripts/update.py` ingests new posts, edits the order, and rebuilds every generated page (`--help`).

## Updating (twice weekly)

Repo: `https://github.com/RGuillimanXIII/malfoid-reader` (branch `master`)

1. `git pull` in the clone.
2. Fetch posts newer than each series' `newest_post_id` with the X API v2 (the X MCP `search_posts_all`, saving with write_to_file). Do this once per author. Use `max_results=25` and
   `post.fields=created_at,author_id,conversation_id,referenced_tweets,note_tweet,attachments,article,article_title,text,entities,edit_history_tweet_ids`,
   `expansions=attachments.media_keys,article.cover_media`.
   Follow `pagination_token` (`meta.next_token`) until it runs out. Keep each raw response file. Do not page with the `next_token` argument; pass `pagination_token`.
   * Veydrick: `query="from:Veydrick -is:retweet"`, `since_id=<Love at Second Sight newest_post_id>`
   * jardiniernormie: `query="from:jardiniernormie -is:retweet"`, `since_id=<Letters to My Cousin newest_post_id>`
   * KarlaBoban97: `query="from:KarlaBoban97 -is:retweet"`, `since_id=<Karla's Malfoid Shorts newest_post_id>`
   * Aurondarklord: `query="from:Aurondarklord -is:retweet"`, `since_id=<Aurondarklord's Malfoid Fics newest_post_id>`
3. `python3 scripts/update.py resp_veydrick.txt resp_letters.txt resp_karla.txt resp_auron.txt --updated YYYY-MM-DD`
   * A new original @Veydrick post whose X Article title is `Love at Second Sight Chapter N` is inserted in chapter order (Book 1 if N ≤ 7, otherwise Book 2) with `needs_review: true`. The script stores `article_id` / `article_url` (from `article.rest_id` or an `x.com/i/article/…` entity URL) and `cover_url` when present. Everything else goes into that series' `skipped`, with the reason printed.
   * A new @jardiniernormie post is a part only when its text starts with the series title and a part number, such as `Letters to my cousin - Part 13` or `Letters to my cousin - part 4.5`. Case does not matter. A hyphen, en dash, em dash, or colon may separate the title and `Part`, and the spacing around it can vary. A decimal part such as `4.5` is allowed. A post that merely starts with `Part N` is not ingested. Quote-of-previous and photos or video are expected, and a quote post is not rejected. The id stored is the latest edit id (`edit_history_tweet_ids` / `edit_history_post_ids` when present, otherwise the post id). An older edit of a part already on the list is skipped. The script stores the heading as the caption and does not store the letter.
   * A new original @KarlaBoban97 post that mentions Malfoid and has an image is appended to the shorts' `new` arc with `needs_review: true`. The script stores a title (first line, at most 60 characters) and a summary (at most 140 characters). It does not store the post body. A quote post is skipped. A reply is skipped, except a long reply to a short already on the list, which is added for review and called out as a possible `--attach`. Everything else goes into that series' `skipped`, with the reason printed.
   * A new original @Aurondarklord post is not inserted into the chronology. If it has an X Article whose title is not in `non_fic_article_titles`, and whose article id is not already on the list or in `excluded` / `skipped`, it is appended to the `new` arc as an article card with `needs_review: true`. The script stores `article_id`, `article_url`, and `cover_url` when the response includes `article.cover_media` (a URL, or a media key expanded from `includes.media`). It does not store the announcement text or the article body. The initial list links every article and has no covers, because those covers were not resolved without the X API. Otherwise, a long-form story post (note text longer than 280 characters once URLs are removed) is appended to `new` as an embed with `needs_review: true`. The title is the first line, at most 60 characters. The post body is not stored. Retweets, list posts (three or more status/article links, or five or more `t.co` links), quote-only chronology labels, short replies, and announcement-only posts are skipped. A long story that also quotes another post is still an embed. Place a reviewed entry with `--move`. `--after START --arc <arc id>` puts it first in that arc.
   * It's safe to re-run, because known ids are skipped.
   * Do not paste article body text (`article.plain_text`), a letter body (`note_tweet` / `note_post`), a short's post body, or an Aurondarklord story into `chapters.json`.
4. Review anything new, then mark it reviewed and tidy the title or summary if needed:
   * `python3 scripts/update.py --set <ID> --title "Chapter N" --summary "…" --reviewed`
   * A thread continuation: `--attach <ID> --to <FIRST_POST_ID>`. A wrongly added post: `--exclude <ID>`.
     A skipped post that belongs on the list: `--include <ID> --after <PREV_ID> --title … --summary …`.
   * To move one inside its series: `python3 scripts/update.py --move <ID> --after <PREV_ID> [--arc book2]`. For a short, the arc is `prologue`, `term`, `poland`, `together`, `summer`, `war`, or `new`. For an Aurondarklord entry, the arc is one of the chronology ids on that series, or `new`. `--after START --arc summer` puts it first in that arc.
5. `git add -A && git commit -m "Update stories" && git push`. That commit includes `index.html` and every series page, which `update.py` rewrites together. GitHub Pages serves `master` (root) and usually goes live within a minute.

Takedown: if an author wants this changed or removed, contact [@RGuillimanXIII](https://x.com/RGuillimanXIII).
