---
name: youtube-fetch-channels
description: Fetch the latest videos from the YouTube channels configured in .claude/skills/youtube-monitor/config.json by parsing each channel's public RSS feed. Returns a JSON list of video metadata (video_id, title, channel, published, url, description). Use this when you need fresh video candidates before filtering or summarising.
allowed-tools: Bash(python3 *), Read
---

# youtube-fetch-channels

Fetches recent uploads from each configured YouTube channel via the public RSS
feed (`https://www.youtube.com/feeds/videos.xml?channel_id=<id>`). No API key
required.

## How to run

Run the bundled Python script — it uses only the standard library:

```bash
python3 .claude/skills/youtube-fetch-channels/scripts/fetch_rss.py
```

The script reads `.claude/skills/youtube-monitor/config.json` for the channel
list and `max_per_channel` cap, then prints JSON to stdout in this shape:

```json
{
  "videos": [
    {
      "video_id": "abc123",
      "title": "...",
      "channel": "AgentOS",
      "channel_author": "AgentOS",
      "published": "2026-04-09T10:00:00+00:00",
      "url": "https://www.youtube.com/watch?v=abc123",
      "description": "..."
    }
  ],
  "errors": []
}
```

## Notes

- Channel IDs must start with `UC` and be 24+ characters. Anything else is
  reported in `errors` and skipped.
- The script never deduplicates against `seen_videos.json` — that is the
  orchestrator's responsibility (`youtube-monitor`).
- If a channel feed fails, other channels still return results. A non-empty
  `errors` array is informational, not fatal.
