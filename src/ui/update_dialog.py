"""Update flow UI: check → confirm → download with progress → apply & restart."""
from PySide6 import QtCore, QtWidgets

import config
from i18n import tr
from core import update as updater


class _DownloadThread(QtCore.QThread):
    progress = QtCore.Signal(int, int)
    finished_ok = QtCore.Signal(str)
    failed = QtCore.Signal(str)

    def __init__(self, url, dest, size, parent=None):
        super().__init__(parent)
        self.url = url
        self.dest = dest
        self.size = size
        self.stop_flag = QtCore.QMetaObject  # placeholder, replaced below
        import threading
        self.stop_flag = threading.Event()

    def run(self):
        try:
            updater.download_update(
                self.url, self.dest, self.size,
                progress_cb=lambda d, t: self.progress.emit(d, t),
                stop_flag=self.stop_flag,
            )
            self.finished_ok.emit(self.dest)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class UpdateDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("软件更新 · VideoDownloader"))
        self.setMinimumWidth(460)
        self.info = None
        self.dl_thread = None
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        self.lbl_status = QtWidgets.QLabel(tr("正在检查更新…"))
        self.lbl_status.setObjectName("cardTitle")
        self.lbl_status.setWordWrap(True)
        layout.addWidget(self.lbl_status)

        self.txt_notes = QtWidgets.QPlainTextEdit()
        self.txt_notes.setReadOnly(True)
        self.txt_notes.setVisible(False)
        self.txt_notes.setMaximumHeight(160)
        layout.addWidget(self.txt_notes)

        self.bar = QtWidgets.QProgressBar()
        self.bar.setVisible(False)
        layout.addWidget(self.bar)

        self.row = QtWidgets.QHBoxLayout()
        self.btn_update = QtWidgets.QPushButton(tr("立即更新"))
        self.btn_update.setObjectName("Primary")
        self.btn_update.clicked.connect(self.start_download)
        self.btn_close = QtWidgets.QPushButton(tr("关闭"))
        self.btn_close.clicked.connect(self.reject)
        self.row.addStretch(1)
        self.row.addWidget(self.btn_update)
        self.row.addWidget(self.btn_close)
        layout.addLayout(self.row)

        self.btn_update.hide()
        updater.check_async(self._on_check, self._on_check_error)

    def _on_check(self, info):
        if info:
            self.info = info
            self.lbl_status.setText(
                tr("发现新版本 v{}\n当前版本：v{}\n发布时间：{}").format(
                    info["version"], config.__version__,
                    (info.get("published_at") or "").split("T")[0]))
            self.txt_notes.setPlainText((info.get("notes") or "").strip()[:2000] or tr("（无更新说明）"))
            self.txt_notes.setVisible(True)
            self.btn_update.show()
        else:
            self.lbl_status.setText(tr("当前已是最新版本（v{}）").format(config.__version__))

    def _on_check_error(self, err):
        self.lbl_status.setText(tr("检查更新失败：{}").format(err))

    def start_download(self):
        if not self.info:
            return
        dest = updater.os.path.join(updater.tempfile.gettempdir(),
                                    "VideoDownloader_{}_update.zip".format(self.info["version"]))
        self.btn_update.setEnabled(False)
        self.btn_update.setText(tr("正在下载…"))
        self.bar.setVisible(True)
        self.bar.setRange(0, 100)
        self.dl_thread = _DownloadThread(self.info["url"], dest, self.info.get("asset_size", 0), self)
        self.dl_thread.progress.connect(self._on_progress)
        self.dl_thread.finished_ok.connect(self._on_downloaded)
        self.dl_thread.failed.connect(self._on_download_error)
        self.dl_thread.start()

    def _on_progress(self, done, total):
        if total:
            self.bar.setValue(min(100, int(done * 100 / total)))
        else:
            self.bar.setRange(0, 0)
        self.lbl_status.setText(tr("正在下载更新… {:.1f} / {} MB").format(
            done / 1048576, total / 1048576 if total else "?"))

    def _on_download_error(self, err):
        self.bar.setVisible(False)
        self.btn_update.setEnabled(True)
        self.btn_update.setText(tr("重试下载"))
        self.lbl_status.setText(tr("下载失败：{}").format(err))

    def _on_downloaded(self, path):
        self.bar.setValue(100)
        self.lbl_status.setText(tr("下载完成，正在准备更新（程序将自动重启并清理旧版）…"))
        QtWidgets.QApplication.processEvents()
        try:
            updater.apply_update(path, config.app_root())
        except Exception as exc:  # noqa: BLE001
            self.lbl_status.setText(tr("更新失败：{}").format(exc))
            self.btn_update.setEnabled(True)
            self.btn_update.setText(tr("重试下载"))
            return
        QtWidgets.QMessageBox.information(
            self, tr("更新就绪"), tr("更新包已就绪，程序将退出并自动完成替换、清理旧版后重新启动。"))
        QtWidgets.QApplication.instance().quit()

    def reject(self):
        if self.dl_thread is not None and self.dl_thread.isRunning():
            self.dl_thread.stop_flag.set()
            self.dl_thread.wait(3000)
        super().reject()
