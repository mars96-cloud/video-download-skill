#!/usr/bin/env python3
"""Download public-source videos into a local intake folder."""

from __future__ import annotations

import argparse
import json
import time
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
    "Mobile/15E148 Safari/604.1"
)


def configure_stdout() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download a public-source video into a local intake folder."
    )
    parser.add_argument("--url", required=True, help="Public share or video page URL.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Parent directory used to store the intake folder.",
    )
    parser.add_argument(
        "--slug",
        help="Folder name for the intake. Defaults to a sanitized URL-based name.",
    )
    parser.add_argument(
        "--prefer-play",
        action="store_true",
        help="For Douyin, try the non-wm play URL before playwm.",
    )
    parser.add_argument(
        "--python-exe",
        default=sys.executable,
        help="Python executable used to invoke yt-dlp when needed.",
    )
    return parser


def sanitize_slug(raw: str) -> str:
    text = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-")
    return text[:80] or "video-intake"


def default_slug_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    parts = [parsed.netloc, parsed.path.strip("/")]
    return sanitize_slug("-".join(part for part in parts if part))


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def save_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def save_binary(path: Path, data: bytes) -> None:
    path.write_bytes(data)


def open_url(url: str, *, referer: str | None = None, timeout: int = 30) -> Any:
    headers = {"User-Agent": MOBILE_UA}
    if referer:
        headers["Referer"] = referer
    request = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(request, timeout=timeout)


def resolve_url(url: str) -> str:
    last_error = None
    for _ in range(3):
        try:
            with open_url(url) as response:
                return response.geturl()
        except Exception as exc:
            last_error = exc
            time.sleep(1)
    raise last_error  # type: ignore[misc]


def fetch_text(url: str, *, referer: str | None = None) -> str:
    with open_url(url, referer=referer) as response:
        return response.read().decode("utf-8", errors="ignore")


def fetch_binary(url: str, *, referer: str | None = None) -> tuple[bytes, str]:
    with open_url(url, referer=referer) as response:
        return response.read(), response.geturl()


def extract_router_data(html: str) -> dict[str, Any]:
    match = re.search(r"window\._ROUTER_DATA = (\{.*\})</script>", html)
    if not match:
        raise ValueError("Could not find window._ROUTER_DATA in the share page.")
    return json.loads(match.group(1))


def is_douyin_url(url: str) -> bool:
    host = urllib.parse.urlparse(url).netloc.lower()
    return "douyin.com" in host or "iesdouyin.com" in host


def unwrap_douyin_page_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if "iesdouyin.com" in parsed.netloc.lower() and "/share/video/" in parsed.path:
        return url
    resolved = resolve_url(url)
    if "iesdouyin.com/share/video/" in resolved:
        return resolved
    return url


def normalize_douyin_page_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    kept = {}
    for key in ("from_ssr", "region", "app"):
        if key in query:
            kept[key] = query[key][-1]
    if "from_ssr" not in kept:
        kept["from_ssr"] = "1"
    if "region" not in kept:
        kept["region"] = "CN"
    if "app" not in kept:
        kept["app"] = "aweme"
    return urllib.parse.urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            "",
            urllib.parse.urlencode(kept),
            "",
        )
    )


def extract_douyin_item(router_data: dict[str, Any]) -> dict[str, Any]:
    page = router_data["loaderData"]["video_(id)/page"]
    return page["videoInfoRes"]["item_list"][0]


def try_download(url: str, output_path: Path, *, referer: str | None = None) -> tuple[bool, str | None]:
    try:
        payload, final_url = fetch_binary(url, referer=referer)
    except Exception:
        return False, None
    save_binary(output_path, payload)
    return True, final_url


def write_metadata_md(path: Path, lines: list[str]) -> None:
    save_text(path, "\n".join(lines).rstrip() + "\n")


def handle_douyin(url: str, output_dir: Path, slug: str, prefer_play: bool) -> int:
    intake_dir = output_dir / slug
    intake_dir.mkdir(parents=True, exist_ok=True)

    page_url = normalize_douyin_page_url(unwrap_douyin_page_url(url))
    html = fetch_text(page_url, referer="https://www.douyin.com/")
    save_text(intake_dir / "share_page.html", html)

    router_data = extract_router_data(html)
    item = extract_douyin_item(router_data)
    write_json(intake_dir / "metadata.json", item)

    playwm = item["video"]["play_addr"]["url_list"][0]
    play = playwm.replace("/playwm/", "/play/")
    download_attempts = []
    if prefer_play:
        download_attempts.extend(
            [
                ("source_play.mp4", play),
                ("source_playwm.mp4", playwm),
            ]
        )
    else:
        download_attempts.extend(
            [
                ("source_playwm.mp4", playwm),
                ("source_play.mp4", play),
            ]
        )

    download_result = None
    for filename, candidate in download_attempts:
        ok, final_url = try_download(
            candidate,
            intake_dir / filename,
            referer="https://www.douyin.com/",
        )
        if ok:
            download_result = {
                "filename": filename,
                "requested_url": candidate,
                "final_url": final_url,
            }
            break

    meta_lines = [
        "# Video Intake Metadata",
        "",
        "- source_platform: Douyin",
        f"- source_url: {url}",
        f"- share_page_url: {page_url}",
        f"- author: {item.get('author', {}).get('nickname', '')}",
        f"- aweme_id: {item.get('aweme_id', '')}",
        f"- title: {item.get('desc', '')}",
        f"- duration_ms: {item.get('video', {}).get('duration', '')}",
        f"- resolution: {item.get('video', {}).get('width', '')}x{item.get('video', {}).get('height', '')}",
    ]
    if download_result:
        meta_lines.extend(
            [
                f"- downloaded_file: {download_result['filename']}",
                f"- final_media_url: {download_result['final_url'] or ''}",
            ]
        )
    else:
        meta_lines.append("- downloaded_file: ")
    write_metadata_md(intake_dir / "metadata.md", meta_lines)

    print(
        json.dumps(
            {
                "mode": "douyin",
                "intake_dir": str(intake_dir),
                "download_result": download_result,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if download_result else 2


def yt_dlp_available(python_exe: str) -> bool:
    command = [
        python_exe,
        "-c",
        "import importlib.util; raise SystemExit(0 if importlib.util.find_spec('yt_dlp') else 1)",
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    return result.returncode == 0


def handle_generic(url: str, output_dir: Path, slug: str, python_exe: str) -> int:
    if not yt_dlp_available(python_exe):
        raise SystemExit("yt_dlp is not available in the selected Python runtime.")

    intake_dir = output_dir / slug
    intake_dir.mkdir(parents=True, exist_ok=True)
    info_path = intake_dir / "yt_dlp_info.json"
    output_template = str(intake_dir / "%(title).120s [%(id)s].%(ext)s")

    command = [
        python_exe,
        "-m",
        "yt_dlp",
        "--dump-single-json",
        "--output",
        output_template,
        "--write-info-json",
        "--no-progress",
        url,
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or "yt-dlp download failed.")

    info = json.loads(result.stdout)
    write_json(info_path, info)
    title = info.get("title", "")
    uploader = info.get("uploader", "") or info.get("channel", "")
    meta_lines = [
        "# Video Intake Metadata",
        "",
        "- source_platform: generic",
        f"- source_url: {url}",
        f"- title: {title}",
        f"- uploader: {uploader}",
        f"- extractor: {info.get('extractor_key', '')}",
        f"- id: {info.get('id', '')}",
        f"- duration: {info.get('duration', '')}",
    ]
    write_metadata_md(intake_dir / "metadata.md", meta_lines)
    print(
        json.dumps(
            {"mode": "generic", "intake_dir": str(intake_dir), "title": title},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main() -> int:
    configure_stdout()
    args = build_parser().parse_args()
    slug = sanitize_slug(args.slug or default_slug_from_url(args.url))
    if is_douyin_url(args.url):
        return handle_douyin(args.url, args.output_dir, slug, args.prefer_play)
    return handle_generic(args.url, args.output_dir, slug, args.python_exe)


if __name__ == "__main__":
    raise SystemExit(main())
