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

## Do not

- Invent `aggregateRating`, `review`, download counts or awards.
- Claim a price, version or OS that the visible page does not show.
- Put different facts in JSON-LD and on the page (version text, OS requirement).

## Release upkeep

On every release update together: visible version text (hero, footer), `softwareVersion`, sitemap `lastmod`, any FAQ numbers that changed.
