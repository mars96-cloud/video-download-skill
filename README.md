# video-download-skill

这个 skill 用来把公开视频链接落到本地工作区，适合做：

- 素材收集
- 海外二创前的源视频留档
- 抖音分享页解析
- 通用公开视频页面下载

## 目录

- `SKILL.md`：给代理看的调用说明
- `scripts/download_video.py`：真正执行下载的脚本
- `references/sources-and-modes.md`：支持模式和限制说明

## 怎么用

### 1. 下载抖音分享链接

```powershell
python scripts/download_video.py `
  --url "https://v.douyin.com/xxxx/" `
  --output-dir "C:/your/project/intake" `
  --slug "2026-06-22_douyin_test"
```

如果你想优先尝试无水印播放地址：

```powershell
python scripts/download_video.py `
  --url "https://v.douyin.com/xxxx/" `
  --output-dir "C:/your/project/intake" `
  --slug "2026-06-22_douyin_test" `
  --prefer-play
```

### 2. 下载其他公开视频页面

前提：当前 Python 运行时已经安装 `yt-dlp`

```powershell
python scripts/download_video.py `
  --url "https://example.com/video-page" `
  --output-dir "C:/your/project/intake" `
  --slug "example-video"
```

## 输出结果

抖音模式一般会得到：

- `share_page.html`
- `metadata.json`
- `metadata.md`
- `source_playwm.mp4` 或 `source_play.mp4`

通用模式一般会得到：

- 下载下来的视频文件
- `yt_dlp_info.json`
- `metadata.md`

## 注意

1. 这个 skill 解决的是“下载和留档”，不是版权授权。
2. 抖音的 `playwm` 通常比 `play` 更稳定。
3. 能下载成功，不代表适合直接商用搬运。
4. 真正做海外二创时，后面还要接字幕、本地化、重剪、配音和包装流程。
