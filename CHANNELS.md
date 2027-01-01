> **Update — English titles mode:** Active sources are OnTV English (DigitAlb, Eutelsat 16E), Telemach BA using each film's original/English title (remaining Eutelsat 16E bouquets), Sky Italia + Freeview Film4/wedoMovies (Hotbird 13E), and Movistar+/MEO (Hispasat 30W, titles as broadcast — those APIs have no English-original title field). Non-English descriptions/categories are dropped everywhere. MTS Serbia stays disabled (Serbian titles). Polish-bouquet movie channels on Hotbird 13E (CANAL+ Film, Ale Kino+, Kino Polska, Polsat Film, FilmBox+, HBO/Cinemax Polska…) are now also included via Teleman.pl station guides, with each film's English original title taken from its Teleman programme page.

# Movie channels by satellite — coverage inventory

Snapshot checked 2027-01-01 against KingOfSat satellite listings (Hotbird 13E, Eutelsat 16E, Hispasat 30W), category **Movies**. `epg.json` contains live EPG for channels marked ✅. Channels marked ➖ are broadcast on the satellite but have no reliable free EPG API found (e.g. Canal+ Polska returned HTTP 403, Nova Cinema/FilmBox+ Polska/
Polsat Film/Kino Nova have no public grabber), so they are documented here but have no programme rows yet. Add a source for them in `movie_channels.json` + `update_epg.py` if one becomes available.


## Hotbird 13E

KingOfSat 'Movies' category: **69** channels — **16 listed rows matched in epg.json**, 53 listed only. Notes: Sky Cinema Uno/Uno HD are one simulcast channel; HBO/Cinemax rows above are Polish/Central-Europe feeds — the Adria feeds of the same brands are included via Eutelsat 16E.


### ✅ With EPG in epg.json

- Cine34 (Italy)
- CineStar Action and Thriller (Serbia)
- Epic Drama (undefined)
- La7 Cinema (Italy)
- Rai Movie HD (Italy)
- Sky Adventure Italia (Italy)
- Sky Cinema Action (Italy)
- Sky Cinema Comedy (Italy)
- Sky Cinema Drama (Italy)
- Sky Cinema Family HD (Italy)
- Sky Cinema Romance (Italy)
- Sky Cinema Stories (Italy)
- Sky Cinema Suspense HD (Italy)
- Sky Cinema Uno (Italy)
- Sky Cinema Uno +24 (Italy)
- Sky Cinema Uno HD (Italy)

### ➖ On satellite, no EPG source yet

- 3+ Movies (Switzerland)
- AMC Eastern Europe (United Kingdom)
- AMC Poland (Poland)
- Action (France)
- Action 24 (Greece)
- Ale Kino+ HD (Poland)
- BTV Cinema (Bulgaria)
- Canal+ Film HD Polska (Poland)
- CineStar TV Bulgaria (Bulgaria)
- Cinemania TV (Serbia)
- Cinemax 2 Europe (Hungary)
- Cinemax East Europe (Hungary)
- Crime District (France)
- Dizi TV (Turkey)
- Dom Kino Premium (Russia)
- FightBOX HD (Bulgaria)
- Film4 HD (United Kingdom)
- FilmBox (Czech republic)
- FilmBox Extra (Czech republic)
- FilmMania (Poland)
- Filmbox Arthouse (Poland)
- Filmbox Stars (Czech republic)
- Filmbox+ Action Polska (Poland)
- Filmbox+ Comedy Polska (Poland)
- Filmbox+ Festival Polska (Poland)
- Filmbox+ Hits Polska (Poland)
- Filmbox+ One Polska (Poland)
- HBO 2 Bulgaria (Bulgaria)
- HBO 2 HD Polska (Poland)
- HBO 3 Bulgaria (Bulgaria)
- HBO Bulgaria (Bulgaria)
- HBO HD Polska (Poland)
- Kino Nova (Bulgaria)
- Kino Polska HD (Poland)
- Movie Star (Bulgaria)
- Nova Cinema 1 HD (Greece)
- Nova Cinema 2 HD (Greece)
- Nova Cinema 3 (Greece)
- Nova Cinema 4 HD (Greece)
- Nova Summer HD (Greece)
- Paramount Channel HD Poland (Poland)
- Polsat Film 2 HD (Poland)
- Polsat Film HD (Poland)
- Rocky Collection HD (Italy)
- Sky Cinema Restart (Italy)
- TV 1000 East (Sweden)
- TV 1000 Russkoe Kino (Russia)
- Wedotv Movies (Germany)
- beIN Movies Türk (Turkey)
- Cinemax 2 HD (Poland) — Adria feed included via 16E, Polish feed not included
- Cinemax HD Eastern Europe (Poland) — Adria feed included via 16E, Polish feed not included
- HBO 3 HD Central Europe — Adria feed included via 16E, Central Europe feed not included
- wedo Movies (Germany)

## Eutelsat 16A/16D 16E

KingOfSat 'Movies' category: **54** channels — **40 in epg.json**, 14 listed only.


### ✅ With EPG in epg.json

- AMC Balkan (Serbia)
- CineStar Action and Thriller (Serbia)
- CineStar Comedy (Croatia)
- CineStar Premiere 2 (Croatia)
- CineStar Premiere HD (Croatia)
- CineStar TV 1 Croatia (Croatia)
- CineStar TV 2 HD (Serbia)
- CineStar TV Serbia (Serbia)
- Epic Drama (undefined)
- EuroFilm (Albania)
- Film Aksion HD (Albania)
- Film Autor HD (Albania)
- Film Drame (Albania)
- Film Hits HD (Albania)
- Film Komedi HD (Albania)
- Film Thriller (Albania)
- Filmbox+ Emotion Adria (Serbia)
- Filmbox+ Festival Adria (Serbia)
- Filmbox+ Hits Adria (Serbia)
- Filmbox+ Love & Crime Adria (Serbia)
- HBO 2 HD Adria (U.S.A.)
- Pink Action (Serbia)
- Pink Classic (Serbia)
- Pink Crime & Mystery (Serbia)
- Pink Film (Serbia)
- Pink Horror (Serbia)
- Pink Movies (Serbia)
- Pink Premium (Serbia)
- Pink Romance (Serbia)
- Pink Sci-Fi and Fantasy (Serbia)
- Pink Thriller (Serbia)
- Pink Western (Serbia)
- Pink World Cinema (Serbia)
- STAR Movies Adria (Serbia)
- Star Movies HD (undefined)
- T HD (Albania)
- Viasat Kino (undefined)
- Viasat Kino Balkan HD (Serbia)
- Cinemania HD (Serbia)
- CineStar Premiere 2 HD (Croatia)

### ➖ On satellite, no EPG source yet

- AMC Central Europe HD (Czech republic) — Adria feed (AMC Balkans) included
- Cinemax HD Eastern Europe (Poland) — Adria feed included
- HBO 3 HD Central Europe — Adria feed included
- HBO HD Czech (Czech republic) — Adria feed included
- Diva Balkans (Serbia)
- FightBOX HD (Bulgaria)
- Film + (Hungary)
- Filmbox+ One Adria (Serbia)
- JOJ Cinema HD (Slovakia)
- Kino TV HD (Poland)
- M1 Gold (North Macedonia)
- Pop Kino (Slovenia)
- Star Movies Slovenia (Slovenia)
- TV 1000 Russkoe Kino (Russia)

## Hispasat 30W (NOS/MEO listings)

KingOfSat 'Movies' category: **13** channels — **10 in epg.json**, 3 listed only.


### ✅ With EPG in epg.json

- AXN Movies HD (Portugal)
- Canal Cinemundo (Portugal)
- TV Cine Action (Portugal)
- TV Cine Action HD (Portugal)
- TV Cine Edition (Portugal)
- TV Cine Edition HD (Portugal)
- TV Cine Emotion (Portugal)
- TV Cine Emotion HD (Portugal)
- TV Cine Top (Portugal)
- TV Cine Top HD (Portugal)

### ➖ On satellite, no EPG source yet

- AMC HD Portugal (Portugal)
- Canal Hollywood Portugal (Portugal)
- NOS Studios HD (Portugal)

## Hispasat 30W — Movistar Plus+ movie channels (not under KingOfSat 'Movies')

KingOfSat classifies several Movistar+ channels under other categories, but they are movie channels on the Hispasat bouquet and are included in epg.json ✅: M+ Estrenos, M+ Hits, M+ Originales, M+ Clásicos, M+ Acción, M+ Comedia, M+ Drama, M+ Indie, M+ Cine Español, Canal FlixOlé 1, Canal FlixOlé 2.


## Hotbird 13E — also included via the Sky guide

✅ Iris HD, 27Twentyseven HD (movie channels carried in the Sky Italia guide; KingOfSat lists Iris/27Twentyseven under General/Series on some feeds).

