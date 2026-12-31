"""国内长视频平台的辅助逻辑：优酷 you-get 兜底探测与流选择。

yt-dlp 的优酷提取器在部分网络环境下会被服务端风控（-6004），
此时回退到 you-get（进程内调用，不走子进程），其返回的 HLS
(m3u8) 流由 ffmpeg 下载合并。
"""
import contextlib
import io
import json
import os
import sys

# 优酷画质档位 → 统一高度（用于与 YouTube/腾讯等一致的质量选择）
PROFILE_HEIGHTS = (
    ("4K", 2160),
    ("蓝光", 1080),
    ("1080P", 1080),
    ("超清", 720),
    ("高清", 480),
    ("标清", 360),
    ("流畅", 240),
)

REFERERS = {
    "tencent": "https://v.qq.com/",
    "iqiyi": "https://www.iqiyi.com/",
    "youku": "https://v.youku.com/",
    "mgtv": "https://www.mgtv.com/",
}


def _profile_height(profile):
    text = str(profile or "")
    for key, height in PROFILE_HEIGHTS:
        if key in text:
            return height
    m = None
    import re
    m = re.search(r"(\d{3,4})P", text)
    return int(m.group(1)) if m else 0


def youku_probe(url):
    """Probe youku via you-get (in-process). Returns dict with options list."""
    try:
        from you_get.extractors.youku import Youku
    except ImportError:
        raise RuntimeError("you-get 未安装，无法使用优酷兜底通道")
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            Youku().download_by_url(url, info_only=True, json_output=True)
        data = json.loads(buf.getvalue())
    except Exception as exc:
        raise RuntimeError("优酷解析失败（you-get 兜底）：{}".format(str(exc)[:200]))
    streams = data.get("streams") or {}
    if not streams:
        raise RuntimeError("优酷未返回可用流（you-get 兜底），该视频可能需要会员或已被限制")
    options = []
    for sid, st in streams.items():
        options.append({
            "height": _profile_height(st.get("video_profile")),
            "label": st.get("video_profile") or sid,
            "stream_id": sid,
            "size": int(st.get("size") or 0),
            "m3u8": st.get("m3u8_url") or "",
            "src": list(st.get("src") or []),
        })
    options.sort(key=lambda x: -x["height"])
    return {"title": data.get("title") or "", "options": options}


def quality_options_from_probe(probe):
    return [(o["height"], o["label"]) for o in probe["options"]]


def select_stream(options, height):
    """Pick stream closest to requested height (0 = best). Returns option dict."""
    if not options:
        raise RuntimeError("没有可用的视频流")
    if height:
        candidates = [o for o in options if o["height"] and o["height"] <= height]
        pool = candidates or options
        return max(pool, key=lambda o: o["height"])
    return max(options, key=lambda o: o["height"])


def site_referer(platform):
    return REFERERS.get(platform, "")


def youku_friendly_error(exc):
    return (
        "优酷解析失败：{}\n"
        "可尝试：① 在「设置」→「会员账号 Cookie」选择浏览器读取（需已登录优酷）；"
        "② 稍后重试（服务端风控 -6004 通常与网络环境有关）".format(str(exc)[:200])
    )


def iqiyi_friendly_error():
    return (
        "爱奇艺站点接口近期已变动，当前解析通道（yt-dlp）无法获取其视频流，"
        "腾讯视频 / 优酷 / 芒果TV 不受影响。你可以稍后升级 yt-dlp 再试，"
        "或使用「设置」中的会员 Cookie 后重试。"
    )
