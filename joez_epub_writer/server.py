"""HTML 版的本機伺服器（只綁 127.0.0.1）。

為什麼需要：瀏覽器不允許直接雙擊開啟的 html 檔讀取本機檔案，所以 HTML 版自動載入 woff/ 字型庫（manifest.json）
必須透過 http 才行。Python 版視窗的「開啟 HTML 版」與命令列 `python run_writer.py --html` 共用這裡的程式。
連接埠優先用固定的 8765：瀏覽器的自動暫存（IndexedDB）以網址為單位，連接埠一變，HTML 版先前的暫存就看不到了。
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import threading
import time
import urllib.parse
import webbrowser
from typing import Optional

try:
    from .validator import app_dir
except ImportError:  # 平面資料夾執行時
    from validator import app_dir  # type: ignore

HTML_PORT = 8765


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:  # 不在主控台印每個請求
        pass

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")  # 字型庫 manifest 更新後，HTML 版重新整理就能看到
        super().end_headers()


def find_html_editor(folder: str) -> str:
    """工作資料夾內最新的 JoeZ_epub_Writer*.html（網頁版編輯器）；沒有回傳空字串。"""
    try:
        cands = [os.path.join(folder, n) for n in os.listdir(folder) if re.match(r"^JoeZ_epub_Writer.*\.html?$", n, re.I)]
    except OSError:
        return ""
    return max(cands, key=os.path.getmtime) if cands else ""


def start_server(work_dir: str, port: int = HTML_PORT) -> http.server.ThreadingHTTPServer:
    """在 work_dir 啟動伺服器（背景執行緒）。固定連接埠被占用時改用系統指派的連接埠。"""
    handler = functools.partial(QuietHandler, directory=work_dir)
    srv: Optional[http.server.ThreadingHTTPServer] = None
    for p in (port, 0):
        try:
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", p), handler)
            break
        except OSError:
            continue
    if srv is None:
        raise OSError("無法啟動本機伺服器")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def html_url(srv: http.server.ThreadingHTTPServer, html_path: str) -> str:
    return f"http://127.0.0.1:{srv.server_address[1]}/{urllib.parse.quote(os.path.basename(html_path))}"


def run_html_cli(work_dir: str = "") -> int:
    """命令列模式：啟動伺服器並開啟 HTML 版，直到按 Ctrl+C（或關閉視窗）。"""
    work = work_dir or app_dir()
    html = find_html_editor(work)
    if not html:
        print(f"找不到 JoeZ_epub_Writer*.html（工作資料夾：{work}）。請把 HTML 版放進這個資料夾。")
        return 1
    srv = start_server(work)
    url = html_url(srv, html)
    print(f"工作資料夾：{work}")
    print(f"HTML 版網址：{url}")
    if srv.server_address[1] != HTML_PORT:
        print(f"（注意：固定連接埠 {HTML_PORT} 被占用，這次改用 {srv.server_address[1]}；HTML 版先前的自動暫存會看不到，建議先關掉占用 {HTML_PORT} 的程式再重開）")
    print("字型庫：HTML 版會自動載入 woff/（依 woff/manifest.json）。")
    print("按 Ctrl+C 或關閉這個視窗即可停止。")
    webbrowser.open(url)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    srv.shutdown()
    srv.server_close()
    return 0
