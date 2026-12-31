"""Classic-style main window for VideoDownloader (MGX Edition)."""
import os

from PySide6 import QtCore, QtGui, QtWidgets

import config
from i18n import tr
from core import naming, parser, resolver, task_factory, youtube
from ui.about_page import AboutPage
from ui.courses_page import CoursesPage
from ui.download_page import DownloadPage
from ui.login import LoginDialog
from ui.settings_page import SettingsPage
from ui.theme import apply_theme
from ui.widgets import AsyncFetch, Card, load_pixmap

APP_NAME = "VideoDownloader"

ICON_PATH = config.resource_path("icon/icon.png")
PLACEHOLDER = config.resource_path("resources/placeholder.png")


class QuickDownloadPage(QtWidgets.QWidget):
    def __init__(self, download_page, settings_page, parent=None):
        super().__init__(parent)
        self.download_page = download_page
        self.settings_page = settings_page
        self.info = None
        self.episodes = []
        self.quality_map = {}
        self.audio_title_map = {}
        self.ai_title_map = {}
        self.resolve_fetch = None
        self.format_fetch = None
        self.cover_fetch = None
        self.auto_clipboard = bool(config.get("auto_fill_data_from_clipboard", True))

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(12)

        header = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel(tr("快捷下载"))
        title.setObjectName("sectionTitle")
        self.type_badge = QtWidgets.QLabel(tr("等待输入"))
        self.type_badge.setObjectName("badge")
        header.addWidget(title)
        header.addWidget(self.type_badge)
        header.addStretch(1)
        hint = QtWidgets.QLabel(tr("支持 B 站 BV / AV / MD / EP、课程 ss/ep、收藏夹、合集、UP 主空间，"
                                "以及 YouTube / 腾讯视频 / 爱奇艺 / 芒果TV / 优酷 链接"))
        hint.setObjectName("muted")
        header.addWidget(hint)
        root.addLayout(header)

        # Input bar
        input_row = QtWidgets.QHBoxLayout()
        self.line_input = QtWidgets.QLineEdit()
        self.line_input.setPlaceholderText(tr("粘贴 B 站 / YouTube / 腾讯视频 / 爱奇艺 / 芒果TV / 优酷 链接，或输入 BV / AV / MD / EP / ss / ep 号…"))
        self.line_input.setMinimumHeight(40)
        self.btn_parse = QtWidgets.QPushButton(tr("解析"))
        self.btn_parse.setObjectName("Primary")
        self.btn_parse.setFixedSize(90, 40)
        self.btn_paste = QtWidgets.QPushButton(tr("粘贴"))
        self.btn_paste.setFixedSize(66, 40)
        input_row.addWidget(self.line_input, 1)
        input_row.addWidget(self.btn_parse)
        input_row.addWidget(self.btn_paste)
        root.addLayout(input_row)
        self.err_label = QtWidgets.QLabel("")
        self.err_label.setObjectName("errorText")
        self.err_label.setWordWrap(True)
        root.addWidget(self.err_label)

        # Preview card
        self.preview = Card(self)
        self.preview.hide()
        pv = QtWidgets.QHBoxLayout(self.preview)
        pv.setContentsMargins(14, 12, 14, 12)
        pv.setSpacing(14)
        self.cover = QtWidgets.QLabel()
        self.cover.setFixedSize(132, 82)
        self.cover.setStyleSheet("background:#f5f6f8;border:1px solid #cfd4dd;")
        self.cover.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        pv.addWidget(self.cover)
        pv_info = QtWidgets.QVBoxLayout()
        pv_info.setSpacing(5)
        self.lbl_title = QtWidgets.QLabel("")
        self.lbl_title.setObjectName("cardTitle")
        self.lbl_title.setWordWrap(True)
        self.lbl_meta = QtWidgets.QLabel("")
        self.lbl_meta.setObjectName("muted")
        self.lbl_desc = QtWidgets.QLabel("")
        self.lbl_desc.setObjectName("muted")
        self.lbl_desc.setMaximumHeight(42)
        self.lbl_desc.setWordWrap(True)
        self.lbl_warn = QtWidgets.QLabel("")
        self.lbl_warn.setObjectName("hint")
        self.lbl_warn.setWordWrap(True)
        for w in (self.lbl_title, self.lbl_meta, self.lbl_desc, self.lbl_warn):
            pv_info.addWidget(w)
        pv.addLayout(pv_info, 1)
        root.addWidget(self.preview)

        # Episodes
        self.eps_card = Card(self)
        self.eps_card.hide()
        el = QtWidgets.QVBoxLayout(self.eps_card)
        el.setContentsMargins(14, 12, 14, 12)
        el.setSpacing(8)
        ep_head = QtWidgets.QHBoxLayout()
        t = QtWidgets.QLabel(tr("选择分集 / 课时"))
        t.setObjectName("cardTitle")
        ep_head.addWidget(t)
        ep_head.addStretch(1)
        for label, fn in ((tr("全选"), self.select_all), (tr("反选"), self.invert_selection),
                          (tr("清空"), self.clear_selection)):
            b = QtWidgets.QPushButton(label)
            b.setObjectName("Ghost")
            b.clicked.connect(fn)
            ep_head.addWidget(b)
        el.addLayout(ep_head)

        range_row = QtWidgets.QHBoxLayout()
        self.line_range = QtWidgets.QLineEdit()
        self.line_range.setPlaceholderText(tr("快速选集，例如：1-3, 5, 8-10（留空点击按钮则反选全部）"))
        self.btn_range = QtWidgets.QPushButton(tr("应用选集"))
        range_row.addWidget(self.line_range, 1)
        range_row.addWidget(self.btn_range)
        el.addLayout(range_row)

        self.table = QtWidgets.QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["", tr("序号"), tr("标题"), tr("时长 / 状态")])
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        # NoEditTriggers blocks checkbox clicks, so toggle per-row via clicks.
        self.table.itemClicked.connect(self._toggle_episode_check)
        self.table.setMaximumHeight(220)
        el.addWidget(self.table)
        root.addWidget(self.eps_card)

        # Config card
        self.config_card = Card(self)
        self.config_card.hide()
        cl = QtWidgets.QVBoxLayout(self.config_card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(10)
        opts = QtWidgets.QHBoxLayout()
        opts.addWidget(QtWidgets.QLabel(tr("画质")))
        self.combo_quality = QtWidgets.QComboBox()
        self.combo_quality.setMinimumWidth(140)
        opts.addWidget(self.combo_quality)
        opts.addWidget(QtWidgets.QLabel(tr("编码")))
        self.combo_codec = QtWidgets.QComboBox()
        for label, cid in SettingsPage.CODECS:
            self.combo_codec.addItem(tr(label), cid)
        opts.addWidget(self.combo_codec)
        opts.addWidget(QtWidgets.QLabel(tr("特殊音频")))
        self.combo_audio = QtWidgets.QComboBox()
        self.combo_audio.addItem(tr("默认"), "")
        opts.addWidget(self.combo_audio)
        opts.addWidget(QtWidgets.QLabel(tr("AI 原声")))
        self.combo_ai = QtWidgets.QComboBox()
        self.combo_ai.addItem(tr("默认"), "")
        opts.addWidget(self.combo_ai)
        opts.addStretch(1)
        cl.addLayout(opts)

        check_row = QtWidgets.QHBoxLayout()
        self.chk_danmaku = QtWidgets.QCheckBox(tr("下载弹幕 (ASS)"))
        self.chk_audio_only = QtWidgets.QCheckBox(tr("仅下载音频"))
        self.lbl_preview_name = QtWidgets.QLabel("")
        self.lbl_preview_name.setObjectName("muted")
        check_row.addWidget(self.chk_danmaku)
        check_row.addWidget(self.chk_audio_only)
        check_row.addWidget(self.lbl_preview_name, 1)
        cl.addLayout(check_row)
        root.addWidget(self.config_card)

        submit_row = QtWidgets.QHBoxLayout()
        submit_row.addStretch(1)
        self.btn_submit = QtWidgets.QPushButton(tr("加入下载队列"))
        self.btn_submit.setObjectName("Primary")
        self.btn_submit.setMinimumSize(180, 40)
        self.btn_submit.setEnabled(False)
        submit_row.addWidget(self.btn_submit)
        root.addLayout(submit_row)
        root.addStretch(1)

        self.line_input.textChanged.connect(self._on_input_changed)
        self.btn_parse.clicked.connect(self.parse_input)
        self.line_input.returnPressed.connect(self.parse_input)
        self.btn_paste.clicked.connect(self.paste_from_clipboard)
        self.btn_range.clicked.connect(self.apply_range)
        self.btn_submit.clicked.connect(self.submit)
        self.combo_quality.currentIndexChanged.connect(self._update_naming_preview)
        self.installEventFilter(self)

    def eventFilter(self, watched, event):
        if watched == self and event.type() == QtCore.QEvent.Type.WindowActivate:
            self.auto_clipboard = bool(config.get("auto_fill_data_from_clipboard", True))
            if self.auto_clipboard:
                import pyperclip
                try:
                    clip = pyperclip.paste().strip()
                    if clip and parser.parse(clip) and clip != self.line_input.text().strip():
                        self.line_input.setText(clip)
                except Exception:
                    pass
        return super().eventFilter(watched, event)

    def _on_input_changed(self, text):
        p = parser.parse(text)
        if p is None:
            self.type_badge.setText(tr("等待输入"))
            self.type_badge.setObjectName("badge")
            self.btn_parse.setEnabled(False)
        else:
            self.type_badge.setText(tr("识别：{}").format(tr(p.label)))
            self.type_badge.setObjectName("badgeGreen")
            self.btn_parse.setEnabled(True)
        self.type_badge.style().unpolish(self.type_badge)
        self.type_badge.style().polish(self.type_badge)

    def paste_from_clipboard(self):
        import pyperclip
        try:
            self.line_input.setText(pyperclip.paste().strip())
        except Exception as exc:
            self.err_label.setText(tr("读取剪贴板失败：{}").format(exc))

    def parse_input(self):
        src = parser.parse(self.line_input.text())
        if src is None:
            self.err_label.setText(tr("无法识别链接或 ID，请检查输入"))
            return
        self.err_label.setText(tr("正在解析…"))
        self.btn_parse.setEnabled(False)
        self.preview.hide()
        self.eps_card.hide()
        self.config_card.hide()
        self.btn_submit.setEnabled(False)
        self.info = None
        self.episodes = []
        passport = config.get_passport()
        if self.resolve_fetch and self.resolve_fetch.isRunning():
            return
        self.resolve_fetch = AsyncFetch(resolver.resolve, src, passport, parent=self)
        self.resolve_fetch.finished_ok.connect(self._on_resolved)
        self.resolve_fetch.failed.connect(self._on_resolve_error)
        self.resolve_fetch.start()

    def _on_resolve_error(self, err):
        self.btn_parse.setEnabled(True)
        self.err_label.setText(tr("解析失败：{}").format(err))

    def _on_resolved(self, info):
        self.btn_parse.setEnabled(True)
        self.err_label.setText("")
        if info.get("kind") == parser.KIND_PURCHASED_LIST:
            self.err_label.setText(tr("已识别「我的已购课程」，正在切换到课程列表…"))
            self.window().show_courses_and_load()
            return
        self.info = info
        self.episodes = info.get("episodes") or []
        if not self.episodes:
            self.err_label.setText(tr("未找到可下载的分集"))
            return
        self.preview.show()
        self.eps_card.show()
        self.config_card.show()
        self.lbl_title.setText(info.get("title") or "")
        meta_parts = []
        if info.get("uploader"):
            meta_parts.append(tr("UP 主 / 讲师：{}").format(info["uploader"]))
        meta_parts.append(tr("{} 个分集").format(len(self.episodes)))
        if info.get("kind") == parser.KIND_COURSE:
            meta_parts.append(tr("已购买") if info.get("payed") else tr("未购买（仅试看）"))
        self.lbl_meta.setText("  ·  ".join(meta_parts))
        self.lbl_desc.setText(info.get("subtitle") or "")
        self.lbl_warn.setText("\n".join(info.get("warnings") or []))
        self._load_cover(info.get("cover") or "")
        self._fill_episodes()
        chk = config.get_all()
        self.chk_danmaku.setChecked(bool(chk.get("saveDanmaku", False)))
        self.chk_audio_only.setChecked(bool(chk.get("download_audio_only", False)))
        idx = self.combo_codec.findData(int(chk.get("video_codec", 7)))
        if idx >= 0:
            self.combo_codec.setCurrentIndex(idx)
        self._load_formats()

    def _load_cover(self, url):
        if not url:
            self.cover.setText(tr("无封面"))
            return
        if url.startswith("//"):
            url = "https:" + url
        self.cover_fetch = AsyncFetch(load_pixmap, url, 132, 82, PLACEHOLDER, parent=self)
        self.cover_fetch.finished_ok.connect(lambda pix: self.cover.setPixmap(QtGui.QPixmap(pix)) if pix else None)
        self.cover_fetch.start()

    def _fill_episodes(self):
        self.table.setRowCount(len(self.episodes))
        for i, ep in enumerate(self.episodes):
            c0 = QtWidgets.QTableWidgetItem()
            c0.setFlags(QtCore.Qt.ItemFlag.ItemIsUserCheckable | QtCore.Qt.ItemFlag.ItemIsEnabled)
            c0.setCheckState(QtCore.Qt.CheckState.Checked if ep.get("status", 1) == 1 else QtCore.Qt.CheckState.Unchecked)
            self.table.setItem(i, 0, c0)
            self.table.setItem(i, 1, QtWidgets.QTableWidgetItem(str(ep.get("page", i + 1))))
            self.table.setItem(i, 2, QtWidgets.QTableWidgetItem(ep.get("name") or ""))
            tail = naming.format_duration(ep.get("duration"))
            if ep.get("notes"):
                tail = (tail + "  ·  " if tail else "") + ep["notes"]
            self.table.setItem(i, 3, QtWidgets.QTableWidgetItem(tail))
        self.table.resizeRowsToContents()
        self.btn_submit.setEnabled(True)
        self._update_naming_preview()

    def _load_formats(self):
        if not self.episodes:
            return
        self.combo_quality.clear()
        self.combo_audio.clear()
        self.combo_ai.clear()
        self.combo_audio.addItem(tr("默认"), "")
        self.combo_ai.addItem(tr("默认"), "")
        self.quality_map = {}
        self.audio_title_map = {}
        self.ai_title_map = {}
        ep = self.episodes[0]
        if ep.get("type") in ("youtube", "vod"):
            # YouTube / CN platforms: resolutions come from yt-dlp or you-get; codec / AI N/A
            self.combo_quality.addItem(tr("最高可用"), 0)
            self.quality_map[tr("最高可用")] = 0
            for widget in (self.combo_codec, self.combo_audio, self.combo_ai, self.chk_danmaku):
                widget.setEnabled(False)
            if ep.get("backend") == "youget" or self.info.get("quality_options"):
                # you-get fallback already returned quality options during resolve
                self._on_youtube_resolutions(self.info.get("quality_options") or [])
                return
            proxy = config.get("youtube_proxy", "") or None if ep.get("type") == "youtube" else None
            cookiefile = config.get("vod_cookiefile", "") or None
            from_browser = config.get("cookies_from_browser", "") or None
            self.err_label.setText(tr("正在获取可用分辨率…") if ep.get("type") == "youtube"
                                   else tr("正在获取分辨率（会员内容需已配置 Cookie）…"))
            self.format_fetch = AsyncFetch(youtube.resolution_options_for_episode,
                                           ep, proxy, cookiefile, from_browser, parent=self)
            self.format_fetch.finished_ok.connect(self._on_youtube_resolutions)
            self.format_fetch.failed.connect(self._on_youtube_resolutions_error)
            self.format_fetch.start()
            self._update_naming_preview()
            return
        for widget in (self.combo_codec, self.combo_audio, self.combo_ai, self.chk_danmaku):
            widget.setEnabled(True)
        fnval = task_factory.compute_fnval(
            bool(config.get("ultra_resolution", True)),
            bool(config.get("pull_dolby_audio", True)),
        )
        passport = config.get_passport()
        self.format_fetch = AsyncFetch(resolver.get_playurl, ep, fnval, None, passport, parent=self)
        self.format_fetch.finished_ok.connect(self._on_formats)
        self.format_fetch.failed.connect(lambda e: self._set_default_qualities())
        self.format_fetch.start()

    def _on_youtube_resolutions(self, opts):
        self.err_label.setText("")
        if not opts:
            self.err_label.setText(tr("未获取到分辨率列表，将默认下载最高可用画质"))
            return
        current = self.combo_quality.currentData()
        self.combo_quality.clear()
        for height, label in opts:
            self.combo_quality.addItem(label, height)
            self.quality_map[label] = height
        if current is not None:
            idx = self.combo_quality.findData(current)
            if idx >= 0:
                self.combo_quality.setCurrentIndex(idx)
        self._update_naming_preview()

    def _on_youtube_resolutions_error(self, err):
        self.err_label.setText(tr("获取 YouTube 分辨率失败：{}\n仍可使用「最高可用」直接加入下载队列").format(err))
        self._update_naming_preview()

    def _set_default_qualities(self):
        self.combo_quality.clear()
        for qid, desc in [(127, tr("最高可用")), (112, tr("1080P 高码率")), (80, tr("1080P 高清")),
                          (64, "720P"), (32, "480P"), (16, "360P")]:
            self.combo_quality.addItem(desc, qid)
            self.quality_map[desc] = qid

    # Quality options are now built strictly from the streams actually present
    # in the playurl response (see _on_formats / resolver.available_qualities).

    def _on_formats(self, playurl):
        opts = resolver.quality_options(playurl)
        if not opts:
            self._set_default_qualities()
            return
        desc_map = {qid: desc for qid, desc in opts}
        # Offer ONLY qualities actually present in the response streams, plus
        # "best available". support_formats lists VIP-only tiers too, and
        # selecting one of those used to silently download a lower quality.
        avail = resolver.available_qualities(playurl)
        merged = {127: tr("最高可用")}
        for qid in sorted(avail, reverse=True):
            merged[qid] = tr(desc_map.get(qid) or "画质 {}".format(qid))
        for qid, desc in sorted(merged.items(), key=lambda x: x[0], reverse=True):
            self.combo_quality.addItem(desc, qid)
            self.quality_map[desc] = qid
        for audio in resolver.special_audio_options(playurl):
            label = "Hi-Res FLAC" if audio == "flac" else tr("Dolby 杜比音效")
            self.combo_audio.addItem(label, audio)
            self.audio_title_map[label] = audio
        for item in resolver.ai_language_options(playurl):
            title = item.get("title") or item.get("lang") or ""
            if title:
                self.combo_ai.addItem(title, item.get("lang"))
                self.ai_title_map[title] = item.get("lang")
        self._update_naming_preview()

    def _toggle_episode_check(self, item):
        """Clicking anywhere in a row toggles that episode's checkbox
        (NoEditTriggers disables direct checkbox clicks)."""
        it = self.table.item(item.row(), 0)
        if it is None or not (it.flags() & QtCore.Qt.ItemFlag.ItemIsUserCheckable):
            return
        it.setCheckState(QtCore.Qt.CheckState.Unchecked if it.checkState() == QtCore.Qt.CheckState.Checked
                         else QtCore.Qt.CheckState.Checked)

    def select_all(self):
        for row in range(self.table.rowCount()):
            self.table.item(row, 0).setCheckState(QtCore.Qt.CheckState.Checked)

    def clear_selection(self):
        for row in range(self.table.rowCount()):
            self.table.item(row, 0).setCheckState(QtCore.Qt.CheckState.Unchecked)

    def invert_selection(self):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            item.setCheckState(QtCore.Qt.CheckState.Unchecked if item.checkState() == QtCore.Qt.CheckState.Checked
                               else QtCore.Qt.CheckState.Checked)

    def apply_range(self):
        text = self.line_range.text().strip()
        if not text:
            self.invert_selection()
            return
        total = self.table.rowCount()
        selected = set()
        try:
            for block in text.replace(" ", "").split(","):
                if not block:
                    continue
                if "-" in block:
                    a, b = block.split("-", 1)
                    lo, hi = int(a), int(b)
                    if lo < 1 or hi > total or lo > hi:
                        raise ValueError
                    selected.update(range(lo - 1, hi))
                else:
                    n = int(block)
                    if n < 1 or n > total:
                        raise ValueError
                    selected.add(n - 1)
        except ValueError:
            QtWidgets.QMessageBox.warning(self, tr("选集格式错误"), tr("请输入如 1-3,5,8-10 的序号，且不超过总集数"))
            return
        for row in range(total):
            self.table.item(row, 0).setCheckState(
                QtCore.Qt.CheckState.Checked if row in selected else QtCore.Qt.CheckState.Unchecked
            )

    def _update_naming_preview(self, *_):
        if not self.episodes:
            return
        settings = config.get_all()
        folder, base = naming.prepare_paths(
            settings, {"episode": self.episodes[0]},
            self.info.get("title", ""), self.combo_quality.currentText(), self.info.get("uploader", ""),
        )
        self.lbl_preview_name.setText(tr("保存为：{}\\{}.mp4").format(os.path.basename(folder), base))

    def selected_episodes(self):
        return [ep for i, ep in enumerate(self.episodes)
                if self.table.item(i, 0).checkState() == QtCore.Qt.CheckState.Checked]

    def submit(self):
        eps = self.selected_episodes()
        if not eps:
            QtWidgets.QMessageBox.information(self, tr("提示"), tr("请至少勾选一个分集"))
            return
        settings = config.get_all()
        download_dir = settings.get("downloadPath") or ""
        if not download_dir:
            QtWidgets.QMessageBox.warning(
                self, tr("未设置下载目录"),
                tr("请先到「设置」页选择下载目录并保存"))
            self.window().show_tab(3)
            return
        os.makedirs(download_dir, exist_ok=True)
        quality = self.combo_quality.currentData() or 127
        codec = self.combo_codec.currentData() or 7
        special = self.combo_audio.currentData() or None
        ai_lang = self.combo_ai.currentData() or None
        tasks = task_factory.build_download_tasks(
            self.info, eps, settings, quality=quality, codec=codec,
            quality_desc=self.combo_quality.currentText(),
            only_audio=self.chk_audio_only.isChecked(),
            save_danmaku=self.chk_danmaku.isChecked(),
            special_audio=special, ai_language=ai_lang,
        )
        # Confirmation step: review video info + quality/audio before downloading
        if not self._confirm_submission(download_dir, len(eps)):
            return
        self.download_page.push_tasks(tasks)
        mw = self.window()
        mw.show_tab(2)
        if config.get("show_download_tip", True):
            QtWidgets.QMessageBox.information(
                mw, tr("已加入队列"), tr("已添加 {} 个下载任务，可在「下载队列」查看进度").format(len(tasks))
            )

    def _confirm_submission(self, download_dir, ep_count):
        """Show a summary of the pending download; return True when confirmed."""
        info = self.info or {}
        lines = [
            tr("标题：{}").format(info.get("title") or ""),
        ]
        if info.get("uploader"):
            lines.append(tr("UP 主 / 讲师：{}").format(info["uploader"]))
        lines.append(tr("分集数：{}").format(ep_count))
        lines.append(tr("画质：{}").format(self.combo_quality.currentText()))
        if self.chk_audio_only.isChecked():
            lines.append(tr("仅下载音频：是"))
        if self.chk_danmaku.isChecked() and self.chk_danmaku.isEnabled():
            lines.append(tr("下载弹幕 (ASS)：是"))
        lines.append(tr("保存到：{}").format(download_dir))
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle(tr("确认下载"))
        box.setIcon(QtWidgets.QMessageBox.Icon.Question)
        box.setText(tr("确认以下设置加入下载队列？\n\n{}").format("\n".join(lines)))
        yes = box.addButton(tr("确认下载"), QtWidgets.QMessageBox.ButtonRole.AcceptRole)
        box.addButton(tr("取消"), QtWidgets.QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is yes


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VideoDownloader v{}".format(config.display_version()))
        self.setMinimumSize(1020, 680)
        self.resize(1180, 760)
        icon = QtGui.QIcon(config.resource_path("icon/icon.ico"))
        if not icon.isNull():
            self.setWindowIcon(icon)

        root = QtWidgets.QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        layout = QtWidgets.QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Compact top bar (title + account), mirroring the classic layout
        topbar = QtWidgets.QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(48)
        tl = QtWidgets.QHBoxLayout(topbar)
        tl.setContentsMargins(14, 6, 14, 6)
        tl.setSpacing(10)
        if os.path.isfile(ICON_PATH):
            ico = QtWidgets.QLabel()
            ico.setPixmap(QtGui.QPixmap(ICON_PATH).scaled(26, 26, QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                                                          QtCore.Qt.TransformationMode.SmoothTransformation))
            tl.addWidget(ico)
        b1 = QtWidgets.QLabel(APP_NAME)
        b1.setObjectName("brand")
        b2 = QtWidgets.QLabel(tr("B 站 · YouTube · 腾讯视频 · 爱奇艺 · 芒果TV · 优酷 · v{}").format(config.display_version()))
        b2.setObjectName("muted")
        tl.addWidget(b1)
        tl.addWidget(b2)
        tl.addStretch(1)
        self.lbl_side_account = QtWidgets.QLabel(tr("未登录"))
        self.lbl_side_account.setObjectName("muted")
        self.btn_side_login = QtWidgets.QPushButton(tr("扫码登录"))
        self.btn_side_login.clicked.connect(self.open_login)
        tl.addWidget(self.lbl_side_account)
        tl.addWidget(self.btn_side_login)
        layout.addWidget(topbar)

        # Classic top tab bar
        self.tabs = QtWidgets.QTabWidget()
        self.download_page = DownloadPage(self)
        self.settings_page = SettingsPage(self)
        self.quick_page = QuickDownloadPage(self.download_page, self.settings_page, self)
        self.courses_page = CoursesPage(self.download_page, self)

        self.pages = [self.quick_page, self.courses_page, self.download_page,
                      self.settings_page, AboutPage(self)]
        for label, page in zip([tr("输入"), tr("我的课程"), tr("下载"), tr("设置"), tr("关于")], self.pages):
            self.tabs.addTab(page, label)
        self.tabs.setTabPosition(QtWidgets.QTabWidget.TabPosition.North)
        layout.addWidget(self.tabs, 1)

        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.settings_page.settings_changed.connect(self._on_settings_changed)
        self.settings_page.login_changed.connect(self.refresh_account)
        self.download_page.task_completed.connect(self._on_task_completed)
        self.courses_page.courses_loaded.connect(lambda n: None)
        self.show_tab(0)
        self.refresh_account()
        apply_theme(QtWidgets.QApplication.instance(), config.get("theme", "light"))

    def show_tab(self, index):
        self.tabs.setCurrentIndex(index)
        self._on_tab_changed(index)

    def _on_tab_changed(self, index):
        if index == 1:
            if config.get_passport() and not self.courses_page.cards:
                self.courses_page.load()

    def show_courses_and_load(self):
        self.show_tab(1)
        self.courses_page.load()

    def open_login(self):
        dlg = LoginDialog(self)
        dlg.logged_in.connect(self.refresh_account)
        dlg.exec()

    def refresh_account(self):
        passport = config.get_passport()
        if passport is None:
            self.lbl_side_account.setText(tr("未登录"))
            self.btn_side_login.setText(tr("扫码登录"))
            return
        self.lbl_side_account.setText(tr("正在验证…"))
        fetch = AsyncFetch(config.account_info, parent=self)
        fetch.finished_ok.connect(self._show_account)
        fetch.failed.connect(lambda e: self.lbl_side_account.setText(tr("登录状态异常")))
        fetch.start()

    def _show_account(self, info):
        if info and info.get("uname"):
            self.lbl_side_account.setText(tr("已登录：{}\n{}").format(
                info["uname"], tr("大会员") if info.get("vip") else tr("普通账号")
            ))
            self.btn_side_login.setText(tr("重新登录"))
        else:
            self.lbl_side_account.setText(tr("登录已失效，请重新扫码"))
            self.btn_side_login.setText(tr("重新登录"))

    def _on_settings_changed(self):
        self.quick_page.auto_clipboard = bool(config.get("auto_fill_data_from_clipboard", True))
        apply_theme(QtWidgets.QApplication.instance(), config.get("theme", "light"))

    def _on_task_completed(self, state, files):
        if state == "completed" and files:
            self.lbl_side_account.setToolTip(tr("最近完成：{}").format(os.path.basename(files[0])))

    def closeEvent(self, event):
        self.settings_page.save(silent=True)
        if self.download_page.shutdown():
            event.accept()
        else:
            event.ignore()
