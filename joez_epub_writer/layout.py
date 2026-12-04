"""工作資料夾的標準配置（Python 版與 HTML 版共用同一份約定）。

程式（run_writer.py）與 JoeZ_epub_Writer.html 放在同一個資料夾（工作資料夾），底下用子資料夾分類：

    工作資料夾/
      run_writer.py, joez_epub_writer/     Python 版
      JoeZ_epub_Writer_v*.html             HTML 版（預覽、文字整理）
      font/    原始字型（.otf .ttf；也可放已縮減的 .woff .woff2）
      woff/    縮減後的字型庫：Python 批次縮減的輸出；HTML 版自動載入這裡（含 manifest.json）
      books/   其他書籍（.epub .txt .docx）：合併字庫時讀取它們的用字
      output/  匯出的 EPUB 預設存放位置
      tools/   epubcheck（解壓縮後的整個 epubcheck-x.x.x 資料夾，需含 lib）

為了相容舊習慣，字型、書籍、epubcheck 找不到子資料夾時，也會看工作資料夾本身（根目錄）。
"""
from __future__ import annotations

import os
from typing import List

DIR_FONT = "font"
DIR_WOFF = "woff"
DIR_BOOKS = "books"
DIR_OUTPUT = "output"
DIR_TOOLS = "tools"
ALL_DIRS = (DIR_FONT, DIR_WOFF, DIR_BOOKS, DIR_OUTPUT, DIR_TOOLS)

MANIFEST_NAME = "manifest.json"          # 放在 woff/ 內，記錄各字型的角色（body／title），HTML 版據此載入

DIR_PURPOSE = {
    DIR_FONT: "原始字型（.otf .ttf，或已縮減的 .woff .woff2）",
    DIR_WOFF: "縮減後的字型庫（Python 批次縮減的輸出，HTML 版自動載入）",
    DIR_BOOKS: "其他書籍（.epub .txt .docx），合併字庫時讀取用字",
    DIR_OUTPUT: "匯出的 EPUB 預設存放位置",
    DIR_TOOLS: "epubcheck（解壓縮後的整個資料夾，需含 lib）",
}


def sub(work: str, name: str) -> str:
    return os.path.join(work, name)


def font_dirs(work: str) -> List[str]:
    """原始字型的搜尋順序：font/ → 根目錄。縮減後的 woff/ 另外看。"""
    return [sub(work, DIR_FONT), work]


def woff_dir(work: str) -> str:
    return sub(work, DIR_WOFF)


def book_dirs(work: str) -> List[str]:
    return [sub(work, DIR_BOOKS), work]


def output_dir(work: str) -> str:
    return sub(work, DIR_OUTPUT)


def tool_dirs(work: str) -> List[str]:
    return [sub(work, DIR_TOOLS), work]


def ensure_dirs(work: str) -> List[str]:
    """建立標準子資料夾，回傳這次新建立的名稱。"""
    made: List[str] = []
    for name in ALL_DIRS:
        path = sub(work, name)
        if not os.path.isdir(path):
            os.makedirs(path, exist_ok=True)
            made.append(name)
        readme = os.path.join(path, "README.md")  # .md 不會被當成書稿納入字庫
        if not os.path.exists(readme):
            with open(readme, "w", encoding="utf-8") as fh:
                fh.write(f"# {name}/\n\n{DIR_PURPOSE[name]}\n")
    return made
