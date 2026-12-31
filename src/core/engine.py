"""Multi-thread chunked download engine with resumable checkpoints and smart skip."""
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import naming, resolver
from vendor.Lib.bili_api import danmaku as danmaku_api
from vendor.Lib.xml2ass import convertMain

RESULT_COMPLETED = "completed"
RESULT_PAUSED = "paused"
RESULT_FAILED = "failed"
RESULT_CANCELLED = "cancelled"
RESULT_SKIPPED = "skipped"

_HEADERS = {
    "Referer": "https://www.bilibili.com",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
    "Accept-Encoding": "identity",
}
_NET_TIMEOUT = 20
_CHUNK_MIN = 1024 * 1024
_CHUNK_MAX = 64 * 1024 * 1024


class DownloadPaused(Exception):
    pass


class DownloadCancelled(Exception):
    pass


class MediaUnavailable(Exception):
    def __init__(self, message, refresh=False):
        super().__init__(message)
        self.refresh = refresh


class Callbacks:
    def on_status(self, message):
        pass

    def on_progress(self, done, total, speed_bps, eta_s):
        pass

    def on_output(self, files):
        pass

    def on_finished(self, result, message=""):
        pass

    def on_actions_available(self, available):
        pass


def _parse_content_range(value):
    m = re.match(r"bytes (\d+)-(\d+)/(\d+|\*)", value or "")
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), (None if m.group(3) == "*" else int(m.group(3)))


def _validator(response):
    etag = response.headers.get("ETag")
    if etag and not etag.startswith("W/"):
        return {"type": "etag", "value": etag}
    lm = response.headers.get("Last-Modified")
    if lm:
        return {"type": "last-modified", "value": lm}
    return None


def _is_network_error(error):
    return isinstance(error, (URLError, TimeoutError, ConnectionError, OSError))


def ffmpeg_binary():
    from config import ffmpeg_path
    return ffmpeg_path()


class DownloadTask(threading.Thread):
    def __init__(self, task, settings, callbacks=None, passport_provider=None, parent=None):
        super().__init__(daemon=True)
        self.task = dict(task)
        self.settings = dict(settings)
        self.cb = callbacks or Callbacks()
        self.passport_provider = passport_provider or (lambda: None)
        self.parent = parent
        self.result = RESULT_FAILED
        self.error = None
        self.output_files = []
        self.total_size = 0
        self.done_size = 0
        self.speed_bps = 0
        self.eta_s = 0
        self._pause = threading.Event()
        self._cancel = threading.Event()
        self._protected = threading.Event()
        self._control_lock = threading.Lock()
        self._process = None
        self._process_lock = threading.Lock()
        self._fallback_single = threading.Event()
        self._last_progress = 0.0
        self._progress_base = 0
        self._progress_window_start = 0.0
        self._progress_window_bytes = 0

    # ---- control ------------------------------------------------------
    def request_pause(self):
        with self._control_lock:
            if self._protected.is_set() or self._cancel.is_set():
                return False
            self._pause.set()
            return True

    def request_cancel(self):
        with self._control_lock:
            if self._protected.is_set():
                return False
            self._cancel.set()
        with self._process_lock:
            proc = self._process
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        return True

    def _enter_protected_stage(self):
        with self._control_lock:
            self._check_control()
            self._protected.set()
        self.cb.on_actions_available(False)

    def _check_control(self):
        if self._cancel.is_set():
            raise DownloadCancelled()
        if self._pause.is_set():
            raise DownloadPaused()

    def _delay(self, seconds=1.2):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self._check_control()
            time.sleep(0.1)

    # ---- progress -----------------------------------------------------
    def _emit_progress(self, done=None, total=None, force=False):
        if done is not None:
            self.done_size = done
        if total is not None:
            self.total_size = total
        now = time.monotonic()
        if not force and now - self._last_progress < 0.2:
            return
        elapsed = max(0.05, now - self._progress_window_start)
        self.speed_bps = int(max(0, self.done_size - self._progress_window_bytes) / elapsed)
        self._progress_window_start = now
        self._progress_window_bytes = self.done_size
        self.eta_s = int((self.total_size - self.done_size) / self.speed_bps) if self.speed_bps > 0 else 0
        self._last_progress = now
        self.cb.on_progress(self.done_size, self.total_size, self.speed_bps, self.eta_s)

    def _status(self, text):
        self.cb.on_status(text)

    # ---- main flow ----------------------------------------------------
    def run(self):
        try:
            self._run()
        except DownloadPaused:
            self.result = RESULT_PAUSED
            self._status("已暂停（可继续下载）")
        except DownloadCancelled:
            self.result = RESULT_CANCELLED
            self.error = "任务已取消"
            self._status("已取消")
        except Exception as exc:
            self.result = RESULT_FAILED
            self.error = str(exc)
            self._status("下载失败：{}".format(exc))
        else:
            self.result = RESULT_COMPLETED
            self._status("下载完成")
        finally:
            self.cb.on_actions_available(False)
            self._emit_progress(force=True)
            if self.result == RESULT_COMPLETED:
                self.cb.on_output(self.output_files)
            self.cb.on_finished(self.result, self.error or "")

    def _run(self):
        self._check_control()
        self._status("准备下载")
        passport = self.passport_provider()
        ep = self.task.get("episode") or {}
        parent_title = self.task.get("parent_title") or ep.get("title") or ""
        folder, base = naming.prepare_paths(
            self.settings, self.task, parent_title,
            self.task.get("quality_desc", ""), self.task.get("uploader", ""),
        )
        existing = naming.find_existing_output(folder, base)
        if existing and self.settings.get("skip_existing", True) and not self.task.get("force"):
            self.result = RESULT_SKIPPED
            self.output_files = [existing]
            self._status("已存在，智能跳过")
            return

        os.makedirs(folder, exist_ok=True)
        if ep.get("type") in ("youtube", "vod"):
            if ep.get("backend") == "youget":
                self._run_youget(folder, base, ep)
            else:
                self._run_ytdlp(folder, base, ep)
            return
        if ep.get("cid") is None:
            self._status("补全视频 CID")
            resolver.resolve_cid(ep, passport)
        self._check_control()

        get_url, used_cache = self._resolve_media(ep, passport, use_cache=True)
        self._check_control()
        try:
            self._dispatch(get_url, folder, base)
        except MediaUnavailable as exc:
            if self.task.get("_media_refreshed") or not exc.refresh:
                raise
            self.task["_media_refreshed"] = True
            self._status("媒体链接失效，正在刷新")
            get_url, _ = self._resolve_media(ep, passport, use_cache=False)
            self._dispatch(get_url, folder, base)

        self._check_control()
        self._enter_protected_stage()
        if self.task.get("save_danmaku") and ep.get("cid"):
            self._save_danmaku(folder, base, ep["cid"])

    def _resolve_media(self, ep, passport, use_cache=True):
        cached = self.task.get("resolved_media") if use_cache else None
        if cached:
            return cached, True
        fnval = self.task.get("fnval", 4048)
        for attempt in range(3):
            self._check_control()
            self._status("正在获取媒体链接")
            try:
                data = resolver.get_playurl(ep, fnval, self.task.get("ai_language"), passport)
            except Exception as exc:
                msg = str(exc)
                if attempt == 2:
                    if "-403" in msg or "未购买" in msg or "权限不足" in msg:
                        raise RuntimeError(
                            "无法获取媒体链接：当前账号未购买该课程或无权限访问。请在「设置」中登录已购买/拥有相应权益的账号"
                        )
                    if "-352" in msg or "-412" in msg:
                        raise RuntimeError("B 站风控校验失败，请稍后重试或先登录账号")
                    raise RuntimeError("获取媒体链接失败：{}".format(msg))
                self._delay(1.0)
                continue
            self.task["resolved_media"] = data
            return data, False
        raise RuntimeError("获取媒体链接失败")

    # ---- yt-dlp（YouTube / 国内视频平台会员） --------------------------
    def _run_ytdlp(self, folder, base, ep):
        from . import youtube as ytmod
        # 代理仅用于 YouTube；国内平台直连，否则会被代理拖垮或 IP 归属地异常
        proxy = (self.settings.get("youtube_proxy") or "").strip() or None if ep.get("type") == "youtube" else None
        cookiefile = (self.settings.get("vod_cookiefile") or "").strip() or None
        from_browser = (self.settings.get("cookies_from_browser") or "").strip() or None
        url = ep.get("url") or ep.get("id")
        only_audio = bool(self.task.get("only_audio"))
        height = int(self.task.get("quality") or 0)
        if height not in (144, 240, 360, 480, 720, 1080, 1440, 2160, 4320):
            height = 0  # bilibili qn values or 0 → best available
        self._status("正在获取视频流信息（{}）".format(self.task.get("quality_desc") or "最高可用"))
        self._yt_totals = {}
        self._yt_done = {}

        def hook(d):
            self._check_control()
            status = d.get("status")
            fn = d.get("filename") or ""
            if not fn:
                return
            if status == "downloading":
                total = int(d.get("total_bytes") or d.get("total_bytes_estimate") or 0)
                if total:
                    self._yt_totals[fn] = total
                self._yt_done[fn] = int(d.get("downloaded_bytes") or 0)
            elif status == "finished":
                self._yt_totals[fn] = int(d.get("total_bytes") or self._yt_totals.get(fn)
                                          or d.get("downloaded_bytes") or 0)
                self._yt_done[fn] = self._yt_totals[fn]
            self._emit_progress(sum(self._yt_done.values()), sum(self._yt_totals.values()))

        opts = ytmod.download_opts(
            url, height=height, only_audio=only_audio, proxy=proxy,
            out_dir=folder, base_name=base, ffmpeg_path=ffmpeg_binary(),
            cookiefile=cookiefile, cookies_from_browser=from_browser,
        )
        opts["progress_hooks"] = [hook]
        try:
            with ytmod.yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
        except ytmod.yt_dlp.utils.DownloadError as exc:
            raise RuntimeError(ytmod._friendly_error(exc))
        self._check_control()
        self._enter_protected_stage()
        files = []
        for rd in ((info or {}).get("requested_downloads") or []):
            fp = rd.get("filepath")
            if fp and os.path.isfile(fp) and os.path.getsize(fp) > 1024:
                files.append(fp)
        if not files:
            # fallback: newest non-temp file matching base
            for name in sorted(os.listdir(folder), reverse=True):
                if name.startswith(base + ".") and not name.endswith((".part", ".ytdl", ".temp", ".tmp")):
                    fp = os.path.join(folder, name)
                    if os.path.isfile(fp) and os.path.getsize(fp) > 1024:
                        files.append(fp)
        if not files:
            raise RuntimeError("下载完成但未找到输出文件")
        self.output_files.extend(files)
        self._emit_progress(force=True)

    def _run_youget(self, folder, base, ep):
        """优酷 you-get 兜底：探测 → 选流 → m3u8 走 ffmpeg，直连走分片引擎。"""
        from . import cnvideo
        self._status("正在获取优酷流信息（you-get 兜底通道）")
        probe = cnvideo.youku_probe(ep.get("url") or ep.get("id"))
        height = int(self.task.get("quality") or 0)
        if height not in (144, 240, 360, 480, 720, 1080, 1440, 2160, 4320):
            height = 0
        stream = cnvideo.select_stream(probe["options"], height)
        self._status("已选择画质：{}".format(stream["label"]))
        out_path = os.path.join(folder, base + ".mp4")
        headers = {"Referer": cnvideo.site_referer(ep.get("platform") or "youku")}
        if stream["m3u8"]:
            self._download_hls(stream["m3u8"], out_path, stream["size"],
                               ep.get("duration"), headers)
        elif stream["src"]:
            urls = stream["src"]
            total = sum(self._probe_size(u) for u in urls)
            self._emit_progress(0, total, force=True)
            seg_paths = []
            done = 0
            for i, u in enumerate(urls):
                ext = ".mp4" if ".mp4" in u.split("?")[0].lower() else ".flv"
                p = os.path.join(folder, "{}_seg{}{}".format(base, i + 1, ext))
                done += self._download_stream(u, p, "video", total, done, headers=headers)
                seg_paths.append(p)
            self._check_control()
            self._enter_protected_stage()
            if len(seg_paths) == 1:
                os.replace(seg_paths[0], out_path)
            else:
                self._concat_segments(seg_paths, out_path)
                for p in seg_paths:
                    self._cleanup(p)
        else:
            raise RuntimeError("优酷未返回可下载的流地址")
        self._check_control()
        self._enter_protected_stage()
        if not os.path.isfile(out_path) or os.path.getsize(out_path) < 1024:
            raise RuntimeError("下载完成但输出文件异常")
        self.output_files.append(out_path)
        self._emit_progress(force=True)

    def _download_hls(self, m3u8_url, out_path, est_size, duration_s, headers=None):
        """Download an HLS playlist via ffmpeg with progress mapping."""
        import re as _re
        self._status("正在通过 ffmpeg 下载 HLS 分段")
        tmp_out = out_path + ".hls.mp4"
        self._cleanup(tmp_out)
        cmd = [ffmpeg_binary(), "-y", "-hide_banner", "-loglevel", "error",
               "-progress", "pipe:1", "-nostats",
               "-headers", "\r\n".join("{}: {}".format(k, v) for k, v in (headers or {}).items()) + "\r\n",
               "-i", m3u8_url, "-c", "copy", "-bsf:a", "aac_adtstoasc",
               "-movflags", "+faststart", tmp_out]
        kwargs = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
        if sys.platform != "linux":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        proc = subprocess.Popen(cmd, **kwargs)
        with self._process_lock:
            self._process = proc
        duration = max(1.0, float(duration_s or 0)) if duration_s else 0.0
        total = int(est_size or 0)
        try:
            for raw in proc.stdout:
                self._check_control()
                line = raw.decode("utf-8", errors="ignore").strip()
                if line.startswith("out_time_ms=") or line.startswith("out_time_us="):
                    try:
                        micros = int(line.split("=", 1)[1])
                    except ValueError:
                        continue
                    if duration > 0 and total > 0:
                        self._emit_progress(min(total, int(micros / 1e6 / duration * total)), total)
            _, stderr = proc.communicate()
        finally:
            with self._process_lock:
                self._process = None
        self._check_control()
        if proc.returncode != 0:
            detail = (stderr or b"").decode("utf-8", errors="ignore").strip()
            raise RuntimeError("HLS 下载失败：{}".format(detail[:300] or "返回码 {}".format(proc.returncode)))
        os.replace(tmp_out, out_path)

    # ---- media dispatch ----------------------------------------------
    def _dispatch(self, get_url, folder, base):
        dash = get_url.get("dash")
        durls = get_url.get("durls") or get_url.get("durl") or []
        temp = self.task.get("temp_name") or "{}_{}".format(base, os.getpid())
        if dash and (dash.get("video") or dash.get("audio")):
            self._download_dash(dash, folder, base, temp)
        elif durls:
            self._download_durls(durls, folder, base, temp)
        else:
            raise RuntimeError("接口未返回可用的音视频流（可能是未购买或清晰度不可用）")

    def _select_dash_video(self, videos):
        videos = [v for v in videos if v.get("baseUrl") or v.get("base_url")]
        videos.sort(key=lambda x: x.get("id", 0), reverse=True)
        want_quality = int(self.task.get("quality") or 0)
        qualities = [int(v["id"]) for v in videos]
        if want_quality > 0:
            q = max((x for x in qualities if x <= want_quality), default=min(qualities))
        else:
            q = max(qualities)
        candidates = [v for v in videos if int(v["id"]) == q]
        codec = self.task.get("codec")
        if codec:
            for v in candidates:
                if int(v.get("codecid", 0)) == int(codec):
                    chosen = v
                    break
            else:
                chosen = candidates[0]
        else:
            chosen = candidates[0]
        want_desc = self.task.get("quality_desc") or "最高可用"
        if want_quality and q != want_quality:
            self._status("所选画质不可用，已自动降至可用最高档 qn{}（请求：{}）".format(q, want_desc))
        else:
            self._status("已选定画质 qn{}".format(q))
        return chosen

    def _select_dash_audio(self, dash):
        special = self.task.get("special_audio")
        if special == "flac":
            a = ((dash.get("flac") or {}).get("audio") or {})
            if a.get("baseUrl") or a.get("base_url"):
                return a, "flac"
        if special == "dolby":
            items = (dash.get("dolby") or {}).get("audio") or []
            if items and (items[0].get("baseUrl") or items[0].get("base_url")):
                return items[0], "m4a"
        audios = [a for a in (dash.get("audio") or []) if a.get("baseUrl") or a.get("base_url")]
        audios.sort(key=lambda x: x.get("bandwidth", 0), reverse=True)
        return (audios[0], "m4a") if audios else (None, "m4a")

    def _download_dash(self, dash, folder, base, temp):
        only_audio = bool(self.task.get("only_audio"))
        video_stream = None if only_audio else self._select_dash_video(dash.get("video") or [])
        audio_stream, audio_ext = self._select_dash_audio(dash)
        if audio_stream is None and only_audio:
            raise RuntimeError("当前视频没有可下载的音频流")
        if video_stream is None and not only_audio:
            raise RuntimeError("当前视频没有可下载的视频流")

        v_url = (video_stream or {}).get("baseUrl") or (video_stream or {}).get("base_url")
        a_url = (audio_stream or {}).get("baseUrl") or (audio_stream or {}).get("base_url")
        v_tmp = os.path.join(folder, "{}_temp.mp4".format(temp))
        a_tmp = os.path.join(folder, "{}_temp.{}".format(temp, audio_ext))

        total = 0
        if v_url:
            total += self._probe_size(v_url)
        if a_url:
            total += self._probe_size(a_url)
        self._emit_progress(0, total, force=True)
        done = 0

        if v_url:
            done += self._download_stream(v_url, v_tmp, "video", total, done)
        self._check_control()
        if a_url:
            done += self._download_stream(a_url, a_tmp, "audio", total, done)
        self._check_control()
        self._enter_protected_stage()

        if v_url and a_url:
            out = os.path.join(folder, base + ".mp4")
            self._merge_dash(v_tmp, a_tmp, out, audio_ext)
            if self.task.get("reserve_audio"):
                reserved = os.path.join(folder, base + "." + audio_ext)
                os.replace(a_tmp, reserved)
                self.output_files.append(reserved)
            self._cleanup(v_tmp, a_tmp)
            self.output_files.append(out)
        elif v_url:
            out = os.path.join(folder, base + ".mp4")
            os.replace(v_tmp, out)
            self.output_files.append(out)
        elif a_url:
            out = os.path.join(folder, base + "." + audio_ext)
            os.replace(a_tmp, out)
            self.output_files.append(out)
        self._cleanup_checkpoints(folder, temp)

    def _download_durls(self, durls, folder, base, temp):
        if self.task.get("only_audio"):
            raise RuntimeError("FLV/MP4 直连格式暂不支持仅下载音频，请取消该选项")
        durls = sorted(durls, key=lambda x: x.get("order") or x.get("quality") or 0)
        want_quality = int(self.task.get("quality") or 0)
        if want_quality > 0 and len(durls) > 1 and all(x.get("quality") for x in durls):
            # Multi-quality list (durls): pick the closest available tier.
            qs = [int(x.get("quality") or 0) for x in durls]
            q = max((x for x in qs if x <= want_quality), default=min(qs))
            durls = [x for x in durls if int(x.get("quality") or 0) == q]
        # Single-quality durl responses carry the quality only at the top
        # level (segments have no quality key); the API already returned the
        # only fetchable tier, so keep it as-is.
        urls = []
        for item in durls:
            segs = item.get("durl") or ([item] if item.get("url") else [])
            urls.extend(s["url"] for s in segs if s.get("url"))
        if not urls:
            raise RuntimeError("未找到可用的分段链接")
        total = sum(self._probe_size(u) for u in urls)
        self._emit_progress(0, total, force=True)
        seg_paths = []
        done = 0
        for i, u in enumerate(urls):
            ext = ".mp4" if ".mp4" in u.split("?")[0].lower() else ".flv"
            p = os.path.join(folder, "{}_seg{}{}".format(temp, i + 1, ext))
            done += self._download_stream(u, p, "video", total, done)
            seg_paths.append(p)
        self._check_control()
        self._enter_protected_stage()
        first_ext = os.path.splitext(seg_paths[0])[1]
        final_ext = ".mp4" if (first_ext == ".mp4" or self.settings.get("convert_flv_to_mp4", True)) else ".flv"
        out = os.path.join(folder, base + final_ext)
        if len(seg_paths) == 1:
            os.replace(seg_paths[0], out)
        else:
            self._concat_segments(seg_paths, out)
            for p in seg_paths:
                self._cleanup(p)
        self._cleanup_checkpoints(folder, temp)
        self.output_files.append(out)

    # ---- HTTP & chunking ---------------------------------------------
    def _probe_size(self, url, headers=None):
        for attempt in range(3):
            self._check_control()
            headers = dict(headers or _HEADERS)
            headers["Range"] = "bytes=0-0"
            try:
                with urlopen(Request(url, headers=headers, method="GET"), timeout=_NET_TIMEOUT) as resp:
                    status = getattr(resp, "status", resp.getcode())
                    cr = _parse_content_range(resp.headers.get("Content-Range", ""))
                    if status == 206 and cr and cr[2]:
                        return int(cr[2])
                    cl = resp.headers.get("Content-Length")
                    if status == 200 and cl:
                        return int(cl)
                    raise MediaUnavailable("服务器未返回文件大小", refresh=True)
            except HTTPError as err:
                try:
                    code = err.code
                finally:
                    err.close()
                raise MediaUnavailable("媒体链接返回状态码 {}".format(code), refresh=code in (401, 403, 404, 410, 416))
            except (DownloadPaused, DownloadCancelled):
                raise
            except Exception as err:
                if not _is_network_error(err):
                    raise
                self._status("探测流信息失败，重试 {}".format(attempt + 1))
                self._delay(0.8)
        raise MediaUnavailable("无法获取媒体流大小", refresh=True)

    def _download_stream(self, url, path, kind, total_base, done_base, headers=None):
        site_headers = dict(headers or _HEADERS)
        size = self._probe_size(url, headers=site_headers)
        ckpt_path = path + ".ckpt"
        valid, ckpt = self._load_checkpoint(ckpt_path, url, size)
        chunk_threads = max(1, min(8, int(self.settings.get("chunk_threads", 4))))
        chunk_size = max(_CHUNK_MIN, min(_CHUNK_MAX, math.ceil(size / max(1, chunk_threads * 4))))
        if not valid:
            ckpt = {
                "url": url, "size": size, "chunk_size": chunk_size,
                "ranges": self._make_ranges(size, chunk_size),
            }
        ranges = ckpt["ranges"]
        if not valid or not os.path.exists(path) or os.path.getsize(path) != size:
            with open(path, "wb") as f:
                f.truncate(size)
        self._save_checkpoint(ckpt_path, ckpt)

        stream_done_base = sum(r[2] for r in ranges)
        self._emit_progress(done_base + stream_done_base, total_base, force=True)
        state_lock = threading.Lock()
        self._fallback_single.clear()
        error_box = []

        def worker(index):
            try:
                with state_lock:
                    start, end, done = ranges[index]
                if done >= end - start:
                    return
                while True:
                    self._check_control()
                    if self._fallback_single.is_set():
                        return
                    with state_lock:
                        start, end, done = ranges[index]
                        if done >= end - start:
                            return
                        pos = start + done
                        ranges[index][2] = done
                    req_headers = dict(site_headers)
                    req_headers["Range"] = "bytes={}-{}".format(pos, end - 1)
                    for retry in range(3):
                        try:
                            with urlopen(Request(url, headers=req_headers, method="GET"), timeout=_NET_TIMEOUT) as resp:
                                status = getattr(resp, "status", resp.getcode())
                                if status == 206:
                                    cr = _parse_content_range(resp.headers.get("Content-Range", ""))
                                    if not cr or cr[0] != pos:
                                        raise MediaUnavailable("服务器返回了无效的分片范围", refresh=True)
                                    with open(path, "r+b") as f:
                                        f.seek(pos)
                                        while True:
                                            self._check_control()
                                            buf = resp.read(128 * 1024)
                                            if not buf:
                                                break
                                            f.write(buf)
                                            with state_lock:
                                                ranges[index][2] += len(buf)
                                                current = sum(r[2] for r in ranges)
                                            self._emit_progress(done_base + current, total_base)
                                    return
                                if status == 200:
                                    self._fallback_single.set()
                                    return
                                raise MediaUnavailable("分片请求状态码 {}".format(status), refresh=status in (401, 403, 404, 410))
                        except (DownloadPaused, DownloadCancelled, MediaUnavailable):
                            raise
                        except HTTPError as err:
                            try:
                                code = err.code
                            finally:
                                err.close()
                            if code in (401, 403, 404, 410, 416):
                                raise MediaUnavailable("分片请求状态码 {}".format(code), refresh=True)
                            if retry == 2:
                                raise MediaUnavailable("分片请求失败 {}".format(code), refresh=True)
                            self._delay(0.6)
                        except Exception as err:
                            if not _is_network_error(err):
                                raise
                            if retry == 2:
                                raise MediaUnavailable("网络中断：{}".format(err), refresh=False)
                            self._delay(0.6)
                    return
            except BaseException as exc:
                with state_lock:
                    error_box.append(exc)

        last_save = 0.0
        try:
            with ThreadPoolExecutor(max_workers=min(chunk_threads, len(ranges))) as pool:
                futures = [pool.submit(worker, i) for i in range(len(ranges))]
                while any(not f.done() for f in futures):
                    self._check_control()
                    now = time.monotonic()
                    if now - last_save >= 0.4:
                        with state_lock:
                            self._save_checkpoint(ckpt_path, ckpt)
                        last_save = now
                    time.sleep(0.05)
                for f in futures:
                    f.result()
        except (DownloadPaused, DownloadCancelled, Exception):
            with state_lock:
                self._save_checkpoint(ckpt_path, ckpt)
            raise
        if error_box:
            with state_lock:
                self._save_checkpoint(ckpt_path, ckpt)
            exc = error_box[0]
            if isinstance(exc, (DownloadPaused, DownloadCancelled)):
                raise exc
            raise exc

        if self._fallback_single.is_set():
            self._status("服务器不支持分片，切换单流下载")
            with open(path, "wb"):
                pass
            self._download_single(url, path, total_base, done_base)

        actual = os.path.getsize(path)
        if actual != size:
            raise MediaUnavailable("文件不完整：{} / {}".format(naming.format_size(actual), naming.format_size(size)), refresh=True)
        self._cleanup(ckpt_path)
        return size

    @staticmethod
    def _make_ranges(size, chunk_size):
        ranges = []
        pos = 0
        while pos < size:
            end = min(size, pos + chunk_size)
            ranges.append([pos, end, 0])
            pos = end
        return ranges

    @staticmethod
    def _load_checkpoint(path, url, size):
        if not os.path.isfile(path):
            return False, None
        try:
            with open(path, "r", encoding="utf-8") as f:
                ck = json.load(f)
            if ck.get("url") != url or int(ck.get("size", -1)) != int(size):
                return False, None
            ranges = ck.get("ranges") or []
            if not ranges or ranges[0][0] != 0 or ranges[-1][1] != size:
                return False, None
            return True, ck
        except (OSError, ValueError, KeyError, TypeError):
            return False, None

    @staticmethod
    def _save_checkpoint(path, ckpt):
        tmp = path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(ckpt, f)
            os.replace(tmp, path)
        except OSError:
            pass

    @staticmethod
    def _cleanup(*paths):
        for path in paths:
            try:
                if path and os.path.isfile(path):
                    os.remove(path)
            except OSError:
                pass

    def _cleanup_checkpoints(self, folder, temp):
        for name in os.listdir(folder):
            if name.startswith(temp) and (name.endswith(".ckpt") or name.endswith(".ckpt.tmp")):
                self._cleanup(os.path.join(folder, name))

    def _download_single(self, url, path, total_base, done_base):
        for retry in range(3):
            self._check_control()
            try:
                with urlopen(Request(url, headers=_HEADERS, method="GET"), timeout=_NET_TIMEOUT) as resp:
                    written = 0
                    with open(path, "wb") as f:
                        while True:
                            self._check_control()
                            buf = resp.read(128 * 1024)
                            if not buf:
                                break
                            f.write(buf)
                            written += len(buf)
                            self._emit_progress(done_base + written, total_base)
                    return
            except (DownloadPaused, DownloadCancelled):
                raise
            except Exception as err:
                if retry == 2 or not _is_network_error(err):
                    raise MediaUnavailable("单流下载失败：{}".format(err), refresh=False)
                self._delay(0.8)

    # ---- merge & danmaku ---------------------------------------------
    def _run_ffmpeg(self, args):
        cmd = [ffmpeg_binary(), "-y", "-hide_banner", "-loglevel", "error"] + args
        self._status("正在合并音视频")
        kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.PIPE}
        if sys.platform != "linux":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        proc = subprocess.Popen(cmd, **kwargs)
        with self._process_lock:
            self._process = proc
        try:
            _, stderr = proc.communicate()
        finally:
            with self._process_lock:
                self._process = None
        self._check_control()
        if proc.returncode != 0:
            detail = (stderr or b"").decode("utf-8", errors="ignore").strip()
            raise RuntimeError("ffmpeg 合并失败：{}".format(detail[:300] or "返回码 {}".format(proc.returncode)))

    def _merge_dash(self, video_path, audio_path, out_path, audio_ext):
        tmp_out = out_path + ".merging.mp4"
        self._cleanup(tmp_out)
        args = ["-i", video_path, "-i", audio_path, "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", tmp_out]
        self._run_ffmpeg(args)
        if not os.path.isfile(tmp_out) or os.path.getsize(tmp_out) < 1024:
            # FLAC or unusual codec: re-encode audio to AAC in MP4
            self._cleanup(tmp_out)
            self._status("重新编码音轨以兼容 MP4")
            self._run_ffmpeg(["-i", video_path, "-i", audio_path, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", tmp_out])
        os.replace(tmp_out, out_path)

    def _concat_segments(self, seg_paths, out_path):
        list_path = out_path + ".concat.txt"
        with open(list_path, "w", encoding="utf-8") as f:
            for p in seg_paths:
                f.write("file '{}'\n".format(p.replace("'", "'\\''")))
        tmp_out = out_path + ".merging.mp4"
        self._cleanup(tmp_out)
        try:
            self._run_ffmpeg(["-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", "-movflags", "+faststart", tmp_out])
            if not os.path.isfile(tmp_out) or os.path.getsize(tmp_out) < 1024:
                raise RuntimeError("分段合并结果为空")
            os.replace(tmp_out, out_path)
        finally:
            self._cleanup(list_path)
            self._cleanup(tmp_out)

    def _save_danmaku(self, folder, base, cid):
        self._status("正在下载弹幕")
        out = os.path.join(folder, base + ".ass")
        try:
            xml = danmaku_api.get_danmaku_xml(cid)
            ass = convertMain(xml, 852, 480, text_opacity=0.6)
            with open(out, "w", encoding="utf-8") as f:
                f.write(ass)
            self.output_files.append(out)
        except Exception as exc:
            self._status("弹幕下载失败，已跳过：{}".format(exc))
