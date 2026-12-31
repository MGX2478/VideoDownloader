"""Configuration and encrypted Bilibili login state for BiliDownloader MGX Edition."""
import copy
import json
import os
import sys
import threading

from vendor.Lib.bili_api.utils import network
from vendor.Lib.bili_api.utils.passport import (
    BiliPassport,
    decode_cookie,
    encode_cookie,
    gen_key,
)

__version__ = "1.0.0"
__author__ = "MGX"


def display_version():
    """Version for UI display: '1.0.0' -> '1.0' (trims trailing .0)."""
    parts = __version__.split(".")
    while len(parts) > 2 and parts[-1] == "0":
        parts.pop()
    return ".".join(parts)

_LOCK = threading.RLock()
_MEM = None
_MEMORY_MODE = False


def app_root():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_dir():
    return os.path.join(app_root(), "data")


def config_path():
    return os.path.join(data_dir(), "userdata.json")


def resource_path(relative):
    """Locate bundled resources both in source tree and PyInstaller bundle."""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", app_root())
        candidate = os.path.join(base, relative)
        if os.path.exists(candidate):
            return candidate
    return os.path.join(app_root(), relative.replace("/", os.sep))


def ffmpeg_path():
    candidate = resource_path("ffmpeg/ffmpeg.upx.exe")
    if os.path.isfile(candidate):
        return candidate
    return "ffmpeg"


DEFAULTS = {
    "downloadPath": os.path.join(app_root(), "Download"),
    "max_thread_count": 4,          # concurrent tasks
    "chunk_threads": 4,             # range threads per stream
    "video_codec": 7,               # 7=AVC, 12=HEVC, 13=AV1
    "ultra_resolution": True,
    "pull_dolby_audio": True,
    "reserveAudio": False,
    "saveDanmaku": False,
    "download_audio_only": False,
    "auto_fill_data_from_clipboard": True,
    "disable_title_length_limit": False,
    "show_download_tip": True,
    "skip_existing": True,
    "convert_flv_to_mp4": True,
    "naming_template": "{page:03d}-{name}",
    "youtube_proxy": "",
    "vod_cookiefile": "",
    "cookies_from_browser": "",
    "theme": "light",
    "language": "zh",               # UI language: zh / en
}


def _default_raw():
    return {"version": __version__, "isnew": False, "userinfo": dict(DEFAULTS)}


def enable_memory_mode():
    """For headless CLI: read once, never persist changes to disk."""
    global _MEM, _MEMORY_MODE
    with _LOCK:
        _MEMORY_MODE = True
        _MEM = _read_disk() if os.path.isfile(config_path()) else _default_raw()


def _read_disk():
    path = config_path()
    if not os.path.isfile(path):
        return _default_raw()
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict) or not isinstance(raw.get("userinfo"), dict):
            return _default_raw()
        info = dict(DEFAULTS)
        info.update(raw["userinfo"])
        raw["userinfo"] = info
        raw.setdefault("version", __version__)
        raw.setdefault("isnew", False)
        return raw
    except (OSError, ValueError):
        return _default_raw()


def _read():
    global _MEM
    with _LOCK:
        if _MEMORY_MODE:
            if _MEM is None:
                _MEM = _read_disk()
            return copy.deepcopy(_MEM)
        return _read_disk()


def _write(raw):
    global _MEM
    with _LOCK:
        if _MEMORY_MODE:
            _MEM = copy.deepcopy(raw)
            return
        os.makedirs(data_dir(), exist_ok=True)
        tmp = config_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False, sort_keys=True, indent=2)
        os.replace(tmp, config_path())
        _MEM = None


def get(key, default=None):
    raw = _read()
    if key in ("version", "isnew"):
        return raw.get(key, default)
    return raw["userinfo"].get(key, DEFAULTS.get(key, default))


def get_all():
    return _read()["userinfo"]


def set(key, value):
    if _MEMORY_MODE and key in ("passport", "passport_crypt_key"):
        raise ValueError("headless 模式不允许修改登录信息")
    raw = _read()
    if key in ("version", "isnew"):
        raw[key] = value
    elif value is None:
        raw["userinfo"].pop(key, None)
    else:
        raw["userinfo"][key] = value
    _write(raw)


def set_many(mapping):
    raw = _read()
    for key, value in mapping.items():
        if value is None:
            raw["userinfo"].pop(key, None)
        else:
            raw["userinfo"][key] = value
    _write(raw)


def reset():
    _write(_default_raw())


def save_passport(cookies: dict):
    """Encrypt cookies with DPAPI-protected AES key and persist."""
    key = gen_key()
    secure = encode_cookie(cookies, key)
    set_many({"passport": {"secure_data": secure, "ts": 0}, "passport_crypt_key": key})


def clear_passport():
    set_many({"passport": None, "passport_crypt_key": None})


def get_passport():
    raw = get("passport")
    if not raw or not isinstance(raw, dict):
        return None
    if "data" in raw and isinstance(raw["data"], dict):
        data = dict(raw["data"])
    else:
        secure = raw.get("secure_data")
        key = get("passport_crypt_key")
        if not secure or not key:
            return None
        try:
            data = decode_cookie(secure, key)
        except Exception:
            return None
        if not data:
            return None
        raw["data"] = data
    data = dict(data)
    data.pop("Expires", None)
    if not data.get("SESSDATA"):
        return None
    return BiliPassport(data)


def get_passport_cookie_string():
    passport = get_passport()
    return passport.get_cookie() if passport else ""


def account_info():
    """Return {'mid', 'uname', 'vip'} when logged in, else None."""
    passport = get_passport()
    if passport is None:
        return None
    try:
        resp = network.get_data(
            scheme="https",
            host="api.bilibili.com",
            method="GET",
            path="/x/web-interface/nav",
            header={"Cookie": passport.get_cookie()},
            timeout=10,
        )
        if resp.get("code") == 0:
            d = resp["data"]
            return {
                "mid": d.get("mid"),
                "uname": d.get("uname"),
                "vip": bool(d.get("isLogin") and d.get("vipStatus") == 1),
                "face": d.get("face", ""),
            }
    except Exception:
        pass
    return {"mid": None, "uname": "登录状态待验证", "vip": False, "face": ""}
