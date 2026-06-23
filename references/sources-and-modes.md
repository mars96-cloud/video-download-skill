# Sources And Modes

## Supported Modes

### 1. Douyin share-page mode

Use this when the source is:

- `https://v.douyin.com/...`
- `https://www.iesdouyin.com/share/video/...`
- other public Douyin share URLs that resolve into the share page

What the script does:

1. resolves short links
2. fetches the share page with a mobile user agent
3. saves `share_page.html`
4. extracts the embedded `window._ROUTER_DATA`
5. saves `metadata.json`
6. downloads either `play` or `playwm`

What to expect:

- `playwm` is usually the more reliable path
- `play` may fail due to redirect or host resolution issues
- raw HTML plus metadata is still useful even if media download fails

### 2. Generic yt-dlp mode

Use this when the source is a public video page outside Douyin and the runtime has `yt_dlp`.

What the script does:

1. creates the intake folder
2. invokes `python -m yt_dlp`
3. downloads the media
4. saves `yt_dlp_info.json`
5. writes a simple `metadata.md`

## Output Layout

Example:

```text
intake-root/
  2026-06-22_douyin_test/
    share_page.html
    metadata.json
    metadata.md
    source_playwm.mp4
```

or:

```text
intake-root/
  example-video/
    Some Title [abc123].mp4
    yt_dlp_info.json
    metadata.md
```

## Limitations

- This skill is for public-source intake, not license verification.
- No-watermark variants may be unstable or unavailable.
- Some sites block data-center IPs or scripted downloads intermittently.
- A successful intake should be treated as source capture, not automatic approval for redistribution.
