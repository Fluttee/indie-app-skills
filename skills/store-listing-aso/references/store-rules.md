# Search and metadata rules

Each fact is tagged: **[Apple]** or **[Google]** = read on the official page on the date given; **[ASO vendors]** = repeated by ASO tools and guides, not stated by the store; **not verified** = not checked against any source yet.

## What App Store search reads

- [Apple, checked 2026-12-01, developer.apple.com/app-store/search] "Search results are based on a number of factors, including text relevance (matches for your app's title, subtitle, keywords, and primary category), as well as user behavior (downloads, ratings and reviews, and more)." The page also says the primary and secondary category are indexed, and promotional text does not affect ranking.
- So the description is not a search field on the App Store; Play has no keyword field and reads the visible text, the full description included.

## App Store keyword field

- 100 characters, comma separated, no spaces after commas. Counts characters, not bytes (see the SKILL).
- Do not repeat words already in the name or subtitle, the developer name, "app", or the category name. Use singular or plural, not both. [ASO vendors; Apple's product page guidance says similar, not rechecked]
- Words from the name, subtitle and keyword field of the same localization combine into phrases, so single words cover more searches than fixed phrases. Words do not combine across localizations. [ASO vendors]

## Extra localizations per storefront

[Apple, checked 2026-12-01, App Store Connect Help "App Store localizations"] Each storefront has a default language and "additional supported languages". Rows read from the table (a fetch summary, not copied cell by cell; open the page before relying on a row):

| Storefront | Default | Additional |
|---|---|---|
| United States | English (US) | Arabic, Chinese (Simplified), Chinese (Traditional), French, Korean, Portuguese (Brazil), Russian, Spanish (Mexico), Vietnamese |
| United Kingdom | English (U.K.) | none |
| Canada | English (Canada) | French (Canada) |
| Australia | English (Australia) | English (U.K.) |
| Japan | Japanese | English (US) |
| Vietnam | English (U.K.) | Vietnamese |
| Indonesia, Thailand | English (U.K.) | the local language |
| Singapore | English (U.K.) | Chinese (Simplified) |
| Mexico, Brazil, Germany, France | the local language | English (U.K.) |
| Spain | Spanish (Spain) | Catalan, English (U.K.) |
| India | English (U.K.) | 11 Indic languages and Urdu |

- [ASO vendors] Search in a storefront also matches the name, subtitle and keywords of its additional localizations, so each one adds 30 + 30 + 100 characters of keyword space ("cross-localization"). Apple's page does not say this (checked 2026-12-01). Treat it as likely, put the main keywords in the default localization, and use different words in each extra one, since a repeat adds nothing.
- Users whose language matches an extra localization see its text. Filling Spanish (Mexico) with English keywords shows that text to Spanish speakers, which conflicts with the rule in the SKILL's follow-up (add a listing only in a language the app supports). Use it only for languages the app supports, or for English variants such as English (U.K.) in storefronts where it is listed.
- A storefront whose default is English (U.K.), for example Vietnam, shows the English (U.K.) listing to users whose device language has no listing of its own.

## Google Play metadata policy

[Google, checked 2026-12-01, Play Console Help 9898842] Title, icon and developer name must not have:
- emojis, emoticons or repeated special characters;
- ALL CAPS, unless it is the brand;
- performance or ranking claims ("App of the year", "#1", "Best of Play 20XX", "Popular", award icons);
- price or promotion ("10% off", "$50 cash back", "free for limited time only");
- Play program names ("Editor's choice", "New").
The title is at most 30 characters. "No Ads" is not on the page; ASO guides list it as risky, so keep it in the description, not the title.

[Google, checked 2026-12-01, Play Console Help 9866151] Preview assets:
- Icon requirement: no badges or text suggesting ranking, price, Play categories, or misleading the user.
- Screenshots, "highly recommended" (not a hard requirement): taglines take at most 20% of the image; no call to action ("Download now", "Install now", "Play now", "Try now"); no "Best", "#1", "Top", "New", "Discount", "Sale", "Million Downloads"; avoid device imagery, which ages fast.
- Wear OS screenshots must not sit in device frames or add text, graphics or backgrounds.

## Android vitals and visibility

[Google, checked 2026-12-01, developer.android.com/topic/performance/vitals] Play judges the last 28 days. Over these bad behavior thresholds the app is less visible:

| Metric | Overall | Per phone model |
|---|---|---|
| User-perceived crash rate | 1.09% | 8% |
| User-perceived ANR rate | 0.47% | 8% |
| Excessive partial wake locks | 5% | none |

Memory, bitmap memory and code optimization thresholds may affect visibility from February 2027.

## App Store tags

[ASO vendors, not verified] Since iOS 26 the App Store shows tags generated from the metadata, US storefront and English (US) text only. App Store Connect lets you remove a wrong tag but not add one, so the English (US) description should name the main use cases in plain sentences.
