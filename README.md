# Love at Second Sight by @Veydrick

This is an unofficial reading list of **[Veydrick (@Veydrick)](https://x.com/Veydrick)**'s
*Love at Second Sight* chapters, in story order.

Each chapter is an [X Article](https://x.com/i/article/2119462137324023808). X does **not** offer an official Article embed (`publish.x.com/oembed` returns 404 for `x.com/i/article/…` URLs; `widgets.js` has no article embed type; `platform.twitter.com/embed/article.html` returns 403). Article pages also cannot be framed (`X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self' https://x.com https://twitter.com`). Official tweet embeds only show the short announcement post, not the article body.

So this site does not embed ordinary posts, and it does not copy the stories. Each chapter is a card with the official title and cover (the cover image is loaded from X's `pbs.twimg.com` CDN) and a **Read the article on X** link to `https://x.com/i/article/<article id>`.

Live site: https://rguillimanxiii.github.io/love-at-second-sight-reader/

The author also keeps a [master chapter list](https://x.com/Veydrick/status/2120556483221897255) on X.

## Files

* `chapters.json`: the source of truth.
  * `author`: handle and numeric X id (`2110169099573559296`)
  * `site`: series title, GitHub Pages URL, repo URL, and the master-list post
  * `arcs[]`: Book 1 (chapters 1–7) and Book 2 (chapter 8 on)
  * `chapters[]`: **in story order**. Each has `arc`, `chapter`, `post_ids` (the announcement post; more than one if it's a thread), `article_id`, `article_url` (`https://x.com/i/article/<id>`), `cover_url` (X CDN), `date`, `title`, `summary`, `text` (the announcement-post caption only, never the article body), and `article_title`. New ingestions may also have `needs_review`.
  * `excluded` / `skipped`: posts that were deliberately left out (the master list and its link replies, polls, quote posts, announcements), so updates don't suggest them again.
  * `newest_post_id`: the newest of the author's posts seen so far. Use it as `since_id`.
* `index.html` is **generated**, so don't edit it. It's one static page with the CSS inlined. No `widgets.js`.
* `assets/style.css` gets inlined into `index.html` at build time.
* `scripts/update.py` ingests new posts, edits the order and rebuilds the page (`--help`).

## Updating (twice weekly)

Local clone: `/workspace/love-at-second-sight-reader`  
Repo: `https://github.com/RGuillimanXIII/love-at-second-sight-reader` (branch `master`)

1. `cd /workspace/love-at-second-sight-reader && git pull`
2. Fetch posts newer than `newest_post_id` with the X API v2 (the X MCP `search_posts_all`, saving with write_to_file):
   `query="from:Veydrick -is:retweet"`, `since_id=<newest_post_id>`, `max_results=25`,
   `post.fields=created_at,author_id,conversation_id,referenced_tweets,note_tweet,attachments,article,article_title,text,entities`,
   `expansions=attachments.media_keys,article.cover_media`. Follow `pagination_token` (`meta.next_token`) until it runs out.
   Keep each raw response file. Do not page with the `next_token` argument; pass `pagination_token`.
3. `python3 scripts/update.py resp1.txt [resp2.txt ...] --updated YYYY-MM-DD`
   * A new original post whose X Article title is `Love at Second Sight Chapter N` is inserted in chapter order
     (Book 1 if N ≤ 7, otherwise Book 2) with `needs_review: true`. The script stores `article_id` / `article_url` (from `article.rest_id` or an `x.com/i/article/…` entity URL) and `cover_url` when present.
     Everything else goes into `skipped`, with the reason printed.
   * It's safe to re-run, because known ids are skipped.
   * Do not paste article body text (`article.plain_text`) into `chapters.json`. The announcement caption is enough.
4. Review any new chapter, then mark it reviewed and tidy the title/summary if needed:
   * `python3 scripts/update.py --set <ID> --title "Chapter N" --summary "…" --reviewed`
   * A thread continuation: `--attach <ID> --to <FIRST_POST_ID>`. A wrongly added post: `--exclude <ID>`.
     A skipped post that's really a chapter: `--include <ID> --after <PREV_ID> --title … --summary …`.
   * To move one: `python3 scripts/update.py --move <ID> --after <PREV_ID> [--arc book2]`
5. `git add -A && git commit -m "Update chapters" && git push`. GitHub Pages serves `master` (root) and usually goes live within a minute.

Takedown: if the author wants this changed or removed, contact [@RGuillimanXIII](https://x.com/RGuillimanXIII).
