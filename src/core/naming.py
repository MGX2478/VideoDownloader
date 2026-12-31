"""Filename sanitization, naming templates and smart-skip detection."""
import datetime
import os
import re
import string

_ILLEGAL = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def sanitize(name, keep_length_limit=True):
    if name is None:
        return ""
    name = _ILLEGAL.sub("_", str(name))
    name = re.sub(r"\s+", " ", name).strip(" .")
    if keep_length_limit:
        name = name[:100]
    return name or "unnamed"


class _SafeDict(dict):
    def __missing__(self, key):
        return ""


def render(template, context, keep_length_limit=True):
    """Render a naming template; supports format specs like {page:03d}."""
    if not template:
        template = "{page:03d}-{name}"
    try:
        out = string.Formatter().vformat(template, (), _SafeDict(context))
    except (KeyError, ValueError, IndexError):
        out = template
    out = _ILLEGAL.sub("_", out)
    out = re.sub(r"\s+", " ", out).strip(" .")
    if keep_length_limit:
        out = out[:120]
    return out or "unnamed"


def build_context(task, parent_title="", quality_desc="", uploader=""):
    ep = task.get("episode") or {}
    page = ep.get("page") or task.get("page") or 1
    return {
        "title": sanitize(parent_title or ep.get("title") or task.get("title") or ""),
        "name": sanitize(ep.get("name") or task.get("name") or ""),
        "page": page,
        "cid": ep.get("cid") or task.get("cid") or "",
        "aid": ep.get("aid") or task.get("aid") or "",
        "bvid": ep.get("id") if ep.get("isbvid") else "",
        "ep_id": ep.get("ep_id") or "",
        "quality": quality_desc or "",
        "type": ep.get("type") or task.get("type") or "",
        "uploader": uploader or "",
        "date": datetime.date.today().strftime("%Y%m%d"),
    }


def prepare_paths(settings, task, parent_title="", quality_desc="", uploader=""):
    """Return (folder_path, base_name).

    Files are saved directly into the user-chosen download directory (no
    automatic subfolders); users create their own subfolders if they want.
    """
    limit = not bool(settings.get("disable_title_length_limit", False))
    ctx = build_context(task, parent_title, quality_desc, uploader)
    title = ctx["title"]
    name = ctx["name"]
    try:
        page = int(ctx["page"] or 1)
    except (TypeError, ValueError):
        page = 1
    if not title:
        base_name = render("{page:03d}-{name}", ctx, limit)
    elif not name or name == title:
        base_name = title
    elif page > 1:
        base_name = "{}-P{:03d}-{}".format(title, page, name)
    else:
        base_name = "{}-{}".format(title, name)
    if limit:
        base_name = base_name[:150]
    root = settings.get("downloadPath") or os.path.join(os.getcwd(), "Download")
    return root, base_name or "unnamed"


FINAL_EXTENSIONS = (".mp4", ".flv", ".m4a", ".flac", ".webm", ".mkv", ".opus")


def find_existing_output(folder, base_name):
    """Return existing output path when a completed file with size > 0 is found."""
    for ext in FINAL_EXTENSIONS:
        candidate = os.path.join(folder, base_name + ext)
        if os.path.isfile(candidate) and os.path.getsize(candidate) > 1024:
            return candidate
    return None


def format_size(num):
    try:
        n = float(num or 0)
    except (TypeError, ValueError):
        return "0 B"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return "{:.1f} {}".format(n, unit) if unit != "B" else "{} B".format(int(n))
        n /= 1024
    return "{:.1f} TB".format(n)


def format_duration(seconds):
    try:
        s = max(0, int(seconds or 0))
    except (TypeError, ValueError):
        s = 0
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return "{:02d}:{:02d}:{:02d}".format(h, m, sec) if h else "{:02d}:{:02d}".format(m, sec)
