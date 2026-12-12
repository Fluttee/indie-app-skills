# Countries that license games: decide before the first release

A game is not an ordinary app in some countries: the publisher needs a local license before it may be offered there, and the stores remove unlicensed games on request. Choose the countries **before** filling availability, not after the release is sent. Ask the owner, and default to leaving these countries out of a first release unless the owner holds the license.

Seen 2026-12-13: a first game release went out with every country on, Vietnam included (the owner's home market), and had to be pulled from Vietnam on both stores mid-review. Nothing broke, but it should have been a question at the start.

## Countries known so far

| Country | What a game needs | What the stores do | Checked |
|---|---|---|---|
| China mainland | A game approval number (ISBN) from the NPPA for any game with paid content, plus the security assessment and AIGC declaration App Store Connect asks every new app for | App Store Connect blocks Add for Review until the proofs are given or China mainland is turned off. Google Play does not operate there | 2026-12-13, App Store Connect |
| Vietnam | Decree 147/2024/ND-CP (in force 2024-12-25). An offline game with no player-to-player or server interaction is class G4. G2 to G4 still need a Certificate for providing G2, G3, G4 game services (issued by the provincial Department, to a Vietnamese enterprise) and a release notification confirmation per game. The holder must run a play-time limit (60 minutes a day per game for players under 18) and verify players by a Vietnamese phone number. G1 (online, interactive) needs a license and a release decision per title | The decree makes offshore stores remove unlicensed games on request. Not seen enforced against a small offline game, but it is not compliant | 2026-12-13, from law-firm and press summaries, not the decree text. An amendment was in draft in 2026 |

Not checked yet: South Korea (GRAC rating, the stores' self-rating path usually covers it), Indonesia, Turkey, Saudi Arabia. Add a row when one is checked, with the date and the source.

## How to apply

1. In the release plan, list the app's category. If it is a game (any game, offline included), go through the table with the owner.
2. Turn the countries off before the first submission:
   - App Store Connect: Pricing and Availability > App Availability > Manage Availability, untick the country, Next, Confirm. It can also be changed while the version is Waiting for Review; no new submission is needed.
   - Google Play: Production (and each testing track) > Countries / regions > Edit countries / regions, untick, Save. A track's countries cannot be empty, so add the rest first.
3. A language listing for that country's language can stay: people in other countries with that device language still see it.
4. The owner cannot download the game from a store account of a removed country. Test with a build installed directly.
5. Write the decision and the date in the project's task list, so turning the country back on after licensing is not forgotten.
