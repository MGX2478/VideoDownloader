"""Purchased Bilibili courses browser and batch download."""
import os

from PySide6 import QtCore, QtGui, QtWidgets

import config
from i18n import tr
from core import course, parser, resolver, task_factory
from ui.widgets import AsyncFetch, Card, load_pixmap

PLACEHOLDER = config.resource_path("resources/placeholder.png")


class CourseDetailDialog(QtWidgets.QDialog):
    """Course info intro + quality/audio selection + confirm-to-download."""

    def __init__(self, season_id, title, download_page, parent=None):
        super().__init__(parent)
        self.season_id = season_id
        self.download_page = download_page
        self.info = None
        self.episodes = []
        self.setWindowTitle(tr("课程详情 · {}").format(title))
        self.resize(720, 560)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        self.lbl_loading = QtWidgets.QLabel(tr("正在加载课程信息…"))
        self.lbl_loading.setObjectName("muted")
        self.lbl_loading.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.lbl_loading)

        # info card
        self.info_card = Card(self)
        self.info_card.hide()
        ic = QtWidgets.QHBoxLayout(self.info_card)
        ic.setContentsMargins(14, 12, 14, 12)
        ic.setSpacing(14)
        self.cover = QtWidgets.QLabel()
        self.cover.setFixedSize(220, 132)
        self.cover.setStyleSheet("background:#f5f6f8;border:1px solid #cfd4dd;")
        self.cover.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        ic.addWidget(self.cover)
        iv = QtWidgets.QVBoxLayout()
        iv.setSpacing(6)
        self.lbl_title = QtWidgets.QLabel("")
        self.lbl_title.setObjectName("cardTitle")
        self.lbl_title.setWordWrap(True)
        self.lbl_meta = QtWidgets.QLabel("")
        self.lbl_meta.setObjectName("muted")
        self.lbl_desc = QtWidgets.QLabel("")
        self.lbl_desc.setObjectName("muted")
        self.lbl_desc.setWordWrap(True)
        iv.addWidget(self.lbl_title)
        iv.addWidget(self.lbl_meta)
        iv.addWidget(self.lbl_desc, 1)
        ic.addLayout(iv, 1)
        root.addWidget(self.info_card)

        # episodes
        self.eps_card = Card(self)
        self.eps_card.hide()
        el = QtWidgets.QVBoxLayout(self.eps_card)
        el.setContentsMargins(14, 12, 14, 12)
        el.setSpacing(8)
        ep_head = QtWidgets.QHBoxLayout()
        ep_head.addWidget(QtWidgets.QLabel(tr("选择课时")))
        ep_head.addStretch(1)
        for label, fn in ((tr("全选"), self._select_all), (tr("清空"), self._clear_all)):
            b = QtWidgets.QPushButton(label)
            b.setObjectName("Ghost")
            b.clicked.connect(fn)
            ep_head.addWidget(b)
        el.addLayout(ep_head)
        self.table = QtWidgets.QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["", tr("序号"), tr("课时标题")])
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        # NoEditTriggers blocks direct checkbox clicks, so toggle per-row via clicks.
        self.table.itemClicked.connect(self._toggle_lesson_check)
        self.table.setMaximumHeight(220)
        el.addWidget(self.table)
        root.addWidget(self.eps_card, 1)

        # options
        self.opts_card = Card(self)
        self.opts_card.hide()
        ol = QtWidgets.QHBoxLayout(self.opts_card)
        ol.setContentsMargins(14, 12, 14, 12)
        ol.setSpacing(10)
        ol.addWidget(QtWidgets.QLabel(tr("画质")))
        self.combo_quality = QtWidgets.QComboBox()
        self.combo_quality.setMinimumWidth(120)
        for value, label in task_factory.BILI_QUALITY_LADDER:
            self.combo_quality.addItem(tr(label), value)
        ol.addWidget(self.combo_quality)
        self.chk_audio_only = QtWidgets.QCheckBox(tr("仅下载音频"))
        self.chk_danmaku = QtWidgets.QCheckBox(tr("下载弹幕 (ASS)"))
        ol.addWidget(self.chk_audio_only)
        ol.addWidget(self.chk_danmaku)
        ol.addStretch(1)
        root.addWidget(self.opts_card)

        self.lbl_warn = QtWidgets.QLabel("")
        self.lbl_warn.setObjectName("hint")
        self.lbl_warn.setWordWrap(True)
        self.lbl_warn.hide()
        root.addWidget(self.lbl_warn)

        btn_row = QtWidgets.QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_cancel = QtWidgets.QPushButton(tr("取消"))
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_confirm = QtWidgets.QPushButton(tr("确认下载"))
        self.btn_confirm.setObjectName("Primary")
        self.btn_confirm.setMinimumSize(140, 36)
        self.btn_confirm.setEnabled(False)
        self.btn_confirm.clicked.connect(self._confirm_download)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_confirm)
        root.addLayout(btn_row)

        QtCore.QTimer.singleShot(50, self._load_info)

    def _load_info(self):
        passport = config.get_passport()
        self.fetch = AsyncFetch(resolver.resolve, parser.parse("ss{}".format(self.season_id)),
                                passport, parent=self)
        self.fetch.finished_ok.connect(self._on_info)
        self.fetch.failed.connect(self._on_error)
        self.fetch.start()

    def _on_info(self, info):
        self.info = info
        self.episodes = info.get("episodes") or []
        self.lbl_loading.hide()
        self.info_card.show()
        self.eps_card.show()
        self.opts_card.show()
        self.lbl_title.setText(info.get("title") or "")
        paid = bool(info.get("payed"))
        meta = [info.get("uploader") and tr("讲师：{}").format(info["uploader"]),
                tr("共 {} 个课时").format(len(self.episodes)),
                tr("已购买") if paid else tr("未购买（仅试看）")]
        self.lbl_meta.setText("  ·  ".join(m for m in meta if m))
        self.lbl_desc.setText(info.get("subtitle") or "")
        warns = info.get("warnings") or []
        if warns:
            self.lbl_warn.setText("\n".join(warns))
            self.lbl_warn.show()
        self._fill_table(paid)
        self._load_real_qualities()
        url = info.get("cover") or ""
        if url:
            if url.startswith("//"):
                url = "https:" + url
            fetch = AsyncFetch(load_pixmap, url, 220, 132, PLACEHOLDER, parent=self)
            fetch.finished_ok.connect(self._set_cover)
            fetch.start()

    def _load_real_qualities(self):
        """Fetch the playurl for the first episode so the quality combo only
        offers qualities this account can actually download."""
        ep = next((e for e in self.episodes if e.get("cid")), None)
        if not ep:
            return
        fnval = task_factory.compute_fnval(
            bool(config.get("ultra_resolution", True)),
            bool(config.get("pull_dolby_audio", True)),
        )
        self.quality_fetch = AsyncFetch(
            resolver.get_playurl, ep, fnval, None, config.get_passport(), parent=self)
        self.quality_fetch.finished_ok.connect(self._on_real_qualities)
        self.quality_fetch.start()

    def _on_real_qualities(self, playurl):
        avail = resolver.available_qualities(playurl)
        if not avail:
            return
        desc_map = {qid: desc for qid, desc in resolver.quality_options(playurl)}
        current = self.combo_quality.currentData()
        self.combo_quality.clear()
        merged = {127: tr("最高可用")}
        for qid in sorted(avail, reverse=True):
            merged[qid] = tr(desc_map.get(qid) or "画质 {}".format(qid))
        for qid, label in sorted(merged.items(), key=lambda x: x[0], reverse=True):
            self.combo_quality.addItem(label, qid)
        if current is not None:
            idx = self.combo_quality.findData(current)
            if idx >= 0:
                self.combo_quality.setCurrentIndex(idx)

    def _set_cover(self, pix):
        if pix:
            self.cover.setPixmap(QtGui.QPixmap(pix))

    def _fill_table(self, paid):
        self.table.setRowCount(len(self.episodes))
        for i, ep in enumerate(self.episodes):
            c0 = QtWidgets.QTableWidgetItem()
            c0.setFlags(QtCore.Qt.ItemFlag.ItemIsUserCheckable | QtCore.Qt.ItemFlag.ItemIsEnabled)
            downloadable = paid or ep.get("status", 1) == 1
            c0.setCheckState(QtCore.Qt.CheckState.Checked if downloadable else QtCore.Qt.CheckState.Unchecked)
            self.table.setItem(i, 0, c0)
            self.table.setItem(i, 1, QtWidgets.QTableWidgetItem(str(ep.get("page", i + 1))))
            name = ep.get("name") or ""
            if not downloadable:
                name += "  ·  " + tr("未购买（仅试看）")
            self.table.setItem(i, 2, QtWidgets.QTableWidgetItem(name))
        self.table.resizeRowsToContents()
        self.btn_confirm.setEnabled(any(
            self.table.item(r, 0).checkState() == QtCore.Qt.CheckState.Checked
            for r in range(self.table.rowCount())))

    def _on_error(self, err):
        self.lbl_loading.setText(tr("课程信息加载失败：{}").format(err))

    def _toggle_lesson_check(self, item):
        """Clicking anywhere in a row toggles that lesson's checkbox, then
        refresh the confirm button (NoEditTriggers disables checkbox clicks)."""
        it = self.table.item(item.row(), 0)
        if it is None or not (it.flags() & QtCore.Qt.ItemFlag.ItemIsUserCheckable):
            return
        it.setCheckState(QtCore.Qt.CheckState.Unchecked if it.checkState() == QtCore.Qt.CheckState.Checked
                         else QtCore.Qt.CheckState.Checked)
        self._update_confirm_enabled()

    def _update_confirm_enabled(self):
        self.btn_confirm.setEnabled(any(
            self.table.item(r, 0).checkState() == QtCore.Qt.CheckState.Checked
            for r in range(self.table.rowCount())))

    def _select_all(self):
        for r in range(self.table.rowCount()):
            self.table.item(r, 0).setCheckState(QtCore.Qt.CheckState.Checked)
        self.btn_confirm.setEnabled(True)

    def _clear_all(self):
        for r in range(self.table.rowCount()):
            self.table.item(r, 0).setCheckState(QtCore.Qt.CheckState.Unchecked)
        self.btn_confirm.setEnabled(False)

    def _confirm_download(self):
        eps = [ep for i, ep in enumerate(self.episodes)
               if self.table.item(i, 0).checkState() == QtCore.Qt.CheckState.Checked]
        if not eps:
            QtWidgets.QMessageBox.information(self, tr("提示"), tr("请至少勾选一个课时"))
            return
        passport = config.get_passport()
        settings = config.get_all()
        tasks = task_factory.build_download_tasks(
            self.info, eps, settings,
            quality=self.combo_quality.currentData() or 127,
            quality_desc=self.combo_quality.currentText(),
            only_audio=self.chk_audio_only.isChecked(),
            save_danmaku=self.chk_danmaku.isChecked(),
        )
        self.download_page.push_tasks(tasks)
        self.accept()


class CourseCard(Card):
    download_requested = QtCore.Signal(int, str)
    detail_requested = QtCore.Signal(int, str)

    def __init__(self, item, parent=None):
        super().__init__(parent)
        self.season_id = int(item.get("id") or 0)
        self.title = item.get("title") or tr("未命名课程")
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(14, 12, 14, 12)
        row.setSpacing(14)

        self.check = QtWidgets.QCheckBox()
        self.check.setFixedWidth(22)
        row.addWidget(self.check)

        self.cover = QtWidgets.QLabel()
        self.cover.setFixedSize(132, 82)
        self.cover.setStyleSheet("background:#f5f6f8;border:1px solid #cfd4dd;")
        self.cover.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self.cover)

        info = QtWidgets.QVBoxLayout()
        info.setSpacing(5)
        t = QtWidgets.QLabel(self.title)
        t.setObjectName("cardTitle")
        t.setWordWrap(True)
        info.addWidget(t)
        sub = QtWidgets.QLabel(item.get("sub_title") or item.get("update_info") or "")
        sub.setObjectName("muted")
        sub.setWordWrap(True)
        info.addWidget(sub)
        meta = QtWidgets.QLabel(tr("课程 ID: ss{}  ·  {}").format(self.season_id, item.get("update_info") or ""))
        meta.setObjectName("muted")
        info.addWidget(meta)
        row.addLayout(info, 1)

        btn = QtWidgets.QPushButton(tr("查看详情 / 下载"))
        btn.setObjectName("Primary")
        btn.setFixedWidth(120)
        btn.clicked.connect(lambda: self.detail_requested.emit(self.season_id, self.title))
        row.addWidget(btn)

        self._load_cover(item.get("cover") or "")

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self.detail_requested.emit(self.season_id, self.title)
        super().mousePressEvent(event)

    def _load_cover(self, url):
        if not url:
            return
        if url.startswith("//"):
            url = "https:" + url
        fetch = AsyncFetch(load_pixmap, url, 132, 82, PLACEHOLDER, parent=self)
        fetch.finished_ok.connect(self._set_cover)
        fetch.start()

    def _set_cover(self, pix):
        if pix:
            self.cover.setPixmap(QtGui.QPixmap(pix))


class CoursesPage(QtWidgets.QWidget):
    courses_loaded = QtCore.Signal(int)

    def __init__(self, download_page, parent=None):
        super().__init__(parent)
        self.download_page = download_page
        self.cards = []
        self.fetch = None
        self.build_fetch = None

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        header = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel(tr("我的已购课程"))
        title.setObjectName("sectionTitle")
        self.lbl_status = QtWidgets.QLabel(tr("扫码登录后即可查看已购课程并批量下载"))
        self.lbl_status.setObjectName("muted")
        header.addWidget(title)
        header.addWidget(self.lbl_status, 1)
        self.btn_refresh = QtWidgets.QPushButton(tr("刷新列表"))
        self.btn_select = QtWidgets.QPushButton(tr("全选 / 取消"))
        self.combo_quality = QtWidgets.QComboBox()
        self.combo_quality.setMinimumWidth(110)
        self.combo_quality.setToolTip(tr("本次批量下载的画质"))
        for value, label in task_factory.BILI_QUALITY_LADDER:
            self.combo_quality.addItem(tr(label), value)
        self.btn_download = QtWidgets.QPushButton(tr("下载选中课程"))
        self.btn_download.setObjectName("Primary")
        header.addWidget(self.btn_refresh)
        header.addWidget(self.btn_select)
        header.addWidget(QtWidgets.QLabel(tr("画质")))
        header.addWidget(self.combo_quality)
        header.addWidget(self.btn_download)
        root.addLayout(header)

        hint = QtWidgets.QLabel(tr(
            "提示：本页仅读取您自己账号下已购买的课程，不支持也未绕过任何付费鉴权。"
            "也可在「快捷下载」直接粘贴 cheese/play/ss* 或 ep* 课程链接。"
        ))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        root.addWidget(hint)

        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QtWidgets.QWidget()
        self.layout_cards = QtWidgets.QVBoxLayout(holder)
        self.layout_cards.setContentsMargins(0, 0, 8, 0)
        self.layout_cards.setSpacing(10)
        self.layout_cards.addStretch(1)
        self.scroll.setWidget(holder)
        root.addWidget(self.scroll, 1)

        self.btn_refresh.clicked.connect(self.load)
        self.btn_select.clicked.connect(self.toggle_select_all)
        self.btn_download.clicked.connect(self.download_selected)

    def load(self):
        passport = config.get_passport()
        if passport is None:
            self.lbl_status.setText(tr("尚未登录，请先到「设置」扫码登录"))
            return
        self.lbl_status.setText(tr("正在加载已购课程…"))
        self.btn_refresh.setEnabled(False)
        if self.fetch and self.fetch.isRunning():
            return
        self.fetch = AsyncFetch(course.get_all_purchased_courses, passport, parent=self)
        self.fetch.finished_ok.connect(self._on_loaded)
        self.fetch.failed.connect(self._on_error)
        self.fetch.start()

    def _on_loaded(self, items):
        self.btn_refresh.setEnabled(True)
        self._clear_cards()
        if not items:
            self.lbl_status.setText(tr("当前账号暂无已购课程"))
            return
        for item in items:
            if int(item.get("status") or 0) == -3:
                continue
            card = CourseCard(item, self)
            card.detail_requested.connect(self._open_detail)
            card.download_requested.connect(self._download_course_by_id)
            self.layout_cards.insertWidget(self.layout_cards.count() - 1, card)
            self.cards.append(card)
        self.lbl_status.setText(tr("共 {} 门已购课程").format(len(self.cards)))
        self.courses_loaded.emit(len(self.cards))

    def _on_error(self, err):
        self.btn_refresh.setEnabled(True)
        self.lbl_status.setText(tr("加载失败：{}").format(err))

    def _clear_cards(self):
        for card in self.cards:
            card.setParent(None)
            card.deleteLater()
        self.cards = []

    def toggle_select_all(self):
        if not self.cards:
            return
        target = not all(c.check.isChecked() for c in self.cards)
        for c in self.cards:
            c.check.setChecked(target)

    def download_selected(self):
        selected = [c for c in self.cards if c.check.isChecked()]
        if not selected:
            QtWidgets.QMessageBox.information(self, tr("提示"), tr("请先勾选要下载的课程"))
            return
        self.btn_download.setEnabled(False)
        self.lbl_status.setText(tr("正在解析 {} 门课程…").format(len(selected)))
        self.build_fetch = AsyncFetch(
            self._build_tasks, [(c.season_id, c.title) for c in selected],
            self.combo_quality.currentData() or 127,
            self.combo_quality.currentText(), parent=self
        )
        self.build_fetch.finished_ok.connect(self._on_tasks_ready)
        self.build_fetch.failed.connect(self._on_tasks_error)
        self.build_fetch.start()

    def _download_course_by_id(self, season_id, title):
        self._open_detail(season_id, title)

    def _open_detail(self, season_id, title):
        """Open the course detail dialog (info intro + quality + confirm)."""
        dlg = CourseDetailDialog(int(season_id), title, self.download_page, self)
        dlg.exec()

    def download_selected_by_ids(self, pairs):
        self.btn_download.setEnabled(False)
        self.lbl_status.setText(tr("正在解析课程…"))
        self.build_fetch = AsyncFetch(self._build_tasks, pairs,
                                      self.combo_quality.currentData() or 127,
                                      self.combo_quality.currentText(), parent=self)
        self.build_fetch.finished_ok.connect(self._on_tasks_ready)
        self.build_fetch.failed.connect(self._on_tasks_error)
        self.build_fetch.start()

    @staticmethod
    def _build_tasks(pairs, quality=127, quality_desc="最高可用"):
        passport = config.get_passport()
        settings = config.get_all()
        from core.task_factory import build_download_tasks
        tasks = []
        errors = []
        for season_id, title in pairs:
            try:
                src = parser.parse("ss{}".format(season_id))
                info = resolver.resolve(src, passport)
                ep_list = [e for e in info["episodes"] if e.get("status") == 1 or info.get("payed")]
                if not ep_list:
                    errors.append(tr("{}：没有可下载的课时（可能未购买）").format(title))
                    continue
                tasks.extend(build_download_tasks(info, ep_list, settings,
                                                  quality=quality, quality_desc=quality_desc))
            except Exception as exc:
                errors.append("{}: {}".format(title, exc))
        return tasks, errors

    def _on_tasks_ready(self, result):
        tasks, errors = result
        self.btn_download.setEnabled(True)
        if tasks:
            self.download_page.push_tasks(tasks)
            self.lbl_status.setText(tr("已加入下载队列 {} 个课时").format(len(tasks)))
            if errors:
                QtWidgets.QMessageBox.warning(self, tr("部分课程解析失败"), "\n".join(errors[:8]))
        else:
            self.lbl_status.setText(tr("没有可下载的课时"))
            QtWidgets.QMessageBox.warning(self, tr("提示"), "\n".join(errors[:8]) or tr("所选课程没有可下载内容"))

    def _on_tasks_error(self, err):
        self.btn_download.setEnabled(True)
        self.lbl_status.setText(tr("解析失败：{}").format(err))
