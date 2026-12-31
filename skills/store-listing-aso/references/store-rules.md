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

## In-app purchase names per language

[Seen in the consoles 2026-12-15] When the app adds languages, the in-app purchases keep showing the default language's name in the new ones until they get their own:
- Play: One-time products, open the product, "Edit one-time product details", "Manage translations" to add the languages, then pick each language in the dropdown and fill Name (max 55) and Description (max 200; Play asks for at least 50 characters to merchandise it on every surface). Save applies at once, no review step was shown.
- App Store Connect: the in-app purchase page, the "+" next to "Display Name and Description" (Display Name max 35, Description max 55 in the dialog). On an approved purchase a new language shows "Prepare for Submission" and needs "Add for Review" on that purchase before it goes live. The "Offer Codes" box with "Create Offer" sits right above that section: do not mistake one for the other.
- Use the in-app wording of each language (the app's own strings) so the store sheet matches the dialog the player saw.

## In-App Events (App Store)

[Seen in App Store Connect 2026-12-15] Event name 30 characters, short description 50, long description 120. Card media 1920x1080 or 3840x2160, details page media 1080x1920 or 2160x3840; the preview lays Apple's text over the lower third of both. Badge (Live Event, Premiere, Challenge, Competition, New Season, Major Update, Special Event), event access (in-app purchase required or not), purpose, priority.
- **"Add for Review" needs an Event Deep Link.** An app that handles no URL (no URL scheme, no universal link) cannot submit an event: add link handling in a release first, then submit. A custom scheme is enough (see `flutter-app-links-page-host`).
- Saving start and end dates with "Publish Start Date and Time" empty failed with a server 500 ("Country or Region Availability couldn't be saved"); it saved once the publish date was set.
- The badge and access dropdowns are native selects: setting them by script showed the value but failed to save ("couldn't be saved"). Focus the select and type the option's first letters instead.
- [From Apple's docs, not checked in the console] An event lasts up to 31 days and shows up to 14 days before it starts.
- [From Apple's in-app events page, read 2026-12-16] Up to 15 approved events, 10 published at a time. An event can be sent without a new app version. One sent that way was approved in under 3 hours, then waited as "Set to Publish" until its publish date (seen 2026-12-16). Not suitable: daily tasks or rewards, price promotions, general awareness. No prices in the text. Avoid text, logos, borders and gradients in the media. Badges: Challenge is a goal to reach before the event ends, Major Update needs significant new features or content.
- **Search results show the event card instead of the screenshots only to people who downloaded the app before.** People who never downloaded it still see the screenshots or app preview (Apple's in-app events page, read 2026-12-21). So an owner who searches on their own phone sees only the card and may think the screenshots are gone for everyone. Check on an Apple ID that never downloaded the app before judging. An outside blog says deleted apps still count as downloaded (not verified).
- [Seen 2026-12-16] The badge shows above the name in the store's language ("THỬ THÁCH" for Challenge in Vietnamese), so do not repeat that word in the event name.
- **Never write "free" in event text, even as a verb.** "free ice" (a game goal: release the frozen tile) was rejected under 2.3.7 as a price reference (2026-12-17). Same for "free" or "gratis" in the name, subtitle, What's New and screenshot captions; Apple points price news to the app description.
- **An event in the same submission can hold the app version back.** That rejection was put on the app version and nothing in the submission could be released. When the version matters more, send the event on its own, after the version is live if its deep link needs that version.
- To fix a rejected submission that holds an event: the event's fields are locked until you remove it from the submission (the minus button on hover; the dialog says "Last Item With Issues" for any row). Past start and publish dates must then be moved. Afterwards "Add for Review" fails with only "An error has occurred": the event stays tied to the old submission (`ITEM_PART_OF_ANOTHER_SUBMISSION`), likely until that one completes or is cancelled. The version goes back with Update Review, then Resubmit to App Review.
- [Seen 2026-12-31] A route that filled and sent an event with no failed save: type the texts with real key presses, focus each select and type the option's first letters, send both images to the two file inputs, pick start, end and publish date in the pickers (each defaults to 12:00 AM in the time zone shown above them), Save, reload and read every field back. "Add for Review" turns on after the save.
- [Seen 2026-12-31] With a version already "Waiting for Review", "Add for Review" on the event opened a new draft submission holding only the event. Check that list before "Submit for Review". App Review then showed two rows, each Waiting for Review; the event's row names the live version.
- An app with no new feature can still run a Challenge on what it already has, when it shows the user's progress toward the goal and the deep link opens that part. Test the exact link on the live version first: an app's allowlist of link pages may leave out the page you want.

## Featuring nomination (App Store Connect)

[Seen 2026-12-15] Featuring > Nominations: name, type (New Content, App Enhancements, App Launch), description (max 1,000), publish date, platforms, countries, languages, related in-app events (a draft event can be linked), supplemental links. A publish date of today failed with a server 500; a date in the future saved. Apple suggests nominating at least 3 weeks before the date. New Content is the type that covers an event, and an event already in review can be linked (2026-12-16).

## Promotional content (Google Play)

[Seen in Play Console 2026-12-15] Grow users > Promotional content > Create event: internal name (cannot change later), type (Offer, Time-limited event, Major update with Features or New content), countries with start and end per group, preview before start (1 or 2 days; the preview start must be in the future), tagline (80, capitals only for brand names), description (500), primary image 1920x1080 16:9 (**no text, logos, slogans or app name in the image**), optional animation and YouTube video, an AI asset declaration, then "Submit event" (no edits after). Start dates as close as 2 days ahead were accepted; the end date picker stopped at about 4 weeks after the start. No deep link was asked for a Major update event.
- **Games get it, other apps only when eligible.** [Google's help, read 2026-12-16] It is open to all games and to apps that meet the Premium growth tools criteria. [Seen the same day] A small education app had no "Promotional content" under Grow users, and opening the page by its address gave an error. Check the menu before making any art. An event goes out up to 4 days after it is sent, and runs at most 4 weeks.
