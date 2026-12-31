"""Bilingual UI strings (Chinese default, optional English).

Source code keeps Chinese literals; tr() returns the English mapping when the
user switches language to "en" in Settings. Language applies after restart.
"""
import config

_EN = {
    # ---- tabs / main window ----
    "输入": "Input", "我的课程": "My Courses", "下载": "Downloads",
    "设置": "Settings", "关于": "About",
    "快捷下载": "Quick Download",
    "等待输入": "Waiting for input",
    "识别：{}": "Recognized: {}",
    "未登录": "Not logged in",
    "扫码登录": "Scan QR to log in",
    "重新登录": "Re-login",
    "正在验证…": "Verifying…",
    "登录状态异常": "Login state error",
    "登录已失效，请重新扫码": "Login expired, please scan again",
    "已登录：{}\n{}": "Logged in: {}\n{}",
    "大会员": "Premium member",
    "普通账号": "Standard account",
    "B 站 · YouTube · 腾讯视频 · 爱奇艺 · 芒果TV · 优酷 · v{}":
        "Bilibili · YouTube · Tencent Video · iQIYI · MGTV · Youku · v{}",
    "最近完成：{}": "Latest done: {}",

    # ---- quick download page ----
    "支持 B 站 BV / AV / MD / EP、课程 ss/ep、收藏夹、合集、UP 主空间，"
    "以及 YouTube / 腾讯视频 / 爱奇艺 / 芒果TV / 优酷 链接":
        "Supports Bilibili BV/AV/MD/EP, course ss/ep, favorites, collections, uploader space, "
        "plus YouTube / Tencent Video / iQIYI / MGTV / Youku links",
    "粘贴 B 站 / YouTube / 腾讯视频 / 爱奇艺 / 芒果TV / 优酷 链接，或输入 BV / AV / MD / EP / ss / ep 号…":
        "Paste a Bilibili / YouTube / Tencent Video / iQIYI / MGTV / Youku link, or type BV / AV / MD / EP / ss / ep id…",
    "解析": "Parse", "粘贴": "Paste",
    "选择分集 / 课时": "Select episodes",
    "全选": "All", "反选": "Invert", "清空": "Clear",
    "快速选集，例如：1-3, 5, 8-10（留空点击按钮则反选全部）":
        "Quick select, e.g. 1-3, 5, 8-10 (leave empty and click to invert all)",
    "应用选集": "Apply",
    "序号": "#", "标题": "Title", "时长 / 状态": "Duration / Status",
    "画质": "Quality", "编码": "Codec", "特殊音频": "Special audio", "AI 原声": "AI dubbing",
    "默认": "Default",
    "保存位置": "Save location", "浏览…": "Browse…",
    "视频将直接保存到所选下载目录；如需子文件夹，可在浏览对话框中自行进入或新建。":
        "Videos are saved directly into the chosen download directory; create or enter "
        "subfolders yourself in the browse dialog if needed.",
    "下载弹幕 (ASS)": "Download danmaku (ASS)",
    "仅下载音频": "Audio only",
    "加入下载队列": "Add to queue",
    "无法识别链接或 ID，请检查输入": "Unrecognized link or id, please check the input",
    "正在解析…": "Parsing…",
    "解析失败：{}": "Parse failed: {}",
    "已识别「我的已购课程」，正在切换到课程列表…":
        "Recognized \"my purchased courses\", switching to the course list…",
    "未找到可下载的分集": "No downloadable episodes found",
    "UP 主 / 讲师：{}": "Uploader: {}",
    "已选定画质 qn{}": "Selected quality qn{}",
    "所选画质不可用，已自动降至可用最高档 qn{}（请求：{}）":
        "Requested quality unavailable; fell back to best available qn{} (requested: {})",
    "画质 {}": "Quality {}",
    "{} 个分集": "{} episodes",
    "已购买": "Purchased", "未购买（仅试看）": "Not purchased (preview only)",
    "查看详情 / 下载": "Details / Download",
    "课程详情 · {}": "Course details · {}",
    "正在加载课程信息…": "Loading course info…",
    "课程信息加载失败：{}": "Failed to load course info: {}",
    "讲师：{}": "Instructor: {}",
    "共 {} 个课时": "{} lessons in total",
    "选择课时": "Select lessons",
    "确认下载": "Confirm download",
    "确认以下设置加入下载队列？\n\n{}":
        "Confirm adding to the download queue with these settings?\n\n{}",
    "标题：{}": "Title: {}",
    "分集数：{}": "Episodes: {}",
    "画质：{}": "Quality: {}",
    "仅下载音频：是": "Audio only: Yes",
    "下载弹幕 (ASS)：是": "Download danmaku (ASS): Yes",
    "保存到：{}": "Save to: {}",
    "请至少勾选一个课时": "Please tick at least one lesson",
    "无封面": "No cover",
    "正在获取可用分辨率…": "Fetching available resolutions…",
    "正在获取分辨率（会员内容需已配置 Cookie）…":
        "Fetching resolutions (member content requires configured cookies)…",
    "未获取到分辨率列表，将默认下载最高可用画质":
        "No resolution list received; will download best available quality",
    "最高可用": "Best available",
    "1080P 高码率": "1080P High bitrate", "1080P 高清": "1080P High quality",
    "8K 超清": "8K Ultra", "杜比视界": "Dolby Vision", "HDR 真彩": "HDR",
    "4K 超清": "4K Ultra", "1080P 60帧": "1080P 60fps", "720P 60帧": "720P 60fps",
    "720P 高清": "720P HD", "480P 清晰": "480P", "360P 流畅": "360P",
    "2K 超清": "2K Ultra",
    "画质（仅排队/暂停中可改）": "Quality (editable while queued / paused)",
    "本次批量下载的画质": "Quality for this batch download",
    "获取 YouTube 分辨率失败：{}\n仍可使用「最高可用」直接加入下载队列":
        "Failed to fetch resolutions: {}\nYou can still add to queue with \"Best available\"",
    "Dolby 杜比音效": "Dolby Audio",
    "选集格式错误": "Invalid selection",
    "请输入如 1-3,5,8-10 的序号，且不超过总集数":
        "Enter indices like 1-3,5,8-10, not exceeding total episodes",
    "选择保存位置": "Choose save location",
    "保存为：{}\\{}.mp4": "Save as: {}\\{}.mp4",
    "提示": "Info",
    "请至少勾选一个分集": "Please tick at least one episode",
    "未设置下载目录": "Download directory not set",
    "请先到「设置」页选择下载目录并保存":
        "Please choose a download directory on the Settings tab and save first",
    "已加入队列": "Added to queue",
    "已添加 {} 个下载任务，可在「下载队列」查看进度":
        "{} download tasks added; check progress in the \"Downloads\" tab",
    "读取剪贴板失败：{}": "Failed to read clipboard: {}",

    # ---- settings page ----
    "保存设置": "Save settings",
    "账号与权益": "Account & privileges",
    "退出登录": "Log out",
    "刷新状态": "Refresh status",
    "登录后才可下载大会员清晰度与已购课程；Cookie 使用本机 DPAPI + AES 加密存储":
        "Log in to download premium quality and purchased courses; cookies are encrypted "
        "locally with DPAPI + AES",
    "下载目录": "Download directory",
    "打开目录": "Open folder",
    "下载与多线程": "Download & threads",
    "同时下载任务数": "Concurrent tasks",
    "个任务并行": "tasks in parallel",
    "单流分片线程数": "Threads per stream",
    "每路下载的分片数": "chunk connections per stream",
    "智能跳过：目标文件已存在时不再重复下载":
        "Smart skip: do not re-download when the target file already exists",
    "课程 FLV 分段自动转换为 MP4": "Auto-convert course FLV segments to MP4",
    "解除文件名长度限制（不推荐，可能导致系统路径错误）":
        "Remove filename length limit (not recommended; may cause path errors)",
    "画质与内容": "Quality & content",
    "编码偏好": "Codec preference",
    "AVC / H.264（兼容性最好）": "AVC / H.264 (best compatibility)",
    "HEVC / H.265（体积更小）": "HEVC / H.265 (smaller size)",
    "AV1（最新编码，体积最小）": "AV1 (newest codec, smallest size)",
    "启用 8K / HDR / 杜比视界解析（需大会员）":
        "Enable 8K / HDR / Dolby Vision parsing (premium required)",
    "拉取 Hi-Res / Dolby 音频": "Fetch Hi-Res / Dolby audio",
    "默认下载弹幕（转换为 ASS 字幕）": "Download danmaku by default (converted to ASS subtitles)",
    "默认仅下载音频": "Audio only by default",
    "合并后保留单独的音频文件": "Keep separate audio file after merging",
    "自动读取剪贴板中的 B 站链接": "Auto-read Bilibili links from clipboard",
    "加入队列后显示提示": "Show a tip after adding to queue",
    "代理地址": "Proxy address",
    "例如 http://127.0.0.1:7890 ；留空表示直连（国内网络直连无法访问 YouTube）":
        "e.g. http://127.0.0.1:7890; leave empty for direct connection "
        "(YouTube is unreachable from mainland networks without a proxy)",
    "YouTube 下载基于 yt-dlp：粘贴视频 / 播放列表链接即可解析分辨率并下载，支持 8K/4K/1080P 等画质选择":
        "YouTube downloads are powered by yt-dlp: paste a video/playlist link to resolve and download, "
        "with 8K/4K/1080P quality options",
    "会员账号 Cookie（腾讯视频 / 爱奇艺 / 芒果TV / 优酷）":
        "Member account cookies (Tencent Video / iQIYI / MGTV / Youku)",
    "从浏览器读取": "Read from browser",
    "不使用": "Disabled",
    "Cookie 文件": "Cookie file",
    "Netscape 格式 cookies.txt 的路径（与浏览器读取二选一，文件优先）":
        "Path to a Netscape-format cookies.txt (alternative to browser reading; file takes priority)",
    "用法：先在浏览器登录对应平台的会员账号，然后选择该浏览器（推荐 Firefox，Edge/Chrome 可能因新版加密读取失败，"
    "此时请用浏览器扩展导出 cookies.txt），或在「输入」页粘贴视频链接解析下载。"
    "仅可下载自己会员账号有权观看的内容，不提供任何绕过付费鉴权的能力。":
        "Usage: log in to the platform's member account in your browser first, then select that browser "
        "(Firefox recommended; Edge/Chrome may fail due to new encryption — in that case export "
        "cookies.txt with a browser extension), or paste a video link in the Input tab. "
        "Only content your own member account is entitled to watch can be downloaded; "
        "no ability to bypass paywalls is provided.",
    "界面主题": "Theme",
    "浅色 / Light": "Light / 浅色", "深色 / Dark": "Dark / 深色",
    "语言": "Language",
    "语言设置已保存，重启程序后生效。\nLanguage setting saved. It takes effect after restarting the app.":
        "Language setting saved. It takes effect after restarting the app.\n语言设置已保存，重启程序后生效。",
    "设置已保存": "Settings saved",
    "选择下载目录": "Choose download directory",
    "选择 cookies.txt（Netscape 格式）": "Choose cookies.txt (Netscape format)",
    "Cookie 文件 (*.txt);;所有文件 (*)": "Cookie files (*.txt);;All files (*)",
    "下载目录不存在": "Download directory does not exist",
    "确定要清除本地登录凭据吗？": "Clear local login credentials?",
    "未登录 · 仅可下载公开/试看内容": "Not logged in · only public/preview content can be downloaded",
    "重新扫码登录": "Scan to log in again",
    "正在验证账号…": "Verifying account…",
    "账号状态异常：{}": "Account state error: {}",
    "已登录：{} (MID {}){}": "Logged in: {} (MID {}){}",
    " · 大会员": " · Premium",
    "登录凭据已失效，请重新扫码登录": "Login credentials expired, please scan to log in again",

    # ---- courses page ----
    "未命名课程": "Untitled course",
    "下载课程": "Download course",
    "我的已购课程": "My Purchased Courses",
    "扫码登录后即可查看已购课程并批量下载":
        "Log in via QR code to view and batch-download your purchased courses",
    "刷新列表": "Refresh list",
    "全选 / 取消": "Select all / none",
    "下载选中课程": "Download selected",
    "提示：本页仅读取您自己账号下已购买的课程，不支持也未绕过任何付费鉴权。"
    "也可在「快捷下载」直接粘贴 cheese/play/ss* 或 ep* 课程链接。":
        "Note: this page only reads courses purchased under your own account; no paywall bypass. "
        "You can also paste cheese/play/ss* or ep* course links in the Quick Download tab.",
    "尚未登录，请先到「设置」扫码登录": "Not logged in; please scan the QR code in Settings first",
    "正在加载已购课程…": "Loading purchased courses…",
    "当前账号暂无已购课程": "No purchased courses on this account",
    "共 {} 门已购课程": "{} purchased courses in total",
    "加载失败：{}": "Load failed: {}",
    "请先勾选要下载的课程": "Please tick the courses to download first",
    "正在解析 {} 门课程…": "Parsing {} courses…",
    "正在解析课程…": "Parsing courses…",
    "{}：没有可下载的课时（可能未购买）": "{}: no downloadable lessons (possibly not purchased)",
    "已加入下载队列 {} 个课时": "{} lessons added to the download queue",
    "部分课程解析失败": "Some courses failed to parse",
    "没有可下载的课时": "No downloadable lessons",
    "所选课程没有可下载内容": "The selected courses have no downloadable content",
    "课程 ID: ss{}  ·  {}": "Course ID: ss{}  ·  {}",

    # ---- download page / task card ----
    "下载队列": "Download Queue",
    "暂无任务": "No tasks",
    "打开下载目录": "Open download folder",
    "全部停止": "Stop all",
    "清除未完成": "Clear unfinished",
    "清空已完成": "Clear finished",
    "未命名": "Untitled",
    "等待中": "Waiting",
    "已停止": "Stopped",
    "重新开始": "Restarted",
    "正在重启…": "Restarting…",
    "排队中": "Queued", "下载中": "Downloading", "暂停中": "Pausing",
    "已暂停": "Paused", "已完成": "Completed", "已跳过": "Skipped", "失败": "Failed",
    "暂停": "Pause", "继续": "Resume", "重试": "Retry", "打开目录": "Open folder",
    "  ·  剩余 {}s": "  ·  {}s left",
    "共 {} 项  ·  进行中 {}  ·  排队 {}  ·  已完成 {}":
        "{} total  ·  running {}  ·  queued {}  ·  done {}",

    # ---- engine status messages ----
    "准备下载": "Preparing to download",
    "下载完成": "Download finished",
    "已取消": "Cancelled",
    "已存在，智能跳过": "Already exists, smart-skipped",
    "已暂停（可继续下载）": "Paused (resumable)",
    "媒体链接失效，正在刷新": "Media links expired, refreshing",
    "服务器不支持分片，切换单流下载": "Server does not support ranges; switched to single stream",
    "正在下载弹幕": "Downloading danmaku",
    "正在合并音视频": "Merging audio & video",
    "正在获取媒体链接": "Fetching media links",
    "正在获取优酷流信息（you-get 兜底通道）":
        "Fetching Youku stream info (you-get fallback)",
    "正在通过 ffmpeg 下载 HLS 分段": "Downloading HLS segments via ffmpeg",
    "补全视频 CID": "Resolving video CID",
    "重新编码音轨以兼容 MP4": "Re-encoding audio track for MP4 compatibility",
    "下载失败：{}": "Download failed: {}",
    "已选择画质：{}": "Selected quality: {}",
    "弹幕下载失败，已跳过：{}": "Danmaku download failed, skipped: {}",
    "探测流信息失败，重试 {}": "Stream probe failed, retry {}",
    "正在获取视频流信息（{}）": "Fetching video stream info ({})",

    # ---- login dialog ----
    "扫码登录 B 站 · VideoDownloader": "Bilibili QR Login · VideoDownloader",
    "登录 B 站账号": "Log in to Bilibili",
    "登录后可下载大会员清晰度与已购买的课程；Cookie 经本机加密保存":
        "Log in to download premium quality and purchased courses; cookies are stored encrypted locally",
    "正在生成二维码…": "Generating QR code…",
    "刷新二维码": "Refresh QR",
    "取消": "Cancel",
    "登录成功": "Logged in",
    "请使用 B 站 App 扫描二维码登录": "Scan the QR code with the Bilibili app to log in",
    "登录成功，正在保存凭据…": "Logged in, saving credentials…",
    "等待扫码…": "Waiting for scan…",
    "扫码成功，请在手机上确认登录": "Scanned; confirm login on your phone",
    "二维码已失效，请点击「刷新二维码」重试":
        "QR code expired; click \"Refresh QR\" to retry",
    "登录失败：{}": "Login failed: {}",
    "登录请求失败：{}": "Login request failed: {}",

    # ---- about page ----
    "关于 VideoDownloader": "About VideoDownloader",
    "B 站 + YouTube · 已购课程下载 · 多线程断点续传 · 智能文件管理":
        "Bilibili + YouTube · purchased courses · multi-thread resume · smart file management",
    "支持：B 站普通视频 (BV/AV)、番剧 (MD/EP)、已购课程 (cheese ss/ep)、"
    "我的已购课程批量下载、收藏夹 / 合集 / UP 主投稿批量解析、"
    "YouTube 视频 / 播放列表（可选分辨率）、腾讯视频 / 爱奇艺 / 芒果TV / 优酷（会员 Cookie 登录后下载自己有权观看的内容）、"
    "DASH 音视频合并、弹幕 ASS、AI 原声翻译、Hi-Res / Dolby 音频、8K / HDR。":
        "Supports: Bilibili videos (BV/AV), anime/movies (MD/EP), purchased courses (cheese ss/ep), "
        "batch download of my purchased courses, favorites/collections/uploader batch parsing, "
        "YouTube videos/playlists (resolution options), Tencent Video / iQIYI / MGTV / Youku "
        "(member cookie login for content you are entitled to), DASH merging, danmaku ASS, "
        "AI dubbing, Hi-Res / Dolby audio, 8K / HDR.",
    "合规声明：本工具仅供备份自己已购买或有权访问的内容，不提供任何绕过付费或会员鉴权的能力。":
        "Compliance: this tool is only for backing up content you purchased or are entitled to access; "
        "it provides no ability to bypass payment or membership authentication.",
    "基于 Majjcom/BiliDownloader（MIT License）二次开发\n"
    "Copyright © 2021-2026 Majjcom  ·  Copyright © 2026 MGX (Modifications)":
        "Based on Majjcom/BiliDownloader (MIT License)\n"
        "Copyright © 2021-2026 Majjcom  ·  Copyright © 2026 MGX (Modifications)",
    "检查更新": "Check for updates",
    "查看 MIT 许可证": "View MIT license",
    "查看更新日志": "View changelog",
    "打开程序目录": "Open app folder",
    "关闭": "Close",
    "无法读取 {}: {}": "Cannot read {}: {}",

    # ---- update dialog ----
    "软件更新 · VideoDownloader": "Software Update · VideoDownloader",
    "正在检查更新…": "Checking for updates…",
    "立即更新": "Update now",
    "发现新版本 v{}\n当前版本：v{}\n发布时间：{}":
        "New version v{} found\nCurrent version: v{}\nPublished: {}",
    "（无更新说明）": "(No release notes)",
    "当前已是最新版本（v{}）": "You are on the latest version (v{})",
    "检查更新失败：{}": "Update check failed: {}",
    "正在下载…": "Downloading…",
    "正在下载更新… {:.1f} / {} MB": "Downloading update… {:.1f} / {} MB",
    "重试下载": "Retry download",
    "下载完成，正在准备更新（程序将自动重启并清理旧版）…":
        "Download finished, preparing update (the app will restart and clean up old files)…",
    "更新失败：{}": "Update failed: {}",
    "更新就绪": "Update ready",
    "更新包已就绪，程序将退出并自动完成替换、清理旧版后重新启动。":
        "The update package is ready; the app will exit, replace files, clean up old versions, and restart automatically.",
    "已取消下载": "Download cancelled",
    "无法连接 GitHub 获取更新信息：{}": "Cannot reach GitHub for update info: {}",
    "仓库 {} 上还没有任何发布版本": "No releases published on {} yet",
    "最新版本 {} 未提供可下载的更新包": "Latest release {} provides no downloadable update package",
    "下载更新包失败：{}": "Failed to download update package: {}",
    "找不到当前程序目录：{}": "Cannot locate the current app folder: {}",
    "更新包内容异常：未找到 {}": "Update package is invalid: {} not found",

    # ---- parser kinds ----
    "投稿视频": "Video",
    "番剧 / 影视": "Anime / Movie",
    "已购课程": "Purchased Course",
    "已购课程列表": "Purchased Course List",
    "收藏夹": "Favorites",
    "合集 / 系列": "Collection / Series",
    "UP 主投稿": "Uploader Uploads",
    "YouTube 视频": "YouTube Video",
}

# Prefix rules for dynamically formatted engine/network messages.
_PREFIXES = (
    ("下载失败：", "Download failed: "),
    ("解析失败：", "Parse failed: "),
    ("加载失败：", "Load failed: "),
    ("登录失败：", "Login failed: "),
    ("登录请求失败：", "Login request failed: "),
    ("读取剪贴板失败：", "Failed to read clipboard: "),
    ("账号状态异常：", "Account state error: "),
    ("已选择画质：", "Selected quality: "),
    ("弹幕下载失败，已跳过：", "Danmaku download failed, skipped: "),
    ("探测流信息失败，重试 ", "Stream probe failed, retry "),
    ("正在获取视频流信息（", "Fetching video stream info ("),
    ("正在获取优酷流信息（", "Fetching Youku stream info ("),
    ("YouTube 解析失败：", "YouTube parse failed: "),
    ("获取 YouTube 分辨率失败：", "Failed to fetch YouTube resolutions: "),
    ("已登录：", "Logged in: "),
    ("保存为：", "Save as: "),
    ("最近完成：", "Latest done: "),
    ("无法连接 GitHub 获取更新信息：", "Cannot reach GitHub for update info: "),
    ("下载更新包失败：", "Failed to download update package: "),
    ("无法读取 ", "Cannot read "),
    ("识别：", "Recognized: "),
)


def lang():
    try:
        return config.get("language", "zh") or "zh"
    except Exception:
        return "zh"


def tr(text):
    """Translate a UI string; exact match first, then prefix rules."""
    if lang() != "en":
        return text
    en = _EN.get(text)
    if en is not None:
        return en
    for cn, enp in _PREFIXES:
        if text.startswith(cn):
            return enp + text[len(cn):]
    return text
