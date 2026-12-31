"""Shared API request helper with clear error reporting."""
from vendor.Lib.bili_api.utils import network

DEFAULT_REFERER = "https://www.bilibili.com/"

CODE_HINTS = {
    -401: "登录信息无效或尚未登录，请在「设置」中扫码登录 B 站账号",
    -403: "权限不足：该内容需要购买或大会员权限，当前账号无权访问",
    -400: "请求参数错误",
    -404: "内容不存在或已下架",
    62002: "稿件不可见",
    -352: "请求过于频繁，请稍后再试",
}


class BiliApiError(Exception):
    def __init__(self, code, message, path=""):
        hint = CODE_HINTS.get(code, "")
        text = "接口返回 {}：{}".format(code, message)
        if hint:
            text += "\n" + hint
        if path:
            text += "\n({})".format(path)
        super().__init__(text)
        self.code = code
        self.message = message


def api_get(host, path, params=None, passport=None, referer=DEFAULT_REFERER, timeout=15):
    header = {"Referer": referer}
    if passport is not None:
        header["Cookie"] = passport.get_cookie()
    resp = network.get_data(
        scheme="https",
        host=host,
        method="GET",
        path=path,
        query=params,
        header=header,
        timeout=timeout,
    )
    if not isinstance(resp, dict):
        raise BiliApiError(-1, "接口返回格式异常", path)
    code = resp.get("code", 0)
    # PGC endpoints wrap result in 'result' rather than 'data'
    if code != 0:
        raise BiliApiError(code, resp.get("message") or resp.get("msg") or "未知错误", path)
    return resp.get("data", resp.get("result"))
