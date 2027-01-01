#!/usr/bin/env python3
"""Build a public EPG snapshot. English titles only.

Sources (see `enabled_sources` in movie_channels.json):
  * ontv          OnTV Albania (ontv.al) English listings -- DigitAlb
                  bouquet on Eutelsat 16E. (Original repo source.)
  * telemach-ba   Eutelsat 16E remaining bouquets (Total TV/Telemach):
                  CineStar TV/Premiere/Fantasy/Comedy/Action, Pink bouquet,
                  FilmBox Premium/Extra, Cinemania, HBO/HBO2/HBO3,
                  Cinemax/Cinemax2 Adria, Epic Drama, AMC Balkans,
                  STAR Movies, Viasat Kino. Titles use the API's
                  `originalTitle` (the film's original, usually English,
                  title) instead of the Serbian/Croatian translated title;
                  local-language descriptions are dropped.
  * sky-it        Hotbird 13E / Sky Italia: every Sky 'Cinema' category
                  channel plus Rai Movie, La7 Cinema, 27Twentyseven and
                  Sky Adventure. Italian descriptions/categories are
                  dropped; titles are kept as broadcast by Sky.
  * freeview      Film4 and wedoMovies -- English movie channels carried
                  on Hotbird 13E, listed via the Freeview UK guide
                  (English titles).
  * movistar-plus Hispasat 30W / Movistar Plus+ movie channels.
  * meo-pt        Hispasat 30W / MEO Portugal (TVCine bouquet, AXN Movies,
                  Cinemundo, STAR Movies).
  Spanish/Portuguese descriptions and categories are dropped for the
  Hispasat sources; titles are kept as broadcast (no English-original
  title field exists in those two APIs).
  * teleman-pl    Hotbird 13E Polish bouquet movie channels via
                  teleman.pl full-day station guides (Teleman lists the
                  Polish feeds of CANAL+ Film, Ale Kino+, Kino Polska,
                  Polsat Film, FilmBox+, HBO/Cinemax Polska etc.).
                  Each programme's English original title is taken
                  from its own Teleman programme page
                  (<h2 class="orig-title">) and cached in
                  title_cache.json; Polish genre descriptions are
                  dropped, production year is kept.
  * mts-rs        MTS Serbia fetchers are kept but NOT enabled: its titles
                  are Serbian and Telemach already covers the same 16E
                  channels with English original titles.

Each enabled source is independent: if one fails, its channels from the
previous epg.json snapshot are kept. Guide-API request patterns follow
the public iptv-org/epg grabber configurations (guidatv.sky.it,
movistarplus.es, meo.pt, epg.telemach.ba, freeview.co.uk).
"""
from __future__ import annotations

import concurrent.futures
import copy
import html
import json
import re
import sys
import time
import unicodedata
import urllib.parse
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

BASE = "https://ontv.al"
INDEX = f"{BASE}/epg/film-aksion"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "epg.json"
CONFIG = ROOT / "movie_channels.json"
TITLE_CACHE = ROOT / "title_cache.json"
UA = "AlbanianEPGUpdater/1.0 (+https://github.com/morafbi/albanian-epg)"

# Receiver service names that differ from the OnTV channel name/id.
# The snapshot adds a duplicate entry under each alias (same id and
# programmes), because clients match channels only by id or name.
# e.g. a receiver may call Family HD "digialb20" / "digitalb20".
ALIASES = {
    "family-hd": ["digialb20", "digitalb20"],
}

# Public client-credentials grant used by the iptv-org/epg Telemach grabber
# (sites/epg.telemach.ba/epg.telemach.ba.config.js). Only used to obtain a
# short-lived read-only EPG session token; if it stops working the Telemach
# source falls back to the previous snapshot.
TELEMACH_BASIC_TOKEN = (
    "MjdlMTFmNWUtODhlMi00OGU0LWJkNDItOGUxNWFiYmM2NmY1"
    "OjEyejJzMXJ3bXdhZmsxMGNkdzl0cjloOWFjYjZwdjJoZDhscXZ0aGc="
)


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return value or "channel"


def load_config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception as exc:  # keep the Albanian snapshot working standalone
        print(f"WARNING: cannot read {CONFIG.name} ({exc}); using empty movie config")
        return {}


def get_bytes(url: str, headers: dict | None = None, data: bytes | None = None,
              attempts: int = 2, timeout: int = 40) -> bytes:
    last_error = None
    hdrs = {
        "User-Agent": UA,
        "Accept": "application/json,text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if headers:
        hdrs.update(headers)
    for attempt in range(attempts):
        req = Request(url, headers=hdrs, data=data)
        try:
            with urlopen(req, timeout=timeout) as response:
                body = response.read()
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}: {url}")
                return body
        except (HTTPError, URLError, TimeoutError, OSError, RuntimeError) as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(2)
    raise RuntimeError(f"Unable to fetch {url}: {last_error}")


def get_json(url: str, headers: dict | None = None, data: bytes | None = None):
    return json.loads(get_bytes(url, headers=headers, data=data).decode("utf-8", errors="replace"))


def parse_instant(value) -> datetime | None:
    """Parse epoch ms/s, ISO strings with Z / offsets, for any source."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 10_000_000_000:  # milliseconds
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    text = str(value).strip()
    if not text:
        return None
    if text.isdigit():
        return parse_instant(int(text))
    text = text.replace("Z", "+00:00")
    # Telemach style: 2027-01-01T00:30:00.000+0000
    text = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", text)
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def clean_programmes(programmes: list[dict]) -> list[dict]:
    out = []
    seen = set()
    for p in programmes:
        start, end, title = p.get("start"), p.get("end"), (p.get("title") or "").strip()
        if not title or start is None or end is None or end <= start:
            continue
        key = (start, end, title)
        if key in seen:
            continue
        seen.add(key)
        item = {"start": int(start), "end": int(end), "title": title,
                "year": p.get("year"), "url": p.get("url")}
        if p.get("description"):
            item["description"] = p["description"][:400]
        if p.get("category"):
            item["category"] = p["category"]
        out.append(item)
    out.sort(key=lambda i: i["start"])
    return out


def make_channel(cid: str, name: str, url, programmes: list[dict], *,
                 source_key: str, satellite: str, bouquet: str) -> dict:
    return {
        "id": cid,
        "name": name,
        "url": url,
        "satellite": satellite,
        "bouquet": bouquet,
        "source_key": source_key,
        "programmes": clean_programmes(programmes),
    }


def auto_hd_alias(name: str) -> str | None:
    """One extra receiver-name variant: strip or add a trailing HD."""
    if re.search(r"\bHD$", name, re.I):
        return re.sub(r"\s*HD$", "", name, flags=re.I).strip()
    if re.search(r"[A-Za-z0-9]$", name) and " " in name.strip():
        return name.strip() + " HD"
    return None


# --------------------------------------------------------------------------
# OnTV Albania (original source)
# --------------------------------------------------------------------------

class ChannelLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items: dict[str, str] = {}
        self._active: tuple[str, list[str]] | None = None

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        attrs = dict(attrs)
        href = attrs.get("href", "")
        parsed = urlparse(href)
        if parsed.netloc and parsed.netloc not in {"ontv.al", "www.ontv.al"}:
            return
        match = re.fullmatch(r"/epg/([a-z0-9-]+)/?", parsed.path, re.I)
        if match:
            self._active = (match.group(1).lower(), [])

    def handle_data(self, data):
        if self._active:
            self._active[1].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._active:
            slug, parts = self._active
            if slug == "episode":
                self._active = None
                return
            label = re.sub(r"\s+", " ", " ".join(parts)).strip()
            if label.lower() in {"today", "now", "yesterday"}:
                label = slug.replace("-", " ").title()
            self.items.setdefault(slug, label or slug.replace("-", " ").title())
            self._active = None


def get(url: str, attempts: int = 2) -> str:
    return get_bytes(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }, attempts=attempts, timeout=25).decode("utf-8", errors="replace")


def text_only(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def parse_duration(value: str) -> int | None:
    value = text_only(value).lower()
    hours = re.search(r"(\d+)\s*h", value)
    minutes = re.search(r"(\d+)\s*m", value)
    total = (int(hours.group(1)) * 60 if hours else 0) + (int(minutes.group(1)) if minutes else 0)
    return total if total > 0 else None


def parse_programmes(page: str, slug: str) -> list[dict]:
    starts = list(re.finditer(r'<li\b[^>]*class="[^"]*\bepg-row\b[^"]*"[^>]*>', page, re.I))
    programmes: list[dict] = []
    for index, marker in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(page)
        block = page[marker.start():end]
        time_match = re.search(r'<time\b[^>]*datetime="([^"]+)"', block, re.I)
        title_match = re.search(
            r'<(?:a|span)\b[^>]*class="[^"]*\bepg-title\b[^"]*"[^>]*>(.*?)</(?:a|span)>',
            block, re.I | re.S,
        )
        href_match = re.search(
            r'<a\b(?=[^>]*\bclass="[^"]*\bepg-title\b[^"]*")[^>]*\bhref="([^"]+)"',
            block, re.I | re.S,
        )
        if not time_match or not title_match:
            continue
        try:
            start_dt = datetime.fromisoformat(time_match.group(1).replace("Z", "+00:00")).astimezone(timezone.utc)
        except ValueError:
            continue
        duration_match = re.search(r'<span\b[^>]*class="epg-time mt-0\.5[^\"]*"[^>]*>(.*?)</span>', block, re.I | re.S)
        end_stamp = re.search(r'data-epg-end="(\d+)"', block)
        duration = parse_duration(duration_match.group(1)) if duration_match else None
        if end_stamp:
            end_dt = datetime.fromtimestamp(int(end_stamp.group(1)), tz=timezone.utc)
        elif duration:
            end_dt = start_dt + timedelta(minutes=duration)
        else:
            continue
        title = text_only(title_match.group(1))
        if not title:
            continue
        year_match = re.search(r'<dt\b[^>]*>\s*Year\s*</dt>\s*<dd\b[^>]*>(\d{4})</dd>', block, re.I | re.S)
        href = html.unescape(href_match.group(1)) if href_match else None
        programmes.append({
            "start": int(start_dt.timestamp()),
            "end": int(end_dt.timestamp()),
            "title": title,
            "year": int(year_match.group(1)) if year_match else None,
            "url": href,
        })
    programmes.sort(key=lambda item: item["start"])
    return programmes


def fetch_ontv_channel(item: tuple[str, str], day: str) -> dict:
    slug, name = item
    url = f"{BASE}/epg/{slug}?day={day}"
    page = get(url)
    programmes = parse_programmes(page, slug)
    if not programmes:
        raise RuntimeError(f"No EPG rows parsed for channel {slug}")
    return make_channel(slug, name, f"{BASE}/epg/{slug}", programmes,
                        source_key="ontv", satellite="Eutelsat 16E", bouquet="DigitAlb / Tring (OnTV)")


def fetch_ontv() -> list[dict]:
    index_html = get(INDEX)
    links = ChannelLinks()
    links.feed(index_html)
    channels = list(links.items.items())
    if len(channels) < 10:
        raise RuntimeError(f"Only {len(channels)} channel links found; refusing to replace data")
    day = datetime.now(ZoneInfo("Europe/Tirane")).date().isoformat()
    results: list[dict] = []
    errors: list[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fetch_ontv_channel, item, day): item[0] for item in channels}
        for future in concurrent.futures.as_completed(futures):
            slug = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:
                errors.append(f"{slug}: {exc}")
    if errors:
        raise RuntimeError("Incomplete OnTV refresh:\n" + "\n".join(errors))
    return results


# --------------------------------------------------------------------------
# Hotbird 13E -- Sky Italia (guidatv.sky.it / apid.sky.it)
# --------------------------------------------------------------------------

def fetch_sky_it(config: dict) -> list[dict]:
    cfg = config.get("sky_it") or {}
    listing = get_json("https://apid.sky.it/gtv/v1/channels?env=DTH")
    all_channels = listing.get("channels") or []
    extra_ids = set(cfg.get("extra_ids") or [])
    wanted = []
    for ch in all_channels:
        category = ((ch.get("category") or {}).get("name") or "")
        # 'Cinema' category = Sky Cinema Uno/Stories/Collection/Family/Action/
        # Suspense/Comedy/Romance/Drama, Uno +24, Iris, Cine34 (+ pop-ups).
        if category.lower() == "cinema" or ch.get("id") in extra_ids:
            wanted.append(ch)
    if not wanted:
        raise RuntimeError("Sky Italia: no Cinema channels returned by API")

    today = datetime.now(timezone.utc).date()
    frm = f"{today.isoformat()}T00:00:00Z"
    to = f"{(today + timedelta(days=2)).isoformat()}T00:00:00Z"
    results = []
    for ch in wanted:
        url = ("https://apid.sky.it/gtv/v1/events"
               f"?from={frm}&to={to}&pageSize=999&pageNum=0&env=DTH&channels={ch['id']}")
        data = get_json(url)
        programmes = []
        for item in data.get("events") or []:
            start = parse_instant(item.get("starttime"))
            end = parse_instant(item.get("endtime"))
            if not start or not end:
                continue
            title = (item.get("eventTitle") or "").strip()
            synopsis = (item.get("eventSynopsis") or "").strip()
            year_match = re.search(r"\b((?:19|20)\d{2})\)?\s*$", synopsis)
            genre = ((item.get("content") or {}).get("genre") or {}).get("name")
            content_url = ((item.get("content") or {}).get("url"))
            programmes.append({
                "start": int(start.timestamp()), "end": int(end.timestamp()),
                "title": title,
                "year": int(year_match.group(1)) if year_match else None,
                "url": f"https://guidatv.sky.it{content_url}" if content_url else None,
                # English-titles mode: drop Sky's Italian synopsis/genre.
            })
        if programmes:
            results.append(make_channel(
                slugify(ch.get("name") or str(ch["id"])), ch.get("name") or str(ch["id"]),
                "https://guidatv.sky.it/", programmes,
                source_key="sky-it", satellite="Hotbird 13E", bouquet="Sky Italia"))
    if not results:
        raise RuntimeError("Sky Italia: no programmes parsed")
    return results


# --------------------------------------------------------------------------
# Hispasat 30W -- Movistar Plus+ (ottcache.dof6.com)
# --------------------------------------------------------------------------

def fetch_movistar(config: dict) -> list[dict]:
    cfg = config.get("movistar_plus") or {}
    entries = cfg.get("channels") or []
    if not entries:
        return []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.movistarplus.es/programacion-tv",
    }
    today = datetime.now(ZoneInfo("Europe/Madrid")).date()
    results = []
    for entry in entries:
        programmes = []
        for offset in (0, 1):
            day = (today + timedelta(days=offset)).isoformat()
            url = ("https://ottcache.dof6.com/movistarplus/webplayer/OTT/epg"
                   f"?from={day}T00:00:00&span=1&channel={entry['code']}"
                   "&version=8&mdrm=true&tlsstream=true&demarcation=18")
            try:
                items = get_json(url, headers=headers)
            except Exception:
                continue
            if isinstance(items, dict):
                items = [items]
            for item in items or []:
                start = parse_instant(item.get("FechaHoraInicio"))
                end = parse_instant(item.get("FechaHoraFin"))
                if not start or not end:
                    continue
                programmes.append({
                    "start": int(start.timestamp()), "end": int(end.timestamp()),
                    "title": (item.get("Titulo") or item.get("TituloSerie") or "").strip(),
                    "year": None, "url": None,
                    # English-titles mode: drop Spanish description/genre.
                })
        if programmes:
            results.append(make_channel(
                entry.get("slug") or slugify(entry["name"]), entry["name"],
                "https://www.movistarplus.es/programacion-tv", programmes,
                source_key="movistar-plus", satellite="Hispasat 30W", bouquet="Movistar Plus+"))
    if not results:
        raise RuntimeError("Movistar+: no programmes parsed")
    return results


# --------------------------------------------------------------------------
# Hispasat 30W -- MEO Portugal (meogouser.apps.meo.pt)
# --------------------------------------------------------------------------

def fetch_meo(config: dict) -> list[dict]:
    cfg = config.get("meo") or {}
    entries = cfg.get("channels") or []
    if not entries:
        return []
    headers = {
        "User-Agent": ("Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Mobile Safari/537.36"),
        "Origin": "https://www.meo.pt",
        "Referer": "https://www.meo.pt/",
    }
    tz = ZoneInfo("Europe/Lisbon")
    today = datetime.now(tz).date()
    results = []
    for entry in entries:
        programmes = []
        for offset in (0, 1):
            day = (today + timedelta(days=offset)).isoformat()
            url = ("https://meogouser.apps.meo.pt/Services/GridTv/GridTv.svc/"
                   f"GetLiveChannelProgramsByDate?callLetter={entry['call']}&date={day}&userAgent=IPTV_OFR_GTV")
            try:
                data = get_json(url, headers=headers)
            except Exception:
                continue
            for item in data.get("Result") or []:
                start = parse_instant(item.get("StartDate"))
                end = parse_instant(item.get("EndDate"))
                if start is None and item.get("StartDate"):
                    try:
                        start = datetime.fromisoformat(str(item["StartDate"])).replace(tzinfo=tz).astimezone(timezone.utc)
                    except ValueError:
                        pass
                if end is None and item.get("EndDate"):
                    try:
                        end = datetime.fromisoformat(str(item["EndDate"])).replace(tzinfo=tz).astimezone(timezone.utc)
                    except ValueError:
                        pass
                if not start or not end:
                    continue
                programmes.append({
                    "start": int(start.timestamp()), "end": int(end.timestamp()),
                    "title": (item.get("Title") or "").strip(),
                    "year": None, "url": None,
                    # English-titles mode: drop Portuguese synopsis.
                })
        if programmes:
            results.append(make_channel(
                entry.get("slug") or slugify(entry["name"]), entry["name"],
                "https://www.meo.pt/", programmes,
                source_key="meo-pt", satellite="Hispasat 30W", bouquet="MEO Portugal"))
    if not results:
        raise RuntimeError("MEO Portugal: no programmes parsed")
    return results


# --------------------------------------------------------------------------
# Eutelsat 16E -- Telemach BA (api-web.ug-be.cdn.united.cloud)
# --------------------------------------------------------------------------

def fetch_telemach(config: dict) -> list[dict]:
    cfg = config.get("telemach_ba") or {}
    entries = cfg.get("channels") or []
    if not entries:
        return []
    token_data = get_json(
        "https://api-web.ug-be.cdn.united.cloud/oauth/token?grant_type=client_credentials",
        headers={"Authorization": f"Basic {TELEMACH_BASIC_TOKEN}"}, data=b"{}")
    token = token_data.get("access_token")
    if not token:
        raise RuntimeError("Telemach: no access token returned")
    headers = {"Authorization": f"Bearer {token}", "Referer": "https://epg.telemach.ba/"}
    today = datetime.now(timezone.utc).date()
    frm = f"{today.isoformat()}T00:00:00-00:00"
    to = f"{(today + timedelta(days=2)).isoformat()}T00:00:00-00:00"
    results = []
    for entry in entries:
        cid = entry["id"]
        url = ("https://api-web.ug-be.cdn.united.cloud/v1/public/events/epg"
               f"?fromTime={frm}&toTime={to}&communityId=12&languageId=59&cid={cid}")
        try:
            data = get_json(url, headers=headers)
        except Exception:
            continue
        programmes = []
        for item in data.get(str(cid)) or []:
            start = parse_instant(item.get("startTime"))
            end = parse_instant(item.get("endTime"))
            if not start or not end:
                continue
            # English-titles mode: prefer the film's original (usually
            # English) title over the Serbian/Croatian translated title,
            # and drop the local-language description.
            title = (item.get("originalTitle") or item.get("title") or "").strip()
            programmes.append({
                "start": int(start.timestamp()), "end": int(end.timestamp()),
                "title": title,
                "year": None, "url": None,
            })
        if programmes:
            results.append(make_channel(
                entry.get("slug") or slugify(entry["name"]), entry["name"],
                "https://epg.telemach.ba/", programmes,
                source_key="telemach-ba", satellite="Eutelsat 16E",
                bouquet="Total TV / Telemach"))
    if not results:
        raise RuntimeError("Telemach BA: no programmes parsed")
    return results


# --------------------------------------------------------------------------
# Eutelsat 16E -- MTS Serbia (mts.rs Hybris search, paginated)
# --------------------------------------------------------------------------

def fetch_mts(config: dict) -> list[dict]:
    cfg = config.get("mts_rs") or {}
    # Each entry maps an MTS product code to a canonical slug/name so the
    # same 16E feed fetched from Telemach merges instead of duplicating.
    entries = {}
    for entry in cfg.get("channels") or []:
        entries[entry["code"]] = entry
    for code in cfg.get("codes") or []:  # legacy bare-code list
        entries.setdefault(code, {"code": code})
    codes = set(entries)
    if not codes:
        return []
    today = datetime.now(ZoneInfo("Europe/Belgrade")).date()
    by_code: dict[str, dict] = {}
    for offset in (0, 1):
        day = (today + timedelta(days=offset)).isoformat()
        query = urllib.parse.quote(
            f":pozicija-rastuce:tip-kanala-radio:TV kanali:channelProgramDates:{day}", safe=":")
        page = 0
        while True:
            url = ("https://mts.rs/hybris/ecommerce/b2c/v1/products/search"
                   f"?searchQueryContext=CHANNEL_PROGRAM&query={query}"
                   f"&pageSize=50&currentPage={page}")
            data = get_json(url)
            products = data.get("products") or []
            for product in products:
                code = product.get("code")
                if code not in codes:
                    continue
                slot = by_code.setdefault(code, {
                    "name": product.get("name") or code, "programmes": []})
                for item in product.get("programs") or []:
                    start = parse_instant(item.get("start"))
                    end = parse_instant(item.get("end"))
                    if not start or not end:
                        continue
                    slot["programmes"].append({
                        "start": int(start.timestamp()), "end": int(end.timestamp()),
                        "title": (item.get("title") or "").strip(),
                        "year": None, "url": None,
                        "description": item.get("description"),
                        "category": item.get("category"),
                    })
            total_pages = (data.get("pagination") or {}).get("totalPages") or 1
            page += 1
            if page >= total_pages:
                break
    results = []
    for code in sorted(by_code):
        slot = by_code[code]
        entry = entries.get(code) or {}
        name = entry.get("name") or slot["name"]
        if slot["programmes"]:
            results.append(make_channel(
                entry.get("slug") or slugify(name), name, "https://mts.rs/", slot["programmes"],
                source_key="mts-rs", satellite="Eutelsat 16E", bouquet="MTS Serbia"))
    if not results:
        raise RuntimeError("MTS Serbia: no programmes parsed for configured codes")
    return results



# --------------------------------------------------------------------------
# Hotbird 13E (English) -- Film4 / wedoMovies via Freeview UK guide
# --------------------------------------------------------------------------

def parse_iso8601_duration(value: str) -> int | None:
    """PT1H30M / PT45M / PT2H -> seconds."""
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", (value or "").strip())
    if not m:
        return None
    hours, minutes, seconds = (int(g) if g else 0 for g in m.groups())
    total = hours * 3600 + minutes * 60 + seconds
    return total if total > 0 else None


def fetch_freeview(config: dict) -> list[dict]:
    """Film4 and wedoMovies are English movie channels carried on Hotbird
    13E (Kabelio/FAST feeds); their schedules match the UK Freeview
    listings, which are in English. One request per day returns every
    Freeview channel's programmes."""
    cfg = config.get("freeview") or {}
    entries = cfg.get("channels") or [
        {"service_id": "8385", "name": "Film4 HD", "slug": "film4"},
        {"service_id": "34496", "name": "wedoMovies", "slug": "wedo-movies"},
    ]
    wanted = {str(e["service_id"]): e for e in entries}
    headers = {
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 Chrome/143.0.0.0 Safari/537.36"),
    }
    today = datetime.now(timezone.utc).date()
    programmes_by_id: dict[str, list[dict]] = {sid: [] for sid in wanted}
    for offset in (0, 1):
        day_start = int(datetime.combine(
            today + timedelta(days=offset), datetime.min.time(),
            tzinfo=timezone.utc).timestamp())
        url = f"https://www.freeview.co.uk/api/tv-guide?nid=64257&start={day_start}"
        try:
            data = get_json(url, headers=headers)
        except Exception:
            continue
        for channel in (data.get("data") or {}).get("programs") or []:
            sid = str(channel.get("service_id") or "")
            if sid not in wanted:
                continue
            for item in channel.get("events") or []:
                start = parse_instant(item.get("start_time"))
                duration = parse_iso8601_duration(item.get("duration") or "")
                if not start or not duration:
                    continue
                title = (item.get("main_title") or "").strip()
                if item.get("secondary_title"):
                    title = f"{title} - {item['secondary_title']}".strip(" -")
                programmes_by_id[sid].append({
                    "start": int(start.timestamp()),
                    "end": int(start.timestamp()) + duration,
                    "title": title,
                    "year": None, "url": None,
                })
    results = []
    for sid, entry in wanted.items():
        if programmes_by_id[sid]:
            results.append(make_channel(
                entry.get("slug") or slugify(entry["name"]), entry["name"],
                "https://www.freeview.co.uk/", programmes_by_id[sid],
                source_key="freeview", satellite="Hotbird 13E",
                bouquet="Film4 / wedoMovies (Freeview UK listings)"))
    if not results:
        raise RuntimeError("Freeview: no programmes parsed for Film4/wedoMovies")
    return results



# --------------------------------------------------------------------------
# Hotbird 13E (Polish bouquet) -- Teleman.pl station guides
# --------------------------------------------------------------------------

def fetch_teleman(config: dict) -> list[dict]:
    """Polish movie channels on Hotbird via teleman.pl full-day guides:
    /program-tv/stacje/<slug>?date=YYYY-MM-DD&hour=-1 lists every
    programme with start time, title and genre/year. End times come from
    the next programme (the two fetched days are chained)."""
    cfg = config.get("teleman") or {}
    entries = cfg.get("channels") or []
    if not entries:
        return []
    headers = {"User-Agent": "Mozilla/5.0"}
    tz = ZoneInfo("Europe/Warsaw")
    today = datetime.now(tz).date()
    results = []
    pending: list[tuple[dict, list[dict]]] = []
    for entry in entries:
        slug = entry["slug"]
        collected: list[tuple[datetime, dict]] = []
        raw_items: list[dict] = []
        for offset in (0, 1):
            day = today + timedelta(days=offset)
            quoted = urllib.parse.quote(slug)
            url = (f"https://www.teleman.pl/program-tv/stacje/{quoted}"
                   f"?date={day.isoformat()}&hour=-1")
            try:
                page = get_bytes(url, headers=headers).decode("utf-8", errors="replace")
            except Exception:
                continue
            for block in re.findall(r'<li id="prog\d+"[^>]*>(.*?)</li>', page, flags=re.S):
                time_match = re.search(r"<em>(\d{1,2}):(\d{2})</em>", block)
                title_match = re.search(
                    r'<div class="detail"><a href="([^"]+)"[^>]*>(.*?)</a>',
                    block, flags=re.S)
                if not time_match or not title_match:
                    continue
                genre_match = re.search(r'<p class="genre">(.*?)</p>', block, flags=re.S)
                genre_text = text_only(genre_match.group(1)) if genre_match else ""
                year_match = re.search(r"\b((?:19|20)\d{2})\b", genre_text)
                raw_items.append({
                    "day": day,
                    "hour": int(time_match.group(1)),
                    "minute": int(time_match.group(2)),
                    "title": text_only(title_match.group(2)),
                    "year": int(year_match.group(1)) if year_match else None,
                    "url": ("https://www.teleman.pl" + title_match.group(1)
                            if title_match.group(1).startswith("/") else title_match.group(1)),
                })
        # Assign calendar dates within each fetched day (programmes past
        # midnight roll over to the next calendar day), then chain ends.
        per_day: dict[object, list[dict]] = {}
        for item in raw_items:
            per_day.setdefault(item["day"], []).append(item)
        starts: list[tuple[datetime, dict]] = []
        for day in sorted(per_day):
            current = day
            prev_minutes = None
            for item in per_day[day]:
                minutes = item["hour"] * 60 + item["minute"]
                if prev_minutes is not None and minutes < prev_minutes:
                    current = current + timedelta(days=1)
                prev_minutes = minutes
                start_dt = datetime.combine(
                    current, datetime.min.time(), tzinfo=tz).astimezone(timezone.utc)
                start_dt += timedelta(hours=item["hour"], minutes=item["minute"])
                starts.append((start_dt, item))
        starts.sort(key=lambda pair: pair[0])
        programmes = []
        for index, (start_dt, item) in enumerate(starts):
            if index + 1 >= len(starts):
                continue  # final programme: no known end time
            end_dt = starts[index + 1][0]
            if end_dt <= start_dt:
                continue
            programmes.append({
                "start": int(start_dt.timestamp()),
                "end": int(end_dt.timestamp()),
                "title": item["title"],
                "year": item["year"],
                "url": item["url"],
            })
        if programmes:
            pending.append((entry, programmes))
    # English original titles: Teleman station pages list Polish release
    # titles, so resolve each programme to the English original title
    # from its own Teleman programme page before writing the snapshot.
    resolve_teleman_orig_titles({str(i): programmes for i, (_e, programmes) in enumerate(pending)})
    for entry, programmes in pending:
        results.append(make_channel(
            entry.get("id") or slugify(entry["name"]), entry["name"],
            f"https://www.teleman.pl/program-tv/stacje/{urllib.parse.quote(entry['slug'])}",
            programmes,
            source_key="teleman-pl", satellite="Hotbird 13E",
            bouquet="Polish bouquet (Teleman.pl)"))
    if not results:
        raise RuntimeError("Teleman.pl: no programmes parsed")
    return results



# --------------------------------------------------------------------------
# English original titles for Teleman (Polish) programmes
# --------------------------------------------------------------------------

def resolve_teleman_orig_titles(programmes_by_key: dict[str, list[dict]]) -> None:
    """Replace Teleman (Polish) programme titles with the English
    original title shown on each programme's own Teleman page as
    <h2 class="orig-title">(English title)</h2> -- e.g. the Polish
    'Piękna i rzeźnik' is listed there as '(Freaky)'. Resolutions are
    cached in title_cache.json (committed by the workflow) keyed by the
    numeric Teleman programme id, so each programme page is fetched once;
    an empty cached string means the page had no orig-title (the Polish
    title is the original, e.g. Polish films) and is kept as-is."""
    try:
        cache = json.loads(TITLE_CACHE.read_text(encoding="utf-8"))
        if not isinstance(cache, dict):
            cache = {}
    except Exception:
        cache = {}

    def programme_id(url: str | None) -> str | None:
        match = re.search(r"-?(\d+)/?$", url or "")
        return match.group(1) if match else None

    wanted: dict[str, str] = {}  # programme id -> programme page URL
    for programmes in programmes_by_key.values():
        for programme in programmes:
            pid = programme_id(programme.get("url"))
            if pid and pid not in cache and programme.get("url"):
                wanted[pid] = programme["url"]
    if wanted:
        def fetch_orig(item):
            pid, url = item
            try:
                page = get_bytes(url, headers={"User-Agent": "Mozilla/5.0"},
                                 attempts=1, timeout=25).decode("utf-8", errors="replace")
            except Exception:
                return pid, None
            match = re.search(
                r'<h2 class="orig-title">\((.*?)\)</h2>', page, flags=re.S)
            return pid, (text_only(match.group(1)) if match else "")

        changed = False
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            for pid, english in pool.map(fetch_orig, wanted.items()):
                if english is None:
                    continue  # fetch failed: retry next run, keep Polish now
                cache[pid] = english
                changed = True
        if changed:
            TITLE_CACHE.write_text(
                json.dumps(cache, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                encoding="utf-8")
    for programmes in programmes_by_key.values():
        for programme in programmes:
            pid = programme_id(programme.get("url"))
            english = cache.get(pid) if pid else None
            if english:
                programme["title"] = english


# --------------------------------------------------------------------------
# Merge / aliases / fallback
# --------------------------------------------------------------------------

def previous_channels() -> list[dict]:
    try:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        return data.get("channels") or []
    except Exception:
        return []


def with_source_key(channel: dict) -> dict:
    channel = copy.deepcopy(channel)
    if not channel.get("source_key"):
        # Snapshots predating source_key: the original file only had OnTV.
        channel["source_key"] = "ontv"
    return channel


def expand_aliases(channels: list[dict], config: dict) -> list[dict]:
    """Duplicate entries under receiver-name variants (same id/programmes)."""
    curated: dict[str, list[str]] = {}
    for section in ("sky_it", "movistar_plus", "meo", "telemach_ba", "mts_rs"):
        sec = config.get(section) or {}
        for slug, names in (sec.get("aliases") or {}).items():
            curated.setdefault(slug, []).extend(names or [])
        for entry in sec.get("channels") or []:
            slug = entry.get("slug") or slugify(entry.get("name") or "")
            curated.setdefault(slug, []).extend(entry.get("aliases") or [])
    curated.update(ALIASES)

    out: list[dict] = []
    seen_names: set[tuple[str, str]] = set()
    for channel in channels:
        out.append(channel)
        seen_names.add((channel["id"], channel["name"]))
        names = list(curated.get(channel["id"], []))
        hd_variant = auto_hd_alias(channel["name"])
        if hd_variant and hd_variant != channel["name"]:
            names.append(hd_variant)
        for alias in names:
            if (channel["id"], alias) in seen_names:
                continue
            seen_names.add((channel["id"], alias))
            duplicate = copy.deepcopy(channel)
            duplicate["name"] = alias
            out.append(duplicate)
    return out


def merge_channels(groups: list[list[dict]]) -> list[dict]:
    """Merge same id+name entries (e.g. Telemach + MTS carrying one channel)."""
    merged: dict[tuple[str, str], dict] = {}
    order: list[tuple[str, str]] = []
    for group in groups:
        for channel in group:
            key = (channel["id"], channel["name"])
            if key not in merged:
                merged[key] = copy.deepcopy(channel)
                order.append(key)
            else:
                existing = merged[key]
                existing["programmes"] = clean_programmes(
                    existing["programmes"] + channel["programmes"])
    return [merged[key] for key in order]


def main() -> int:
    config = load_config()
    previous = [with_source_key(c) for c in previous_channels()]

    all_sources = [
        ("ontv", "OnTV Albania (Eutelsat 16E) - English / DigitAlb", fetch_ontv),
        ("sky-it", "Sky Italia (Hotbird 13E)", lambda: fetch_sky_it(config)),
        ("movistar-plus", "Movistar+ (Hispasat 30W)", lambda: fetch_movistar(config)),
        ("meo-pt", "MEO Portugal (Hispasat 30W)", lambda: fetch_meo(config)),
        ("telemach-ba", "Telemach/TotalTV (Eutelsat 16E)", lambda: fetch_telemach(config)),
        ("mts-rs", "MTS Serbia (Eutelsat 16E)", lambda: fetch_mts(config)),
        ("freeview", "Freeview UK Film4/wedoMovies (Hotbird 13E) - English", lambda: fetch_freeview(config)),
        ("teleman-pl", "Teleman.pl Polish bouquet (Hotbird 13E)", lambda: fetch_teleman(config)),
    ]
    # English listings only by default. movie_channels.json may list more
    # source keys in "enabled_sources" to opt back in; anything not listed
    # (and its channels from older snapshots) is left out of the rebuild.
    enabled = config.get("enabled_sources") or ["ontv"]
    sources = [s for s in all_sources if s[0] in enabled]
    if not sources:
        raise RuntimeError(f"enabled_sources {enabled!r} matches no known source")

    groups: list[list[dict]] = []
    summary: dict[str, dict] = {}
    for key, label, fetch in sources:
        try:
            channels = fetch()
            if key == "mts-rs" and not channels:
                raise RuntimeError("no channels")
            status = "ok"
        except Exception as exc:
            fallback = [c for c in previous if c.get("source_key") == key]
            print(f"WARNING: {label} failed ({exc}); "
                  f"{'keeping ' + str(len(fallback)) + ' previous channels' if fallback else 'no previous snapshot to keep'}")
            channels = fallback
            status = "fallback" if fallback else "failed"
        groups.append(channels)
        summary[key] = {
            "label": label,
            "status": status,
            "channels": len({c['id'] for c in channels}),
        }
        print(f"{label}: {summary[key]['channels']} channels ({status})")

    if summary.get("ontv", {}).get("status") == "failed" and not previous:
        raise RuntimeError("OnTV failed and there is no previous snapshot; refusing to write empty EPG")

    results = merge_channels(groups)
    results = expand_aliases(results, config)
    results.sort(key=lambda c: (c.get("satellite") or "", c["id"], c["name"]))

    generated = datetime.now(timezone.utc)
    snapshot = {
        "schema_version": 1,
        "source": "OnTV Albania English listings (DigitAlb, Eutelsat 16E)" + (
            " + " + ", ".join(v["label"] for k, v in summary.items() if k != "ontv")
            if len(summary) > 1 else ""),
        "timezone": "UTC",
        "generated_at": generated.isoformat(timespec="seconds"),
        "generated_at_unix": int(generated.timestamp()),
        "sources": summary,
        "channels": results,
    }
    temp = OUT.with_suffix(".json.tmp")
    temp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(OUT)
    total = sum(len(channel["programmes"]) for channel in results)
    print(f"Wrote {OUT.name}: {len(results)} channel entries, {total} programmes")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
