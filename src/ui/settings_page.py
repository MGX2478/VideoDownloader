"""Settings page: account, download options, platform cookies, theme and language."""
import os

from PySide6 import QtCore, QtWidgets

import config
from i18n import tr
from ui.widgets import AsyncFetch, Card
from vendor.Lib.bili_api import user as bili_user

CODECS = [("AVC / H.264（兼容性最好）", 7), ("HEVC / H.265（体积更小）", 12), ("AV1（最新编码，体积最小）", 13)]


class SettingsPage(QtWidgets.QWidget):
    CODECS = CODECS
    settings_changed = QtCore.Signal()
    login_changed = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        header = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel(tr("设置"))
        title.setObjectName("sectionTitle")
        header.addWidget(title)
        header.addStretch(1)
        self.btn_save = QtWidgets.QPushButton(tr("保存设置"))
        self.btn_save.setObjectName("Primary")
        self.btn_save.clicked.connect(self.save)
        header.addWidget(self.btn_save)
        root.addLayout(header)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QtWidgets.QWidget()
        form = QtWidgets.QVBoxLayout(holder)
        form.setContentsMargins(0, 0, 8, 0)
        form.setSpacing(14)
        scroll.setWidget(holder)
        root.addWidget(scroll, 1)

        # Account
        account = Card(holder)
        al = QtWidgets.QVBoxLayout(account)
        al.setContentsMargins(18, 16, 18, 16)
        al.setSpacing(10)
        t = QtWidgets.QLabel(tr("账号与权益"))
        t.setObjectName("cardTitle")
        al.addWidget(t)
        acc_row = QtWidgets.QHBoxLayout()
        self.lbl_account = QtWidgets.QLabel(tr("未登录"))
        self.lbl_account.setObjectName("muted")
        acc_row.addWidget(self.lbl_account, 1)
        self.btn_login = QtWidgets.QPushButton(tr("扫码登录"))
        self.btn_login.setObjectName("Primary")
        self.btn_logout = QtWidgets.QPushButton(tr("退出登录"))
        self.btn_refresh_account = QtWidgets.QPushButton(tr("刷新状态"))
        acc_row.addWidget(self.btn_login)
        acc_row.addWidget(self.btn_refresh_account)
        acc_row.addWidget(self.btn_logout)
        al.addLayout(acc_row)
        note = QtWidgets.QLabel(tr("登录后才可下载大会员清晰度与已购课程；Cookie 使用本机 DPAPI + AES 加密存储"))
        note.setObjectName("muted")
        note.setWordWrap(True)
        al.addWidget(note)
        form.addWidget(account)

        # Paths & naming
        paths = Card(holder)
        pl = QtWidgets.QVBoxLayout(paths)
        pl.setContentsMargins(18, 16, 18, 16)
        pl.setSpacing(10)
        t = QtWidgets.QLabel(tr("保存位置与命名"))
        t.setObjectName("cardTitle")
        pl.addWidget(t)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel(tr("下载目录")))
        self.line_path = QtWidgets.QLineEdit()
        row.addWidget(self.line_path, 1)
        self.btn_browse = QtWidgets.QPushButton(tr("浏览…"))
        self.btn_open_dir = QtWidgets.QPushButton(tr("打开目录"))
        row.addWidget(self.btn_browse)
        row.addWidget(self.btn_open_dir)
        pl.addLayout(row)

        row2 = QtWidgets.QHBoxLayout()
        row2.addWidget(QtWidgets.QLabel(tr("文件命名")))
        self.line_name_tpl = QtWidgets.QLineEdit()
        row2.addWidget(self.line_name_tpl, 1)
        pl.addLayout(row2)
        tv = QtWidgets.QLabel(tr("每个视频/课程自动在下载目录内按标题建立子文件夹；文件命名可用变量：{title} 标题  {name} 分集名  {page:03d} 三位序号  {cid}  {date}  {quality}  {uploader}"))
        tv.setObjectName("muted")
        tv.setWordWrap(True)
        pl.addWidget(tv)
        form.addWidget(paths)

        # Download performance
        perf = Card(holder)
        vl = QtWidgets.QVBoxLayout(perf)
        vl.setContentsMargins(18, 16, 18, 16)
        vl.setSpacing(10)
        t = QtWidgets.QLabel(tr("下载与多线程"))
        t.setObjectName("cardTitle")
        vl.addWidget(t)
        perf_grid = QtWidgets.QGridLayout()
        perf_grid.setHorizontalSpacing(16)
        perf_grid.setVerticalSpacing(10)
        lbl_concurrent = QtWidgets.QLabel(tr("同时下载任务数"))
        lbl_concurrent.setMinimumWidth(110)
        self.spin_concurrent = QtWidgets.QSpinBox()
        self.spin_concurrent.setRange(1, 16)
        self.spin_concurrent.setMinimumWidth(92)
        hint_concurrent = QtWidgets.QLabel(tr("个任务并行"))
        hint_concurrent.setObjectName("muted")
        perf_grid.addWidget(lbl_concurrent, 0, 0)
        perf_grid.addWidget(self.spin_concurrent, 0, 1)
        perf_grid.addWidget(hint_concurrent, 0, 2)

        lbl_chunks = QtWidgets.QLabel(tr("单流分片线程数"))
        lbl_chunks.setMinimumWidth(110)
        self.spin_chunks = QtWidgets.QSpinBox()
        self.spin_chunks.setRange(1, 8)
        self.spin_chunks.setMinimumWidth(92)
        hint_chunks = QtWidgets.QLabel(tr("每路下载的分片数"))
        hint_chunks.setObjectName("muted")
        perf_grid.addWidget(lbl_chunks, 1, 0)
        perf_grid.addWidget(self.spin_chunks, 1, 1)
        perf_grid.addWidget(hint_chunks, 1, 2)
        perf_grid.setColumnStretch(3, 1)
        vl.addLayout(perf_grid)
        self.chk_skip = QtWidgets.QCheckBox(tr("智能跳过：目标文件已存在时不再重复下载"))
        self.chk_convert = QtWidgets.QCheckBox(tr("课程 FLV 分段自动转换为 MP4"))
        self.chk_limit = QtWidgets.QCheckBox(tr("解除文件名长度限制（不推荐，可能导致系统路径错误）"))
        for w in (self.chk_skip, self.chk_convert, self.chk_limit):
            vl.addWidget(w)
        form.addWidget(perf)

        # Media
        media = Card(holder)
        ml = QtWidgets.QVBoxLayout(media)
        ml.setContentsMargins(18, 16, 18, 16)
        ml.setSpacing(10)
        t = QtWidgets.QLabel(tr("画质与内容"))
        t.setObjectName("cardTitle")
        ml.addWidget(t)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel(tr("编码偏好")))
        self.combo_codec = QtWidgets.QComboBox()
        for label, cid in CODECS:
            self.combo_codec.addItem(tr(label), cid)
        row.addWidget(self.combo_codec)
        row.addStretch(1)
        ml.addLayout(row)
        self.chk_ultra = QtWidgets.QCheckBox(tr("启用 8K / HDR / 杜比视界解析（需大会员）"))
        self.chk_dolby = QtWidgets.QCheckBox(tr("拉取 Hi-Res / Dolby 音频"))
        self.chk_danmaku = QtWidgets.QCheckBox(tr("默认下载弹幕（转换为 ASS 字幕）"))
        self.chk_audio_only = QtWidgets.QCheckBox(tr("默认仅下载音频"))
        self.chk_reserve = QtWidgets.QCheckBox(tr("合并后保留单独的音频文件"))
        self.chk_clipboard = QtWidgets.QCheckBox(tr("自动读取剪贴板中的 B 站链接"))
        self.chk_tip = QtWidgets.QCheckBox(tr("加入队列后显示提示"))
        for w in (self.chk_ultra, self.chk_dolby, self.chk_danmaku, self.chk_audio_only,
                  self.chk_reserve, self.chk_clipboard, self.chk_tip):
            ml.addWidget(w)
        form.addWidget(media)

        # YouTube
        yt_card = Card(holder)
        yl = QtWidgets.QVBoxLayout(yt_card)
        yl.setContentsMargins(18, 16, 18, 16)
        yl.setSpacing(10)
        t = QtWidgets.QLabel("YouTube")
        t.setObjectName("cardTitle")
        yl.addWidget(t)
        yrow = QtWidgets.QHBoxLayout()
        yrow.addWidget(QtWidgets.QLabel(tr("代理地址")))
        self.line_yt_proxy = QtWidgets.QLineEdit()
        self.line_yt_proxy.setPlaceholderText(tr("例如 http://127.0.0.1:7890 ；留空表示直连（国内网络直连无法访问 YouTube）"))
        yrow.addWidget(self.line_yt_proxy, 1)
        yl.addLayout(yrow)
        ynote = QtWidgets.QLabel(tr("YouTube 下载基于 yt-dlp：粘贴视频 / 播放列表链接即可解析分辨率并下载，支持 8K/4K/1080P 等画质选择"))
        ynote.setObjectName("muted")
        ynote.setWordWrap(True)
        yl.addWidget(ynote)
        form.addWidget(yt_card)

        # CN platform member cookies
        vip_card = Card(holder)
        v = QtWidgets.QVBoxLayout(vip_card)
        v.setContentsMargins(18, 16, 18, 16)
        v.setSpacing(10)
        t = QtWidgets.QLabel(tr("会员账号 Cookie（腾讯视频 / 爱奇艺 / 芒果TV / 优酷）"))
        t.setObjectName("cardTitle")
        v.addWidget(t)
        brow = QtWidgets.QHBoxLayout()
        brow.addWidget(QtWidgets.QLabel(tr("从浏览器读取")))
        self.combo_cookies_browser = QtWidgets.QComboBox()
        self.combo_cookies_browser.addItem(tr("不使用"), "")
        self.combo_cookies_browser.addItem("Edge", "edge")
        self.combo_cookies_browser.addItem("Chrome", "chrome")
        self.combo_cookies_browser.addItem("Firefox", "firefox")
        self.combo_cookies_browser.addItem("Chromium", "chromium")
        self.combo_cookies_browser.addItem("Brave", "brave")
        brow.addWidget(self.combo_cookies_browser)
        brow.addStretch(1)
        v.addLayout(brow)
        crow = QtWidgets.QHBoxLayout()
        crow.addWidget(QtWidgets.QLabel(tr("Cookie 文件")))
        self.line_vod_cookie = QtWidgets.QLineEdit()
        self.line_vod_cookie.setPlaceholderText(tr("Netscape 格式 cookies.txt 的路径（与浏览器读取二选一，文件优先）"))
        crow.addWidget(self.line_vod_cookie, 1)
        self.btn_cookie_browse = QtWidgets.QPushButton(tr("浏览…"))
        crow.addWidget(self.btn_cookie_browse)
        v.addLayout(crow)
        vnote = QtWidgets.QLabel(tr(
            "用法：先在浏览器登录对应平台的会员账号，然后选择该浏览器（推荐 Firefox，Edge/Chrome 可能因新版加密读取失败，"
            "此时请用浏览器扩展导出 cookies.txt），或在「输入」页粘贴视频链接解析下载。"
            "仅可下载自己会员账号有权观看的内容，不提供任何绕过付费鉴权的能力。"))
        vnote.setObjectName("muted")
        vnote.setWordWrap(True)
        v.addWidget(vnote)
        form.addWidget(vip_card)

        # Appearance & language
        ui_card = Card(holder)
        ul = QtWidgets.QHBoxLayout(ui_card)
        ul.setContentsMargins(18, 16, 18, 16)
        ul.addWidget(QtWidgets.QLabel(tr("界面主题")))
        self.combo_theme = QtWidgets.QComboBox()
        self.combo_theme.addItem(tr("浅色 / Light"), "light")
        self.combo_theme.addItem(tr("深色 / Dark"), "dark")
        ul.addWidget(self.combo_theme)
        ul.addSpacing(28)
        ul.addWidget(QtWidgets.QLabel(tr("语言")))
        self.combo_language = QtWidgets.QComboBox()
        self.combo_language.addItem("简体中文", "zh")
        self.combo_language.addItem("English", "en")
        ul.addWidget(self.combo_language)
        ul.addStretch(1)
        form.addWidget(ui_card)
        form.addStretch(1)

        self.btn_browse.clicked.connect(self.browse_path)
        self.btn_cookie_browse.clicked.connect(self.browse_cookie_file)
        self.btn_open_dir.clicked.connect(self.open_path)
        self.btn_login.clicked.connect(self.open_login)
        self.btn_logout.clicked.connect(self.logout)
        self.btn_refresh_account.clicked.connect(self.refresh_account)
        self.combo_theme.currentIndexChanged.connect(self._on_theme_changed)
        self.combo_language.currentIndexChanged.connect(self._on_language_changed)
        self.load()

    def _on_theme_changed(self):
        from ui.theme import apply_theme
        theme = self.combo_theme.currentData()
        config.set("theme", theme)
        apply_theme(QtWidgets.QApplication.instance(), theme)

    def _on_language_changed(self):
        lang = self.combo_language.currentData()
        if lang == config.get("language", "zh"):
            return
        config.set("language", lang)
        QtWidgets.QMessageBox.information(
            self, tr("提示"),
            tr("语言设置已保存，重启程序后生效。\nLanguage setting saved. It takes effect after restarting the app."))

    def load(self):
        self.line_path.setText(config.get("downloadPath", ""))
        self.line_name_tpl.setText(config.get("naming_template", "{page:03d}-{name}"))
        self.spin_concurrent.setValue(int(config.get("max_thread_count", 4)))
        self.spin_chunks.setValue(int(config.get("chunk_threads", 4)))
        self.chk_skip.setChecked(bool(config.get("skip_existing", True)))
        self.chk_convert.setChecked(bool(config.get("convert_flv_to_mp4", True)))
        self.chk_limit.setChecked(bool(config.get("disable_title_length_limit", False)))
        self.chk_ultra.setChecked(bool(config.get("ultra_resolution", True)))
        self.chk_dolby.setChecked(bool(config.get("pull_dolby_audio", True)))
        self.chk_danmaku.setChecked(bool(config.get("saveDanmaku", False)))
        self.chk_audio_only.setChecked(bool(config.get("download_audio_only", False)))
        self.chk_reserve.setChecked(bool(config.get("reserveAudio", False)))
        self.chk_clipboard.setChecked(bool(config.get("auto_fill_data_from_clipboard", True)))
        self.chk_tip.setChecked(bool(config.get("show_download_tip", True)))
        idx = self.combo_codec.findData(int(config.get("video_codec", 7)))
        if idx >= 0:
            self.combo_codec.setCurrentIndex(idx)
        tidx = self.combo_theme.findData(config.get("theme", "light"))
        if tidx >= 0:
            self.combo_theme.setCurrentIndex(tidx)
        lidx = self.combo_language.findData(config.get("language", "zh"))
        if lidx >= 0:
            self.combo_language.setCurrentIndex(lidx)
        self.line_yt_proxy.setText(config.get("youtube_proxy", ""))
        self.line_vod_cookie.setText(config.get("vod_cookiefile", ""))
        bidx = self.combo_cookies_browser.findData(config.get("cookies_from_browser", ""))
        if bidx >= 0:
            self.combo_cookies_browser.setCurrentIndex(bidx)
        self.refresh_account()

    def save(self, silent=False):
        config.set_many({
            "downloadPath": self.line_path.text().strip() or config.app_root() + "/Download",
            "naming_template": self.line_name_tpl.text().strip() or "{page:03d}-{name}",
            "max_thread_count": self.spin_concurrent.value(),
            "chunk_threads": self.spin_chunks.value(),
            "skip_existing": self.chk_skip.isChecked(),
            "convert_flv_to_mp4": self.chk_convert.isChecked(),
            "disable_title_length_limit": self.chk_limit.isChecked(),
            "ultra_resolution": self.chk_ultra.isChecked(),
            "pull_dolby_audio": self.chk_dolby.isChecked(),
            "saveDanmaku": self.chk_danmaku.isChecked(),
            "download_audio_only": self.chk_audio_only.isChecked(),
            "reserveAudio": self.chk_reserve.isChecked(),
            "auto_fill_data_from_clipboard": self.chk_clipboard.isChecked(),
            "show_download_tip": self.chk_tip.isChecked(),
            "video_codec": self.combo_codec.currentData(),
            "youtube_proxy": self.line_yt_proxy.text().strip(),
            "vod_cookiefile": self.line_vod_cookie.text().strip(),
            "cookies_from_browser": self.combo_cookies_browser.currentData() or "",
            "theme": self.combo_theme.currentData(),
            "language": self.combo_language.currentData(),
        })
        self.settings_changed.emit()
        if not silent:
            QtWidgets.QMessageBox.information(self, tr("设置"), tr("设置已保存"))

    def browse_path(self):
        path = QtWidgets.QFileDialog.getExistingDirectory(self, tr("选择下载目录"), self.line_path.text())
        if path:
            self.line_path.setText(path)

    def browse_cookie_file(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("选择 cookies.txt（Netscape 格式）"), "", tr("Cookie 文件 (*.txt);;所有文件 (*)"))
        if path:
            self.line_vod_cookie.setText(path)

    def open_path(self):
        path = self.line_path.text().strip()
        if os.path.isdir(path):
            os.startfile(path)
        else:
            QtWidgets.QMessageBox.warning(self, tr("提示"), tr("下载目录不存在"))

    def open_login(self):
        from ui.login import LoginDialog
        dlg = LoginDialog(self)
        dlg.logged_in.connect(self._on_login_done)
        dlg.exec()

    def _on_login_done(self):
        self.refresh_account()
        self.login_changed.emit()

    def logout(self):
        if config.get_passport() is None:
            return
        if QtWidgets.QMessageBox.question(self, tr("退出登录"), tr("确定要清除本地登录凭据吗？")) == QtWidgets.QMessageBox.StandardButton.Yes:
            config.clear_passport()
            self.refresh_account()
            self.login_changed.emit()

    def refresh_account(self):
        passport = config.get_passport()
        if passport is None:
            self.lbl_account.setText(tr("未登录 · 仅可下载公开/试看内容"))
            self.btn_logout.setEnabled(False)
            self.btn_login.setText(tr("扫码登录"))
            return
        self.btn_login.setText(tr("重新扫码登录"))
        self.btn_logout.setEnabled(True)
        self.lbl_account.setText(tr("正在验证账号…"))
        fetch = AsyncFetch(config.account_info, parent=self)
        fetch.finished_ok.connect(self._show_account)
        fetch.failed.connect(lambda e: self.lbl_account.setText(tr("账号状态异常：{}").format(e)))
        fetch.start()

    def _show_account(self, info):
        if info and info.get("uname"):
            vip = tr(" · 大会员") if info.get("vip") else ""
            self.lbl_account.setText(tr("已登录：{} (MID {}){}").format(info["uname"], info.get("mid"), vip))
        else:
            self.lbl_account.setText(tr("登录凭据已失效，请重新扫码登录"))
