"""Headless JSON CLI for 视频下载器 (MGX Edition)."""
import argparse
import json
import os
import sys

import config
from core import course, naming, parser, resolver, task_factory, youtube
from core.engine import Callbacks, DownloadTask, RESULT_COMPLETED, RESULT_SKIPPED

config.enable_memory_mode()


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def parse_episodes(spec, total):
    if not spec or spec.lower() in ("all", "*"):
        return list(range(total))
    chosen = set()
    for block in spec.replace(" ", "").split(","):
        if not block:
            continue
        if "-" in block:
            a, b = block.split("-", 1)
            lo, hi = int(a), int(b)
            if lo < 1 or hi > total or lo > hi:
                raise ValueError("选集范围越界：{}".format(block))
            chosen.update(range(lo - 1, hi))
        else:
            n = int(block)
            if n < 1 or n > total:
                raise ValueError("选集越界：{}".format(n))
            chosen.add(n - 1)
    return sorted(chosen)


def build_parser():
    p = argparse.ArgumentParser(prog="BiliDownloader --headless", description="BiliDownloader MGX Edition CLI")
    p.add_argument("--mode", choices=["download", "courses"], default="download")
    p.add_argument("--url", help="B 站 / YouTube / 腾讯视频 / 爱奇艺 / 芒果TV / 优酷 链接或编号")
    p.add_argument("--info", action="store_true", help="输出标题、UP 主、简介等基本信息")
    p.add_argument("--list-episodes", action="store_true", help="输出分集列表")
    p.add_argument("--list-formats", action="store_true", help="输出可用画质 / 音轨 / AI 语言")
    p.add_argument("--course-list", action="store_true", help="输出当前账号已购课程列表")
    p.add_argument("--download", action="store_true", help="实际执行下载")
    p.add_argument("--path", help="下载保存目录（须已存在）")
    p.add_argument("--episodes", default="all", help="选集，例如 1-3,5（默认 all）")
    p.add_argument("--quality", type=int, default=127,
                   help="B 站目标画质 qn（默认最高可用）；YouTube 用分辨率高度，如 1080 / 720")
    p.add_argument("--codec", type=int, default=7, help="视频编码 codecid：7=AVC, 12=HEVC, 13=AV1")
    p.add_argument("--proxy", default=None, help="代理地址（YouTube 等境外源），例如 http://127.0.0.1:7890")
    p.add_argument("--cookies-file", default=None, help="会员 Cookie 文件（Netscape cookies.txt），用于国内平台会员内容")
    p.add_argument("--cookies-browser", default=None,
                   choices=["edge", "chrome", "firefox", "chromium", "brave"],
                   help="从本机浏览器读取会员 Cookie（与 --cookies-file 二选一）")
    p.add_argument("--danmaku", choices=["true", "false"], default=None)
    p.add_argument("--audio-only", choices=["true", "false"], default=None)
    p.add_argument("--chunk-threads", type=int, default=None, help="单流分片线程数 1~8")
    p.add_argument("--skip-existing", choices=["true", "false"], default=None)
    return p


def run(args):
    parser_cli = build_parser()
    ns = parser_cli.parse_args(args)
    settings = config.get_all()

    if ns.chunk_threads is not None:
        settings["chunk_threads"] = max(1, min(8, ns.chunk_threads))
    if ns.skip_existing is not None:
        settings["skip_existing"] = ns.skip_existing == "true"
    if ns.proxy is not None:
        settings["youtube_proxy"] = ns.proxy
    if ns.cookies_file is not None:
        settings["vod_cookiefile"] = ns.cookies_file
    if ns.cookies_browser is not None:
        settings["cookies_from_browser"] = ns.cookies_browser
    if ns.danmaku is not None:
        settings["saveDanmaku"] = ns.danmaku == "true"
    if ns.audio_only is not None:
        settings["download_audio_only"] = ns.audio_only == "true"
    if ns.path:
        if not os.path.isdir(ns.path):
            emit({"ok": False, "error": "下载目录不存在：{}".format(ns.path)})
            return 1
        settings["downloadPath"] = ns.path

    passport = config.get_passport()

    # Purchased course list
    if ns.course_list or ns.mode == "courses":
        try:
            items = course.get_all_purchased_courses(passport)
            emit({"ok": True, "courses": [
                {
                    "season_id": it.get("id"),
                    "title": it.get("title"),
                    "sub_title": it.get("sub_title"),
                    "update_info": it.get("update_info"),
                    "cover": it.get("cover"),
                    "status": it.get("status"),
                }
                for it in items
            ], "count": len(items)})
            return 0
        except Exception as exc:
            emit({"ok": False, "error": str(exc)})
            return 1

    if not ns.url:
        emit({"ok": False, "error": "请提供 --url，或使用 --course-list"})
        return 1
    if not (ns.info or ns.list_episodes or ns.list_formats or ns.download):
        emit({"ok": False, "error": "请至少指定 --info / --list-episodes / --list-formats / --download"})
        return 1

    src = parser.parse(ns.url)
    if src is None:
        emit({"ok": False, "error": "无法识别链接或编号：{}".format(ns.url)})
        return 1
    try:
        info = resolver.resolve(src, passport)
    except Exception as exc:
        emit({"ok": False, "error": str(exc)})
        return 1

    episodes = info.get("episodes") or []
    if ns.info:
        emit({"ok": True, "event": "info", "kind": info["kind"], "title": info["title"],
              "subtitle": info.get("subtitle", ""), "cover": info.get("cover", ""),
              "uploader": info.get("uploader", ""), "season_id": info.get("season_id"),
              "payed": info.get("payed", True), "episode_count": len(episodes),
              "warnings": info.get("warnings", [])})
    if ns.list_episodes:
        emit({"ok": True, "event": "episodes", "episodes": [
            {"index": e.get("page", i + 1), "title": e.get("name"), "cid": e.get("cid"),
             "aid": e.get("aid"), "ep_id": e.get("ep_id"), "type": e.get("type"),
             "status": e.get("status"), "duration": e.get("duration"), "notes": e.get("notes", "")}
            for i, e in enumerate(episodes)
        ]})
    if ns.list_formats and episodes:
        try:
            ep0 = episodes[0]
            if ep0.get("backend") == "youget":
                from core import cnvideo
                probe = cnvideo.youku_probe(ep0.get("url"))
                opts = cnvideo.quality_options_from_probe(probe)
                emit({"ok": True, "event": "formats", "source": "youku-youget",
                      "qualities": [{"height": h, "description": d} for h, d in opts]})
            elif ep0.get("type") in ("youtube", "vod"):
                opts = youtube.resolution_options_for_episode(
                    ep0,
                    settings.get("youtube_proxy") or None if ep0.get("type") == "youtube" else None,
                    settings.get("vod_cookiefile") or None,
                    settings.get("cookies_from_browser") or None)
                emit({"ok": True, "event": "formats",
                      "source": "youtube" if ep0.get("type") == "youtube" else "vod",
                      "qualities": [{"height": h, "description": d} for h, d in opts]})
            else:
                fnval = task_factory.compute_fnval(
                    bool(settings.get("ultra_resolution", True)),
                    bool(settings.get("pull_dolby_audio", True)),
                )
                pl = resolver.get_playurl(episodes[0], fnval, None, passport)
                emit({"ok": True, "event": "formats",
                      "qualities": [{"quality": q, "description": d} for q, d in resolver.quality_options(pl)],
                      "special_audio": resolver.special_audio_options(pl),
                      "ai_language": resolver.ai_language_options(pl)})
        except Exception as exc:
            emit({"ok": False, "error": "获取可用格式失败：{}".format(exc)})
            return 1

    if ns.download:
        try:
            indices = parse_episodes(ns.episodes, len(episodes))
        except (ValueError, TypeError) as exc:
            emit({"ok": False, "error": str(exc)})
            return 1
        selected = [episodes[i] for i in indices]
        tasks = task_factory.build_download_tasks(
            info, selected, settings, quality=ns.quality, codec=ns.codec,
            quality_desc="qn{}".format(ns.quality),
            only_audio=None if ns.audio_only is None else ns.audio_only == "true",
            save_danmaku=None if ns.danmaku is None else ns.danmaku == "true",
        )
        failed = False
        for task in tasks:
            holder = {}

            class CB(Callbacks):
                def on_finished(self, result, message=""):
                    holder["result"] = result
                    holder["message"] = message

            worker = DownloadTask(task, settings, CB(), lambda: passport)
            worker.start()
            worker.join()
            ok = holder.get("result") in (RESULT_COMPLETED, RESULT_SKIPPED)
            emit({"ok": ok, "event": "download", "status": holder.get("result", "failed"),
                  "title": (task["episode"].get("name") or ""),
                  "files": worker.output_files,
                  "message": holder.get("message", "")})
            if not ok:
                failed = True
        return 1 if failed else 0
    return 0


def main(argv=None):
    return run(argv if argv is not None else sys.argv[1:])
