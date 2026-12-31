# VideoDownloader

A Windows video downloader for **Bilibili** (including purchased courses), **YouTube**, **Tencent Video**, **iQIYI**, **MGTV** and **Youku**.

Based on [Majjcom/BiliDownloader](https://github.com/Majjcom/BiliDownloader) (MIT License), rewritten and heavily extended by MGX.

- Source: <https://github.com/MGX2478/VideoDownloader>
- Downloads: <https://github.com/MGX2478/VideoDownloader/releases/latest> (`VideoDownloader-vX.Y.Z.zip`)
- **Auto update**: the app checks GitHub Releases on startup (at most once every 24 hours) and can also check manually from the About page. Confirmed updates are downloaded, applied, old files cleaned up, and the app restarted — your settings and downloaded videos are preserved.

> This tool is only for downloading content you have purchased or are entitled to access with your own account. It does not provide any ability to bypass paywalls, DRM, or membership authentication.

## Features

| Feature | Description |
| --- | --- |
| Bilibili videos | BV / AV / MD / EP ids or full links, multi-part selection, quality / codec / audio track / danmaku / audio-only |
| YouTube | Video / playlist / shorts / live links via yt-dlp; resolution picker (8K / 4K / 2K / 1080P...); proxy supported |
| CN premium platforms | Tencent Video / iQIYI / MGTV / Youku links; Youku has a you-get fallback channel; member content uses **your own** account cookies |
| Purchased courses | `cheese/play/ss*` / `cheese/play/ep*` links; a "My Courses" tab lists all purchased courses for batch download |
| Batch parsing | Favorites folders, collections / series, and uploader space links resolve to selectable episode lists |
| Multi-threaded download | 1–8 range-request threads per stream |
| Resume & retry | Checkpoint files track chunk progress; pause / resume / retry across network failures |
| Smart skip | Skips download when the finished file already exists; configurable naming template |
| Bilingual UI | Chinese / English switchable in Settings (takes effect after restart) |
| Secure login | Bilibili QR-code login; cookies stored locally encrypted with DPAPI + AES |
| Diagnostics | Unhandled exceptions are written to `data/error.log` and shown in a dialog |
| CLI | `--headless` JSON mode for scripts and agents; `--proxy` for YouTube |

## Download & install

Grab the latest `VideoDownloader-vX.Y.Z.zip` from the [Releases](https://github.com/MGX2478/VideoDownloader/releases/latest) page, unzip, and run `VideoDownloader.exe`. No installation or Python setup required (Windows 10 / 11, 64-bit). If Windows SmartScreen shows a warning, click "More info" → "Run anyway" (normal for unsigned apps).

`VideoDownloader.exe` must stay in the same folder as `_internal/`.

## Usage notes

- **Bilibili**: scan the QR code in Settings to unlock premium quality and purchased-course downloads.
- **YouTube**: set your local proxy (e.g. `http://127.0.0.1:7890`) in Settings → YouTube; mainland networks cannot reach YouTube directly.
- **Tencent Video / MGTV / Youku member content**: log in to the platform's member account in your browser first, then choose "Read from browser" (Firefox recommended) or provide a `cookies.txt` in Settings. DRM-protected streams cannot be downloaded.
- **iQIYI**: the site interface changed recently, so its parsing channel (including iq.com) is temporarily unavailable; Tencent Video / MGTV / Youku are not affected.
- **Language**: Settings → Language → 简体中文 / English (restart to apply).

## Build from source

```bat
git clone https://github.com/MGX2478/VideoDownloader.git
cd VideoDownloader
build.bat
```

`build.bat` uses the bundled portable Python 3.10 runtime (`_runtime/`) and PyInstaller to produce `dist\VideoDownloader\VideoDownloader.exe`. You can also run from source directly: `_runtime\py310\python.exe src\main.py`, or open the project in Visual Studio 2022 for editing and debugging.

```
VideoDownloader/
├── src/            # application code (core/, ui/, vendor/)
├── tools/          # asset generation scripts
├── tests/          # offline unit tests
├── ffmpeg/         # bundled ffmpeg for merging
├── icon/           # app icon
├── build.bat       # one-click packaging script
└── LICENSE         # MIT (Majjcom + MGX)
```

## CLI examples

```bat
:: Inspect a Bilibili course
VideoDownloader.exe --headless --mode download --url "https://www.bilibili.com/cheese/play/ss61" --info --list-episodes --list-formats

:: Download episode 1 of a video at 360P
VideoDownloader.exe --headless --mode download --url "BV1GJ411x7h7" --episodes 1 --quality 16 --download --path D:/Downloads

:: YouTube via proxy
VideoDownloader.exe --headless --mode download --url "https://www.youtube.com/watch?v=xxxx" --info --proxy http://127.0.0.1:7890
```

## License

MIT. See [LICENSE](LICENSE). Original work Copyright © 2021-2026 Majjcom; modifications Copyright © 2026 MGX.

## Acknowledgements

- [Majjcom/BiliDownloader](https://github.com/Majjcom/BiliDownloader) — the upstream project this app is built upon
- [yt-dlp](https://github.com/yt-dlp/yt-dlp), [you-get](https://github.com/soimort/you-get) — YouTube and CN platform extraction
