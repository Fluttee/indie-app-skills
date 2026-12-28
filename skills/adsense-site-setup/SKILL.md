---
name: adsense-site-setup
description: Decide whether to put Google AdSense on an app's marketing or content website, then sign up, connect and verify the site without slowing it down. Covers when the traffic is worth it, the SEO risks for a site that lives on Google search, signing up with the Google account that already holds AdMob (shared publisher ID and payments), the three verification methods and why the meta tag fits a static site, ads.txt beside app-ads.txt, and what to wait for before placing any ad. Use when the owner asks "có nên gắn AdSense", "should I add AdSense to my site", "monetize the website", "đăng ký AdSense", or after the site's traffic grows.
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

## 4. Before placing ads

- Place ads only when approved and the traffic still clears the bar for a second month.
- Start with one fixed-size slot below the main content (reserve its height so nothing shifts), not on the home page, the app download page, a donation page, or pages opened from the app's in-app browser. No Auto ads.
- Watch Search Console for 2 to 4 weeks after. If the main pages lose ranking, remove the ads.

## Not verified yet

- Real revenue per 1,000 views for Vietnamese traffic on such a site.
