# Malfoid story reader

Unofficial reading list of Malfoid stories on X, in story order. Each series stays with its author. Love at Second Sight and Karla's Malfoid Shorts are read on X and are not copied here. Letters to My Cousin is shown here with the author's permission, with a link to each original post.

* **[Love at Second Sight](https://x.com/Veydrick)** by [Veydrick (@Veydrick)](https://x.com/Veydrick). X Articles, Book 1 then Book 2. X does not offer an official Article embed (`publish.x.com/oembed` returns 404 for `x.com/i/article/…` URLs; `widgets.js` has no article embed type; `platform.twitter.com/embed/article.html` returns 403). Article pages also cannot be framed (`X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self' https://x.com https://twitter.com`). Each chapter is a card with the official title and cover (the cover loads from X's `pbs.twimg.com` CDN) and a **Read the article on X** link to `https://x.com/i/article/<article id>`. The announcement post is a second link. The article body is not copied.
* **[Letters to My Cousin](https://x.com/jardiniernormie)** by [jardiniernormie (@jardiniernormie)](https://x.com/jardiniernormie), numeric id `1267576165025398785`. These are long-form posts (`note_tweet`), not X Articles. With the author's permission, each part's letter and pictures are shown on the series page, Part 5 includes its video, and each part links to the original post. The quoted previous post is not shown. Previous and next part links on the page replace that chain. Part 4.5 sits between Part 4 and Part 5. Only the latest edit id of each part is listed. The letter text and media live in `letters-to-my-cousin/letters.json`. This is the only series whose text is copied. Love at Second Sight and Karla's Malfoid Shorts are not.
* **[Karla's Malfoid Shorts](https://x.com/KarlaBoban97)** by [Karla (@KarlaBoban97)](https://x.com/KarlaBoban97), numeric id `2009643135618756609`. Short stories in in-universe order, not posting order. Arcs, in order: prologue, term, poland, together, summer, war. A temporary `new` arc is shown last when a short has not been placed yet. Each short is an official X post embed, same lazy loading as the letters, with `data-conversation="none"`. A thread is one short with more than one id in `post_ids`, and each id is embedded. The page stores the title and a short summary only. The post body is not copied.

Live site: https://rguillimanxiii.github.io/malfoid-reader/

Repository: `https://github.com/RGuillimanXIII/malfoid-reader`. GitHub Pages serves `master` from the repo root. The Pages path is lowercase `malfoid-reader`.

Veydrick also keeps a [master chapter list](https://x.com/Veydrick/status/2120556483221897255) on X.

## Files

* `chapters.json`: the source of truth. One site, a `series` list.
  * `site`: reader title, GitHub Pages URL, and repo URL.
  * `updated`: the day the list was last checked.
  * `series[]`: one object per series.
    * `id`, `title`, `kind` (`article`, `embed`, or `extracted`), `ingest` (`article`, `letter`, or `short`), `blurb`, optional `page_credit` (the series page shows this instead of `blurb`; Love at Second Sight uses it for the short credit line), optional `permission_url` and `media_dir` on an extracted series, `author` (`username`, numeric `id`, `name`). Letters to My Cousin is `extracted` / `letter`. Karla's Malfoid Shorts is `embed` / `short`. Love at Second Sight is `article`.
    * `source_query`: the X search used on update day
    * `newest_post_id`: the newest post id seen for **that author**. Use it as `since_id`. Tracked per author, on the series.
    * `updated`: optional day that series was last checked. The page uses it when it is set, and otherwise the site `updated`.
    * `arcs[]`: sections inside the series. Love at Second Sight has Book 1 (chapters 1–7) and Book 2 (chapter 8 on). Letters has a single Parts arc. The shorts run prologue, term, poland, together, summer, war.
    * `chapters[]`: **in story order**.
      * Love at Second Sight: `arc`, `chapter`, `post_ids` (the announcement post), `article_id`, `article_url` (`https://x.com/i/article/<id>`), `cover_url`, `date`, `title`, `summary`, `text` (the announcement caption only, never the article body), `article_title`. New ingestions may also have `needs_review`.
      * Letters to My Cousin: `arc`, `part` (`"4.5"` sorts between `"4"` and `"5"`), `post_ids` (the latest edit id only), `date`, `title`, `summary` (a short caption such as `Posted YYYY-MM-DD.`). No letter body on the chapter row. The body, heading, and media are in the sidecar, keyed by that latest edit id.
      * Karla's Malfoid Shorts: `arc`, `post_ids` (more than one when it is a thread), `date`, `title`, `summary`, and optionally `needs_review`. No post body. Order inside the file is in-universe order.
    * `excluded` / `skipped`: posts deliberately left out, so updates don't suggest them again. Superseded letter edits live in `skipped`.
    * `posts_cache`: short records from ingest. Letter entries store the heading caption only.
* `letters-to-my-cousin/letters.json` is the sidecar for that series only, keyed by the latest edit id. Each record holds `text` (verbatim, `note_tweet` when the post has one), `text_source`, `heading`, `body_offset`, `media`, `entities_urls`, `edit_history_post_ids`, and `quoted_post_id`. `update.py` rewrites it on ingest. Do not put a letter body in `chapters.json`.
* `letters-to-my-cousin/media/` holds the vendored photos, the Part 5 video, and its poster. Paths in the sidecar are relative to the series page (`media/part-1-1.jpg`) and to the repo (`repo_path`).
* `index.html` is **generated**, so don't edit it. It is the home page: the site title, a short intro, and one entry per series (author, count, and a link). It does not list chapters, parts, or shorts.
* `love-at-second-sight/index.html`, `letters-to-my-cousin/index.html`, and `karlas-malfoid-shorts/index.html` are **generated** too. They hold the listings. Love at Second Sight has no post embed. Letters to My Cousin shows the letter text and vendored pictures, and does not load `widgets.js`. Karla's Malfoid Shorts embeds are activated by a small ES5 script (safe on iOS Safari) that loads `widgets.js` as each post nears the screen. Chapter and part anchors are unchanged (`#love-at-second-sight-c-1`, `#letters-to-my-cousin-c-4-5`, `#letters-to-my-cousin-c-14`, and the book anchors). Karla's Malfoid Shorts uses `#karlas-malfoid-shorts-c-1` and `#karlas-malfoid-shorts-prologue` (and the other arcs), and also the older `#s1` numbering plus `#prologue`, `#term`, `#poland`, `#together`, `#summer`, and `#war`. A hash on the home page for one of those ids, or for the earlier `#malfoid-shorts-c-1` form, is sent to `/karlas-malfoid-shorts/`. `malfoid-shorts/index.html` is a generated redirect to that page.
* `assets/style.css` is inlined into each generated page at build time.
* `assets/og-image.png` is the link preview. Rebuild it with `python3 tools/build_og_image.py` after changing the title lockup.
* `scripts/update.py` ingests new posts, edits the order, and rebuilds every generated page (`--help`).

## Updating (twice weekly)

Repo: `https://github.com/RGuillimanXIII/malfoid-reader` (branch `master`)

1. `git pull` in the clone.
2. Fetch posts newer than each series' `newest_post_id` with the X API v2 (the X MCP `search_posts_all`, saving with write_to_file). Do this once per author. `update.py` makes no network calls; it only reads these saved responses. Use `max_results=25` and
   `post.fields=created_at,author_id,conversation_id,referenced_tweets,note_tweet,attachments,article,article_title,text,entities,edit_history_tweet_ids`,
   `expansions=attachments.media_keys,article.cover_media`.
   Follow `pagination_token` (`meta.next_token`) until it runs out. Keep each raw response file. Do not page with the `next_token` argument; pass `pagination_token`.
   * Veydrick: `query="from:Veydrick -is:retweet"`, `since_id=<Love at Second Sight newest_post_id>`
   * jardiniernormie: `query="from:jardiniernormie -is:retweet"`, `since_id=<Letters to My Cousin newest_post_id>`. The saved search has to include the letter and its pictures, or a new part cannot be stored. Request `post.fields=created_at,author_id,conversation_id,referenced_tweets,note_tweet,attachments,entities,edit_history_tweet_ids,text`, `expansions=attachments.media_keys,referenced_tweets.id`, and `media.fields=type,url,preview_image_url,alt_text,width,height,variants,duration_ms,media_key`. `note_tweet` is the letter when X has one. `referenced_tweets.id` is only so the quote id is present; the quoted post is not rendered.
   * KarlaBoban97: `query="from:KarlaBoban97 -is:retweet"`, `since_id=<Karla's Malfoid Shorts newest_post_id>`
3. `python3 scripts/update.py resp_veydrick.txt resp_letters.txt resp_karla.txt --updated YYYY-MM-DD && python3 scripts/update.py --fetch-media`
   * A new original @Veydrick post whose X Article title is `Love at Second Sight Chapter N` is inserted in chapter order (Book 1 if N ≤ 7, otherwise Book 2) with `needs_review: true`. The script stores `article_id` / `article_url` (from `article.rest_id` or an `x.com/i/article/…` entity URL) and `cover_url` when present. Everything else goes into that series' `skipped`, with the reason printed.
   * A new @jardiniernormie post is a part only when its text starts with the series title and a part number, such as `Letters to my cousin - Part 13` or `Letters to my cousin - part 4.5`. Case does not matter. A hyphen, en dash, em dash, or colon may separate the title and `Part`, and the spacing around it can vary. A decimal part such as `4.5` is allowed. A post that merely starts with `Part N` is not ingested. Quote-of-previous and photos or video are expected, and a quote post is not rejected. The id stored is the latest edit id (`edit_history_tweet_ids` / `edit_history_post_ids` when present, otherwise the post id). An older edit of a part already on the list is skipped. The script stores the letter in `letters-to-my-cousin/letters.json`: `note_tweet` when present, otherwise `text`. It also stores the attached media, in attachment order. A later edit of a part replaces that text and media and sets `needs_review`. A trailing `https://t.co/…` is removed only when the body came from `text` and that link is the post's own media or a link to a `/status/` quote. Nothing else is removed. U+2028 and U+2029 are kept in the sidecar and turned into newlines when the page is built. The quoted post is not stored as a second letter. A reply that only points at the next part is not a part. Its text is kept in the sidecar so `--attach` can append it, in order, if it really continues the letter. `--fetch-media` then downloads any missing file into `letters-to-my-cousin/media/` (a photo from `?format=jpg&name=orig`, a video from the highest-bitrate mp4 plus `preview_image_url` as the poster) and records bytes and sha256. Plain `--build` stays offline.
   * A new original @KarlaBoban97 post that mentions Malfoid and has an image is appended to the shorts' `new` arc with `needs_review: true`. The script stores a title (first line, at most 60 characters) and a summary (at most 140 characters). It does not store the post body. A quote post is skipped. A reply is skipped, except a long reply to a short already on the list, which is added for review and called out as a possible `--attach`. Everything else goes into that series' `skipped`, with the reason printed.
   * It's safe to re-run, because known ids are skipped.
   * Do not paste article body text (`article.plain_text`) or a short's post body into `chapters.json`. Do not paste a Letters to My Cousin body into `chapters.json` either. Ingest writes that text to the sidecar, and only for this series. Love at Second Sight and Karla's Malfoid Shorts never take a post body. `python3 scripts/update.py --self-test` checks that.
4. Review anything new, then mark it reviewed and tidy the title or summary if needed:
   * `python3 scripts/update.py --set <ID> --title "Chapter N" --summary "…" --reviewed`
   * A thread continuation: `--attach <ID> --to <FIRST_POST_ID>`. A wrongly added post: `--exclude <ID>`.
     A skipped post that belongs on the list: `--include <ID> --after <PREV_ID> --title … --summary …`.
   * To move one inside its series: `python3 scripts/update.py --move <ID> --after <PREV_ID> [--arc book2]`. For a short, the arc is `prologue`, `term`, `poland`, `together`, `summer`, `war`, or `new`. `--after START --arc summer` puts it first in that arc.
5. `git add -A && git commit -m "Update stories" && git push`. That commit includes `index.html` and every series page, which `update.py` rewrites together. GitHub Pages serves `master` (root) and usually goes live within a minute.

Takedown: if an author wants this changed or removed, contact [@RGuillimanXIII](https://x.com/RGuillimanXIII).
