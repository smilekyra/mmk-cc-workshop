---
name: youtube-filter
description: Filter a list of YouTube video metadata by (a) excluding Shorts via `mmk youtube videotype` and (b) keyword matching against title/description. Use this after youtube-fetch-channels and before youtube-summarize to drop unwanted candidates.
allowed-tools: Bash(mmk youtube videotype *), Read
---

# youtube-filter

Trims a candidate list of videos down to ones worth summarising by applying
two filters in order:

1. **Keyword filter** — match the configured keywords against the title and
   description (case-insensitive). Done first because it is free and removes
   most noise.
2. **Shorts filter** — for surviving candidates, call
   `mmk youtube videotype <url>`; drop anything reported as `Short`. This step
   makes one CLI call per candidate, so always run the keyword filter first.

## Inputs

- `videos`: array of `{video_id, title, description, url, ...}` objects (from
  `youtube-fetch-channels`)
- `keywords`: list of strings from `config.json`
- `filters`: object from `config.json`
  - `match_any_keyword` (bool, default true): if true, a video passes when
    **any** keyword matches; if false it must match **all** keywords
  - `exclude_shorts` (bool, default true): if true, drop anything classified
    as Short

## Procedure

For each video:

1. Build `haystack = (title + " " + description).lower()`.
2. If `keywords` is non-empty:
   - `match_any_keyword=true`: keep if `any(k.lower() in haystack)`
   - else: keep only if `all(k.lower() in haystack)`
   - record which keywords matched (for downstream Notion `Keywords` column)
3. If `exclude_shorts=true`:
   - Run `mmk youtube videotype <url>`
   - If stdout contains the token `Short` (case-insensitive), drop the video
4. Return the surviving list with an extra `matched_keywords` field per item.

## Output shape

```json
[
  {
    "video_id": "...",
    "title": "...",
    "url": "...",
    "channel": "...",
    "published": "...",
    "matched_keywords": ["Claude", "agent"]
  }
]
```

## Notes

- Skip the Shorts CLI call entirely if `exclude_shorts=false` to save quota.
- If `mmk youtube videotype` fails for a video, treat it as **not a Short**
  (keep the video) and log a warning so the pipeline keeps moving.
