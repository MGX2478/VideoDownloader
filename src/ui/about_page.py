"""About page with version info, MIT attribution and update check."""
from PySide6 import QtWidgets

import config
from i18n import tr
from ui.widgets import Card


class AboutPage(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)
        title = QtWidgets.QLabel(tr("关于 VideoDownloader"))
        title.setObjectName("sectionTitle")
        root.addWidget(title)

        card = Card(self)
        vl = QtWidgets.QVBoxLayout(card)
        vl.setContentsMargins(22, 20, 22, 20)
        vl.setSpacing(10)

        brand = QtWidgets.QLabel("VideoDownloader  v{}".format(config.display_version()))
        brand.setObjectName("brand")
        vl.addWidget(brand)
        sub = QtWidgets.QLabel(tr("B 站 + YouTube · 已购课程下载 · 多线程断点续传 · 智能文件管理"))
        sub.setObjectName("muted")
        vl.addWidget(sub)

        features = QtWidgets.QLabel(tr(
            "支持：B 站普通视频 (BV/AV)、番剧 (MD/EP)、已购课程 (cheese ss/ep)、"
            "我的已购课程批量下载、收藏夹 / 合集 / UP 主投稿批量解析、"
            "YouTube 视频 / 播放列表（可选分辨率）、腾讯视频 / 爱奇艺 / 芒果TV / 优酷（会员 Cookie 登录后下载自己有权观看的内容）、"
            "DASH 音视频合并、弹幕 ASS、AI 原声翻译、Hi-Res / Dolby 音频、8K / HDR。"
        ))
        features.setWordWrap(True)
        vl.addWidget(features)

        notice = QtWidgets.QLabel(tr(
            "合规声明：本工具仅供备份自己已购买或有权访问的内容，不提供任何绕过付费或会员鉴权的能力。"
        ))
        notice.setObjectName("hint")
        notice.setWordWrap(True)
        vl.addWidget(notice)

        license_label = QtWidgets.QLabel(tr(
            "基于 Majjcom/BiliDownloader（MIT License）二次开发\n"
            "Copyright © 2021-2026 Majjcom  ·  Copyright © 2026 MGX (Modifications)"
        ))
        license_label.setObjectName("muted")
        license_label.setWordWrap(True)
        vl.addWidget(license_label)
        root.addWidget(card)

        row = QtWidgets.QHBoxLayout()
        self.btn_update = QtWidgets.QPushButton(tr("检查更新"))
        self.btn_update.setObjectName("Primary")
        self.btn_license = QtWidgets.QPushButton(tr("查看 MIT 许可证"))
        self.btn_changelog = QtWidgets.QPushButton(tr("查看更新日志"))
        self.btn_dir = QtWidgets.QPushButton(tr("打开程序目录"))
        row.addWidget(self.btn_update)
        row.addWidget(self.btn_license)
        row.addWidget(self.btn_changelog)
        row.addWidget(self.btn_dir)
        row.addStretch(1)
        root.addLayout(row)
        root.addStretch(1)

        self.btn_update.clicked.connect(self.check_update)
        self.btn_license.clicked.connect(lambda: self._show_text(tr("MIT 许可证"), "LICENSE"))
        self.btn_changelog.clicked.connect(lambda: self._show_text("CHANGELOG", "CHANGELOG.md"))
        self.btn_dir.clicked.connect(lambda: __import__("os").startfile(config.app_root()))

    def check_update(self):
        from ui.update_dialog import UpdateDialog
        UpdateDialog(self).exec()

    @staticmethod
    def _show_text(title, name):
        path = config.resource_path(name)
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as exc:
            text = tr("无法读取 {}: {}").format(path, exc)
        dlg = QtWidgets.QDialog(None)
        dlg.setWindowTitle(title)
        dlg.resize(680, 520)
        layout = QtWidgets.QVBoxLayout(dlg)
        edit = QtWidgets.QPlainTextEdit(text)
        edit.setReadOnly(True)
        layout.addWidget(edit)
        btn = QtWidgets.QPushButton(tr("关闭"))
        btn.clicked.connect(dlg.accept)
        layout.addWidget(btn)
        dlg.exec()
