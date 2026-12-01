# Structured data templates

Put one `<script type="application/ld+json">` in the home page `<head>` with a single `@graph`. Only include properties that are true today.

## Desktop or open-source app

```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebSite",
      "@id": "https://memstats.example.dev/#website",
      "name": "MemStats",
      "alternateName": ["Mem Stats", "memstats"],
      "url": "https://memstats.example.dev/"
    },
    {
      "@type": "SoftwareApplication",
      "name": "MemStats",
      "alternateName": ["Mem Stats", "memstats"],
      "url": "https://memstats.example.dev/",
      "image": "https://memstats.example.dev/assets/icon.png",
      "description": "Menu bar memory monitor that splits RAM usage by user account.",
      "operatingSystem": "macOS 14 Sonoma or later",
      "applicationCategory": "UtilitiesApplication",
      "softwareVersion": "1.1.0",
      "isAccessibleForFree": true,
      "offers": { "@type": "Offer", "price": "0", "priceCurrency": "USD" },
      "downloadUrl": "https://github.com/owner/repo/releases/latest",
      "license": "https://opensource.org/licenses/MIT",
      "author": { "@type": "Person", "name": "Author Name", "url": "https://github.com/author" }
    },
    { "@type": "FAQPage", "mainEntity": [] }
  ]
}
```

## Mobile app (not released yet)

```json
{
  "@type": "MobileApplication",
  "name": "Ôn thi bằng lái",
  "alternateName": "On thi bang lai",
  "url": "https://app.example.vn/",
  "image": "https://app.example.vn/assets/icon-512.png",
  "operatingSystem": "iOS, Android",
  "applicationCategory": "EducationalApplication",
  "inLanguage": "vi"
}
```

Add `offers` and `downloadUrl` (store links) only after release and pricing are final.

## FAQPage

```json
{
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Câu điểm liệt là gì?",
      "acceptedAnswer": { "@type": "Answer", "text": "Exact visible answer text, HTML tags stripped." }
    }
  ]
}
```

Rules:
- `name` and `text` must equal the visible question and answer as rendered text: no HTML tags or entities in JSON-LD, a link becomes its plain text, `<br>` becomes a space.
- Same order as on the page.
- Generate the JSON from the page, or check it with `scripts/check_faq_jsonld.py index.html` (add `--item details` for `<details><summary>` FAQs). Never type it twice by hand without a check.

## alternateName

Use it when the brand:
- has spelling variants (`MemStats`, `Mem Stats`, `memstats`),
- uses diacritics (`Ôn thi bằng lái` and `On thi bang lai`),
- is a generic phrase or collides with other terms (add the domain, for example `app.example.vn`).

Do not add competitor names or generic category phrases that other apps use as their names.

## Server-rendered JSON-LD (checked 2026-11)

When a server or template builds the block from data instead of a hand-written file:
- Serialize with `JSON.stringify`, then replace every `<` with `\u003c`. A value holding `</script>` or `<!--` can then not close or break the tag, and the JSON still parses to the same value. Inject it raw (for example `dangerouslySetInnerHTML`), not as escaped text, or the HTML entities end up in the JSON.
- Test it with a hostile value: the output has no `<` and `JSON.parse` returns the input.
- A strict CSP (`default-src 'none'`, no `script-src`) does not block `type="application/ld+json"`: it is a data block that never runs, and the browser logs no violation (verified in Chrome).

## VideoObject (for a self-hosted intro video)

Add it to the same `@graph` when the page shows the video itself. Google lists `name`, `thumbnailUrl` and `uploadDate` as required; `contentUrl` (the MP4), `description` and `duration` help. Checked 2026-11-25 in the Rich Results Test on a live page: the fields below gave a valid "Videos" item with no issues.

```json
{
  "@type": "VideoObject",
  "name": "<App> intro",
  "description": "<one sentence on what the video shows>",
  "thumbnailUrl": "https://<domain>/assets/video/<name>-v1.webp",
  "contentUrl": "https://<domain>/assets/video/<name>-v1.mp4",
  "uploadDate": "2026-11-25T00:00:00+07:00",
  "duration": "PT53S",
  "inLanguage": "<lang>"
}
```

Use the poster as `thumbnailUrl`, and a versioned file name for both, since assets are usually cached for days.

When the page shows the same clip as a YouTube embed, add `"embedUrl": "https://www.youtube.com/embed/<id>"` and keep `contentUrl` if the MP4 is still hosted. Google accepts either field and both together: checked 2026-12-01 in the Rich Results Test on a live page, still a valid "Videos" item with no issues.

## Do not

- Invent `aggregateRating`, `review`, download counts or awards.
- Claim a price, version or OS that the visible page does not show.
- Put different facts in JSON-LD and on the page (version text, OS requirement).

## Release upkeep

On every release update together: visible version text (hero, footer), `softwareVersion`, sitemap `lastmod`, any FAQ numbers that changed.
