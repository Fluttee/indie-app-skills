---
name: adsense-site-setup
description: Decide whether to put Google AdSense on an app's marketing or content website, then sign up, connect and verify the site without slowing it down. Covers when the traffic is worth it, the SEO risks for a site that lives on Google search, signing up with the Google account that already holds AdMob (shared publisher ID and payments), the three verification methods and why the meta tag fits a static site, ads.txt beside app-ads.txt, and placing fixed ad units without layout shift, brand safety blocks and the European consent message. Use when the owner asks "có nên gắn AdSense", "should I add AdSense to my site", "monetize the website", "đăng ký AdSense", or after the site's traffic grows.
---

# AdSense on an app's website

Checked 2026-12-26 on a static Eleventy site (one person's account, Vietnam). Revenue per page view is an estimate, not measured.

## 1. Is it worth it

- Estimate first: monthly page views x revenue per 1,000 views. For mostly Vietnamese traffic a common estimate is about $0.5 to $2 per 1,000 views **(not verified on a live site)**. AdSense pays out only from $100, so below about 30,000 page views a month the first payout is many months away.
- Compare with what the app earns in the same period. When the site alone could match the app's ad revenue, it is worth a look.
- Read the traffic from the site's own analytics (page views, not visits) and from Search Console (clicks per day). A rising month can be seasonal (for example a page about next month's schedule peaks at month end): wait for a second month before placing ads.
- Risks for a site that lives on Google search:
  - The ad script and late-loading ad boxes hurt speed and layout stability on phones. Search Console's Core Web Vitals may say "not enough usage data" for a young site, so there is no field baseline: measure with PageSpeed Insights before and after.
  - Ads compete with the site's own "install the app" buttons, and may show competitors' apps. Block categories and competitor URLs in Brand safety.
  - Content copied from official notices can be rejected as low value. Pages that add structure, guides and original text pass more easily. A site whose main pages are exam schedules rebuilt from official notices, plus original blog posts, was approved in 2 days (2026-12-28).

## 2. Sign up

- adsense.google.com, Sign up, pick the Google account. Use the account that already holds the app's AdMob: AdSense then shows "Continue with this account?" with the existing publisher ID, account type, name, address and payment currency. Continuing joins that payments profile, so web and app earnings add up toward the payout threshold, and no name, address or bank details are asked again. One person may have only one AdSense account.
- Next screen: the site URL (bare domain) and whether to get suggestion emails. reCAPTCHA is invisible there. "Start using AdSense" creates the account.

## 3. Connect the site

AdSense → Sites → the domain offers three verification methods:

| Method | What goes on the site | Note |
|---|---|---|
| AdSense code snippet | `adsbygoogle.js` script in every `<head>` | Loads the ad script on every page from day one |
| Ads.txt snippet | `ads.txt` at the root | Needed later anyway |
| Meta tag | `<meta name="google-adsense-account" content="ca-pub-<ID>">` in every `<head>` | No script. Verified at once after deploy |

- On a static site, put the meta tag next to the viewport tag in the shared layout and in every hand-written page. Build and count that every output HTML file has it.
- Add `ads.txt` with the same line as the existing `app-ads.txt` (`google.com, pub-<ID>, DIRECT, f08c47fec0942fa0`) and make sure the build copies it. Keep both files in step.
- After deploy, check the live page and `/ads.txt` with curl, then tick "I've placed the HTML <meta> tag", Verify ("Your site is verified"), then Request review. The site shows "Getting ready". Review is said to take 2 to 4 weeks; one approval came in 2 days (2026-12-28). The result comes by email.

## 4. Placing ads

Checked 2026-12-28.

- A new site's Auto ads is OFF (Ads → By site). Keep it off and load `adsbygoogle.js` only on pages that have a slot: then Google cannot place ads anywhere else even if someone turns Auto ads on later. Competing sites checked the same day all used Auto ads (script only, no `<ins>` in the HTML).
- Make one unit per placement (Ads → By ad unit → Display ads, Fixed), so the report shows which place earns. 300 x 250 fits a 320px phone when the wrapper's side gutter is 8px or less; 336 x 280 does not fit a 360px phone with a 24px gutter. Check that the site's own phone media query on `.container` does not override the wrapper width (same specificity, later rule wins).
- No layout shift: decide in a blocking `<head>` script, before first paint, whether ads may show (live host only, not localhost or previews, not the app's in-app browser), set a flag attribute on `<html>`, and let CSS show the fixed-height slot only with that flag. The deferred script then loads AdSense and calls `push({})` once per `<ins>`.
- Empty slots: hide `.ad-unit[data-ad-status="unfilled"]` (Google's documented attribute) in its own rule, plus `:has()` on the wrapper to hide the label too. Remove the slot in the script's `onerror`, so a blocked script leaves no empty box.
- Ad blockers fake the ad (checked 2026-12-28 with AdGuard in Edge): the request for `adsbygoogle.js` never reaches Google, a surrogate script runs instead, sets `data-ad-status="filled"` and adds iframes `aswift_0` and `google_ads_iframe_0` styled `width:1px!important;height:1px!important` (about 4 x 4 px with the default iframe border, or 0 when the blocker also hides them). `onerror` and "unfilled" never fire, so the label stays above an empty box. Watch `data-ad-status` with a MutationObserver set before `push`; on "filled", wait about 2 s and remove the slot unless an iframe inside is at least 50px tall. A real fixed 300 x 250 unit measured 300 x 250 at "filled". A 1px threshold does not work because of the border.
- Edge InPrivate uses strict tracking prevention by default and blocks the ad script, so a private window shows no ad either; a slot that flashes and disappears there is the `onerror` path working. Check real ads on a phone browser without a blocker, or after allowing the site in the blocker.
- Keep the space instead of removing the slot (decided 2026-12-28): removing a 250px box shifts the page (CLS) and looks broken. Pattern: a fixed 300 x 250 box with `data-state` loading (skeleton, small "Ad" tag, a few shimmer sweeps then still), filled (the ad covers the skeleton; hide the tag, never draw over a live ad, no rounded corners clipping the creative) or house (own content, e.g. an app card). Go to house only on a sure no-ad (script `onerror`, `unfilled`, or the fake fill above) and make it final; a slot that never answers (consent message open, slow network) stays on the skeleton, so a late ad never swaps in under a finger. Put the house card above the `<ins>` (z-index) in case the `<ins>` keeps inline styles.
- Do not start slot class names with `ad-`: EasyList and AdGuard Base have generic rules `##.ad-box`, `##.ad-wrap`, `##.ad-unit`, `##.ad-label` (checked 2026-12-28), so blocker users lose the whole wrapper, house card included. Grep the lists for a candidate name with `^##\.<name>`.
- Google also injects its own hidden `<ins class="adsbygoogle adsbygoogle-noablate" data-ad-hi>` with `data-ad-status="unfilled"`, even with Auto ads off. Collect your own `<ins>` elements before the script loads and watch only those; a page-wide `ins[data-ad-status]` query reads the wrong one.
- Fixed units load lazily: until the slot is scrolled near, it has no `data-ad-status`. Headless checks that never scroll see the slot still loading; that is not a failure.
- Surveying whether other sites run ads: browse with a clean profile (headless `--user-data-dir=<new dir>`), not the everyday browser, whose blocker hides ads and their requests. Publisher ads are requests to `pagead2.googlesyndication.com` / `tpc.googlesyndication.com` plus `<ins class="adsbygoogle">`; `googleadservices.com` and `ad.doubleclick.net` alone are the site's own Google Ads conversion tags, not ads shown.
- Overlay formats without in-content ads (checked 2026-12-28): AdSense → Ads → By site → pencil → Auto ads on → Overlay formats: Anchor ads (Advanced settings: untick "Allow dynamic anchors", which is on by default and lets the anchor grow to about half a phone screen with a collapse handle, seen 2026-12-28; position "Bottom only"; untick "Allow anchor ads on screens wider than 1000px" when side rails cover desktop), Side rail ads (left and right), untick Vignette ads → In-page formats: untick Banner ads (Multiplex off) → Intent-driven formats: Ad intents off → Apply to site. The apply dialog offers "Apply now" or "Run experiment first" (new settings on 50% of traffic for up to 90 days), useful to measure the cost of overlays. Changes take up to an hour. Overlays only appear on pages that load the script, so loading it only on pages with a manual slot keeps them off the home and app pages. Side rails can show the same ad on both sides and overlap the header line on a wide desktop; the owner rejected them (2026-12-29), so leave them off by default.
- A blocker can hide the ad without blocking the script (seen in Edge with AdGuard, 2026-12-28): `adsbygoogle.js` loads from the network, but an extension stylesheet the page cannot read hides `ins.adsbygoogle[data-ad-client]` / `[data-ad-slot]`, so Google never fills it and `data-ad-status` never appears. Test: create `<ins class="adsbygoogle" data-ad-client="x">` in the console and read `getComputedStyle(el).display`; "none" with no matching rule in `document.styleSheets` means a blocker. Check ads in a browser without one.
- One look at 2 s can hide a real but slow ad behind the house card (code path confirmed with a stub DOM 2026-12-29, how often it happens live is not verified). Look again at about 5 s before falling back; the slot stays on the skeleton meanwhile.
- When AdSense reports far fewer impressions than filled requests, send one GA4 event per slot with its outcome (filled, filled late, unfilled, optimized, script error, hidden). Put the outcome in the event name, so no custom dimension is needed. No event means the visitor never scrolled near the slot or left early. Visitors who block GA4 are missing.
- Two fixed slots on one page (a long article: middle and end): give each its own ad unit and add a suffix to the middle slot's event names, or GA4 mixes them. Insert the middle slot in the page layout at build time, not in the article body, so feeds and JSON read by an app stay clean. Place it between two sections and only after a paragraph or list, never right after a table or picture. Inside an article wrapper, check that its link styles do not restyle the fallback card. Built and checked locally 2026-12-29, revenue effect not verified.
- `data-ad-status` has a third documented value, `unfill-optimized` (Google help page read 2026-12-29): no ad, but AdSense fills the slot itself because "Fill empty in-page ads" is on. Code that knows only filled and unfilled misses it.
- What "Fill empty in-page ads" looks like (seen on a live site 2026-12-29): a box of suggested topics ("Explore more", class `goog-rentry`) inside a manual unit. A click opens a side panel on the same page with an ad and Gemini-written text. It looks like Ad intents but needs no Auto ads. The class alone does not tell them apart: check that the box sits in the site's own `<ins>` with `unfill-optimized`. Setting: Brand safety → Content → Blocking controls → Ad serving → Display ads; it was already "Allowed" on a new account. Its toggles are block switches: switch off means allowed. On `unfill-optimized`, drop your loading skeleton and leave the box to Google.
- Responsive slot without a big jump: `data-ad-format="auto" data-full-width-responsive="false"`, `width: 100%` with a max width, a `min-height` on the box and `height: auto` on box and `<ins>`; Google's help says not to put a responsive unit in a fixed-height box. States checked with a stub script 2026-12-29. Whether it fills or earns better than fixed 300 x 250 is not verified yet.
- A new ad unit reports `unfilled` for its first minutes to an hour; the fallback state shows meanwhile.
- When the page body also feeds an app (JSON), place the slot in the web template around the body (split the rendered body at a stable marker such as a section id), never inside it.
- Test the live page right after deploy, before calling it done: ads cannot be seen on localhost. In the browser: scroll to the slot (ads lazy-load), then read `data-ad-status` and the iframe sizes.
- Pages opened from the app: hide ads there (store rules on paying the developer outside in-app purchase apply to donation links; ads in a web page opened by the app are kept out for the same reason, owner decision).
- Privacy page: add that Google and partners use cookies for ads, with links to adssettings.google.com and policies.google.com/technologies/partner-sites (AdSense requires the second).
- Brand safety → Blocking controls:
  - Sensitive categories: Gambling and Alcohol come blocked. Others (Dating, Get Rich Quick, Social Casino Games) are toggles. "References to Sex" and "Sexual & Reproductive Health" are allowed by default, so a pharmacy's condom ads can show; block both on a general-audience site. The page shows each category's share of impressions and earnings: read it before blocking (seen 2026-12-29: "Drugs & Supplements" was about half of the earnings on a Vietnamese site).
  - General categories: search "loan" for Payday & Emergency Loans and Personal Loans; search "driv" finds "Driving Instruction & Driver Education" (blocks rival driving-test apps and driving schools alike).
  - Advertiser URLs: paste competitor domains separated by commas, then "Block all" (limit 500).
- European regulations message (Privacy & messaging → European regulations → Create a European regulations message). Publish stays greyed out, with no error shown, until all of these are set:
  - Each site has a site name, a privacy policy URL and a logo (PNG or JPG under 150 kB), set in "Your sites" → pencil.
  - User choices → "Do not consent" has a value. It starts as an empty "Select"; pick Off (only Consent and Manage options) or On (adds a Do not consent button: closer to what EU regulators expect, fewer personalized ads).
  - It only covers the website. The app's consent message is set apart in AdMob → Privacy & messaging.
  - Without a published message, EEA, UK and Swiss visitors get only limited ads.
- Ad blockers (for example AdGuard) blank some AdSense console pages, such as Privacy & messaging, and hide ads on every site. Allowing adsense.google.com is not enough: the logo uploader loads `uploader.js` from `www.gstatic.com/pod-content-ads-contributor/...`, which the blocker still stops, so the logo dialog says "File uploaded", then "You can't make these changes. Something went wrong" (console: `Failed to upload site logo`, script error on `uploader.js`). Pause the blocker, reload, then upload. A greyed-out Publish button is not the blocker (see the European message above). Do not judge competitors' ad density from a browser with a blocker.
- Watch Search Console for 2 to 4 weeks after. If the main pages lose ranking, remove the ads.

## Not verified yet

- Real revenue per 1,000 views for Vietnamese traffic on such a site. First two days only (2026-12-28 and 29, too short to conclude): page RPM $0.06 on day one, far below the $0.5 to $2 estimate; impression RPM $0.17 to $0.25 for the anchor and $0.05 to $0.07 for fixed 300 x 250 units.
- Whether ads change the ranking of the pages that carry them.
