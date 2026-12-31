"""Download queue page with concurrent task scheduling and live progress."""
import os

from PySide6 import QtCore, QtWidgets

import config
from i18n import tr
from core import engine, naming, task_factory
from ui.widgets import Card, TaskCard


class _Bridge(QtCore.QObject):
    status = QtCore.Signal(object, str)
    progress = QtCore.Signal(object, int, int, int, int)
    output = QtCore.Signal(object, list)
    finished = QtCore.Signal(object, str, str)
    actions = QtCore.Signal(object, bool)


class _Callbacks(engine.Callbacks):
    def __init__(self, bridge, task):
        self.bridge = bridge
        self.task = task

    def on_status(self, msg):
        self.bridge.status.emit(self.task, msg)

    def on_progress(self, done, total, speed, eta):
        self.bridge.progress.emit(self.task, int(done), int(total), int(speed), int(eta))

    def on_output(self, files):
        self.bridge.output.emit(self.task, list(files))

    def on_finished(self, result, message=""):
        self.bridge.finished.emit(self.task, result, message)

    def on_actions_available(self, available):
        self.bridge.actions.emit(self.task, bool(available))


class DownloadPage(QtWidgets.QWidget):
    task_completed = QtCore.Signal(str, list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bridge = _Bridge(self)
        self.bridge.status.connect(self._on_status, QtCore.Qt.ConnectionType.QueuedConnection)
        self.bridge.progress.connect(self._on_progress, QtCore.Qt.ConnectionType.QueuedConnection)
        self.bridge.output.connect(self._on_output, QtCore.Qt.ConnectionType.QueuedConnection)
        self.bridge.finished.connect(self._on_finished, QtCore.Qt.ConnectionType.QueuedConnection)
        self.bridge.actions.connect(self._on_actions, QtCore.Qt.ConnectionType.QueuedConnection)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        header = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel(tr("下载队列"))
        title.setObjectName("sectionTitle")
        self.lbl_summary = QtWidgets.QLabel(tr("暂无任务"))
        self.lbl_summary.setObjectName("muted")
        header.addWidget(title)
        header.addWidget(self.lbl_summary, 1)

        self.btn_open = QtWidgets.QPushButton(tr("打开下载目录"))
        self.btn_stop_all = QtWidgets.QPushButton(tr("全部停止"))
        self.btn_clear_unfinished = QtWidgets.QPushButton(tr("清除未完成"))
        self.btn_clear = QtWidgets.QPushButton(tr("清空已完成"))
        self.btn_open.clicked.connect(self.open_folder)
        self.btn_stop_all.clicked.connect(self.stop_all)
        self.btn_clear_unfinished.clicked.connect(self.clear_unfinished)
        self.btn_clear.clicked.connect(self.clear_finished)
        header.addWidget(self.btn_open)
        header.addWidget(self.btn_stop_all)
        header.addWidget(self.btn_clear_unfinished)
        header.addWidget(self.btn_clear)
        root.addLayout(header)

        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QtWidgets.QWidget()
        self.list_layout = QtWidgets.QVBoxLayout(holder)
        self.list_layout.setContentsMargins(0, 0, 8, 0)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(holder)
        root.addWidget(self.scroll, 1)

        self.tasks = []
        self._zombies = []
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(600)
        self.timer.timeout.connect(self._schedule)
        self.timer.start()

    def _max_concurrent(self):
        return max(1, min(16, int(config.get("max_thread_count", 4))))

    def push_tasks(self, task_dicts):
        added = 0
        for data in task_dicts:
            ep = data.get("episode") or {}
            name = ep.get("name") or data.get("name") or tr("未命名")
            parent = data.get("parent_title") or ep.get("title") or ""
            card = TaskCard(self)
            card.title.setText("{}  ·  {}".format(parent, name) if parent else name)
            card.update_status(tr("等待中"))
            card.pause_requested.connect(lambda t=data: self.pause_task(t))
            card.resume_requested.connect(lambda t=data: self.resume_task(t))
            card.restart_requested.connect(lambda t=data: self.restart_task(t))
            card.open_requested.connect(lambda t=data: self.open_task_folder(t))
            card.quality_changed.connect(lambda q, d, t=data: self.change_quality(t, q, d))
            card.setup_quality(task_factory.quality_ladder_for_episode(ep),
                               data.get("quality", 0))
            card.set_task_state("queued")
            self.list_layout.insertWidget(self.list_layout.count() - 1, card)
            entry = {"data": data, "widget": card, "state": "queued", "thread": None, "pending": None}
            data["_entry"] = entry
            self.tasks.append(entry)
            added += 1
        self._update_summary()
        return added

    def _schedule(self):
        running = sum(1 for t in self.tasks if t["state"] in ("running", "pausing", "restarting"))
        limit = self._max_concurrent()
        if running >= limit:
            return
        for entry in reversed(self.tasks):
            if entry["state"] == "queued":
                self._start(entry)
                running += 1
                if running >= limit:
                    break

    def _start(self, entry):
        data = entry["data"]
        # Always use the current settings so a changed download directory in
        # Settings applies to queued tasks that have not started yet.
        settings = config.get_all()
        data["temp_name"] = "{}_{}".format(data.get("name") or "task", os.getpid())
        thread = engine.DownloadTask(
            data, settings,
            callbacks=_Callbacks(self.bridge, data),
            passport_provider=config.get_passport,
        )
        entry["thread"] = thread
        entry["pending"] = None
        entry["state"] = "running"
        entry["widget"].set_task_state("running")
        thread.start()
        self._update_summary()

    def _on_status(self, data, msg):
        entry = data.get("_entry")
        if entry:
            entry["widget"].update_status(tr(msg))

    def _on_progress(self, data, done, total, speed, eta):
        entry = data.get("_entry")
        if entry:
            entry["widget"].update_progress(done, total, speed, eta)

    def _on_output(self, data, files):
        data["_output_files"] = files

    def _on_actions(self, data, available):
        entry = data.get("_entry")
        if entry:
            entry["widget"].btn_pause.setEnabled(available)
            entry["widget"].btn_restart.setEnabled(available)

    def _on_finished(self, data, result, message):
        entry = data.get("_entry")
        if not entry:
            return
        entry["thread"] = None
        if entry.get("pending") == "restart":
            entry["pending"] = None
            self._remove_partial(data)
            entry["data"]["force"] = True
            entry["state"] = "queued"
            entry["widget"].set_task_state("queued")
            entry["widget"].update_status(tr("重新开始"))
            entry["widget"].update_progress(0, 0)
            return
        state = {
            engine.RESULT_COMPLETED: "completed",
            engine.RESULT_SKIPPED: "skipped",
            engine.RESULT_PAUSED: "paused",
            engine.RESULT_CANCELLED: "failed",
            engine.RESULT_FAILED: "failed",
        }.get(result, "failed")
        entry["state"] = state
        entry["widget"].set_task_state(state)
        if message:
            entry["widget"].update_status(tr(message))
        if state in ("completed", "skipped") and data.get("_output_files"):
            self.task_completed.emit(state, data["_output_files"])
        self._update_summary()

    def pause_task(self, data):
        entry = data.get("_entry")
        if not entry:
            return
        if entry["state"] == "queued":
            entry["state"] = "paused"
            entry["widget"].set_task_state("paused")
        elif entry["state"] == "running" and entry["thread"]:
            if entry["thread"].request_pause():
                entry["state"] = "pausing"
                entry["widget"].set_task_state("pausing")
        self._update_summary()

    def resume_task(self, data):
        entry = data.get("_entry")
        if entry and entry["state"] == "paused":
            entry["state"] = "queued"
            entry["widget"].set_task_state("queued")
            entry["widget"].update_status(tr("等待中"))
            self._update_summary()

    def change_quality(self, data, value, desc):
        """Apply a per-task quality change; only for tasks not started yet."""
        entry = data.get("_entry")
        if not entry or entry["state"] not in ("queued", "paused"):
            return
        data["quality"] = int(value)
        data["quality_desc"] = desc

    def restart_task(self, data):
        entry = data.get("_entry")
        if not entry:
            return
        if entry["state"] in ("running", "pausing") and entry["thread"]:
            if not entry["thread"].request_cancel():
                return
            entry["pending"] = "restart"
            entry["state"] = "restarting"
            entry["widget"].set_task_state("running")
            entry["widget"].update_status(tr("正在重启…"))
            return
        self._remove_partial(data)
        entry["state"] = "queued"
        data["force"] = True
        entry["widget"].set_task_state("queued")
        entry["widget"].update_status(tr("重新开始"))
        entry["widget"].update_progress(0, 0)
        self._update_summary()

    @staticmethod
    def _remove_partial(data):
        settings = config.get_all()
        try:
            folder, base = naming.prepare_paths(
                settings, data, data.get("parent_title", ""),
                data.get("quality_desc", ""), data.get("uploader", ""),
            )
        except Exception:
            return
        if not os.path.isdir(folder):
            return
        temp = data.get("temp_name")
        for name in os.listdir(folder):
            if temp and name.startswith(temp):
                try:
                    os.remove(os.path.join(folder, name))
                except OSError:
                    pass
        data.pop("resolved_media", None)
        data.pop("_media_refreshed", None)

    def open_task_folder(self, data):
        folder = os.path.dirname((data.get("_output_files") or [""])[0]) if data.get("_output_files") else None
        if not folder:
            settings = config.get_all()
            folder, _ = naming.prepare_paths(
                settings, data, data.get("parent_title", ""),
                data.get("quality_desc", ""), data.get("uploader", ""),
            )
        self._open_dir(folder)

    def open_folder(self):
        self._open_dir(config.get("downloadPath"))

    @staticmethod
    def _open_dir(path):
        if path and os.path.isdir(path):
            os.startfile(path)

    def stop_all(self):
        """Stop every unfinished task: pause running ones, hold queued ones."""
        for entry in self.tasks:
            st = entry["state"]
            if st == "queued":
                entry["state"] = "paused"
                entry["widget"].set_task_state("paused")
                entry["widget"].update_status(tr("已停止"))
            elif st == "running" and entry["thread"]:
                if entry["thread"].request_pause():
                    entry["state"] = "pausing"
                    entry["widget"].set_task_state("pausing")
        self._update_summary()

    def clear_unfinished(self):
        """Remove every unfinished task from the list and delete partial files."""
        for entry in list(self.tasks):
            if entry["state"] in ("completed", "skipped"):
                continue
            if entry["state"] in ("running", "pausing", "restarting") and entry["thread"]:
                entry["thread"].request_cancel()
                self._zombies.append(entry["thread"])
                entry["thread"] = None
                # partial files are written by the still-running thread;
                # clean them up after it has noticed the cancellation
                QtCore.QTimer.singleShot(2000, lambda d=entry["data"]: self._remove_partial(d))
            else:
                self._remove_partial(entry["data"])
            entry["data"]["_entry"] = None
            entry["widget"].setParent(None)
            entry["widget"].deleteLater()
            self.tasks.remove(entry)
        self._update_summary()

    def clear_finished(self):
        for entry in list(self.tasks):
            if entry["state"] in ("completed", "skipped"):
                entry["widget"].setParent(None)
                entry["widget"].deleteLater()
                self.tasks.remove(entry)
        self._update_summary()

    def _update_summary(self):
        running = sum(1 for t in self.tasks if t["state"] in ("running", "pausing", "restarting"))
        done = sum(1 for t in self.tasks if t["state"] in ("completed", "skipped"))
        queued = sum(1 for t in self.tasks if t["state"] == "queued")
        self.lbl_summary.setText(
            tr("共 {} 项  ·  进行中 {}  ·  排队 {}  ·  已完成 {}").format(len(self.tasks), running, queued, done)
        )

    def shutdown(self):
        self.timer.stop()
        active = [e["thread"] for e in self.tasks if e["thread"] is not None]
        active += [t for t in self._zombies if t is not None]
        for t in active:
            t.request_cancel()
        for t in active:
            t.join(timeout=2.0)
        for entry in self.tasks:
            if entry["state"] not in ("completed", "skipped"):
                self._remove_partial(entry["data"])
        return True
