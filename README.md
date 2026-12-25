# Albanian TV EPG snapshot

This repository mirrors public English-language programme listings from OnTV Albania into epg.json for clients that cannot reliably reach OnTV directly.

## Data

- channels[].id: OnTV channel slug
- channels[].name: OnTV channel label
- channels[].programmes[]: English title, optional year, UTC Unix start/end seconds, and source URL
- generated_at: UTC snapshot time

Raw JSON: https://raw.githubusercontent.com/morafbi/albanian-epg/main/epg.json

GitHub Actions refreshes hourly. If OnTV blocks GitHub-hosted requests, refresh fails and preserves the last valid snapshot. Respect OnTV access rules and do not increase refresh frequency without checking them.
