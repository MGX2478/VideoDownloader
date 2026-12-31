"""Classic native-style light/dark QSS themes for BiliDownloader MGX Edition.

Styled after the original BiliDownloader UI: flat white panels, plain 1px
borders, top tab bar, no rounded cards or decorative shadows.
"""
import os
import sys

_BASE = """
QMainWindow, QWidget#Root, QDialog { background: %(bg)s; color: %(text)s; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 13px; }
QWidget { background: transparent; color: %(text)s; }
QFrame#TopBar { background: %(surface)s; border: none; border-bottom: 1px solid %(border)s; }
QFrame#card { background: %(surface)s; border: 1px solid %(border)s; border-radius: 2px; }
QLabel { background: transparent; }
QLabel#brand { font-size: 15px; font-weight: 700; color: %(text)s; }
QLabel#sectionTitle { font-size: 15px; font-weight: 700; color: %(text)s; }
QLabel#cardTitle { font-size: 13px; font-weight: 700; color: %(text)s; }
QLabel#muted { color: %(muted)s; font-size: 12px; }
QLabel#hint { color: %(danger)s; font-size: 12px; }
QLabel#badge { color: %(accent)s; font-size: 12px; padding: 2px 6px; border: 1px solid %(accent_border)s; background: %(surface)s; }
QLabel#badgeGreen { color: %(success)s; font-size: 12px; padding: 2px 6px; border: 1px solid %(success_border)s; background: %(surface)s; }
QLabel#badgeWarn { color: %(warn)s; font-size: 12px; padding: 2px 6px; border: 1px solid %(warn_border)s; background: %(surface)s; }
QLabel#errorText { color: %(danger)s; font-size: 12px; }

QTabWidget::pane { border: 1px solid %(border)s; background: %(surface)s; }
QTabBar::tab {
    background: %(tab_bg)s; color: %(text)s; border: 1px solid %(border)s;
    border-bottom: none; padding: 8px 20px; margin-right: 2px;
}
QTabBar::tab:hover { background: %(hover)s; }
QTabBar::tab:selected { background: %(surface)s; color: %(text)s; font-weight: 700; border-top: 2px solid %(accent)s; }

QPushButton {
    background: %(button)s; color: %(text)s; border: 1px solid %(input_border)s;
    border-radius: 2px; padding: 6px 14px; font-weight: 500;
}
QPushButton:hover { background: %(hover)s; border-color: %(accent)s; }
QPushButton:pressed { background: %(pressed)s; }
QPushButton:disabled { color: %(muted)s; border-color: %(border)s; background: %(tab_bg)s; }
QPushButton#Primary { background: %(accent)s; color: %(on_accent)s; border: 1px solid %(accent_border)s; font-weight: 600; }
QPushButton#Primary:hover { background: %(accent_hover)s; border-color: %(accent_hover)s; }
QPushButton#Primary:disabled { background: %(tab_bg)s; color: %(muted)s; border-color: %(border)s; }
QPushButton#Ghost { background: transparent; border: none; color: %(accent)s; padding: 4px 8px; font-weight: 600; }
QPushButton#Ghost:hover { background: %(hover)s; }
QPushButton#Danger { color: %(danger)s; border-color: %(danger)s; }

QLineEdit, QComboBox, QPlainTextEdit, QTextEdit {
    background: %(input)s; color: %(text)s; border: 1px solid %(input_border)s; border-radius: 2px;
    padding: 6px 8px; selection-background-color: %(accent)s; selection-color: %(on_accent)s;
}
QSpinBox {
    background: %(input)s; color: %(text)s; border: 1px solid %(input_border)s; border-radius: 2px;
    padding: 0px 0px 0px 8px; min-width: 88px; min-height: 30px;
    selection-background-color: %(accent)s; selection-color: %(on_accent)s;
}
QSpinBox::up-button, QSpinBox::down-button { width: 18px; border: none; background: transparent; }
QSpinBox::up-button { subcontrol-position: right top; }
QSpinBox::down-button { subcontrol-position: right bottom; }
QSpinBox::up-arrow { image: url("%(arrow_up)s"); width: 10px; height: 6px; }
QSpinBox::down-arrow { image: url("%(arrow_down)s"); width: 10px; height: 6px; }
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: %(accent)s; }
QLineEdit:disabled, QComboBox:disabled { color: %(muted)s; }
QComboBox::drop-down { border: none; width: 20px; }
QComboBox QAbstractItemView { background: %(surface)s; color: %(text)s; border: 1px solid %(input_border)s; selection-background-color: %(accent_soft)s; selection-color: %(text)s; outline: none; }
QCheckBox, QRadioButton { spacing: 7px; }
QCheckBox::indicator { width: 15px; height: 15px; border-radius: 1px; border: 1px solid %(input_border)s; background: %(input)s; }
QCheckBox::indicator:checked { background: %(accent)s; border-color: %(accent_border)s; image: none; }
QCheckBox::indicator:hover { border-color: %(accent)s; }

QProgressBar { background: %(tab_bg)s; border: 1px solid %(border)s; border-radius: 1px; height: 12px; text-align: center; }
QProgressBar::chunk { background: %(accent)s; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 1px; }
QScrollBar::handle:vertical { background: %(scroll)s; border-radius: 1px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: %(muted)s; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { height: 10px; background: transparent; }
QScrollBar::handle:horizontal { background: %(scroll)s; }

QTableWidget, QListWidget { background: %(surface)s; border: 1px solid %(input_border)s; border-radius: 1px; gridline-color: %(border)s; outline: none; }
QTableWidget::item, QListWidget::item { padding: 4px 6px; border-bottom: 1px solid %(border)s; }
QTableWidget::item:selected, QListWidget::item:selected { background: %(accent_soft)s; color: %(text)s; }
QHeaderView::section { background: %(tab_bg)s; color: %(text)s; border: none; border-right: 1px solid %(border)s; border-bottom: 1px solid %(input_border)s; padding: 6px 8px; font-weight: 600; }
QMessageBox { background: %(surface)s; color: %(text)s; }
QToolTip { background: %(surface)s; color: %(text)s; border: 1px solid %(input_border)s; padding: 5px; }
"""

PALETTES = {
    "light": {
        "bg": "#ffffff", "surface": "#ffffff", "input": "#ffffff",
        "tab_bg": "#f1f2f5", "button": "#f7f8fa", "hover": "#eaf2fc", "pressed": "#dae8f8",
        "border": "#cfd4dd", "input_border": "#aeb6c2", "scroll": "#c5ccd8",
        "text": "#1d2129", "muted": "#6b7280",
        "accent": "#2d7dd2", "accent_hover": "#2369b4", "accent_border": "#2369b4",
        "accent_soft": "#e8f2fd", "on_accent": "#ffffff",
        "success": "#18794e", "success_border": "#9ad3b8",
        "warn": "#b45309", "warn_border": "#e8c48a",
        "danger": "#c0392b",
    },
    "dark": {
        "bg": "#1d2028", "surface": "#232731", "input": "#1a1e26",
        "tab_bg": "#2b303c", "button": "#2c313d", "hover": "#334154", "pressed": "#3a4c64",
        "border": "#3d4452", "input_border": "#545d6e", "scroll": "#4c5566",
        "text": "#e8ebf2", "muted": "#9aa4b6",
        "accent": "#5ca8f5", "accent_hover": "#72b6fa", "accent_border": "#4d94e0",
        "accent_soft": "#2b3d54", "on_accent": "#ffffff",
        "success": "#4ade80", "success_border": "#2e6e4b",
        "warn": "#fbbf24", "warn_border": "#7a5c23",
        "danger": "#fb7185",
    },
}


def _resource_path(name):
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(getattr(sys, "_MEIPASS", ""), "resources", name),
        os.path.join(here, "resources", name),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path.replace("\\", "/")
    return name


def qss(theme="light"):
    palette = dict(PALETTES.get(theme, PALETTES["light"]))
    palette["arrow_up"] = _resource_path("arrow_up.png")
    palette["arrow_down"] = _resource_path("arrow_down.png")
    return _BASE % palette


def apply_theme(app, theme="light"):
    app.setStyleSheet(qss(theme))
