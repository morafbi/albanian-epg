#!/usr/bin/env python3
"""Build a public EPG snapshot from OnTV Albania pages."""
from __future__ import annotations

import concurrent.futures
import copy
import html
import json
import re
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

BASE = "https://ontv.al"
INDEX = f"{BASE}/epg/film-aksion"
OUT = Path(__file__).resolve().parent / "epg.json"
UA = "AlbanianEPGUpdater/1.0 (+https://github.com/morafbi/albanian-epg)"

# Receiver service names that differ from the OnTV channel name/id.
# The snapshot adds a duplicate entry under each alias (same id and
# programmes), because clients match channels only by id or name.
# e.g. a receiver may call Family HD "digialb20" / "digitalb20".
ALIASES = {
    "family-hd": ["digialb20", "digitalb20"],
}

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
            # The index page's own tab is labelled “Today”; the slug is the channel ID.
            if label.lower() in {"today", "now", "yesterday"}:
                label = slug.replace("-", " ").title()
            self.items.setdefault(slug, label or slug.replace("-", " ").title())
            self._active = None


def get(url: str, attempts: int = 2) -> str:
    last_error = None
    for attempt in range(attempts):
        req = Request(url, headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        })
        try:
            with urlopen(req, timeout=25) as response:
                body = response.read()
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}: {url}")
                return body.decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError, OSError, RuntimeError) as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(2)
    raise RuntimeError(f"Unable to fetch {url}: {last_error}")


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
            from datetime import timedelta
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


def fetch_channel(item: tuple[str, str], day: str) -> dict:
    slug, name = item
    url = f"{BASE}/epg/{slug}?day={day}"
    page = get(url)
    programmes = parse_programmes(page, slug)
    if not programmes:
        raise RuntimeError(f"No EPG rows parsed for channel {slug}")
    return {
        "id": slug,
        "name": name,
        "url": f"{BASE}/epg/{slug}",
        "programmes": programmes,
    }


def main() -> int:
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
        futures = {pool.submit(fetch_channel, item, day): item[0] for item in channels}
        for future in concurrent.futures.as_completed(futures):
            slug = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:
                errors.append(f"{slug}: {exc}")
    if errors:
        raise RuntimeError("Incomplete EPG refresh; preserving previous snapshot:\n" + "\n".join(errors))

    results.sort(key=lambda item: item["id"])
    for channel in list(results):
        for alias in ALIASES.get(channel["id"], []):
            duplicate = copy.deepcopy(channel)
            duplicate["name"] = alias
            results.append(duplicate)
    generated = datetime.now(timezone.utc)
    snapshot = {
        "schema_version": 1,
        "source": BASE,
        "timezone": "UTC",
        "generated_at": generated.isoformat(timespec="seconds"),
        "generated_at_unix": int(generated.timestamp()),
        "channels": results,
    }
    temp = OUT.with_suffix(".json.tmp")
    temp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(OUT)
    total = sum(len(channel["programmes"]) for channel in results)
    print(f"Wrote {OUT.name}: {len(results)} channels, {total} programmes, date {day}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
