---
name: youtube-summarize
description: Extract the transcript of a single YouTube video with `mmk youtube transcript` and produce a Korean summary (5-line TL;DR + 3 key insights). Pass a video URL as $ARGUMENTS or as part of the orchestrator pipeline.
allowed-tools: Bash(mmk youtube transcript *)
---

# youtube-summarize

Single-video summariser. Takes one YouTube URL, fetches its transcript, and
produces a Korean-language summary suitable for Slack notifications and Notion
storage.

## How to run

```bash
mmk youtube transcript <url> --format text
```

Then read the stdout transcript and produce the summary directly (no extra
LLM call needed — Claude already drives this skill).

## Input

- `$ARGUMENTS`: one YouTube watch URL (e.g.
  `https://www.youtube.com/watch?v=abc123`).

## Output format

Always emit Korean output in this exact structure so the orchestrator can
forward it verbatim to Slack/Notion:

```
## TL;DR
- (한 줄)
- (한 줄)
- (한 줄)
- (한 줄)
- (한 줄)

## 핵심 인사이트
1. (인사이트 한 줄)
2. (인사이트 한 줄)
3. (인사이트 한 줄)
```

Rules:

- TL;DR is exactly 5 bullets, each one sentence.
- 핵심 인사이트 is exactly 3 numbered items, each one sentence with a concrete
  takeaway (not generic praise).
- Never invent facts that are not in the transcript. If the transcript is
  missing or empty, return:
  ```
  (자막을 가져올 수 없습니다.)
  ```
  and stop.

## Notes

- The `--format text` flag returns plain text without timestamps, which is
  what we want for summarisation.
- Long transcripts are fine — focus the summary on the main thesis, not
  filler/intros.
- If `mmk youtube transcript` errors out (e.g. no captions available), report
  the error verbatim so the orchestrator can skip the video gracefully.
