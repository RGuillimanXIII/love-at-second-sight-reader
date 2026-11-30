# Love at Second Sight by @Veydrick

This is an unofficial reading list of **[Veydrick (@Veydrick)](https://x.com/Veydrick)**'s
*Love at Second Sight* chapters, in story order. Every chapter appears as an official X embed
(`blockquote.twitter-tweet` + `platform.twitter.com/widgets.js`), so views, likes and reposts all go to the original posts.
The chapters themselves are X Articles; this site embeds those posts rather than copying the story text.

Live site: https://rguillimanxiii.github.io/love-at-second-sight-reader/

The author also keeps a [master chapter list](https://x.com/Veydrick/status/2120556483221897255) on X.

## Files

* `chapters.json`: the source of truth.
  * `author`: handle and numeric X id (`2110169099573559296`)
  * `site`: series title, GitHub Pages URL, repo URL, and the master-list post
  * `arcs[]`: Book 1 (chapters 1–7) and Book 2 (chapter 8 on)
  * `chapters[]`: **in story order**. Each has `arc`, `chapter`, `post_ids` (more than one if it's a thread), `date`, `title`, `summary`, `text` (the post caption, shown as a fallback inside the blockquote), and `article_title`. New ingestions may also have `needs_review`.
  * `excluded` / `skipped`: posts that were deliberately left out (the master list and its link replies, polls, quote posts, announcements), so updates don't suggest them again.
  * `newest_post_id`: the newest of the author's posts seen so far. Use it as `since_id`.
* `index.html` is **generated**, so don't edit it. It's one static page with the CSS inlined and a small ES5 script.
  Embeds activate lazily, a few screens ahead, and the post caption sits inside each blockquote as a fallback, so the page also works when
  `widgets.js` is blocked, for example in some in-app browsers.
* `assets/style.css` gets inlined into `index.html` at build time.
* `scripts/update.py` ingests new posts, edits the order and rebuilds the page (`--help`).

## Updating (twice weekly)

Local clone: `/workspace/love-at-second-sight-reader`  
Repo: `https://github.com/RGuillimanXIII/love-at-second-sight-reader` (branch `master`)

1. `cd /workspace/love-at-second-sight-reader && git pull`
2. Fetch posts newer than `newest_post_id` with the X API v2 (the X MCP `search_posts_all`, saving with write_to_file):
   `query="from:Veydrick -is:retweet"`, `since_id=<newest_post_id>`, `max_results=25`,
   `post.fields=created_at,author_id,conversation_id,referenced_tweets,note_tweet,attachments,article,article_title,text`,
   `expansions=attachments.media_keys,article.cover_media`. Follow `pagination_token` (`meta.next_token`) until it runs out.
   Keep each raw response file. Do not page with the `next_token` argument; pass `pagination_token`.
3. `python3 scripts/update.py resp1.txt [resp2.txt ...] --updated YYYY-MM-DD`
   * A new original post whose X Article title is `Love at Second Sight Chapter N` is inserted in chapter order
     (Book 1 if N ≤ 7, otherwise Book 2) with `needs_review: true`.
     Everything else goes into `skipped`, with the reason printed.
   * It's safe to re-run, because known ids are skipped.
   * Do not paste article body text (`article.plain_text`) into `chapters.json`. The caption is enough for the fallback.
4. Review any new chapter, then mark it reviewed and tidy the title/summary if needed:
   * `python3 scripts/update.py --set <ID> --title "Chapter N" --summary "…" --reviewed`
   * A thread continuation: `--attach <ID> --to <FIRST_POST_ID>`. A wrongly added post: `--exclude <ID>`.
     A skipped post that's really a chapter: `--include <ID> --after <PREV_ID> --title … --summary …`.
   * To move one: `python3 scripts/update.py --move <ID> --after <PREV_ID> [--arc book2]`
5. `git add -A && git commit -m "Update chapters" && git push`. GitHub Pages serves `master` (root) and usually goes live within a minute.

Takedown: if the author wants this changed or removed, contact [@RGuillimanXIII](https://x.com/RGuillimanXIII).
