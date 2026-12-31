"""Purchased Bilibili courses browser and batch download."""
import os

from PySide6 import QtCore, QtGui, QtWidgets

import config
from i18n import tr
from core import course, parser, resolver
from ui.widgets import AsyncFetch, Card, load_pixmap

PLACEHOLDER = config.resource_path("resources/placeholder.png")


class CourseCard(Card):
    download_requested = QtCore.Signal(int, str)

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

        btn = QtWidgets.QPushButton(tr("下载课程"))
        btn.setObjectName("Primary")
        btn.setFixedWidth(96)
        btn.clicked.connect(lambda: self.download_requested.emit(self.season_id, self.title))
        row.addWidget(btn)

        self._load_cover(item.get("cover") or "")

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
        self.btn_download = QtWidgets.QPushButton(tr("下载选中课程"))
        self.btn_download.setObjectName("Primary")
        header.addWidget(self.btn_refresh)
        header.addWidget(self.btn_select)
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
            self._build_tasks, [(c.season_id, c.title) for c in selected], parent=self
        )
        self.build_fetch.finished_ok.connect(self._on_tasks_ready)
        self.build_fetch.failed.connect(self._on_tasks_error)
        self.build_fetch.start()

    def _download_course_by_id(self, season_id, title):
        self.download_selected_by_ids([(season_id, title)])

    def download_selected_by_ids(self, pairs):
        self.btn_download.setEnabled(False)
        self.lbl_status.setText(tr("正在解析课程…"))
        self.build_fetch = AsyncFetch(self._build_tasks, pairs, parent=self)
        self.build_fetch.finished_ok.connect(self._on_tasks_ready)
        self.build_fetch.failed.connect(self._on_tasks_error)
        self.build_fetch.start()

    @staticmethod
    def _build_tasks(pairs):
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
                tasks.extend(build_download_tasks(info, ep_list, settings))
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
