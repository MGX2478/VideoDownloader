"""GitHub Release 自动更新：检查新版本、下载、替换并清理旧版。

发布约定（MGX2478/VideoDownloader）：
- Release tag 形如 v3.2.0，与本程序 config.__version__ 对应；
- Release 资产包含形如 VideoDownloader-v3.2.0.zip 的压缩包；
- 压缩包内为顶层文件夹 VideoDownloader/（VideoDownloader.exe + _internal）。
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.request

GITHUB_REPO = "MGX2478/VideoDownloader"
EXE_NAME = "VideoDownloader.exe"

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VideoDownloader-Updater"


class UpdateError(Exception):
    pass


def _http_get(url, headers=None, timeout=20, proxy=None):
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({
            "http": proxy, "https": proxy,
        }))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, headers={"User-Agent": _UA, **(headers or {})})
    return opener.open(req, timeout=timeout)


def _proxy_candidates():
    """直连优先；失败后若有 YouTube 代理配置则复用（GitHub 直连在国内不稳定）。"""
    try:
        import config
        proxy = (config.get("youtube_proxy", "") or "").strip()
    except Exception:
        proxy = ""
    return [None] + ([proxy] if proxy else [])


def fetch_latest():
    """Return {'version','notes','url','asset_size','published_at'} or raise UpdateError."""
    headers = {"Accept": "application/vnd.github+json"}
    last_err = None
    for proxy in _proxy_candidates():
        try:
            with _http_get(
                "https://api.github.com/repos/{}/releases/latest".format(GITHUB_REPO),
                headers=headers, timeout=20, proxy=proxy,
            ) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            data = None
    if data is None:
        raise UpdateError("无法连接 GitHub 获取更新信息：{}".format(last_err))
    if "message" in data and data.get("message") == "Not Found":
        raise UpdateError("仓库 {} 上还没有任何发布版本".format(GITHUB_REPO))
    version = str(data.get("tag_name") or "").lstrip("vV")
    notes = data.get("body") or ""
    published = data.get("published_at") or ""
    asset = None
    for a in data.get("assets") or []:
        name = str(a.get("name") or "")
        if name.startswith(EXE_NAME.replace(".exe", "") + "-") and name.lower().endswith(".zip"):
            asset = a
            break
    if not asset:
        raise UpdateError("最新版本 {} 未提供可下载的更新包".format(version))
    return {
        "version": version,
        "notes": notes,
        "url": asset.get("browser_download_url"),
        "asset_size": int(asset.get("size") or 0),
        "published_at": published,
    }


def _version_tuple(text):
    parts = []
    for p in str(text).lstrip("vV").split("."):
        num = ""
        for ch in p:
            if ch.isdigit():
                num += ch
            else:
                break
        parts.append(int(num or 0))
    return tuple(parts) or (0,)


def is_newer(remote_version, local_version):
    remote = _version_tuple(remote_version)
    local = _version_tuple(local_version)
    # Rebrand: pre-1.0 builds (v2.x/v3.x) are older than the new v1.x series.
    if remote[0] == 1 and local[0] >= 2:
        return True
    return remote > local


def check_update(local_version):
    """Return update info dict if newer available, else None."""
    info = fetch_latest()
    if is_newer(info["version"], local_version):
        return info
    return None


def download_update(url, dest_path, size=0, progress_cb=None, stop_flag=None):
    """Stream-download the update package with progress callback(done, total)."""
    total = int(size or 0)
    done = 0
    last_err = None
    for proxy in _proxy_candidates():
        try:
            with _http_get(url, timeout=30, proxy=proxy) as resp:
                if not total:
                    try:
                        total = int(resp.headers.get("Content-Length") or 0)
                    except (TypeError, ValueError):
                        total = 0
                with open(dest_path, "wb") as f:
                    while True:
                        if stop_flag is not None and stop_flag.is_set():
                            raise UpdateError("已取消下载")
                        buf = resp.read(256 * 1024)
                        if not buf:
                            break
                        f.write(buf)
                        done += len(buf)
                        if progress_cb:
                            progress_cb(done, total)
            return dest_path
        except Exception as exc:  # noqa: BLE001
            if stop_flag is not None and stop_flag.is_set():
                raise UpdateError("已取消下载")
            last_err = exc
            done = 0
    raise UpdateError("下载更新包失败：{}".format(last_err))


def _update_bat_text(install_dir, stage_dir, stage_root, exe_name):
    return """@echo off
setlocal
set "INSTALL={install}"
set "STAGE={stage}"
set "STAGE_ROOT={stage_root}"
set "EXE={exe}"

rem wait up to 30s for the running app to exit
set /a tries=0
:waitloop
tasklist /FI "IMAGENAME eq %EXE%" 2>nul | find /I "%EXE%" >nul
if not errorlevel 1 (
    set /a tries+=1
    if %tries% GEQ 30 goto :force
    ping -n 2 127.0.0.1 >nul
    goto :waitloop
)
:force
taskkill /F /IM %EXE% >nul 2>nul
ping -n 2 127.0.0.1 >nul

robocopy "%STAGE%" "%INSTALL%" /MIR /XD data Download /NFL /NDL /NJH /NJS /NP /R:2 /W:1
if errorlevel 8 (
    echo Update failed: robocopy error %errorlevel%
    exit /b 1
)
if exist "%STAGE%" rmdir /s /q "%STAGE%"
if exist "%STAGE_ROOT%" rmdir /s /q "%STAGE_ROOT%"
start "" "%INSTALL%\\%EXE%"
del "%~f0"
""".format(install=install_dir, stage=stage_dir, stage_root=stage_root, exe=exe_name)


def apply_update(zip_path, install_dir):
    """Extract package, spawn detached updater script; returns True (app should exit)."""
    import zipfile
    install_dir = os.path.abspath(install_dir)
    exe_path = os.path.join(install_dir, EXE_NAME)
    if not os.path.isfile(exe_path):
        raise UpdateError("找不到当前程序目录：{}".format(install_dir))
    stage_root = os.path.join(tempfile.gettempdir(), "VideoDownloader_update")
    stage_dir = os.path.join(stage_root, "VideoDownloader")
    # clean previous staging
    subprocess.call(
        ["cmd", "/c", "rmdir", "/s", "/q", stage_root],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    os.makedirs(stage_root, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(stage_root)
    if not os.path.isdir(stage_dir):
        # zip 可能没有顶层文件夹，直接视为内容目录
        stage_dir = stage_root
    if not os.path.isfile(os.path.join(stage_dir, EXE_NAME)):
        raise UpdateError("更新包内容异常：未找到 {}".format(EXE_NAME))
    bat_path = os.path.join(tempfile.gettempdir(), "apply_updater_VideoDownloader.bat")
    # 注意：bat 必须放在暂存目录之外，否则 cmd 运行中会锁住该目录导致 rmdir 清理失败
    with open(bat_path, "w", encoding="gbk", errors="replace") as f:
        f.write(_update_bat_text(install_dir, stage_dir, stage_root, EXE_NAME))
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.CREATE_NO_WINDOW | getattr(subprocess, "DETACHED_PROCESS", 0)
    subprocess.Popen(
        ["cmd", "/c", bat_path],
        cwd=tempfile.gettempdir(), creationflags=flags,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    try:
        os.remove(zip_path)
    except OSError:
        pass
    return True


def check_async(callback, error_callback=None):
    """Run check_update in a background thread; callback(info_or_None) on main thread."""
    import config

    def worker():
        try:
            info = check_update(config.__version__)
            callback(info)
        except Exception as exc:  # noqa: BLE001
            if error_callback:
                error_callback(str(exc))

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    return t
