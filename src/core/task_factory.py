"""Build normalized download task dicts from resolved media info."""
from . import naming

FNVAL_BASE = 16 | 128 | 2048  # DASH | FourK | AV1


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
