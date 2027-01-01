# EPL MatchLab — Open Data Edition
### Project by Rehan

Independent educational football analytics. No private account details, video uploads, football footage, licensed PL/FPL/FotMob feed or branded assets. No affiliation with Premier League.

## Run locally

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Deploy with Streamlit Community Cloud using app.py as entry point. Choose a Python version supported by the pinned dependencies; confirm package installation on that host. The app checks daily community-maintained public-domain/CC0 data on active sessions every 30 minutes or by manual refresh. A bundled snapshot is used if the network/source is unavailable. This is not a 24/7 minute-level live feed. Current displayed season 2026/27; next season requires updating the seasons list and seed files.

## Licensed sources

- https://github.com/openfootball/football.json (README dedicates schema, data and scripts to the public domain)
- https://github.com/openfootball/england (CC0 1.0 Universal license; full license included in data/CC0_LICENSE.md)

The three JSON schedules plus CC0 text results for 2025/26 and 2026/27 are cached with original source links, SHA-256 hashes and fetched timestamp in data/seed_manifest.json. Source scores are merged by unique club pairing within each season, and discrepancies fail validation. Previous two seasons are used for training; the current season contains only reported scores. Missing results are flagged, not made up. The table is calculated, not official.

Model: chronological whole-day groups, prior Elo, goals, points and form, logistic model vs feed-forward ANN, validation selection by log loss, isolated test segment, final fit on all known completed matches. Simulated seasons are conditional on frozen probabilities; unreported earlier fixtures are hypothetical only with user acknowledgement. Forecasts and title frequencies are not betting advice or guarantees.

Features excluded without authorized data rights: live clock and goals, player injuries/news, lineups/squads, detailed ratings and match events, branded photos/crests. There are no external PL/FPL/FotMob calls. No video option.
