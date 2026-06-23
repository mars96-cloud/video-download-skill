---
name: video-download-skill
description: "Use when collecting public-source videos into a local workspace for research, editing, localization, or secondary-creation workflows. Trigger this skill when Claude needs to resolve short-share links, especially Douyin share URLs, download public video files and save source metadata, create a per-video intake folder with raw page data and notes, or fall back to yt-dlp for non-Douyin public video pages."
---

# Video Download Skill

## Overview

Download public videos into a predictable local folder structure, save the share page and metadata, and keep the source trail intact for later editing and review.

Prefer the bundled downloader script over ad hoc shell snippets. It handles Douyin share pages directly and uses `yt-dlp` as a generic fallback when available.

## Quick Start

### Douyin share link

```powershell
python scripts/download_video.py `
  --url "https://v.douyin.com/xxxx/" `
  --output-dir "C:/path/to/intake" `
  --slug "2026-06-22_douyin_test"
```

### Generic public page with yt-dlp available

```powershell
python scripts/download_video.py `
  --url "https://example.com/video-page" `
  --output-dir "C:/path/to/intake" `
  --slug "example-video"
```

## Workflow

1. Create one folder per source video under the chosen output directory.
2. Resolve the input URL.
3. If the URL is a Douyin short/share URL, fetch the share page and save it as `share_page.html`.
4. Extract metadata and playback URLs from the share page JSON.
5. Download the best available source the script can reach:
   - try `play` first when `--prefer-play` is set
   - always fall back to `playwm`
6. Save `metadata.json` and `metadata.md`.
7. For non-Douyin URLs, call `yt-dlp` and capture its JSON plus downloaded media.

## Output Contract

Each successful download folder should contain the source trail, not just the video file.

- Douyin:
  - `share_page.html`
  - `metadata.json`
  - `metadata.md`
  - `source_play.mp4` or `source_playwm.mp4`
- Generic yt-dlp fallback:
  - downloaded media
  - `yt_dlp_info.json`
  - `metadata.md`

## Operating Rules

- Keep the original source URL in `metadata.md`.
- Preserve the raw share page when available.
- Treat public download success as intake only, not proof of reuse rights.
- Use this skill to collect and document sources; handle rights and secondary-creation policy separately.
- For Douyin, expect no-watermark access to be less reliable than `playwm`.

## Troubleshooting

- If a Douyin short link works in a browser but not in a downloader, resolve the short link first and fetch the share page with a mobile user agent.
- If `yt-dlp` is unavailable, install it into the active Python runtime before retrying generic sources.
- If `play` fails on Douyin, retry with `playwm` instead of blocking the whole intake.
- If the saved folder has only HTML and metadata, the intake partially succeeded; inspect the extracted URLs before retrying.

## Resources

- `scripts/download_video.py`: bundled intake script for Douyin and generic public video pages.
- `references/sources-and-modes.md`: supported modes, output structure, and current limitations.
