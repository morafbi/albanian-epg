# Albanian TV EPG snapshot — English listings only

This repository mirrors the **English-language** programme listings from OnTV Albania into epg.json for clients that cannot reliably reach OnTV directly. English titles only — this is the DigitAlb bouquet feed (Eutelsat 16E) as listed by OnTV.

> Scope note: only the OnTV English source is active. Non-English sources that were tried earlier (Sky Italia in Italian, Movistar+/MEO in Spanish/Portuguese, Telemach/MTS in Serbian/Croatian) are **disabled** via `enabled_sources: ["ontv"]` in `movie_channels.json` and are not fetched or written to `epg.json`. Their grabber code remains in `update_epg.py` for reference only.

## Data

- channels[].id: OnTV channel slug
- channels[].name: OnTV channel label (duplicate entries under receiver alias names are emitted — same id and programmes — because clients match channels only by id or name)
- channels[].satellite / bouquet / source_key: `Eutelsat 16E` / `DigitAlb / Tring (OnTV)` / `ontv`
- channels[].programmes[]: English title, optional year, UTC Unix start/end seconds, and source URL
- generated_at: UTC snapshot time
- sources{}: per-source refresh status of the last run (`ontv` only)

Raw JSON: https://raw.githubusercontent.com/morafbi/albanian-epg/main/epg.json

GitHub Actions refreshes every 15 minutes. If OnTV blocks GitHub-hosted requests, the refresh fails and the previous snapshot's OnTV channels are kept. Respect OnTV access rules and do not increase refresh frequency without checking them.

See [CHANNELS.md](CHANNELS.md) for the satellite/movie-channel inventory and why the non-English bouquets are not included.
