# VideoDownloader — Changelog

## 1.1.0 (2026-12-31)

### Added
- **Stop all / Clear unfinished** buttons on the Downloads tab: stop every queued and in-progress task with one click, then clear them (partial temp files removed automatically). "Clear finished" remains for completed entries.
- Standard quality ladder is always offered when available: **360P / 480P / 720P / 1080P / 2K / 4K / 8K** (merged with platform-provided options for Bilibili, YouTube and CN platforms).
- Bilingual (Chinese + English) user guide included in the distribution zip.

### Fixed
- **Download directory now works reliably**: videos always go to the directory configured in Settings. The per-download "save location" override on the Input tab was removed (it could silently point tasks at a stale path), and queued tasks pick up directory changes made in Settings before they start.

### Changed
- Removed the file naming template setting; output filenames use a fixed, clear pattern, and no subfolders are created automatically — users organize files themselves.
- Settings version bumped; existing users receive this update automatically via the built-in updater.

## 1.0.0 (2026-12-31) — Official v1.0 release

The first release of the rebranded **VideoDownloader**. Version numbering restarts at 1.0; older internal builds (v2.x / v3.x) automatically receive this update through the built-in updater.

### Added
- **Bilingual UI**: language switcher (简体中文 / English) in Settings; applied after restart. The GitHub repository and docs are now fully in English.
- **New app icon**: modern rounded-square, indigo→teal gradient with a white download glyph — intentionally distinct from the upstream BiliDownloader icon.
- **Rebrand**: window title now shows `VideoDownloader v1.0`; the "MGX Edition" label was removed from the UI while the MIT attribution to Majjcom is preserved on the About page and in LICENSE.

### Inherited features (from previous internal releases)
- Bilibili videos, purchased courses (with a dedicated "My Courses" batch tab), favorites / collections / uploader batch parsing
- YouTube videos / playlists with resolution picker (yt-dlp, proxy support)
- Tencent Video / MGTV / Youku downloads (you-get fallback for Youku; member content authenticated with the user's own cookies)
- Multi-threaded chunked downloads with checkpoint resume, smart skip, naming templates
- QR-code login with DPAPI+AES encrypted cookie storage
- Auto-update system backed by GitHub Releases (download → replace → clean old files → restart, preserving `data/` and `Download/`)
- Headless JSON CLI

## History (pre-rebrand internal versions)

<details>
<summary>v3.2.0 — Auto-update system</summary>

- Silent GitHub Release check on startup (once per 24h) plus a manual "Check for updates" button on the About page
- Update flow: confirm → download (with progress) → replace → clean up old files (keeping `data/` and `Download/`) → automatic restart
</details>

<details>
<summary>v3.1.0 — CN premium platforms</summary>

- Tencent Video / iQIYI / MGTV / Youku link recognition and downloads; member content authenticated with the user's own cookies
- Automatic you-get fallback for Youku when yt-dlp is rate-limited (HLS merged to MP4 via ffmpeg)
</details>

<details>
<summary>v3.0.0 — Rebrand and YouTube</summary>

- YouTube downloads (watch / youtu.be / shorts / live / playlist) with resolution picker and proxy settings
- Diagnostics: unhandled exceptions written to data/error.log
</details>

<details>
<summary>v2.0.0 — First customized build</summary>

- Purchased-course recognition and downloads (cheese ss/ep, "My Courses" batch tab)
- Multi-threaded chunked downloads + checkpoint resume + smart skip + naming templates
- Favorites / collections / uploader batch parsing; JSON CLI
- Classic top-tab UI, light/dark themes
</details>

## Acknowledgements

- Upstream: [Majjcom/BiliDownloader](https://github.com/Majjcom/BiliDownloader) (MIT License)
- API references: bilibili-API-collect community docs
