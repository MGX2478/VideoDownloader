"""Bilibili Cheese / purchased course (PUGV) APIs.

Course IDs (ss/ep/aid/cid) are NOT interchangeable with bangumi or normal video IDs.
All requests require a logged-in Cookie (SESSDATA) for purchased content and a
bilibili.com Referer. No authentication bypass is implemented here.
"""
import json
import re
from urllib.parse import urlencode

from .api_common import BiliApiError, api_get
from vendor.Lib.bili_api.utils import network

HOST = "api.bilibili.com"
REFERER = "https://www.bilibili.com"
PAY_REFERER = "https://www.bilibili.com/cheese/mine/list"


def get_course_season(season_id=None, ep_id=None, passport=None):
    """GET /pugv/view/web/season -> course metadata + episode list + user_status."""
    if season_id is None and ep_id is None:
        raise ValueError("season_id 与 ep_id 至少提供一个")
    params = {}
    if season_id is not None:
        params["season_id"] = int(season_id)
    else:
        params["ep_id"] = int(ep_id)
    return api_get(HOST, "/pugv/view/web/season", params, passport, REFERER)


def get_course_episode_page(season_id, pn=1, ps=50, passport=None):
    """GET /pugv/view/web/ep/list -> {'items': [...], 'page': {...}}"""
    params = {"season_id": int(season_id), "pn": int(pn), "ps": int(ps)}
    return api_get(HOST, "/pugv/view/web/ep/list", params, passport, REFERER)


def get_course_episodes(season_id, passport=None, max_pages=20):
    """Fetch complete episode list across pages."""
    items = []
    for pn in range(1, max_pages + 1):
        page = get_course_episode_page(season_id, pn=pn, ps=50, passport=passport)
        items.extend(page.get("items") or [])
        info = page.get("page") or {}
        if not info.get("next"):
            break
    return items


def get_purchased_courses(page=1, ps=10, passport=None):
    """GET /pugv/pay/web/my/paid -> {'data': [...], 'total': int}"""
    if passport is None:
        raise BiliApiError(-401, "尚未登录，无法获取已购课程列表")
    params = {"ps": int(ps), "pn": int(page)}
    return api_get(HOST, "/pugv/pay/web/my/paid", params, passport, PAY_REFERER)


def get_all_purchased_courses(passport=None, max_pages=50):
    """Fetch all purchased courses (paid list)."""
    results = []
    total_pages = 1
    for pn in range(1, max_pages + 1):
        data = get_purchased_courses(page=pn, ps=10, passport=passport)
        items = data.get("data") or []
        results.extend(items)
        total = int(data.get("total") or 0)
        total_pages = max(1, (total + 9) // 10)
        if pn >= total_pages or not items:
            break
    return results


def get_course_playurl(avid, ep_id, cid, qn=80, fnval=4048, fourk=1, passport=None):
    """GET /pugv/player/web/playurl -> DASH or durl media streams."""
    params = {
        "avid": int(avid),
        "ep_id": int(ep_id),
        "cid": int(cid),
        "qn": int(qn),
        "fnval": int(fnval),
        "fnver": 0,
        "fourk": int(fourk),
    }
    return api_get(HOST, "/pugv/player/web/playurl", params, passport, REFERER)


def get_course_ssr_state(season_id):
    """Fallback: parse window.__EduPlayPiniaState__ from the course page HTML."""
    header = {"User-Agent": network.DEFAULT_HEADERS["User-Agent"], "Referer": REFERER}
    import http.client
    conn = http.client.HTTPSConnection("www.bilibili.com", timeout=15)
    try:
        conn.request("GET", "/cheese/play/ss{}".format(season_id), headers=header)
        r = conn.getresponse()
        html = r.read().decode("utf-8", errors="ignore")
    finally:
        conn.close()
    m = re.search(r'window\.__EduPlayPiniaState__="(.*?)";', html, re.S)
    if not m:
        return None
    try:
        raw = json.loads('"' + m.group(1) + '"')
        return json.loads(raw)
    except (ValueError, TypeError):
        return None


def course_user_status(season_data):
    us = season_data.get("user_status") or {}
    return {
        "payed": bool(us.get("payed", 0)),
        "favored": bool(us.get("favored", 0)),
        "progress": us.get("progress") or {},
    }


def playable_episodes(season_data):
    eps = season_data.get("episodes") or []
    # status 1 = free/preview watchable; status 2 = requires purchase
    return [e for e in eps if e.get("status") == 1]
