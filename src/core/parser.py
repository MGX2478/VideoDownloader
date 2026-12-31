"""Unified Bilibili link / ID recognition."""
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlparse

KIND_VIDEO = "video"                # av / bv
KIND_BANGUMI = "bangumi"            # md / bangumi ep
KIND_COURSE = "course"              # cheese ss / cheese ep
KIND_PURCHASED_LIST = "purchased"   # cheese/mine/list
KIND_FAVORITES = "favorites"        # user favorites folder
KIND_COLLECTION = "collection"      # UP collection / series
KIND_SPACE = "space"                # UP uploads
KIND_YOUTUBE = "youtube"            # youtube video / playlist
KIND_VOD = "vod"                    # tencent / iqiyi / mgtv / youku

KIND_LABELS = {
    KIND_VIDEO: "投稿视频",
    KIND_BANGUMI: "番剧 / 影视",
    KIND_COURSE: "已购课程",
    KIND_PURCHASED_LIST: "已购课程列表",
    KIND_FAVORITES: "收藏夹",
    KIND_COLLECTION: "合集 / 系列",
    KIND_SPACE: "UP 主投稿",
    KIND_YOUTUBE: "YouTube 视频",
    KIND_VOD: "会员视频",
}

# (host suffix, platform key, display label)
VOD_HOSTS = (
    ("v.qq.com", "tencent", "腾讯视频"),
    ("film.qq.com", "tencent", "腾讯视频"),
    ("jx.qq.com", "tencent", "腾讯视频"),
    ("iqiyi.com", "iqiyi", "爱奇艺"),
    ("iq.com", "iqiyi", "爱奇艺"),
    ("mgtv.com", "mgtv", "芒果TV"),
    ("youku.com", "youku", "优酷"),
)


@dataclass
class ParsedSource:
    kind: str
    value: str
    label: str = ""
    extra: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.label:
            self.label = KIND_LABELS.get(self.kind, self.kind)


def parse_bvid(text):
    m = re.search(r"(BV[0-9A-Za-z]{10})\b", text, re.IGNORECASE)
    if m:
        bv = m.group(1)
        # Canonical BV uses mixed case; preserve case from input
        if re.fullmatch(r"BV[0-9A-Za-z]{10}", bv):
            return bv
    return None


def _looks_like_vod_page(host, path):
    """Heuristics: accept concrete video-page paths, reject homepages."""
    if "qq.com" in host:
        # v.qq.com/x/cover/<cid>/<vid>.html ; film.qq.com ; jx.qq.com?x_id= in query
        return "/cover/" in path or "/play/" in path or "/x/" in path or path.endswith(".html")
    if "iqiyi.com" in host or "iq.com" in host:
        return "/v_" in path or "/episode/" in path or "/play/" in path or ".html" in path
    if "mgtv.com" in host:
        return bool(re.match(r"/(b|a|hj)/[\w/.-]+\.html", path)) or "/play/" in path or ".html" in path
    if "youku.com" in host:
        return "/v_show/" in path or "/id_" in path or "/v/" in path or "/video" in path or "sid=" in path
    return path.endswith(".html") and len(path) > 4


def parse(text: str):
    """Parse a raw URL or ID string into a ParsedSource, or None if unmatched."""
    if text is None:
        return None
    raw = text.strip()
    if not raw:
        return None
    low = raw.lower()

    # Bare IDs first (fast path)
    m = re.fullmatch(r"(av)(\d+)", low)
    if m:
        return ParsedSource(KIND_VIDEO, m.group(2), extra={"id_type": "aid"})
    m = re.fullmatch(r"(bv[0-9a-z]{10})", low)
    if m:
        return ParsedSource(KIND_VIDEO, raw[:2] + raw[2:], extra={"id_type": "bvid"})
    m = re.fullmatch(r"(md)(\d+)", low)
    if m:
        return ParsedSource(KIND_BANGUMI, m.group(2), extra={"id_type": "media_id"})
    m = re.fullmatch(r"(ss)(\d+)", low)
    if m:
        # bare ss is ambiguous (bangumi season vs course season); default to course
        # when user explicitly chose course context, otherwise resolver handles fallback
        return ParsedSource(KIND_COURSE, m.group(2), extra={"id_type": "season_id", "ambiguous": True})
    m = re.fullmatch(r"(ep)(\d+)", low)
    if m:
        return ParsedSource(KIND_COURSE, m.group(2), extra={"id_type": "ep_id", "ambiguous": True})
    m = re.fullmatch(r"(cheese|course)[:/]?(\d+)", low)
    if m:
        return ParsedSource(KIND_COURSE, m.group(2), extra={"id_type": "season_id"})
    m = re.fullmatch(r"(\d+)", low)
    if m:
        return ParsedSource(KIND_VIDEO, m.group(1), extra={"id_type": "aid"})

    # bilibili:// deep links
    if low.startswith("bilibili://"):
        m = re.search(r"cheese/season/(\d+)", low)
        if m:
            return ParsedSource(KIND_COURSE, m.group(1), extra={"id_type": "season_id"})
        m = re.search(r"cheese/ep/(\d+)", low)
        if m:
            return ParsedSource(KIND_COURSE, m.group(1), extra={"id_type": "ep_id"})
        m = re.search(r"bangumi/play/(ep|ss)(\d+)", low)
        if m:
            return ParsedSource(KIND_BANGUMI, m.group(2), extra={"id_type": "ep_id" if m.group(1) == "ep" else "season_id"})

    if "://" not in low:
        low = "https://" + low
        raw = "https://" + raw

    try:
        u = urlparse(raw)
    except ValueError:
        return None
    host = (u.hostname or "").lower()
    path = u.path.lower()
    qs = {k: v[0] for k, v in parse_qs(u.query).items()}

    # YouTube
    if host == "youtu.be" or host.endswith("youtube.com") or host.endswith("youtube-nocookie.com"):
        watch = None
        if host == "youtu.be":
            seg = (u.path or "").strip("/").split("/")
            if seg and seg[0]:
                watch = "https://www.youtube.com/watch?v=" + seg[0]
        if watch is None:
            m = re.search(r"(?:v=|/shorts/|/live/|/embed/|/v/)([0-9A-Za-z_-]{6,})", raw, re.IGNORECASE)
            if m and not m.group(1).startswith("PL") and m.group(1) not in ("videos", "results"):
                watch = "https://www.youtube.com/watch?v=" + m.group(1)
        if "/playlist" in path and qs.get("list"):
            return ParsedSource(KIND_YOUTUBE, qs["list"], extra={"yt_type": "playlist", "url": raw})
        if watch:
            if qs.get("list"):
                watch = watch + "&list=" + qs["list"]
            return ParsedSource(KIND_YOUTUBE, watch, extra={"yt_type": "video", "url": watch})
        if qs.get("list"):
            return ParsedSource(KIND_YOUTUBE, qs["list"], extra={"yt_type": "playlist", "url": raw})
        return None

    # 国内视频平台（腾讯视频 / 爱奇艺 / 芒果TV / 优酷）
    for suffix, plat, label in VOD_HOSTS:
        if host == suffix or host.endswith("." + suffix):
            if _looks_like_vod_page(host, path):
                return ParsedSource(KIND_VOD, raw, label=label,
                                    extra={"platform": plat, "url": raw})
            return None

    # Course pages
    if "/cheese/mine/list" in path or "/v/cheese/mine/list" in path:
        return ParsedSource(KIND_PURCHASED_LIST, "", extra={"url": raw})
    if "/cheese/play/" in path or "/cheese/season/" in path or "edu" in host:
        m = re.search(r"/cheese/play/(ss|ep)(\d+)", path)
        if m:
            return ParsedSource(KIND_COURSE, m.group(2), extra={"id_type": "season_id" if m.group(1) == "ss" else "ep_id", "url": raw})
        m = re.search(r"/(ss|ep)(\d+)", path)
        if m:
            return ParsedSource(KIND_COURSE, m.group(2), extra={"id_type": "season_id" if m.group(1) == "ss" else "ep_id", "url": raw})
        m = re.search(r"season[/_]?(\d+)", path)
        if m:
            return ParsedSource(KIND_COURSE, m.group(1), extra={"id_type": "season_id", "url": raw})

    # Space / favorites / collections / series
    if host.startswith("space.bilibili.com"):
        m = re.search(r"/(\d+)", path)
        mid = m.group(1) if m else ""
        if "/favlist" in path:
            return ParsedSource(KIND_FAVORITES, mid, extra={"fid": qs.get("fid", ""), "mid": mid, "url": raw})
        if "/collections/" in path:
            m2 = re.search(r"/collections/(\d+)", path)
            return ParsedSource(KIND_COLLECTION, m2.group(1) if m2 else "", extra={"mid": mid, "type": "collection", "url": raw})
        if "/series/" in path:
            m2 = re.search(r"/series/(\d+)", path)
            return ParsedSource(KIND_COLLECTION, m2.group(1) if m2 else "", extra={"mid": mid, "type": "series", "url": raw})
        if mid:
            return ParsedSource(KIND_SPACE, mid, extra={"mid": mid, "url": raw})

    if "/medialist/" in path:
        business = qs.get("business", "")
        bid = qs.get("business_id", "")
        m = re.search(r"/medialist/play/(\d+)", path)
        mid = m.group(1) if m else ""
        if business in ("space_favorite", "favorite") or "/favlist" in path:
            return ParsedSource(KIND_FAVORITES, mid, extra={"fid": bid or qs.get("fid", ""), "mid": mid, "url": raw})
        if business == "series":
            return ParsedSource(KIND_COLLECTION, bid, extra={"mid": mid, "type": "series", "url": raw})
        if business in ("collection", "space_collection"):
            return ParsedSource(KIND_COLLECTION, bid, extra={"mid": mid, "type": "collection", "url": raw})
        if bid:
            return ParsedSource(KIND_COLLECTION, bid, extra={"mid": mid, "type": "collection", "url": raw})

    # Regular video
    bv = parse_bvid(raw)
    if bv:
        return ParsedSource(KIND_VIDEO, bv, extra={"id_type": "bvid", "url": raw})
    m = re.search(r"video/(av)(\d+)", path)
    if m:
        return ParsedSource(KIND_VIDEO, m.group(2), extra={"id_type": "aid", "url": raw})
    m = re.search(r"\bav(\d+)\b", low)
    if m:
        return ParsedSource(KIND_VIDEO, m.group(1), extra={"id_type": "aid", "url": raw})

    # Bangumi
    m = re.search(r"bangumi/(?:media/(md\d+)|play/(ep|ss)(\d+))", path)
    if m:
        if m.group(1):
            return ParsedSource(KIND_BANGUMI, m.group(1)[2:], extra={"id_type": "media_id", "url": raw})
        return ParsedSource(KIND_BANGUMI, m.group(3), extra={"id_type": m.group(2) + "_id", "url": raw})
    m = re.search(r"/(md)(\d+)", path)
    if m:
        return ParsedSource(KIND_BANGUMI, m.group(2), extra={"id_type": "media_id", "url": raw})
    m = re.search(r"play/(ep|ss)(\d+)", path)
    if m:
        return ParsedSource(KIND_BANGUMI, m.group(2), extra={"id_type": m.group(1) + "_id", "url": raw})

    # Generic bare ep / ss in URLs without explicit cheese/bangumi path
    m = re.search(r"[/_-](ss|ep)(\d+)\b", path)
    if m:
        return ParsedSource(KIND_COURSE, m.group(2), extra={"id_type": m.group(1) + "_id", "ambiguous": True, "url": raw})

    return None
