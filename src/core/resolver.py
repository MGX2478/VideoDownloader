"""Resolve a ParsedSource into normalized title, cover and episode list."""
import config as _config
from . import batch, course, youtube
from .api_common import BiliApiError
from .parser import (
    KIND_BANGUMI, KIND_COLLECTION, KIND_COURSE, KIND_FAVORITES,
    KIND_PURCHASED_LIST, KIND_SPACE, KIND_VIDEO, KIND_VOD, KIND_YOUTUBE,
)
from vendor.Lib.bili_api import bangumi as bangumi_api, video as video_api


class ResolveError(Exception):
    pass


def _video_info(bvid=None, aid=None):
    if bvid:
        return video_api.get_video_info(bvid=bvid)
    return video_api.get_video_info(aid=int(aid))


def resolve_video(source, passport=None):
    ident = source.value
    is_bvid = source.extra.get("id_type") == "bvid"
    try:
        info = _video_info(bvid=ident if is_bvid else None, aid=None if is_bvid else ident)
    except Exception as exc:
        raise ResolveError("获取视频信息失败：{}".format(exc))
    pages = info.get("pages") or []
    if not pages:
        pages = [{"cid": info["cid"], "page": 1, "part": info["title"]}]
    episodes = []
    for p in pages:
        episodes.append({
            "page": int(p.get("page") or len(episodes) + 1),
            "name": p.get("part") or info["title"],
            "title": info["title"],
            "id": ident,
            "isbvid": is_bvid,
            "aid": info.get("aid"),
            "ep_id": None,
            "cid": p.get("cid"),
            "type": "video",
            "duration": p.get("duration"),
            "status": 1,
            "notes": "",
        })
    return {
        "kind": KIND_VIDEO,
        "title": info["title"],
        "subtitle": info.get("desc", ""),
        "cover": info.get("pic", ""),
        "uploader": info.get("owner", {}).get("name", ""),
        "season_id": None,
        "payed": True,
        "episodes": episodes,
        "warnings": [],
    }


def resolve_bangumi(source, passport=None):
    id_type = source.extra.get("id_type", "")
    kwargs = {}
    if id_type == "media_id":
        kwargs["media_id"] = int(source.value)
    elif id_type == "season_id":
        kwargs["season_id"] = int(source.value)
    else:
        kwargs["ep_id"] = int(source.value)
    try:
        data = bangumi_api.get_bangumi_detailed_info(**kwargs)
    except Exception as exc:
        raise ResolveError("获取番剧信息失败：{}".format(exc))
    media = data["info"]["media"]
    detail = data["data"]
    title = media.get("title", "未命名番剧")
    cover = media.get("cover", "")
    desc = detail.get("evaluate", "") or media.get("evaluate", "")
    episodes = []
    for idx, ep in enumerate(detail.get("episodes") or []):
        episodes.append({
            "page": int(ep.get("episode_id") or idx + 1),
            "name": (ep.get("title") or "") + "-" + (ep.get("long_title") or ""),
            "title": title,
            "id": ep.get("bvid") or str(ep.get("aid") or ""),
            "isbvid": bool(ep.get("bvid")),
            "aid": ep.get("aid"),
            "ep_id": ep.get("id"),
            "cid": ep.get("cid"),
            "type": "bangumi",
            "duration": None,
            "status": 1,
            "notes": "预告" if ep.get("is_preview") else "",
        })
    return {
        "kind": KIND_BANGUMI,
        "title": title,
        "subtitle": desc,
        "cover": cover,
        "uploader": detail.get("staff", "") or media.get("up_info", {}).get("uname", ""),
        "season_id": detail.get("season_id"),
        "payed": True,
        "episodes": episodes,
        "warnings": [],
    }


def resolve_course(source, passport=None):
    id_type = source.extra.get("id_type", "season_id")
    kwargs = {"season_id": int(source.value)} if id_type == "season_id" else {"ep_id": int(source.value)}
    data = None
    try:
        data = course.get_course_season(passport=passport, **kwargs)
    except BiliApiError as err:
        if source.extra.get("ambiguous"):
            # ss/ep without cheese context might be a bangumi season/episode
            try:
                return resolve_bangumi(source, passport)
            except ResolveError:
                pass
        if err.code in (-404, -400):
            ssr = None
            if kwargs.get("season_id"):
                ssr = course.get_course_ssr_state(kwargs["season_id"])
            if ssr:
                data = (ssr.get("index") or {}).get("viewInfo") or ssr.get("viewInfo")
        if data is None:
            raise ResolveError(str(err))

    season_id = data.get("season_id")
    eps = data.get("episodes") or []
    ep_page = data.get("episode_page") or {}
    total = int(ep_page.get("total") or len(eps))
    if season_id and len(eps) < total:
        try:
            eps = course.get_course_episodes(season_id, passport=passport)
        except Exception:
            pass

    status = course.course_user_status(data)
    payed = status["payed"]
    warnings = []
    if not payed:
        warnings.append("当前账号未购买本课程，仅可下载试看/免费课时；请登录已购买该课程的账号")
    if passport is None:
        warnings.append("未登录 B 站账号，720P 以上清晰度与已购课时可能无法获取")

    episodes = []
    for ep in eps:
        ep_status = int(ep.get("status") or 0)
        locked = ep_status != 1 and not payed
        episodes.append({
            "page": int(ep.get("index") or len(episodes) + 1),
            "name": ep.get("title") or "第{}节".format(len(episodes) + 1),
            "title": data.get("title", "未命名课程"),
            "id": str(ep.get("aid") or ""),
            "isbvid": False,
            "aid": ep.get("aid"),
            "ep_id": ep.get("id"),
            "cid": ep.get("cid"),
            "type": "course",
            "duration": ep.get("duration"),
            "status": ep_status,
            "notes": "试看/免费" if ep_status == 1 and not payed else ("未购买" if locked else ""),
        })
    return {
        "kind": KIND_COURSE,
        "title": data.get("title", "未命名课程"),
        "subtitle": data.get("subtitle", "") or (data.get("brief") or {}).get("content", ""),
        "cover": data.get("cover", ""),
        "uploader": (data.get("up_info") or {}).get("uname", ""),
        "season_id": season_id,
        "payed": payed,
        "episodes": episodes,
        "warnings": warnings,
    }


def resolve_favorites(source, passport=None):
    fid = source.extra.get("fid")
    if not fid:
        folders = batch.get_favorite_folders(source.value or 1, passport)
        if not folders:
            raise ResolveError("未找到可用的收藏夹，请打开具体收藏夹链接（含 fid 参数）")
        fid = folders[0]["id"]
    try:
        info = batch.get_favorite_folder_info(fid, passport) or {}
    except Exception:
        info = {}
    try:
        medias = batch.get_all_favorite_items(fid, passport)
    except Exception as exc:
        raise ResolveError("获取收藏夹内容失败：{}".format(exc))
    if not medias:
        raise ResolveError("收藏夹为空或无权访问（私有收藏夹需登录对应账号）")
    title = info.get("title") or "收藏夹 {}".format(fid)
    episodes = [_as_episode_batch(m, i + 1, title) for i, m in enumerate(medias)]
    return {
        "kind": KIND_FAVORITES, "title": title,
        "subtitle": "{} 个视频".format(len(episodes)),
        "cover": "", "uploader": "", "season_id": None, "payed": True,
        "episodes": episodes,
        "warnings": ["批量解析仅列出条目，下载时会自动补全各视频 cid"],
    }


def resolve_collection(source, passport=None):
    mid = source.extra.get("mid") or 0
    typ = source.extra.get("type", "collection")
    cid = source.value
    archives = []
    title = "合集 {}".format(cid)
    try:
        if typ == "series":
            for pn in range(1, 50):
                d = batch.get_series_archives(mid, cid, pn=pn, ps=30, passport=passport)
                archives.extend(d.get("archives") or [])
                page = d.get("page") or {}
                if not page.get("next") and len(archives) >= int(page.get("total") or 0):
                    break
                if len(archives) >= int(page.get("total") or 0) or not (d.get("archives") or []):
                    break
        else:
            for pn in range(1, 50):
                d = batch.get_collection_archives(mid, cid, page_num=pn, page_size=30, passport=passport)
                archives.extend(d.get("archives") or [])
                if not (d.get("archives") or []):
                    break
                meta = d.get("meta") or {}
                if len(archives) >= int(meta.get("total") or 0):
                    break
                page = d.get("page") or {}
                if page.get("next") is False:
                    break
    except Exception as exc:
        raise ResolveError("获取合集内容失败：{}".format(exc))
    if not archives:
        raise ResolveError("合集为空或无权访问")
    first = archives[0]
    title = (first.get("season") or {}).get("name") or first.get("title") or title
    episodes = [_as_episode_batch(a, i + 1, title) for i, a in enumerate(archives)]
    return {
        "kind": KIND_COLLECTION, "title": title,
        "subtitle": "{} 个视频".format(len(episodes)),
        "cover": (first.get("season") or {}).get("cover") or first.get("pic", ""),
        "uploader": (first.get("owner") or {}).get("name", ""),
        "season_id": None, "payed": True, "episodes": episodes,
        "warnings": ["批量解析仅列出条目，下载时会自动补全各视频 cid"],
    }


def resolve_space(source, passport=None):
    mid = source.value
    archives = []
    title = "UP 投稿 {}".format(mid)
    try:
        for pn in range(1, 50):
            d = batch.get_space_videos(mid, pn=pn, ps=30, passport=passport)
            vlist = ((d.get("data") or {}).get("list") or {}).get("vlist") or []
            archives.extend(vlist)
            if not vlist:
                break
            if len(archives) >= int(((d.get("data") or {}).get("page") or {}).get("count") or 0):
                break
    except Exception as exc:
        raise ResolveError("获取 UP 主投稿失败：{}".format(exc))
    if not archives:
        raise ResolveError("该 UP 主暂无公开投稿，或触发 B 站风控，请稍后重试/登录")
    title = (archives[0].get("owner") or {}).get("name") or title
    episodes = [_as_episode_batch(a, i + 1, title) for i, a in enumerate(archives)]
    return {
        "kind": KIND_SPACE, "title": title,
        "subtitle": "{} 个视频".format(len(episodes)),
        "cover": "", "uploader": title, "season_id": None, "payed": True,
        "episodes": episodes,
        "warnings": ["批量解析仅列出条目，下载时会自动补全各视频 cid"],
    }


def _as_episode_batch(item, page, parent_title):
    bvid = item.get("bvid")
    aid = item.get("aid") or item.get("id") or item.get("aid")
    return {
        "page": page,
        "name": item.get("title") or item.get("name") or "未命名视频",
        "title": parent_title,
        "id": bvid or str(aid or ""),
        "isbvid": bool(bvid),
        "aid": aid,
        "ep_id": None,
        "cid": item.get("cid"),
        "type": "video",
        "duration": item.get("duration"),
        "status": 1,
        "notes": "",
    }


def resolve_youtube(source, passport=None):
    proxy = _config.get("youtube_proxy", "") or None
    try:
        info = youtube.probe(source.value, proxy)
    except youtube.YouTubeError as exc:
        raise ResolveError(str(exc))
    except Exception as exc:
        raise ResolveError("YouTube 解析失败：{}".format(exc))

    if info["_type"] == "playlist":
        entries = info.get("entries") or []
        if not entries:
            raise ResolveError("YouTube 播放列表为空或无法访问")
        episodes = []
        for i, e in enumerate(entries):
            vid = e.get("id") or ""
            episodes.append({
                "page": i + 1,
                "name": e.get("title") or "第{}个视频".format(i + 1),
                "title": info.get("title") or "YouTube 播放列表",
                "id": vid,
                "type": "youtube",
                "url": e.get("webpage_url") or ("https://www.youtube.com/watch?v=" + vid),
                "duration": e.get("duration"),
                "status": 1,
                "notes": "",
            })
        cover = ""
        for e in entries[:5]:
            if e.get("thumbnail"):
                cover = e["thumbnail"]
                break
        return {
            "kind": KIND_YOUTUBE, "title": info.get("title") or "YouTube 播放列表",
            "subtitle": "播放列表 · {} 个视频".format(len(episodes)),
            "cover": cover, "uploader": info.get("uploader") or "",
            "season_id": None, "payed": True, "episodes": episodes,
            "warnings": ["播放列表较大时解析可能需要一些时间"],
        }

    watch_url = info.get("webpage_url") or source.value
    return {
        "kind": KIND_YOUTUBE,
        "title": info.get("title") or "未命名视频",
        "subtitle": "",
        "cover": info.get("thumbnail") or "",
        "uploader": info.get("uploader") or "",
        "season_id": None,
        "payed": True,
        "episodes": [{
            "page": 1,
            "name": info.get("title") or "未命名视频",
            "title": info.get("title") or "未命名视频",
            "id": info.get("id") or "",
            "type": "youtube",
            "url": watch_url,
            "duration": info.get("duration"),
            "status": 1,
            "notes": "",
        }],
        "warnings": [],
    }


def resolve_vod(source, passport=None):
    """腾讯视频 / 爱奇艺 / 芒果TV / 优酷，走 yt-dlp 对应提取器。国内平台直连不走代理。"""
    from . import cnvideo
    cookiefile = _config.get("vod_cookiefile", "") or None
    from_browser = _config.get("cookies_from_browser", "") or None
    fallback = None  # (probe, platform) for you-get backend
    try:
        info = youtube.probe(source.value, None, cookiefile, from_browser)
    except youtube.YouTubeError as exc:
        msg = str(exc).replace("YouTube 解析失败", "视频解析失败").replace("无法连接 YouTube", "无法连接视频网站")
        if source.extra.get("platform") == "youku":
            # yt-dlp 优酷通道被风控时，回退 you-get
            try:
                fallback = cnvideo.youku_probe(source.value)
            except Exception:
                raise ResolveError(cnvideo.youku_friendly_error(msg))
        elif "iqiyi" in msg or "iqiyi" in source.value:
            raise ResolveError(cnvideo.iqiyi_friendly_error())
        else:
            raise ResolveError(msg)
    except Exception as exc:
        raise ResolveError("视频解析失败：{}".format(exc))

    label = source.label or "视频"
    if fallback is not None:
        return {
            "kind": KIND_VOD,
            "title": fallback["title"] or label,
            "subtitle": "{} · you-get 兜底通道".format(label),
            "cover": "",
            "uploader": "",
            "season_id": None,
            "payed": True,
            "quality_options": cnvideo.quality_options_from_probe(fallback),
            "episodes": [{
                "page": 1,
                "name": fallback["title"] or label,
                "title": fallback["title"] or label,
                "id": "",
                "type": "vod",
                "backend": "youget",
                "platform": "youku",
                "url": source.value,
                "duration": None,
                "status": 1,
                "notes": "",
            }],
            "warnings": [],
        }

    def _ep(idx, e, parent):
        vid = e.get("id") or ""
        return {
            "page": idx + 1,
            "name": e.get("title") or "第{}集".format(idx + 1),
            "title": parent,
            "id": vid,
            "type": "vod",
            "url": e.get("webpage_url") or source.value,
            "duration": e.get("duration"),
            "status": 1,
            "notes": "",
        }

    if info["_type"] == "playlist":
        entries = info.get("entries") or []
        if not entries:
            raise ResolveError("未解析到可下载的视频，请确认链接是具体的视频播放页")
        parent = info.get("title") or label
        episodes = [_ep(i, e, parent) for i, e in enumerate(entries)]
        cover = ""
        for e in entries[:5]:
            if e.get("thumbnail"):
                cover = e["thumbnail"]
                break
        return {
            "kind": KIND_VOD, "title": parent,
            "subtitle": "{} · {} 个视频".format(label, len(episodes)),
            "cover": cover, "uploader": info.get("uploader") or "",
            "season_id": None, "payed": True, "episodes": episodes,
            "warnings": ["下载会员内容需已在「设置」配置会员账号 Cookie，且账号已开通对应平台会员"],
        }

    return {
        "kind": KIND_VOD,
        "title": info.get("title") or "未命名视频",
        "subtitle": label,
        "cover": info.get("thumbnail") or "",
        "uploader": info.get("uploader") or "",
        "season_id": None,
        "payed": True,
        "episodes": [{
            "page": 1,
            "name": info.get("title") or "未命名视频",
            "title": info.get("title") or "未命名视频",
            "id": info.get("id") or "",
            "type": "vod",
            "url": info.get("webpage_url") or source.value,
            "duration": info.get("duration"),
            "status": 1,
            "notes": "",
        }],
        "warnings": [
            "下载会员内容需已在「设置」配置会员账号 Cookie，且账号已开通对应平台会员",
        ] if not (cookiefile or from_browser) else [],
    }


def resolve(source, passport=None):
    if source.kind == KIND_VIDEO:
        return resolve_video(source, passport)
    if source.kind == KIND_BANGUMI:
        return resolve_bangumi(source, passport)
    if source.kind == KIND_COURSE:
        return resolve_course(source, passport)
    if source.kind == KIND_FAVORITES:
        return resolve_favorites(source, passport)
    if source.kind == KIND_COLLECTION:
        return resolve_collection(source, passport)
    if source.kind == KIND_SPACE:
        return resolve_space(source, passport)
    if source.kind == KIND_YOUTUBE:
        return resolve_youtube(source, passport)
    if source.kind == KIND_VOD:
        return resolve_vod(source, passport)
    if source.kind == KIND_PURCHASED_LIST:
        return {"kind": KIND_PURCHASED_LIST, "episodes": [], "title": "我的已购课程"}
    raise ResolveError("暂不支持的来源类型：{}".format(source.kind))


def resolve_cid(episode, passport=None):
    """Fill cid for batch-parsed episodes lacking cid."""
    if episode.get("cid"):
        return episode["cid"]
    if episode.get("type") != "video":
        return None
    info = _video_info(bvid=episode["id"] if episode.get("isbvid") else None,
                       aid=None if episode.get("isbvid") else episode["id"])
    cids = [p.get("cid") for p in (info.get("pages") or []) if p.get("cid")]
    if not cids:
        cids = [info.get("cid")]
    episode["cid"] = cids[0]
    return cids[0]


def get_playurl(episode, fnval, ai_language=None, passport=None):
    """Fetch media playurl for any episode type."""
    if episode["type"] == "course":
        return course.get_course_playurl(
            avid=episode["aid"], ep_id=episode["ep_id"], cid=episode["cid"],
            fnval=fnval, fourk=1, passport=passport,
        )
    if episode["type"] == "bangumi":
        return bangumi_api.get_bangumi_url(
            bvid=episode["id"] if episode.get("isbvid") else None,
            avid=None if episode.get("isbvid") else episode["aid"],
            cid=episode["cid"], fnval=fnval, passport=passport,
        )["video_info"]
    return video_api.get_video_url(
        bvid=episode["id"] if episode.get("isbvid") else None,
        avid=None if episode.get("isbvid") else episode["aid"],
        cid=episode["cid"], fnval=fnval,
        cur_language=ai_language, passport=passport,
    )


def quality_options(playurl):
    """Normalize quality descriptions from support_formats / accept_quality."""
    sfs = playurl.get("support_formats") or playurl.get("supportFormats") or []
    opts = []
    if sfs:
        for item in sfs:
            qid = item.get("quality")
            desc = item.get("new_description") or item.get("description") or "画质 {}".format(qid)
            if qid is not None:
                opts.append((int(qid), str(desc)))
    else:
        qs = playurl.get("accept_quality") or []
        descs = playurl.get("accept_description") or []
        for i, qid in enumerate(qs):
            opts.append((int(qid), str(descs[i]) if i < len(descs) else "画质 {}".format(qid)))
    # de-duplicate by quality id, keep highest-priority description
    seen = {}
    for qid, desc in opts:
        seen.setdefault(qid, desc)
    return sorted(((k, v) for k, v in seen.items()), key=lambda x: x[0], reverse=True)


def available_qualities(playurl):
    """Qualities actually downloadable from this playurl response.

    support_formats / accept_quality advertise every quality the format
    supports (including VIP-only tiers), but dash.video / durls / durl only
    contain streams the current account can really fetch. The GUI must offer
    only the latter, otherwise a chosen quality silently degrades.
    """
    ids = set()
    dash = playurl.get("dash") or {}
    for v in dash.get("video") or []:
        try:
            qid = int(v.get("id") or 0)
        except (TypeError, ValueError):
            continue
        if qid > 0:
            ids.add(qid)
    for x in playurl.get("durls") or []:
        try:
            qid = int(x.get("quality") or 0)
        except (TypeError, ValueError):
            continue
        if qid > 0:
            ids.add(qid)
    if not ids and (playurl.get("durl") or []):
        try:
            qid = int(playurl.get("quality") or 0)
        except (TypeError, ValueError):
            qid = 0
        if qid > 0:
            ids.add(qid)
    return ids


def special_audio_options(playurl):
    audio = []
    dash = playurl.get("dash") or {}
    if (dash.get("flac") or {}).get("audio"):
        audio.append("flac")
    if (dash.get("dolby") or {}).get("audio"):
        audio.append("dolby")
    return audio


def ai_language_options(playurl):
    items = (playurl.get("language") or {}).get("items") or []
    return [{"lang": i.get("lang"), "title": i.get("title")} for i in items]
