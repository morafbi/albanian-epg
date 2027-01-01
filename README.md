# Albanian TV EPG snapshot + movie channels (13E / 16E / 30W)

This repository mirrors public English-language programme listings from OnTV Albania into epg.json for clients that cannot reliably reach OnTV directly, **plus movie-channel EPG from Hotbird, Eutelsat 16E and Hispasat**.

## Data

- channels[].id: stable channel slug (OnTV slug for Albanian channels, or the slug from `movie_channels.json`)
- channels[].name: channel label as named by receivers (duplicate entries under alias names are emitted — same id and programmes — because clients match channels only by id or name)
- channels[].satellite / bouquet / source_key: which satellite and bouquet the channel belongs to
- channels[].programmes[]: title, optional year, UTC Unix start/end seconds, optional source URL, description and category
- generated_at: UTC snapshot time
- sources{}: per-source refresh status of the last run

Raw JSON: https://raw.githubusercontent.com/morafbi/albanian-epg/main/epg.json

## Movie channels by satellite

Edit **`movie_channels.json`** to add/remove channels — no code change needed.

| Satellite | Bouquet / source | Channels |
|---|---|---|
| Hotbird 13E | Sky Italia guide API (apid.sky.it) | All Sky Cinema channels (Uno, Uno +24, Stories, Collection, Family, Action, Suspense, Comedy, Romance, Drama + seasonal pop-ups), Iris HD, Cine34 HD, Rai Movie HD, La7 Cinema, 27Twentyseven HD, Sky Adventure |
| Eutelsat 16E | OnTV Albania (DigitAlb/Tring) | Original Albanian channels incl. Film Aksion/Autor/Drame/Hits/Komedi/Thriller, EuroFilm, T HD, Kino 1-3, Tring movie channels |
| Eutelsat 16E | Telemach BA + MTS Serbia guides | CineStar TV 1/2, Premiere 1/2, Fantasy, Comedy & Family, Action & Thriller; Pink Action/Classic/Crime & Mystery/Film/Horror/Movies/Premium/Romance/Sci-Fi & Fantasy/Thriller/Western/World Cinema/Comedy/Family; FilmBox Premium/Extra, FilmBox+ Hits/Emotion/Festival/Love & Crime Adria; Cinemania; HBO/HBO 2/HBO 3 + Cinemax/Cinemax 2 Adria; Epic Drama; AMC Balkans; STAR Movies; Viasat Kino |
| Hispasat 30W | Movistar Plus+ guide | M+ Estrenos, M+ Hits, M+ Originales, M+ Clásicos, M+ Acción, M+ Comedia, M+ Drama, M+ Indie, M+ Cine Español, Canal FlixOlé 1/2 |
| Hispasat 30W | MEO Portugal guide | TVCine Top/Action/Edition/Emotion HD, AXN Movies HD, Cinemundo, STAR Movies |

Full satellite inventory (which KingOfSat "Movies" channels have EPG here and which have none yet): see **[CHANNELS.md](CHANNELS.md)**.

Notes:
- Sky Italia channels are taken dynamically from the Sky API "Cinema" category, so seasonal channels (e.g. Sky Cinema Christmas, Rocky Collection) appear automatically while they are on air.
- Each source refreshes independently: if one endpoint blocks GitHub Actions, its previous channels are kept from the last snapshot and the other bouquets still update.
- Guide request patterns follow the public [iptv-org/epg](https://github.com/iptv-org/epg) grabber configurations (guidatv.sky.it, movistarplus.es, meo.pt, epg.telemach.ba, mts.rs). Respect each source's access rules and do not increase refresh frequency without checking them. GitHub Actions refreshes every 15 minutes (cron in `.github/workflows/update-epg.yml`).
