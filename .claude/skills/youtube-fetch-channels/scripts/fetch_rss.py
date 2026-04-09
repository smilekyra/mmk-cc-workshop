#!/usr/bin/env python3
"""Fetch latest videos from configured YouTube channels via public RSS feeds.

Reads channel list from `.claude/skills/youtube-monitor/config.json` and prints
a JSON array of video metadata to stdout. Uses only the Python stdlib so no
extra dependencies are required in the workshop environment.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def repo_root() -> Path:
    # This file lives at .claude/skills/youtube-fetch-channels/scripts/fetch_rss.py
    return Path(__file__).resolve().parents[4]


def load_config() -> dict:
    cfg_path = repo_root() / ".claude" / "skills" / "youtube-monitor" / "config.json"
    with cfg_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def fetch_feed(channel_id: str, timeout: float = 15.0) -> bytes:
    req = urllib.request.Request(
        RSS_URL.format(channel_id=channel_id),
        headers={"User-Agent": "mmk-cc-workshop/1.0 (+youtube-monitor skill)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_feed(xml_bytes: bytes, channel_label: str, max_entries: int) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    entries = []
    for entry in root.findall("atom:entry", NS)[:max_entries]:
        video_id_el = entry.find("yt:videoId", NS)
        title_el = entry.find("atom:title", NS)
        link_el = entry.find("atom:link", NS)
        published_el = entry.find("atom:published", NS)
        author_el = entry.find("atom:author/atom:name", NS)
        media_group = entry.find("media:group", NS)
        description_el = (
            media_group.find("media:description", NS) if media_group is not None else None
        )

        if video_id_el is None or title_el is None:
            continue

        video_id = video_id_el.text or ""
        link = (link_el.get("href") if link_el is not None else "") or f"https://www.youtube.com/watch?v={video_id}"
        entries.append(
            {
                "video_id": video_id,
                "title": (title_el.text or "").strip(),
                "channel": channel_label,
                "channel_author": (author_el.text or "").strip() if author_el is not None else "",
                "published": (published_el.text or "").strip() if published_el is not None else "",
                "url": link,
                "description": (description_el.text or "").strip() if description_el is not None else "",
            }
        )
    return entries


def main() -> int:
    try:
        cfg = load_config()
    except FileNotFoundError:
        print("config.json not found. Expected at .claude/skills/youtube-monitor/config.json", file=sys.stderr)
        return 2

    channels = cfg.get("channels", [])
    max_per_channel = int(cfg.get("max_per_channel", 15))

    results: list[dict] = []
    errors: list[dict] = []

    for ch in channels:
        cid = ch.get("id", "").strip()
        name = ch.get("name", cid)
        if not cid or not re.match(r"^UC[A-Za-z0-9_-]{20,}$", cid):
            errors.append({"channel": name, "error": f"invalid channel id: {cid!r}"})
            continue
        try:
            xml_bytes = fetch_feed(cid)
            results.extend(parse_feed(xml_bytes, name, max_per_channel))
        except urllib.error.HTTPError as exc:
            errors.append({"channel": name, "error": f"HTTP {exc.code}"})
        except urllib.error.URLError as exc:
            errors.append({"channel": name, "error": f"URL error: {exc.reason}"})
        except ET.ParseError as exc:
            errors.append({"channel": name, "error": f"XML parse error: {exc}"})

    json.dump({"videos": results, "errors": errors}, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if not errors else (0 if results else 1)


if __name__ == "__main__":
    raise SystemExit(main())
