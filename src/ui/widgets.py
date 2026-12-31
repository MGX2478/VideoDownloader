"""Reusable modern Qt widgets and async worker helper."""
import os

from PySide6 import QtCore, QtGui, QtWidgets

from core.naming import format_size
from i18n import tr


class Card(QtWidgets.QFrame):
    def __init__(self, parent=None, object_name="card"):
        super().__init__(parent)
        self.setObjectName(object_name)


class NavButton(QtWidgets.QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setObjectName("NavButton")
        self.setCheckable(True)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)


class AsyncFetch(QtCore.QThread):
    """Run a callable off the GUI thread and deliver its result or error."""
    finished_ok = QtCore.Signal(object)
    failed = QtCore.Signal(str)

    def __init__(self, fn, *args, **kwargs):
        parent = kwargs.pop("parent", None)
        super().__init__(parent)
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    def run(self):
        try:
            self.finished_ok.emit(self._fn(*self._args, **self._kwargs))
        except Exception as exc:
            self.failed.emit(str(exc))


def load_pixmap(url, width=160, height=100, placeholder=None):
    """Fetch a Bilibili cover image synchronously (call from worker thread)."""
    from vendor.Lib.bili_api.utils import loadImage
    try:
        data = loadImage.load_bili_image(url)
        img = QtGui.QImage.fromData(data)
        if not img.isNull():
            pix = QtGui.QPixmap.fromImage(img)
            return pix.scaled(width, height, QtCore.Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                              QtCore.Qt.TransformationMode.SmoothTransformation)
    except Exception:
        pass
    if placeholder and os.path.isfile(placeholder):
        pix = QtGui.QPixmap(placeholder)
        return pix.scaled(width, height, QtCore.Qt.AspectRatioMode.KeepAspectRatioByExpanding)
    return None


class TaskCard(Card):
    pause_requested = QtCore.Signal()
    resume_requested = QtCore.Signal()
    restart_requested = QtCore.Signal()
    open_requested = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 13)
        layout.setSpacing(7)

        top = QtWidgets.QHBoxLayout()
        self.title = QtWidgets.QLabel("")
        self.title.setObjectName("cardTitle")
        self.title.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Preferred)
        self.badge = QtWidgets.QLabel(tr("排队中"))
        self.badge.setObjectName("badge")
        top.addWidget(self.title, 1)
        top.addWidget(self.badge)
        layout.addLayout(top)

        self.status = QtWidgets.QLabel(tr("等待中"))
        self.status.setObjectName("muted")
        layout.addWidget(self.status)

        self.bar = QtWidgets.QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        layout.addWidget(self.bar)

        bottom = QtWidgets.QHBoxLayout()
        self.info = QtWidgets.QLabel("0 B / 0 B")
        self.info.setObjectName("muted")
        self.btn_pause = QtWidgets.QPushButton(tr("暂停"))
        self.btn_resume = QtWidgets.QPushButton(tr("继续"))
        self.btn_restart = QtWidgets.QPushButton(tr("重试"))
        self.btn_open = QtWidgets.QPushButton(tr("打开目录"))
        for btn in (self.btn_pause, self.btn_resume, self.btn_restart, self.btn_open):
            btn.setFixedHeight(28)
            btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_resume.hide()
        bottom.addWidget(self.info, 1)
        bottom.addWidget(self.btn_pause)
        bottom.addWidget(self.btn_resume)
        bottom.addWidget(self.btn_restart)
        bottom.addWidget(self.btn_open)
        layout.addLayout(bottom)

        self.btn_pause.clicked.connect(self.pause_requested.emit)
        self.btn_resume.clicked.connect(self.resume_requested.emit)
        self.btn_restart.clicked.connect(self.restart_requested.emit)
        self.btn_open.clicked.connect(self.open_requested.emit)

    def set_task_state(self, state):
        labels = {
            "queued": (tr("排队中"), "badge"),
            "running": (tr("下载中"), "badge"),
            "pausing": (tr("暂停中"), "badgeWarn"),
            "paused": (tr("已暂停"), "badgeWarn"),
            "completed": (tr("已完成"), "badgeGreen"),
            "skipped": (tr("已跳过"), "badgeGreen"),
            "failed": (tr("失败"), "badgeWarn"),
        }
        text, obj = labels.get(state, ("排队中", "badge"))
        self.badge.setText(text)
        self.badge.setObjectName(obj)
        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)
        self.btn_pause.setVisible(state == "running")
        self.btn_resume.setVisible(state == "paused")

    def update_progress(self, done, total, speed=0, eta=0):
        if total > 0:
            self.bar.setValue(max(0, min(100, int(done * 100 / total))))
            speed_text = "  ·  {}/s".format(format_size(speed)) if speed > 0 else ""
            eta_text = tr("  ·  剩余 {}s").format(eta) if eta > 0 else ""
            self.info.setText("{}{}{}".format(format_size(total), speed_text, eta_text))
        else:
            self.bar.setValue(0)
            self.info.setText("0 B / 0 B")

    def update_status(self, text):
        self.status.setText(text)
