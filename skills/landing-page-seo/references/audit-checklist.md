# Audit checklist

Run each command against the production URL (`SITE=https://example.com`) and the local files. Record the result in the audit table.

## Crawl and status

| Check | Command | Good |
|---|---|---|
| Home is up | `curl -s -o /dev/null -w '%{http_code}\n' $SITE/` | `200` |
| Unknown path | `curl -s -o /dev/null -w '%{http_code}\n' $SITE/does-not-exist-123` | `404`, not `200` |
| robots.txt | `curl -sI $SITE/robots.txt` | `200`, `text/plain`, contains `Sitemap:` |
| sitemap.xml | `curl -sI $SITE/sitemap.xml` and `xmllint --noout sitemap.xml` | `200`, XML content type, valid |
| www variant | `curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' https://www.example.com/` | `301` to the apex (or the reverse), never two live copies |
| http to https | same with `http://` | `301` to https |
| No accidental noindex | `curl -sI $SITE/ \| rg -i x-robots` and `rg -n 'name="robots"' *.html` | nothing on indexable pages |
| Googlebot not blocked | `curl -s -o /dev/null -w '%{http_code}\n' -A 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)' $SITE/` | `200` (WAF or bot fight mode can block) |
| Old host retired | old GitHub Pages or Vercel URL | `404` or `301`, not a duplicate copy |
| Repo files exposed | `curl -sI $SITE/README.md`, `$SITE/.github/FUNDING.yml` | `404`, or `X-Robots-Tag: noindex` |
| Production equals repo | `curl -s $SITE/ \| diff - index.html` | only host rewrites (for example Cloudflare email obfuscation) |

## Head tags (per page)

```sh
rg -n '<title>|name="description"|rel="canonical"|og:|twitter:|apple-touch-icon|rel="icon"|manifest|ld\+json' *.html
```

- Title has brand plus keyword, unique per page.
- Canonical is absolute and points to itself (not to the home page on subpages).
- `og:image` absolute, 1200x630 (`sips -g pixelWidth -g pixelHeight og.png` or `file og.png`).
- Legal pages (privacy, terms) have their own title, description and canonical; 404 has `noindex`.

## Content

- Exactly one `h1`; it or a line next to it carries the brand or category keyword.
- Main keyword appears in title, description, first paragraph, at least one `h2`.
- Images have meaningful `alt` (decorative ones `alt=""`).
- Facts shown only inside JS widgets are also present in static text.
- FAQ answers are specific and match the app data.

## Generated pages

Run on the build output folder (`OUT`) after every template or data change. Build into an empty folder first: some static generators keep old pages whose URL changed, and those stale files show up as false findings.

```python
import pathlib, re, html
from collections import Counter
OUT = "_site"  # the site's build output folder
titles = Counter()
for f in sorted(pathlib.Path(OUT).rglob("*.html")):
    t = f.read_text(encoding="utf-8")
    m = re.search(r"<title>(.*?)</title>", t, re.S)
    title = html.unescape(m.group(1).strip()) if m else ""
    m = re.search(r'<meta[^>]*name=["\']description["\'][^>]*>', t)
    m = m and re.search(r'content=["\'](.*?)["\']', m.group(0), re.S)
    desc = html.unescape(m.group(1)) if m else ""
    noindex = bool(re.search(r'<meta[^>]*name=["\']robots["\'][^>]*noindex', t))
    titles[title] += 1
    if not title or len(title) > 60 or not desc or len(desc) > 160:
        print(f, len(title), len(desc), "noindex" if noindex else "")
print("duplicate titles:", [t for t, n in titles.items() if n > 1])
```

- Pages with no real content are `noindex` and absent from the sitemap; pages with content are indexable and listed. Compare the two counts.
- No duplicate titles across generated pages.

## Store links

- `rg -n 'play.google.com/store/apps|apps.apple.com' -g '*.html' -g '*.njk' -g '*.js'`: links from the site carry a referrer or campaign; share pages and JSON-LD `downloadUrl` stay clean.

## Speed

- Largest hero element: GIF, huge PNG, or web font? (`ls -la assets/`, check the hero markup.)
- Third-party render-blocking requests (`fonts.googleapis.com`, analytics in `<head>` without `defer`).
- Images have `width`/`height`; below-the-fold images lazy.
- Optional: `npx lighthouse $SITE --only-categories=performance,seo --quiet --chrome-flags=--headless`.

## Competitor sites

Read every rival with a site, not only the ones named in the request (a competitor list in the repo counts). Done for 25 clipboard apps on 2026-12-21.

- Content: one reader per 4 or 5 sites, each told what our site already has, so it reports only gaps: hero line and CTA, prices and trial, sections we lack, claims, what changed since the last note
- Source: one `curl` loop over the home pages with a desktop browser User-Agent, printing `<title>`, meta description, `og:image`, canonical, the `hreflang` count, the JSON-LD `@type` set, the `sitemap.xml` URL count (and how many look like `/blog`, `/vs/`, `/compare`, `/alternatives`) and whether `llms.txt` answers 200. The sitemap count shows who invests in search pages faster than reading the blogs
- Pages that render only with JavaScript (a Lovable or similar build, some vendor sites) come back as a title: mark them unread, never guess their content
- Take: one honest "where others win" block on a compare page (seen at a rival that lists where it falls short), an FAQ answering the objection most rivals lead with (for example "no account"), plans and limits written out in `llms.txt`, and other apps with a similar name named there as unrelated
- Leave: unsourced logo strips and user counters, meta keywords

## Structured data

- `python3 -c 'import json,re,sys; ...'` or the bundled `scripts/check_faq_jsonld.py index.html`.
- Google Rich Results Test (https://search.google.com/test/rich-results) after deploy, by the user.

## Example finding table

| Issue | Now | Fix | Owner |
|---|---|---|---|
| Hero GIF 2 MB is the LCP | `<img src="demo.gif">` | WebM/MP4 `<video>` with poster | code |
| `og:image` relative and portrait | `assets/poster.png` 852x1192 | absolute 1200x630 `og.png` | code |
| Unknown paths return 200 | home page served | add `404.html` | code |
| `www` does not resolve | no DNS record | add proxied `www` record and redirect rule | user |
| Not submitted to Search Console | none | Domain property, sitemap, request indexing | user |
