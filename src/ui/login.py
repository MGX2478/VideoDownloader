"""QR-code login dialog using upstream Bilibili passport flow."""
import pickle
import time
from io import BytesIO

import qrcode
from PySide6 import QtCore, QtGui, QtWidgets

import config
from i18n import tr
from vendor.Lib.bili_api import user
from vendor.Lib.bili_api.utils import cookieTools, passport as passport_tools


class LoginWorker(QtCore.QThread):
    update_qr = QtCore.Signal(QtGui.QImage)
    update_status = QtCore.Signal(str)
    logged_in = QtCore.Signal(dict)
    failed = QtCore.Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stop_flag = False

    def stop(self):
        self.stop_flag = True

    def run(self):
        try:
            info = user.get_login_url()
            qr = qrcode.make(info["data"]["url"], box_size=6, border=2)
            buf = BytesIO()
            qr.save(buf, format="PNG")
            img = QtGui.QImage.fromData(buf.getvalue())
            self.update_qr.emit(img)
            self.update_status.emit(tr("请使用 B 站 App 扫描二维码登录"))
            with user.Get_login_info(info["data"]["qrcode_key"]) as getter:
                while not self.stop_flag:
                    status = getter.request()
                    if self.stop_flag:
                        return
                    code = str((status.get("data") or {}).get("code", ""))
                    if code == "0":
                        self.update_status.emit(tr("登录成功，正在保存凭据…"))
                        cookies = cookieTools.get_cookie_v2(getter.get_headers().get_all("Set-Cookie"))
                        self.logged_in.emit(cookies)
                        return
                    if code == "86101":
                        self.update_status.emit(tr("等待扫码…"))
                    elif code == "86090":
                        self.update_status.emit(tr("扫码成功，请在手机上确认登录"))
                    elif code == "86038":
                        self.failed.emit(tr("二维码已失效，请点击「刷新二维码」重试"))
                        return
                    else:
                        self.failed.emit(tr("登录失败：{}").format(status.get("message") or code))
                        return
                    time.sleep(1.2)
        except Exception as exc:
            if not self.stop_flag:
                self.failed.emit(tr("登录请求失败：{}").format(exc))


class LoginDialog(QtWidgets.QDialog):
    logged_in = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("扫码登录 B 站 · VideoDownloader"))
        self.setFixedSize(420, 520)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QtWidgets.QLabel(tr("登录 B 站账号"))
        title.setObjectName("sectionTitle")
        layout.addWidget(title)
        hint = QtWidgets.QLabel(tr("登录后可下载大会员清晰度与已购买的课程；Cookie 经本机加密保存"))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.qr_label = QtWidgets.QLabel()
        self.qr_label.setFixedSize(260, 260)
        self.qr_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setStyleSheet("background:#ffffff;border:1px solid #aeb6c2;")
        layout.addWidget(self.qr_label, 0, QtCore.Qt.AlignmentFlag.AlignCenter)

        self.status = QtWidgets.QLabel(tr("正在生成二维码…"))
        self.status.setObjectName("cardTitle")
        self.status.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)

        row = QtWidgets.QHBoxLayout()
        self.btn_refresh = QtWidgets.QPushButton(tr("刷新二维码"))
        self.btn_cancel = QtWidgets.QPushButton(tr("取消"))
        row.addWidget(self.btn_refresh)
        row.addWidget(self.btn_cancel)
        layout.addLayout(row)

        self.worker = None
        self.btn_refresh.clicked.connect(self.start)
        self.btn_cancel.clicked.connect(self.close)
        self.start()

    def start(self):
        if self.worker is not None:
            self.worker.stop()
            self.worker.wait(1500)
        self.status.setText(tr("正在生成二维码…"))
        self.worker = LoginWorker(self)
        self.worker.update_qr.connect(self.show_qr)
        self.worker.update_status.connect(self.status.setText)
        self.worker.logged_in.connect(self.on_logged_in)
        self.worker.failed.connect(self.status.setText)
        self.worker.start()

    def show_qr(self, img):
        self.qr_label.setPixmap(QtGui.QPixmap.fromImage(img.scaled(250, 250, QtCore.Qt.AspectRatioMode.KeepAspectRatio)))

    def on_logged_in(self, cookies):
        config.save_passport(cookies)
        self.status.setText(tr("登录成功"))
        self.logged_in.emit()
        QtCore.QTimer.singleShot(500, self.accept)

    def closeEvent(self, event):
        if self.worker is not None:
            self.worker.stop()
            self.worker.wait(1500)
        event.accept()
