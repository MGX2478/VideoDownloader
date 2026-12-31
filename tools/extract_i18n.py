"""Dev helper: extract Chinese string literals from target files (i18n prep)."""
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
TARGETS = [
    "ui/main_window.py", "ui/settings_page.py", "ui/download_page.py",
    "ui/courses_page.py", "ui/about_page.py", "ui/login.py",
    "ui/update_dialog.py", "ui/widgets.py",
    "core/engine.py", "core/parser.py", "core/cnvideo.py", "core/api_common.py",
    "core/batch.py", "core/course.py", "core/resolver.py", "core/youtube.py",
    "main.py",
]
STR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'')
CJK = re.compile(r'[\u4e00-\u9fff]')

for rel in TARGETS:
    path = os.path.join(ROOT, rel)
    src = open(path, "r", encoding="utf-8").read()
    # strip triple-quoted docstrings crudely
    src2 = re.sub(r'""".*?"""', '""', src, flags=re.S)
    src2 = re.sub(r"'''.*?'''", "''", src2, flags=re.S)
    seen = []
    for m in STR_RE.finditer(src2):
        s = m.group(1) if m.group(1) is not None else m.group(2)
        if s and CJK.search(s):
            seen.append(s)
    if seen:
        print("###", rel)
        for s in sorted(set(seen)):
            print(repr(s))
