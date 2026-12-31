"""Build normalized download task dicts from resolved media info."""
from . import naming

FNVAL_BASE = 16 | 128 | 2048  # DASH | FourK | AV1

# Bilibili qn ladder (engine picks the nearest available quality <= target).
BILI_QUALITY_LADDER = [
    (127, "最高可用"),
    (120, "4K 超清"),
    (116, "1080P 60帧"),
    (112, "1080P 高码率"),
    (80, "1080P 高清"),
    (74, "720P 60帧"),
    (64, "720P 高清"),
    (32, "480P 清晰"),
    (16, "360P 流畅"),
]

# Height ladder for YouTube / CN platforms (yt-dlp & you-get use pixel height).
HEIGHT_QUALITY_LADDER = [
    (0, "最高可用"),
    (4320, "8K 超清"),
    (2160, "4K 超清"),
    (1440, "2K 超清"),
    (1080, "1080P 高清"),
    (720, "720P 高清"),
    (480, "480P 清晰"),
    (360, "360P 流畅"),
]


def quality_ladder_for_episode(ep):
    """Return [(value, label)] appropriate for the episode's platform."""
    if (ep or {}).get("type") in ("youtube", "vod"):
        return HEIGHT_QUALITY_LADDER
    return BILI_QUALITY_LADDER


def compute_fnval(ultra=True, dolby=True):
    val = FNVAL_BASE
    if ultra:
        val |= 64 | 1024 | 512  # HDR | EighK | DolbyVision
    if dolby:
        val |= 256             # DolbyAudio
    return val


def build_download_tasks(info, episodes, settings, quality=127, codec=None,
                         quality_desc="最高可用", only_audio=None, save_danmaku=None,
                         special_audio=None, ai_language=None):
    tasks = []
    fnval = compute_fnval(
        bool(settings.get("ultra_resolution", True)),
        bool(settings.get("pull_dolby_audio", True)),
    )
    if only_audio is None:
        only_audio = bool(settings.get("download_audio_only", False))
    if save_danmaku is None:
        save_danmaku = bool(settings.get("saveDanmaku", False))
    if codec is None:
        codec = int(settings.get("video_codec", 7))
    parent = info.get("title") or ""
    uploader = info.get("uploader") or ""
    for ep in episodes:
        tasks.append({
            "episode": ep,
            "parent_title": parent,
            "name": ep.get("name") or parent,
            "title": parent,
            "type": ep.get("type"),
            "quality": int(quality or 127),
            "codec": int(codec or 7),
            "fnval": fnval,
            "quality_desc": quality_desc,
            "only_audio": bool(only_audio),
            "save_danmaku": bool(save_danmaku),
            "reserve_audio": bool(settings.get("reserveAudio", False)),
            "special_audio": special_audio,
            "ai_language": ai_language,
            "uploader": uploader,
            "skip_existing": bool(settings.get("skip_existing", True)),
            "downloadPath": settings.get("downloadPath") or "",
        })
    return tasks
