"""Generic yt-dlp wrapper: YouTube + 国内视频平台（腾讯视频/爱奇艺/芒果TV/优酷）."""
import os

try:
    import yt_dlp
except ImportError:  # pragma: no cover
    yt_dlp = None


class YouTubeUnavailable(Exception):
    pass


class YouTubeError(Exception):
    pass


def _ensure():
    if yt_dlp is None:
        raise YouTubeUnavailable("未安装 yt-dlp，无法处理 YouTube 链接")


def _cookie_opts(cookiefile=None, cookies_from_browser=None):
    """Build yt-dlp cookie options. cookiefile must be Netscape cookies.txt format."""
    opts = {}
    if cookiefile and os.path.isfile(cookiefile):
        opts["cookiefile"] = cookiefile
    elif cookies_from_browser:
        # e.g. "edge", "chrome", "firefox" — yt-dlp reads cookies from local browser profile
        opts["cookiesfrombrowser"] = (cookies_from_browser.strip().lower(), None, None, None)
    return opts


def _base_opts(proxy=None, cookiefile=None, cookies_from_browser=None):
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": 25,
        "retries": 5,
        "fragment_retries": 10,
        "continuedl": True,
        "concurrent_fragment_downloads": 4,
    }
    if proxy:
        opts["proxy"] = proxy.strip()
    opts.update(_cookie_opts(cookiefile, cookies_from_browser))
    return opts


def _friendly_error(exc):
    msg = str(exc)
    low = msg.lower()
    if "iqiyi" in low and ("can't find any video" in low or "cant find" in low):
        from . import cnvideo
        return cnvideo.iqiyi_friendly_error()
    if "youku" in low and ("-6004" in msg or "可疑违规" in msg or "限制播放" in msg):
        from . import cnvideo
        return cnvideo.youku_friendly_error(msg)
    if "phantomjs" in low:
        return "该平台（爱奇艺国际版 iq.com）的解析通道需要额外组件，当前暂不支持；请改用 iqiyi.com 或其他平台链接"
    if "getaddrinfo" in low or "connection reset" in low or "timed out" in low \
            or "unable to download" in low or "network" in low or "proxy" in low:
        return (
            "无法连接 YouTube：国内网络需要代理才能访问。"
            "请到「设置」→「YouTube 代理」填写本机代理地址，"
            "例如 http://127.0.0.1:7890（具体端口以你的代理软件为准）。原始错误：{}".format(msg[:200])
        )
    if "video unavailable" in low or "private" in low or "removed" in low:
        return "该 YouTube 视频不可用（可能已删除、设为私享或地区限制）：{}".format(msg[:200])
    if "sign in" in low or "age" in low and "confirm" in low:
        return "该视频需要登录验证（年龄限制等），本工具暂不支持：{}".format(msg[:200])
    if "vip" in low or "会员" in msg or "版权" in msg or "copyright" in low:
        return (
            "该内容需要会员账号或存在版权限制。请先在「设置」→「会员账号 Cookie」"
            "配置你自己的会员登录信息（Cookie 文件或浏览器），且账号需已开通对应平台会员。原始错误：{}".format(msg[:200])
        )
    return "YouTube 解析失败：{}".format(msg[:300])


def probe(url, proxy=None, cookiefile=None, cookies_from_browser=None):
    """Extract info without downloading. Returns normalized dict."""
    _ensure()
    opts = _base_opts(proxy, cookiefile, cookies_from_browser)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        raise YouTubeError(_friendly_error(exc))
    except Exception as exc:
        raise YouTubeError(_friendly_error(exc))
    if not info:
        raise YouTubeError("YouTube 未返回任何信息")
    if info.get("_type") == "playlist":
        entries = [e for e in (info.get("entries") or []) if e]
        return {
            "_type": "playlist",
            "id": info.get("id") or "",
            "title": info.get("title") or "YouTube 播放列表",
            "uploader": info.get("uploader") or (entries[0].get("uploader") if entries else ""),
            "webpage_url": info.get("webpage_url") or url,
            "entries": entries,
        }
    return {
        "_type": "video",
        "id": info.get("id") or "",
        "title": info.get("title") or "未命名视频",
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail") or "",
        "webpage_url": info.get("webpage_url") or url,
        "formats": info.get("formats") or [],
    }


def resolution_options(info):
    """Return [(height, label)] sorted from high to low."""
    heights = set()
    for f in info.get("formats") or []:
        if f.get("vcodec") not in (None, "none") and f.get("height"):
            try:
                heights.add(int(f["height"]))
            except (TypeError, ValueError):
                pass
    opts = []
    for h in sorted(heights, reverse=True):
        label = "{}p".format(h)
        if h >= 4320:
            label += " (8K)"
        elif h >= 2160:
            label += " (4K)"
        elif h >= 1440:
            label += " (2K)"
        elif h >= 1080:
            label += " (高清)"
        opts.append((h, label))
    return opts


def resolution_options_for_episode(ep, proxy=None, cookiefile=None, cookies_from_browser=None):
    """Probe resolutions for a resolved episode (used by GUI)."""
    info = probe(ep.get("url") or ep.get("id"), proxy, cookiefile, cookies_from_browser)
    return resolution_options(info)


def download_opts(url, height=0, only_audio=False, proxy=None,
                  out_dir="", base_name="", ffmpeg_path=None,
                  cookiefile=None, cookies_from_browser=None):
    """Build yt-dlp options for a single-video download."""
    if only_audio:
        fmt = "bestaudio/best"
    elif height and height > 0:
        fmt = "bestvideo[height<={h}]+bestaudio/best[height<={h}]/best".format(h=int(height))
    else:
        fmt = "bestvideo+bestaudio/best"
    opts = _base_opts(proxy, cookiefile, cookies_from_browser)
    opts.update({
        "format": fmt,
        "outtmpl": os.path.join(out_dir, base_name + ".%(ext)s"),
        "ffmpeg_location": os.path.dirname(ffmpeg_path) if ffmpeg_path else None,
        "writethumbnail": False,
        "noplaylist": True,
    })
    if not only_audio:
        opts["merge_output_format"] = "mp4"
    return opts
