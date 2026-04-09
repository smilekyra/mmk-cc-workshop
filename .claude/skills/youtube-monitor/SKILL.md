---
name: youtube-monitor
description: Orchestrator for the AI/Claude YouTube monitoring pipeline. Fetches the latest videos from configured channels, filters by keywords and excludes Shorts, summarises survivors via mmk transcripts, and posts the result to Slack and a Notion database. Designed to be the target of `/loop 1h /youtube-monitor`.
allowed-tools: Bash(mmk *), Bash(python3 *), Read, Write
---

# youtube-monitor

Top-level orchestrator that runs the full pipeline once per invocation. Use
`/youtube-monitor` for a manual run, or `/loop 1h /youtube-monitor` to repeat
hourly for the duration of the current Claude Code session.

## Files this skill touches

- `.claude/skills/youtube-monitor/config.json` — read-only (channels, keywords, filters)
- `.claude/state/runtime.json` — read/write (`notion_db_id`, `slack_channel_id`)
- `.claude/state/seen_videos.json` — read/write (array of processed `video_id`s)

If `.claude/state/runtime.json` or `.claude/state/seen_videos.json` does not
exist, create them with an empty default (`{}` and `{"seen": []}` respectively).

## Step-by-step procedure

### 1. Load config and state

Ensure `.claude/state/` exists (`mkdir -p .claude/state`). Then read
`config.json`, `state/runtime.json`, `state/seen_videos.json`. Treat any
missing file as empty defaults rather than erroring out.

### 2. Bootstrap (first run only)

If `runtime.json.slack_channel_id` is missing:

1. Call the Slack MCP `slack_search_channels` tool with a broad query
   (e.g. "ai", "claude", "youtube") to surface candidate channels.
2. Use `AskUserQuestion` to present up to 4 candidates plus an "Other" option.
3. Save the chosen channel ID into `runtime.json` and continue.

If `runtime.json.notion_db_id` is missing:

1. Use the Notion MCP `notion-search` (or equivalent) to find a parent page
   the user can write to. If multiple, ask via `AskUserQuestion`.
2. Call `notion-create-database` (a.k.a. `mcp__...notion-create-database`)
   under that parent with the schema:
   - `Title` — title
   - `Channel` — rich_text
   - `Published` — date
   - `URL` — url
   - `Keywords` — multi_select
   - `Summary` — rich_text
   - `VideoId` — rich_text
3. Store the new database ID in `runtime.json`.

If `seen_videos.json.seen` is empty AND this is the first bootstrap, ask the
user via `AskUserQuestion`:

- **Seed only** (recommended): mark every currently visible video as already
  seen so the next cycle only processes truly new uploads.
- **Process backlog**: run the full pipeline against the current RSS results.

### 3. Fetch latest videos

Run:

```bash
python3 .claude/skills/youtube-fetch-channels/scripts/fetch_rss.py
```

Parse the JSON output. Drop any video whose `video_id` is already in
`seen_videos.json.seen`.

### 4. Apply filters (see `youtube-filter` skill)

1. Keyword filter first (free): for each surviving video, lowercase
   `title + " " + description` and require any/all keywords per
   `filters.match_any_keyword`. Record `matched_keywords` per video.
2. If `filters.exclude_shorts`, run `mmk youtube videotype <url>` for each
   remaining video and drop the ones reported as `Short`. If the CLI errors,
   keep the video (better a false positive than a missed video).

If nothing survives, log "No new matching videos." and **still update**
`seen_videos.json` with every fetched id (so they don't reappear) before
exiting.

### 5. Summarise (see `youtube-summarize` skill)

For each survivor, run:

```bash
mmk youtube transcript <url> --format text
```

Produce the Korean summary in the exact format from `youtube-summarize`
(5-line TL;DR + 3 key insights). If the transcript is unavailable, mark the
video as `summary_failed: true` and continue without breaking the loop.

### 6. Notify Slack

For each successful summary, send one message to the configured channel via
`slack_send_message` with this body template:

```
*[<channel_name>] <video_title>*
<video_url>
매칭 키워드: <matched_keywords joined by ", ">
게시일: <published>

<summary>
```

### 7. Save to Notion

For each successful summary, call `notion-create-pages` against the
`runtime.json.notion_db_id` with these properties:

- `Title` ← video title
- `Channel` ← channel name
- `Published` ← ISO date from RSS
- `URL` ← video URL
- `Keywords` ← matched_keywords (multi_select)
- `Summary` ← Korean summary text
- `VideoId` ← video_id

### 8. Persist state

Append every processed `video_id` (success **or** summary_failed) to
`seen_videos.json.seen` and write the file back. This is critical: without it
the same videos will be re-processed on the next loop tick.

Also write a `last_run` timestamp into `runtime.json` for debugging.

### 9. Final report

Print a one-line summary to the console, e.g.:

```
[youtube-monitor] fetched=42 new=7 kept_after_filter=3 summarised=3 slack=3 notion=3 errors=0
```

## Failure handling

- Any single video failing in step 5/6/7 must NOT abort the run. Log the
  error, increment an `errors` counter, and move on.
- Slack/Notion MCP errors should retry once with a 2s backoff before giving
  up on that video.
- If the bootstrap step fails (no Slack channel chosen, Notion DB creation
  refused), exit cleanly without touching `seen_videos.json` so the user can
  retry.

## Manual testing

```bash
# 1. Dry-run the fetcher
python3 .claude/skills/youtube-fetch-channels/scripts/fetch_rss.py | head -50

# 2. Try the orchestrator manually
/youtube-monitor

# 3. Once happy, schedule it
/loop 1h /youtube-monitor
```
