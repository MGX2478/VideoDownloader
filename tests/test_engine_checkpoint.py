"""Offline unit/integration tests for parser, naming, and chunked resume engine."""
import http.server
import os
import shutil
import socketserver
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from core import naming, parser
from core.engine import DownloadTask, Callbacks, RESULT_COMPLETED, RESULT_PAUSED


class RangeHandler(http.server.BaseHTTPRequestHandler):
    DATA = os.urandom(16 * 1024 * 1024 + 12345)

    def log_message(self, *args):
        pass

    def do_GET(self):
        total = len(self.DATA)
        rng = self.headers.get("Range")
        if rng:
            start, end = rng.replace("bytes=", "").split("-")
            start = int(start)
            end = int(end) if end else total - 1
            end = min(end, total - 1)
            chunk = self.DATA[start:end + 1]
            self.send_response(206)
            self.send_header("Content-Range", "bytes {}-{}/{}".format(start, end, total))
            self.send_header("Content-Length", str(len(chunk)))
            self.send_header("ETag", '"test-etag"')
            self.end_headers()
            try:
                self.wfile.write(chunk[:128 * 1024])
                self.wfile.flush()
                time.sleep(0.004)
                self.wfile.write(chunk[128 * 1024:])
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
        else:
            self.send_response(200)
            self.send_header("Content-Length", str(total))
            self.send_header("ETag", '"test-etag"')
            self.end_headers()
            self.wfile.write(self.DATA)


def start_server():
    httpd = socketserver.TCPServer(("127.0.0.1", 0), RangeHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def test_parser():
    cases = [
        ("BV1GJ411x7h7", "video"),
        ("av80433022", "video"),
        ("https://www.bilibili.com/video/BV1GJ411x7h7?spm_id_from=333", "video"),
        ("https://www.bilibili.com/cheese/play/ss61", "course"),
        ("https://www.bilibili.com/cheese/play/ep790", "course"),
        ("bilibili://cheese/season/61", "course"),
        ("https://www.bilibili.com/cheese/mine/list", "purchased"),
        ("https://www.bilibili.com/bangumi/play/ep12345", "bangumi"),
        ("https://space.bilibili.com/946974/favlist?fid=123", "favorites"),
        ("https://space.bilibili.com/946974/collections/456", "collection"),
        ("https://space.bilibili.com/946974/series/789", "collection"),
        ("https://space.bilibili.com/946974/video", "space"),
    ]
    for text, expected in cases:
        got = parser.parse(text)
        assert got is not None and got.kind == expected, (text, got)
    assert parser.parse("!!!") is None
    print("parser: OK ({} cases)".format(len(cases)))


def test_naming():
    ctx = {"title": "A/B:C", "name": "第一课?", "page": 3, "date": "20261229"}
    assert naming.render("{page:03d}-{name}", ctx) == "003-第一课_"
    assert naming.sanitize("a\\b/c:d*e?f\"g<h>i|j") == "a_b_c_d_e_f_g_h_i_j"
    print("naming: OK")


def test_chunked_resume():
    httpd = start_server()
    url = "http://127.0.0.1:{}/test".format(httpd.server_address[1])
    tmpdir = tempfile.mkdtemp(prefix="bdl_test_")
    try:
        # First attempt: pause once real chunk data has been written
        reached = threading.Event()

        class PauseCB(Callbacks):
            def on_progress(self, done, total, speed, eta):
                if done > 2 * 1024 * 1024:
                    reached.set()

        task = {
            "temp_name": "resume_test",
            "episode": {"page": 1, "name": "test", "title": "test", "cid": 1, "type": "video"},
        }
        settings = {
            "downloadPath": tmpdir,
            "naming_template": "{page:03d}-{name}", "chunk_threads": 4,
            "skip_existing": False,
        }
        t = DownloadTask(task, settings, PauseCB(), lambda: None)
        # Monkeypatch _probe_size and _dispatch to serve local URL as single stream
        t._probe_size = lambda u, headers=None: len(RangeHandler.DATA)
        t._resolve_media = lambda ep, pp, use_cache=True: ({}, False)
        t._dispatch = lambda get_url, folder, base: t._download_stream(url, os.path.join(folder, base + ".mp4"), "video", 0, 0)
        t.start()
        assert reached.wait(8), "download did not progress"
        assert t.request_pause(), "pause should be accepted (result={})".format(t.result)
        t.join(timeout=15)
        assert t.result == RESULT_PAUSED, t.result
        first_path = os.path.join(tmpdir, "test", "001-test.mp4")
        ckpt = first_path + ".ckpt"
        assert os.path.isfile(ckpt), "checkpoint should exist after pause"
        saved = sum(r[2] for r in __import__("json").load(open(ckpt, encoding="utf-8"))["ranges"])
        assert 0 < saved < len(RangeHandler.DATA), saved
        print("chunked pause: OK (saved {}/{} bytes)".format(saved, len(RangeHandler.DATA)))

        # Resume: new task reads checkpoint and completes
        t2 = DownloadTask(task, settings, Callbacks(), lambda: None)
        t2._probe_size = lambda u, headers=None: len(RangeHandler.DATA)
        t2._resolve_media = lambda ep, pp, use_cache=True: ({}, False)
        t2._dispatch = lambda get_url, folder, base: t2._download_stream(url, os.path.join(folder, base + ".mp4"), "video", 0, 0)
        t2.start()
        t2.join(timeout=30)
        assert t2.result == RESULT_COMPLETED, t2.error
        with open(first_path, "rb") as f:
            assert f.read() == RangeHandler.DATA
        assert not os.path.exists(ckpt), "checkpoint should be removed on completion"
        print("chunked resume: OK (bytes match source)")
    finally:
        httpd.shutdown()
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    test_parser()
    test_naming()
    test_chunked_resume()
    print("ALL TESTS PASSED")
