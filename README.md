# Albanian TV EPG snapshot + movie channels — English titles

This repository mirrors the **English-language** listings from OnTV Albania (DigitAlb bouquet, Eutelsat 16E) into epg.json, **plus movie-channel listings with English/original titles from the other bouquets below**. Non-English descriptions and categories are dropped; where a source provides the film's original title (Telemach `originalTitle`; Teleman programme pages' `orig-title`), that English title is used.

Active sources (`enabled_sources` in `movie_channels.json`):

| Satellite | Source | Channels |
|---|---|---|
| Eutelsat 16E | OnTV Albania (English) | DigitAlb/Tring bouquet incl. its movie channels (Film Aksion/Autor/Drame/Hits/Komedi/Thriller, Kino 1-3, Premiere 1-4, Tring movie channels, EuroFilm, T HD…) |
| Eutelsat 16E | Telemach BA (original titles) | Remaining 16E bouquets: CineStar TV/Premiere/Fantasy/Comedy/Action, Pink bouquet, FilmBox Premium/Extra, Cinemania, HBO/HBO 2/HBO 3, Cinemax/Cinemax 2 Adria, Epic Drama, AMC Balkans, STAR Movies, Viasat Kino — film names in their original (English) titles |
| Hotbird 13E | Sky Italia guide | Sky Cinema Uno/Uno +24/Stories/Collection/Family/Action/Suspense/Comedy/Romance/Drama (+ seasonal pop-ups), Iris HD, Cine34 HD, Rai Movie HD, La7 Cinema, 27Twentyseven HD, Sky Adventure |
| Hotbird 13E | Freeview UK guide | Film4 HD, wedoMovies (English movie channels carried on Hotbird) |
| Hotbird 13E | Teleman.pl station guides | Polish bouquet movie channels with English original film titles: CANAL+ Film HD, Ale Kino+ HD, Kino Polska HD, Kino TV HD, Polsat Film/HD 2, FilmBox+ Action/Extra/Family/Premium/Arthouse, FilmMania, Film Cafe, HBO/HBO 2/HBO 3 Polska, Cinemax/Cinemax 2 Polska, Paramount Network, AMC Polska, Epic Drama, Warner TV Polska, Stopklatka, TVN Fabula, Romance TV, Sci-Fi |
| Hispasat 30W | Movistar Plus+ guide | M+ Estrenos, M+ Hits, M+ Originales, M+ Clásicos, M+ Acción, M+ Comedia, M+ Drama, M+ Indie, M+ Cine Español, Canal FlixOlé 1/2 (titles as broadcast; no English-original field in this API) |
| Hispasat 30W | MEO Portugal guide | TVCine Top/Action/Edition/Emotion HD, AXN Movies HD, Cinemundo, STAR Movies (titles as broadcast; no English-original field in this API) |

Disabled: `mts-rs` (Serbian titles; Telemach covers the same Eutelsat 16E channels with English original titles).

## Data

- channels[].id: stable channel slug
- channels[].name: channel label (duplicate entries under receiver alias names are emitted — same id and programmes — because clients match channels only by id or name)
- channels[].satellite / bouquet / source_key: origin of each channel
- channels[].programmes[]: title, optional year, UTC Unix start/end seconds, optional source URL
- generated_at: UTC snapshot time; sources{}: per-source status of the last run

Raw JSON: https://raw.githubusercontent.com/morafbi/albanian-epg/main/epg.json

GitHub Actions refreshes every 15 minutes and can also be run manually (**Run workflow**). Each source refreshes independently: if one endpoint blocks GitHub Actions, its previous channels are kept from the last snapshot and the other bouquets still update. Guide request patterns follow the public iptv-org/epg grabber configurations (guidatv.sky.it, movistarplus.es, meo.pt, epg.telemach.ba, freeview.co.uk). Respect each source's access rules.

Edit `movie_channels.json` to add/remove channels or toggle sources in `enabled_sources` — no code change needed. See [CHANNELS.md](CHANNELS.md) for the full satellite inventory.
