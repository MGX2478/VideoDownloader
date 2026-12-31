# VideoDownloader — Changelog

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

## History (pre-rebrand internal versions, Chinese notes)

<details>
<summary>v3.2.0 — 自动更新系统</summary>

- 启动静默检查 GitHub Release（24 小时一次）+「关于」页手动检查
- 更新流程：确认 → 下载（带进度）→ 替换 → 清理旧版（保留 data 与 Download）→ 自动重启
</details>

<details>
<summary>v3.1.0 — 国内长视频平台</summary>

- 腾讯视频 / 爱奇艺 / 芒果TV / 优酷链接识别与下载；会员内容使用自己的会员账号 Cookie
- 优酷 yt-dlp 风控时自动切换 you-get 兜底（HLS 由 ffmpeg 合并 MP4）
</details>

<details>
<summary>v3.0.0 — 更名与 YouTube</summary>

- YouTube 下载（watch/youtu.be/shorts/live/playlist），分辨率选择，代理设置
- 异常诊断：data/error.log
</details>

<details>
<summary>v2.0.0 — 首个定制版</summary>

- 已购课程识别与下载（cheese ss/ep、「我的课程」批量）
- 多线程分片 + 断点续传 + 智能跳过 + 命名模板
- 收藏夹 / 合集 / UP 主批量解析；JSON CLI
- 经典顶部标签页界面、浅/深主题
</details>

## Acknowledgements

- Upstream: [Majjcom/BiliDownloader](https://github.com/Majjcom/BiliDownloader) (MIT License)
- API references: bilibili-API-collect community docs
