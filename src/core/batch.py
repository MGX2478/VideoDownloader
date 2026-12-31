"""Batch source parsing: favorites folders, collections/series, UP uploads."""
from .api_common import api_get, BiliApiError
from vendor.Lib.bili_api.utils import wbisign

HOST = "api.bilibili.com"


def get_favorite_folders(mid, passport=None):
    return api_get(
        HOST, "/x/v3/fav/folder/created/list-all",
        {"up_mid": int(mid)}, passport,
        "https://space.bilibili.com/{}/favlist".format(mid),
    ) or []


def get_favorite_folder_info(fid, passport=None):
    return api_get(
        HOST, "/x/v3/fav/folder/info", {"fid": int(fid)}, passport,
        "https://www.bilibili.com/medialist/play/{}?business=space_favorite&business_id={}".format(0, fid),
    )


def get_favorite_items(fid, pn=1, ps=20, passport=None):
    """Return {'medias': [...], 'info': {...}} for a favorites folder."""
    return api_get(
        HOST, "/x/v3/fav/resource/list",
        {"media_id": int(fid), "pn": int(pn), "ps": int(ps), "platform": "web"},
        passport, "https://www.bilibili.com/medialist/detail/ml{}".format(fid),
    ) or {}


def get_all_favorite_items(fid, passport=None, max_pages=100):
    medias = []
    for pn in range(1, max_pages + 1):
        data = get_favorite_items(fid, pn=pn, ps=20, passport=passport)
        batch = data.get("medias") or []
        medias.extend(batch)
        if len(batch) < 20 or not data.get("has_more"):
            break
    return medias


def get_series_archives(mid, series_id, pn=1, ps=30, passport=None):
    return api_get(
        HOST, "/x/series/archives",
        {"mid": int(mid), "series_id": int(series_id), "pn": int(pn), "ps": int(ps)},
        passport, "https://space.bilibili.com/{}/series".format(mid),
    ) or {}


def get_collection_archives(mid, season_id, page_num=1, page_size=30, passport=None):
    return api_get(
        HOST, "/x/polymer/web-space/seasons_archives_list",
        {
            "mid": int(mid), "season_id": int(season_id),
            "page_num": int(page_num), "page_size": int(page_size),
            "sort_reverse": "false",
        },
        passport, "https://space.bilibili.com/{}/collections/{}".format(mid, season_id),
    ) or {}


def get_space_videos(mid, pn=1, ps=30, passport=None):
    """WBI-signed UP upload list; falls back to legacy endpoint."""
    params = {"mid": int(mid), "pn": int(pn), "ps": int(ps), "index": 1, "order": "pubdate"}
    referer = "https://space.bilibili.com/{}/video".format(mid)
    try:
        signed = wbisign.sign_params(dict(params), passport)
        return api_get(HOST, "/x/space/wbi/arc/search", signed, passport, referer) or {}
    except BiliApiError as err:
        if err.code in (-352, -412, -403, -401):
            raise
        return api_get(HOST, "/x/space/arc/search", params, passport, referer) or {}


def _as_episode(archive, page_number):
    """Convert a video archive dict into a normalized episode dict."""
    bvid = archive.get("bvid")
    aid = archive.get("aid") or archive.get("id")
    return {
        "page": page_number,
        "id": bvid if bvid else str(aid),
        "isbvid": bool(bvid),
        "aid": aid,
        "cid": archive.get("cid"),
        "name": archive.get("title") or "未命名视频",
        "title": archive.get("title") or "",
        "type": "video",
        "duration": archive.get("duration"),
        "cid_required": True,
    }
