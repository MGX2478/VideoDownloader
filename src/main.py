"""VideoDownloader (MGX Edition) entry point (GUI or --headless CLI)."""
import os
import sys
import traceback

_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


def _install_excepthook():
    """Log fatal errors to data/error.log and show a message box instead of dying silently."""
    import config

    def hook(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            os.makedirs(config.data_dir(), exist_ok=True)
            with open(os.path.join(config.data_dir(), "error.log"), "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            pass
        try:
            from PySide6 import QtWidgets
            if QtWidgets.QApplication.instance() is not None:
                QtWidgets.QMessageBox.critical(
                    None, "视频下载器遇到错误",
                    "程序发生未处理的错误，详细信息已写入：\n{}\n\n{}".format(
                        os.path.join(config.data_dir(), "error.log"), text[-1200:])
                )
        except Exception:
            pass
        sys.__stderr__ and sys.__stderr__.write(text)

    sys.excepthook = hook


def main():
    args = sys.argv[1:]
    if "--headless" in args:
        args.remove("--headless")
        # In windowed frozen builds, restore stdout/stderr for CLI output.
        if sys.platform == "win32" and getattr(sys, "frozen", False):
            import io
            for stream_name, fd in (("stdout", 1), ("stderr", 2)):
                if getattr(sys, stream_name) is None:
                    try:
                        setattr(sys, stream_name, io.TextIOWrapper(os.fdopen(os.dup(fd), "wb"), encoding="utf-8", errors="replace"))
                    except Exception:
                        pass
            if sys.stdout is None:
                try:
                    import ctypes
                    ctypes.windll.kernel32.AttachConsole(-1)
                    sys.stdout = open("CONOUT$", "w", encoding="utf-8")
                    sys.stderr = open("CONOUT$", "w", encoding="utf-8")
                except Exception:
                    pass
        from cli import main as cli_main
        return cli_main(args)

    from PySide6 import QtCore, QtGui, QtWidgets
    from ui.main_window import MainWindow
    from ui.theme import apply_theme

    _install_excepthook()
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    app = QtWidgets.QApplication(sys.argv)
    font = app.font()
    font.setHintingPreference(QtGui.QFont.HintingPreference.PreferNoHinting)
    app.setFont(font)
    app.setApplicationName("VideoDownloader")
    import config
    apply_theme(app, config.get("theme", "light"))

    window = MainWindow()
    window.show()
    QtCore.QTimer.singleShot(2500, lambda: _auto_check_update(window))
    return app.exec()


def _auto_check_update(window):
    """Startup update check (at most once per 24h), silent unless a new version exists."""
    import time as _time
    import config
    from core import update as updater
    try:
        last = float(config.get("update_last_check", 0) or 0)
    except (TypeError, ValueError):
        last = 0
    if _time.time() - last < 24 * 3600:
        return
    from ui.update_dialog import UpdateDialog

    def on_result(info):
        try:
            config.set("update_last_check", _time.time())
        except Exception:
            pass
        if info:
            ret = QtWidgets.QMessageBox.question(
                window, "发现新版本",
                "VideoDownloader 有新版本 v{}（当前 v{}）\n\n是否立即更新？（下载完成后自动替换并重启）".format(
                    info["version"], config.__version__),
            )
            if ret == QtWidgets.QMessageBox.StandardButton.Yes:
                UpdateDialog(window).exec()

    def on_error(_err):
        try:
            config.set("update_last_check", _time.time())
        except Exception:
            pass

    updater.check_async(on_result, on_error)


if __name__ == "__main__":
    sys.exit(main())
