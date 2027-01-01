# EPL MatchLab — Open Data Edition
### Project by Rehan

Independent educational football analytics. No private account details, video uploads, football footage, licensed PL/FPL/FotMob feed or branded assets. No affiliation with Premier League.

## Run locally

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Deploy with Streamlit Community Cloud using app.py as entry point. Choose a Python version supported by the pinned dependencies; confirm package installation on that host. The app checks the authorized Football-Data.org and publicly documented SportScore sources every 120 seconds while active, with day-long historical cache and a bundled CC0 fallback; Live centre refreshes at 90 seconds when active. Current displayed season 2026/27; next season requires updating the seasons list and seed files.

## Licensed sources

- https://github.com/openfootball/football.json (README dedicates schema, data and scripts to the public domain)
- https://github.com/openfootball/england (CC0 1.0 Universal license; full license included in data/CC0_LICENSE.md)

The three JSON schedules plus CC0 text results for 2025/26 and 2026/27 are cached with original source links, SHA-256 hashes and fetched timestamp in data/seed_manifest.json. Source scores are merged by unique club pairing within each season, and discrepancies fail validation. Previous two seasons are used for training; the current season contains only reported scores. Missing results are flagged, not made up. Provider standings are used when available and labelled; otherwise a calculated table is displayed.

Model: chronological whole-day groups, prior Elo, goals, points and form, logistic model vs feed-forward ANN, validation selection by log loss, isolated test segment, final fit on all known completed matches. Simulated seasons are conditional on frozen probabilities; unreported earlier fixtures are hypothetical only with user acknowledgement. Forecasts and title frequencies are not betting advice or guarantees.

SportScore supplies live scores, events, lineups and team squads where available. Excluded without authorized rights/coverage: structured player injuries, comprehensive ratings, and official branded crests. There are no external PL/FPL/FotMob calls. No video option.

## Expanded analytics

MatchLab now has team comparison, detailed fixture centre, dedicated pre-match analysis with outcome-conditioned Poisson scorelines, compact clickable standings, historic season overview and calculated team awards. Players & lineups shows source-confirmed data; availability links to the official current news rather than inventing injuries. Historical season selection is available for trends and team awards; forecast season remains 2026/27 until the source schedules are updated.

## Optional authorized free delayed feed

The default public-domain mode requires no key. An operator may separately register for the zero-cost Football-Data.org API plan (https://www.football-data.org/pricing), subject to its terms. Put the operator-owned API token ONLY in the hosting dashboard's server-side secret configuration named FOOTBALL_DATA_API_KEY, or set the environment variable with that name for local operation. Never put it in source code or the public UI. No token is included in this repository.

When authorized the app obtains competition PL matches and standings from API v4, validates 380 fixture identities and 20 standings rows, and uses these data in memory only. The provider table is displayed with attribution. Historical training remains CC0 OpenFootball. No restricted provider responses are bundled or written to disk. The free service is delayed, not live; absent/failed credentials leave partial CC0 results visible. Maintain authorization and comply with provider terms.


Original MatchLab visual identity and text monograms are generated in branding.py; no official third-party crests or portraits are included.

## SportScore free live match intelligence

The documented SportScore API (https://sportscore.com/developers/football-api/) is used only for derived dashboard display under https://sportscore.com/developers/terms/. Every page visibly links Powered by SportScore. The application caches provider requests at least 90 seconds; never redistributes raw responses, bulk datasets, images or betting data. It adds the provider table when no authorized alternative is configured, fills only exact date/club/kickoff-matched finished results within the last seven UK days without overriding existing finals, and shows available confirmed starting XIs/bench, incidents, substitutions, match statistics, live score clock, club squads and goals/assist leaders. Existing Football-Data.org standings are retained and any different cutoff is displayed. SportScore does not provide injuries or reliable individual match ratings. No synthetic data, protected imagery, raw exports or private data are bundled.

**Derived keeper leaderboard:** `golden_glove_snapshot.json` contains only a MatchLab-computed aggregate, with source/coverage/as-of metadata, not raw provider records. The dashboard can refresh this conservative calculation using the attributed SportScore data. It is not the official Golden Glove; unknown cases are excluded. The injury page links to current official news, without republishing the articles.

**Player photo rights:** `photos.py` contains individually verified Wikimedia Commons photo links, author, exact source and per-file license attribution. Only approved reuse licenses are shown, and missing identities use placeholders. Images and private/paid datasets are not committed.

MatchLab club colors and text shields are original. A free provider-hosted SportScore standings widget is embedded as supplied, with visible provider credit (https://sportscore.com/embed/); third-party marks are not copied into the project. Confirmed starting XI cards use the same individually licensed, attributed Commons photos when available.

## Independent background checks
GitHub Actions polls the documented SportScore free endpoints every five minutes (GitHub scheduling can be delayed, especially at busy times), even when no one has the dashboard open. It retains only a hash, aggregate counts and verified timestamp; no raw fixtures, player records or credentials are written. On material changes it publishes status immediately, otherwise at most every 30 minutes, to the separate matchlab-live branch, so the main app is not redeployed. Provider or network failure preserves the last good state. The app sidebar displays the publication timestamp and stale status. GitHub may suspend scheduled workflows on inactive public repositories; operators can re-enable the workflow. This does not prevent Streamlit sleep or run the model in the background. Dashboard predictions refresh from provider data on use. To start the first check, open repository Actions > MatchLab background data check > Run workflow on main. The workflow uses the repository-scoped GitHub token with contents:write, no separate secrets.
